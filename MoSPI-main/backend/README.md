# 🔒 Live Aggregation Engine - Privacy Enforcement Backend

Government-grade privacy enforcement layer for MoSPI Data Gateway statistical data API.

## 📋 Overview

The Live Aggregation Engine automatically inspects incoming SQL queries and enforces privacy by converting unsafe queries into safe aggregate queries. It prevents raw microdata exposure while maintaining analytical utility.

## 🎯 Key Features

### 1. **Automatic Query Inspection**
- Parses SQL queries to detect raw data access patterns
- Identifies sensitive fields (age, household_id, wages, etc.)
- Detects aggregate functions and GROUP BY clauses
- Analyzes WHERE clause complexity

### 2. **Risk Classification**
- **SAFE**: Already aggregated queries with GROUP BY
- **UNSAFE**: Raw microdata access without aggregation
- **HIGH_RISK**: Very specific filters that could identify individuals

### 3. **Automatic Transformation**
- Converts unsafe queries to aggregated versions
- Adds COUNT(*), AVG() for numeric fields
- Enforces GROUP BY on allowed dimensions only
- Preserves WHERE clause filters

### 4. **Privacy Controls**
- **k-anonymity**: Minimum cell count threshold (default: 10)
- **Cell Suppression**: Suppresses results below threshold
- **Dimension Control**: Only approved dimensions for grouping
- **No Raw Data Leakage**: Zero tolerance policy

## 🚀 Quick Start

### Installation

```bash
cd backend
pip install -r requirements.txt
```

### Basic Usage

```python
from live_aggregation_engine import enforce_privacy

# Inspect and transform a query
query = "SELECT age, wages FROM plfs_2023_24.person WHERE state = 'Tamil Nadu'"
result = enforce_privacy(query, min_cell_count=10)

print(result['privacy_action'])  # "AGGREGATED"
print(result['final_query'])     # Safe aggregated version
```

### Advanced Usage

```python
from live_aggregation_engine import LiveAggregationEngine, PrivacyConfig

# Custom configuration
config = PrivacyConfig(
    min_cell_count=20,
    allowed_dimensions={'state', 'gender', 'age_group'},
    suppress_small_groups=True
)

engine = LiveAggregationEngine(config)
result = engine.process_query(query)
```

## 📊 Examples

### Example 1: Unsafe Query → Aggregated

**Input:**
```sql
SELECT age, gender, wages 
FROM plfs_2023_24.person 
WHERE age > 25
```

**Output:**
```sql
SELECT COUNT(*) as record_count, AVG(age) as avg_age, AVG(wages) as avg_wages, state 
FROM plfs_2023_24.person 
WHERE age > 25 
GROUP BY state 
HAVING COUNT(*) >= 10
```

**Privacy Action:** `AGGREGATED`  
**Reason:** Raw access to sensitive fields: age, wages

---

### Example 2: High-Risk Query → Suppressed

**Input:**
```sql
SELECT * 
FROM plfs_2023_24.person 
WHERE age > 85 AND district = 'Lakshadweep'
```

**Privacy Action:** `SUPPRESSED`  
**Reason:** High-risk query with very specific filters; estimated 3 rows < threshold 10

---

### Example 3: Safe Query → Allowed

**Input:**
```sql
SELECT state, gender, COUNT(*) as total, AVG(wages) as avg_wages
FROM plfs_2023_24.person 
GROUP BY state, gender
HAVING COUNT(*) >= 10
```

**Privacy Action:** `ALLOWED`  
**Reason:** Query is already aggregated and safe

## 🔌 FastAPI Integration

### Start the API Server

```bash
python fastapi_integration.py
```

The API will be available at:
- **Server**: http://localhost:5000
- **Docs**: http://localhost:5000/api/docs
- **Health**: http://localhost:5000/health

### API Endpoints

#### 1. Inspect Query (No Execution)
```http
POST /api/v1/query/inspect
Content-Type: application/json

{
  "query": "SELECT age FROM persons WHERE state = 'Tamil Nadu'",
  "privacy_level": "standard"
}
```

#### 2. Execute Query (With Privacy)
```http
POST /api/v1/query/execute
Content-Type: application/json
X-API-Key: test_key_12345

{
  "query": "SELECT age, wages FROM plfs_2023_24.person",
  "metadata": {"user_id": "researcher_123"}
}
```

#### 3. Validate Query
```http
POST /api/v1/privacy/validate
Content-Type: application/json

{
  "query": "SELECT state, COUNT(*) FROM persons GROUP BY state"
}
```

#### 4. Get Privacy Config
```http
GET /api/v1/privacy/config
X-API-Key: test_key_12345
```

### Response Format

```json
{
  "success": true,
  "original_query": "SELECT age FROM persons",
  "final_query": "SELECT COUNT(*) as record_count, state FROM persons GROUP BY state HAVING COUNT(*) >= 10",
  "privacy_action": "AGGREGATED",
  "risk_level": "UNSAFE",
  "reason": "Automatically aggregated: Raw access to sensitive fields: age",
  "timestamp": "2026-02-02T10:30:00",
  "metadata": {
    "min_cell_count_enforced": 10,
    "has_aggregation": false,
    "transformation_applied": true
  },
  "results": [...]
}
```

## 🧪 Testing

### Run All Tests

```bash
pytest test_live_aggregation_engine.py -v
```

### Test Coverage Areas

- ✅ Query inspection and parsing
- ✅ Risk classification (SAFE, UNSAFE, HIGH_RISK)
- ✅ Query transformation logic
- ✅ Privacy action decisions
- ✅ k-anonymity enforcement
- ✅ Edge cases and error handling
- ✅ Real-world MoSPI scenarios
- ✅ Security attack prevention

### Example Test Output

```
test_detect_aggregate_functions PASSED
test_detect_select_star PASSED
test_safe_aggregated_query PASSED
test_unsafe_raw_data_query PASSED
test_transform_select_star PASSED
test_prevent_raw_identification PASSED
test_k_anonymity_enforcement PASSED
test_plfs_employment_query PASSED
```

## 🔧 Configuration Options

### PrivacyConfig Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `min_cell_count` | 10 | k-anonymity threshold |
| `allowed_dimensions` | See below | Approved GROUP BY dimensions |
| `suppress_small_groups` | True | Suppress results below threshold |
| `auto_aggregate` | True | Auto-transform unsafe queries |

### Default Allowed Dimensions

```python
{
    'state', 'gender', 'age_group', 'education_level',
    'location', 'employment_status', 'sector', 'district'
}
```

### Sensitive Raw Fields (Not Allowed)

```python
{
    'age', 'household_id', 'person_id', 'wages', 'income',
    'expenditure', 'aadhaar', 'phone', 'name', 'address',
    'exact_age', 'salary', 'ration_card', 'voter_id'
}
```

## 📐 Architecture

### Processing Flow

```
User Query
    ↓
┌─────────────────────┐
│ 1. Normalize Query  │
│ (lowercase, trim)   │
└─────────────────────┘
    ↓
┌─────────────────────┐
│ 2. Inspect Query    │
│ - Detect fields     │
│ - Check aggregation │
│ - Analyze filters   │
└─────────────────────┘
    ↓
┌─────────────────────┐
│ 3. Classify Risk    │
│ SAFE / UNSAFE /     │
│ HIGH_RISK           │
└─────────────────────┘
    ↓
┌─────────────────────┐
│ 4. Transform Query  │
│ - Add COUNT(*)      │
│ - Add GROUP BY      │
│ - Add HAVING        │
└─────────────────────┘
    ↓
┌─────────────────────┐
│ 5. Suppression      │
│ Check cell count    │
└─────────────────────┘
    ↓
Safe Query Output
```

## 🛡️ Security Features

### 1. **k-Anonymity Enforcement**
- Minimum group size of 10 (configurable)
- HAVING clause automatically added
- Small cells suppressed

### 2. **Re-identification Prevention**
- Detects high-risk filter combinations
- Prevents exact individual targeting
- Blocks linkage attack patterns

### 3. **Dimension Control**
- Only approved dimensions for grouping
- No raw ID fields allowed
- Age groups instead of exact age

### 4. **Audit Trail**
- All queries logged with privacy actions
- Risk levels recorded
- Transformation reasons documented

## 📈 Performance

- **Query Inspection**: < 10ms
- **Transformation**: < 50ms
- **Total Overhead**: < 100ms

Suitable for real-time API requests with minimal latency impact.

## 🎯 Use Cases

### For Researchers
- Submit natural queries
- Automatically protected
- Maintain analytical value

### For Data Stewards
- Enforce privacy policy
- Audit all data access
- Generate compliance reports

### For API Developers
- Easy integration
- RESTful endpoints
- Clear documentation

## 📚 Documentation

### Core Classes

- **`LiveAggregationEngine`**: Main privacy enforcement engine
- **`PrivacyConfig`**: Configuration dataclass
- **`QueryAnalysis`**: Analysis results dataclass
- **`PrivacyAction`**: Enum for actions (ALLOWED, AGGREGATED, SUPPRESSED)
- **`RiskLevel`**: Enum for risk levels (SAFE, UNSAFE, HIGH_RISK)

### Main Methods

- **`process_query(query, metadata)`**: Main entry point
- **`_inspect_query(query)`**: Analyze query structure
- **`_classify_risk(query, inspection)`**: Determine risk level
- **`_transform_query(query, inspection, risk)`**: Convert to safe version
- **`validate_group_by_dimensions(query)`**: Validate dimensions

## 🤝 Contributing

This is government infrastructure code. All changes must:

1. Pass all tests
2. Maintain privacy guarantees
3. Include documentation
4. Follow coding standards

## 📄 License

Developed for the **Ministry of Statistics and Programme Implementation (MoSPI)**, Government of India.

## 🆘 Support

For issues or questions:
- **Technical**: Check test suite for examples
- **Policy**: Refer to MoSPI data access guidelines
- **Security**: Report vulnerabilities immediately

---

<div align="center">

**🇮🇳 Privacy-First Data Access for India 🇮🇳**

Built with ❤️ for the Ministry of Statistics and Programme Implementation

</div>

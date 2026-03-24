# 🚀 Quick Start Guide - Full Stack Integration

## Starting the Full Application

### Option 1: Automated Startup (Recommended)

**Windows PowerShell:**
```powershell
# Start backend (Privacy Enforcement Engine)
cd backend
Start-Process python -ArgumentList "fastapi_integration.py" -WindowStyle Minimized
cd ..

# Start frontend (React UI)
npm start
```

### Option 2: Manual Startup (Two Terminals)

**Terminal 1 - Backend:**
```bash
cd backend
python fastapi_integration.py
```

**Terminal 2 - Frontend:**
```bash
npm start
```

---

## 🌐 Access the Application

Once both servers are running:

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:5000
- **API Documentation**: http://localhost:5000/api/docs
- **Health Check**: http://localhost:5000/health

---

## 🎯 Using the Privacy-Enforced Visual Filters

### Step-by-Step Instructions:

1. **Open Browser**: Navigate to http://localhost:3000

2. **Click "Visual Filters"** in the left sidebar (4th menu item)

3. **Select Survey**: Choose from dropdown (e.g., "PLFS 2023-24")

4. **Apply Filters** (optional):
   - Select states (Tamil Nadu, Kerala, etc.)
   - Choose age group (15-29, 30-44, etc.)
   - Select gender and education level

5. **Click "Apply Filters & Check Privacy"**

6. **See Privacy Enforcement Results**:
   - ✅ **Privacy Action**: ALLOWED / AGGREGATED / SUPPRESSED
   - ⚠️ **Risk Level**: SAFE / UNSAFE / HIGH_RISK
   - 📊 **Original Query**: Your raw SQL query
   - 🔒 **Privacy-Safe Query**: Automatically transformed query
   - 📝 **Reason**: Why transformation happened
   - 🛡️ **k-anonymity**: Minimum 10 records enforced

---

## 🔍 What You'll See

### Example Transformation:

**Your Query (Unsafe):**
```sql
SELECT person_id, age, gender, wages 
FROM plfs_2023_24.person 
WHERE state IN ('Tamil Nadu')
```

**Backend Transforms To (Safe):**
```sql
SELECT COUNT(*) as record_count, AVG(age) as avg_age, 
       AVG(wages) as avg_wages, gender, state 
FROM plfs_2023_24.person 
WHERE state IN ('Tamil Nadu') 
GROUP BY gender, state 
HAVING COUNT(*) >= 10
```

**Privacy Action:** `AGGREGATED`  
**Risk Level:** `UNSAFE` → `SAFE`  
**Reason:** "Raw access to sensitive fields: person_id, age, wages"

---

## ✨ Features in Action

### 1. **Automatic Privacy Protection**
- Detects raw microdata access
- Converts to aggregate queries
- Enforces k-anonymity (min 10 records)

### 2. **Risk Classification**
- 🟢 **SAFE**: Already aggregated
- 🟡 **UNSAFE**: Raw data access (auto-fixed)
- 🔴 **HIGH_RISK**: Very specific filters (suppressed)

### 3. **Live Backend Integration**
- Real-time query inspection
- Privacy transformation engine
- Government-grade security

### 4. **Visual Results**
- Color-coded privacy status
- Side-by-side query comparison
- Detailed transformation explanation

---

## 🐛 Troubleshooting

### Backend Not Running
If you see "Backend server is not running" error:
```bash
cd backend
python fastapi_integration.py
```

### Port Already in Use
```bash
# Kill process on port 3000 (frontend)
Get-Process -Id (Get-NetTCPConnection -LocalPort 3000).OwningProcess | Stop-Process

# Kill process on port 5000 (backend)
Get-Process -Id (Get-NetTCPConnection -LocalPort 5000).OwningProcess | Stop-Process
```

### Missing Dependencies
```bash
# Frontend
npm install

# Backend
cd backend
pip install fastapi uvicorn pydantic
```

---

## 📊 API Endpoints (Backend)

### Inspect Query (Privacy Check Only)
```http
POST http://localhost:5000/api/v1/query/inspect
Content-Type: application/json

{
  "query": "SELECT age FROM persons",
  "privacy_level": "standard"
}
```

### Execute Query (With Privacy)
```http
POST http://localhost:5000/api/v1/query/execute
Content-Type: application/json
X-API-Key: test_key_12345

{
  "query": "SELECT * FROM plfs_2023_24.person"
}
```

### Get Privacy Config
```http
GET http://localhost:5000/api/v1/privacy/config
```

---

## 🎓 Understanding the Flow

```
User Selects Filters
       ↓
Frontend Generates SQL
       ↓
Sends to Backend API (http://localhost:5000)
       ↓
Privacy Engine Inspects Query
       ↓
Classifies Risk: SAFE/UNSAFE/HIGH_RISK
       ↓
Transforms Query (if needed)
       ↓
Enforces k-anonymity (≥10 records)
       ↓
Returns Privacy-Safe Query
       ↓
Frontend Displays Results
```

---

## 📈 Testing Different Scenarios

### Test 1: Safe Query (Already Aggregated)
- Select survey: PLFS 2023-24
- Select multiple states
- Click Apply
- **Expected**: Privacy Action = `ALLOWED`

### Test 2: Unsafe Query (Gets Transformed)
- Select survey: HCES 2022-23
- Select 1-2 states only
- Choose specific age group and gender
- Click Apply
- **Expected**: Privacy Action = `AGGREGATED`

### Test 3: High-Risk Query (May be Suppressed)
- Try very specific filters (rare combinations)
- **Expected**: Privacy Action = `SUPPRESSED` (if too few records)

---

## 🔐 Privacy Guarantees

✅ **Zero Raw Microdata Exposure**  
✅ **Automatic k-Anonymity (k=10)**  
✅ **Small Cell Suppression**  
✅ **Re-identification Prevention**  
✅ **Government-Grade Security**

---

## 📚 Additional Resources

- **Backend README**: `backend/README.md`
- **API Documentation**: http://localhost:5000/api/docs
- **Interactive Demo**: `cd backend && python demo.py`
- **Run Tests**: `cd backend && pytest test_live_aggregation_engine.py`

---

<div align="center">

**🇮🇳 Privacy-First Data Access for India 🇮🇳**

Built for the Ministry of Statistics and Programme Implementation

</div>

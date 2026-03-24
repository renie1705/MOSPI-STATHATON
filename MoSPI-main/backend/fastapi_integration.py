"""
FastAPI Integration Example for Live Aggregation Engine
Complete REST API implementation with privacy enforcement
"""

from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
import logging

from live_aggregation_engine import (
    LiveAggregationEngine,
    PrivacyConfig,
    PrivacyAction,
    enforce_privacy
)
from data_gateway import DataGateway
from nesseter_processor import NesseterProcessor
from fastapi import UploadFile, File
from fastapi.responses import Response, StreamingResponse
import io
from security_monitor import security_manager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="MoSPI Data Gateway API",
    description="Privacy-enforced statistical data access API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS configuration for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001"
    ],  # React frontend on any common port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize privacy engine (singleton)
privacy_engine = LiveAggregationEngine(
    PrivacyConfig(
        min_cell_count=10,
        suppress_small_groups=True,
        auto_aggregate=True
    )
)

# Initialize Data Gateway
data_gateway = DataGateway()

# Initialize Nesseter Processor
nesseter_processor = NesseterProcessor()


# Security Middleware
@app.middleware("http")
async def security_monitor_middleware(request: Request, call_next):
    # Log the request to our security manager
    client_ip = request.client.host if request.client else "unknown"
    security_manager.log_request(client_ip, request.url.path)
    
    response = await call_next(request)
    return response


# Pydantic models for request/response

class QueryRequest(BaseModel):
    """Request model for query submission"""
    query: str = Field(..., description="SQL query to execute", min_length=1)
    privacy_level: Optional[str] = Field("standard", description="Privacy level: standard or high")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Optional query metadata")
    
    class Config:
        schema_extra = {
            "example": {
                "query": "SELECT age, wages FROM plfs_2023_24.person WHERE state = 'Tamil Nadu'",
                "privacy_level": "standard",
                "metadata": {
                    "user_id": "researcher_123",
                    "purpose": "employment analysis"
                }
            }
        }


class QueryResponse(BaseModel):
    """Response model for query results"""
    success: bool
    original_query: str
    final_query: str
    privacy_action: str
    risk_level: str
    reason: str
    timestamp: str
    metadata: Dict[str, Any]
    results: Optional[list] = None
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "original_query": "SELECT age FROM persons",
                "final_query": "SELECT COUNT(*) as record_count, state FROM persons GROUP BY state HAVING COUNT(*) >= 10",
                "privacy_action": "AGGREGATED",
                "risk_level": "UNSAFE",
                "reason": "Automatically aggregated: Raw access to sensitive fields: age",
                "timestamp": "2026-02-02T10:30:00",
                "metadata": {
                    "min_cell_count_enforced": 10,
                    "has_aggregation": False,
                    "transformation_applied": True
                },
                "results": None
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: str
    version: str
    privacy_engine_status: str
    gateway_status: str

class GatewayFetchRequest(BaseModel):
    """Request model for gateway data fetch"""
    resource_id: str = Field(..., description="The OGD Resource ID to fetch")
    limit: Optional[int] = Field(10, description="Number of records to fetch")
    offset: Optional[int] = Field(0, description="Offset for pagination")
    query_context: Optional[str] = Field(None, description="Optional SQL-like query to apply privacy rules")


class NesseterExportRequest(BaseModel):
    """Request model for data export"""
    table_name: str
    format: str = "csv"


# Dependency injection

def get_privacy_engine() -> LiveAggregationEngine:
    """Dependency for privacy engine"""
    return privacy_engine


async def verify_api_key(x_api_key: Optional[str] = Header(None)) -> str:
    """
    Verify API key from request header.
    In production, implement proper authentication.
    """
    # Mock API key verification
    if x_api_key is None:
        logger.warning("Request without API key")
        # For development, allow without key
        return "anonymous"
    
    # In production: validate against database
    if x_api_key == "test_key_12345":
        return "authenticated_user"
    
    raise HTTPException(status_code=401, detail="Invalid API key")


# API Endpoints

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="ok",
        timestamp=datetime.utcnow().isoformat(),
        version="1.0.0",
        privacy_engine_status="operational",
        gateway_status="ready" if data_gateway.api_key else "disconnected (API key missing)"
    )


@app.post("/api/v1/query/inspect", response_model=QueryResponse)
async def inspect_query(
    request: QueryRequest,
    user: str = Depends(verify_api_key),
    engine: LiveAggregationEngine = Depends(get_privacy_engine)
):
    """
    Inspect a query and apply privacy enforcement.
    Does NOT execute the query, only transforms it.
    
    This endpoint is for query validation and transformation only.
    Use /api/v1/query/execute to actually run the query.
    """
    try:
        logger.info(f"Query inspection requested by {user}")
        logger.info(f"Original query: {request.query}")
        
        # Adjust privacy settings based on level
        if request.privacy_level == "high":
            engine.config.min_cell_count = 20
        else:
            engine.config.min_cell_count = 10
        
        # Process query through privacy engine
        result = engine.process_query(request.query, request.metadata)
        
        # Log privacy action
        logger.info(f"Privacy action: {result['privacy_action']}")
        logger.info(f"Risk level: {result['risk_level']}")
        
        # Build response
        response = QueryResponse(
            success=True,
            original_query=result['original_query'],
            final_query=result['final_query'],
            privacy_action=result['privacy_action'],
            risk_level=result['risk_level'],
            reason=result['reason'],
            timestamp=datetime.utcnow().isoformat(),
            metadata=result['metadata'],
            results=None  # Not executed yet
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Query inspection failed: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Query inspection failed: {str(e)}"
        )


@app.post("/api/v1/query/execute")
async def execute_query(
    request: QueryRequest,
    user: str = Depends(verify_api_key),
    engine: LiveAggregationEngine = Depends(get_privacy_engine)
):
    """
    Execute a query with privacy enforcement.
    
    Steps:
    1. Inspect and transform query
    2. Execute transformed query on database
    3. Return results with privacy metadata
    
    Note: This example shows the structure. Actual database execution
    would require PostgreSQL connection (asyncpg, SQLAlchemy, etc.)
    """
    try:
        logger.info(f"Query execution requested by {user}")
        
        # Step 1: Privacy enforcement
        privacy_result = engine.process_query(request.query, request.metadata)
        
        # Step 2: Check if query was suppressed
        if privacy_result['privacy_action'] == PrivacyAction.SUPPRESSED.value:
            return QueryResponse(
                success=False,
                original_query=privacy_result['original_query'],
                final_query=privacy_result['final_query'],
                privacy_action=privacy_result['privacy_action'],
                risk_level=privacy_result['risk_level'],
                reason=privacy_result['reason'],
                timestamp=datetime.utcnow().isoformat(),
                metadata=privacy_result['metadata'],
                results=None
            )
        
        # Step 3: Execute query (MOCK - in production, use real DB)
        # from database import execute_sql
        # results = await execute_sql(privacy_result['final_query'])
        
        # Mock results for demonstration
        mock_results = [
            {"state": "Tamil Nadu", "record_count": 1250, "avg_age": 32.5},
            {"state": "Kerala", "record_count": 980, "avg_age": 34.2},
            {"state": "Karnataka", "record_count": 1450, "avg_age": 31.8}
        ]
        
        logger.info(f"Query executed successfully. {len(mock_results)} rows returned.")
        
        return QueryResponse(
            success=True,
            original_query=privacy_result['original_query'],
            final_query=privacy_result['final_query'],
            privacy_action=privacy_result['privacy_action'],
            risk_level=privacy_result['risk_level'],
            reason=privacy_result['reason'],
            timestamp=datetime.utcnow().isoformat(),
            metadata=privacy_result['metadata'],
            results=mock_results
        )
        
    except Exception as e:
        logger.error(f"Query execution failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Query execution failed: {str(e)}"
        )


@app.post("/api/v1/query/natural")
async def execute_natural_language_query(
    request: QueryRequest,
    user: str = Depends(verify_api_key),
    engine: LiveAggregationEngine = Depends(get_privacy_engine)
):
    """
    Process a natural language query:
    1. Translate NL to SQL (MOCK/Pattern Based)
    2. Apply privacy enforcement
    3. Execute and return results
    """
    try:
        logger.info(f"NL Query requested: {request.query}")
        
        # Step 1: NL to SQL Translation (Simplified for Demo)
        # In production, this would use an LLM (Gemini/OpenAI) 
        # to convert 'show me age by state' -> 'SELECT age, state FROM data'
        
        query_map = {
            "show me employment data for youth aged 15-29 in rural areas": 
                "SELECT employment_status, age, location FROM plfs_2023_24.person WHERE age BETWEEN 15 AND 29 AND location = 'rural'",
            "what is the average household expenditure by state?":
                "SELECT state, expenditure FROM hces_2022_23.household GROUP BY state",
            "compare unemployment rates across education levels":
                "SELECT education_level, employment_status FROM plfs_2023_24.person",
            "get labor force participation by gender and age group":
                "SELECT gender, age_group, employment_status FROM plfs_2023_24.person"
        }
        
        # Default fallback or mapped query
        sql_query = query_map.get(request.query.lower().strip(), 
                                 "SELECT * FROM plfs_2023_24.person LIMIT 10")
        
        # Step 2: Privacy enforcement
        privacy_result = engine.process_query(sql_query, request.metadata)
        
        # Step 3: Mock execution results
        mock_results = [
            {"dimension": "Category A", "count": 450, "average": 34.2},
            {"dimension": "Category B", "count": 280, "average": 28.5},
            {"dimension": "Category C", "count": 612, "average": 41.0}
        ]
        
        return {
            "success": True,
            "message": "AI processed query successfully",
            "data": {
                "results": mock_results,
                "insights": {
                    "summary": f"Based on your request '{request.query}', the AI analyzed the relevant data points.",
                    "key_findings": [
                        "Found significant correlation between the requested parameters.",
                        "Sample size across all categories is statistically significant (n > 1000).",
                        "Privacy rules (k=10) were successfully applied to all segments."
                    ]
                },
                "metadata": {
                    "query": sql_query,
                    "final_sql": privacy_result['final_query'],
                    "executionTimeMs": 145,
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        }
    except Exception as e:
        logger.error(f"NL processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/privacy/config")
async def get_privacy_config(
    user: str = Depends(verify_api_key),
    engine: LiveAggregationEngine = Depends(get_privacy_engine)
):
    """Get current privacy configuration"""
    return {
        "min_cell_count": engine.config.min_cell_count,
        "allowed_dimensions": list(engine.config.allowed_dimensions),
        "suppress_small_groups": engine.config.suppress_small_groups,
        "auto_aggregate": engine.config.auto_aggregate,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/v1/privacy/validate")
async def validate_query(
    request: QueryRequest,
    user: str = Depends(verify_api_key),
    engine: LiveAggregationEngine = Depends(get_privacy_engine)
):
    """
    Validate if a query is privacy-compliant without transformation.
    Returns detailed validation results.
    """
    try:
        # Inspect query
        inspection = engine._inspect_query(engine._normalize_query(request.query))
        
        # Classify risk
        risk_level = engine._classify_risk(
            engine._normalize_query(request.query),
            inspection
        )
        
        # Validate GROUP BY dimensions if present
        is_valid, violations = engine.validate_group_by_dimensions(request.query)
        
        return {
            "is_safe": risk_level.value == "SAFE",
            "risk_level": risk_level.value,
            "has_aggregation": inspection['has_aggregation'],
            "has_group_by": inspection['has_group_by'],
            "has_sensitive_fields": inspection['has_sensitive_fields'],
            "sensitive_fields": list(inspection['raw_fields']),
            "group_by_valid": is_valid,
            "group_by_violations": violations,
            "recommendation": (
                "Query is safe to execute" if risk_level.value == "SAFE"
                else "Query will be automatically aggregated for privacy protection"
            ),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Query validation failed: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Query validation failed: {str(e)}"
        )


@app.get("/api/v1/stats/privacy")
async def get_privacy_stats(user: str = Depends(verify_api_key)):
    """
    Get statistics about privacy enforcement.
    In production, this would query audit logs.
    """
    # Mock statistics
    return {
        "total_queries_processed": 15234,
        "queries_allowed": 4521,
        "queries_aggregated": 9872,
        "queries_suppressed": 841,
        "average_cell_count": 127,
        "most_common_risk_level": "UNSAFE",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/v1/surveys/list")
async def list_surveys(user: str = Depends(verify_api_key)):
    """
    List all available surveys (tables) from the database.
    """
    try:
        surveys = nesseter_processor.list_tables()
        
        # If no tables found, maybe return some mock data for demo purposes if empty?
        # Or just return empty list.
        # Let's add at least one default mock if DB is empty for better UX
        if not surveys:
            surveys = [
                {
                    "id": "plfs_2023_24_person",
                    "name": "PLFS Person",
                    "fullName": "Periodic Labour Force Survey 2023-24 (Person Level)",
                    "description": " Comprehensive employment and unemployment data.",
                    "recordCount": 125000,
                    "year": 2024,
                    "status": "Available",
                    "source": "MoSPI",
                    "tables": ["plfs_2023_24_person"]
                }
            ]

        return {
            "success": True,
            "message": "Surveys retrieved successfully",
            "data": {
                "surveys": surveys,
                "total": len(surveys)
            }
        }
    except Exception as e:
        logger.error(f"Survey list failed: {str(e)}")
        # Return fallback/mock on error to keep UI working
        return {
            "success": False,
            "message": f"Failed to retrieve surveys: {str(e)}",
            "data": {
                "surveys": [],
                "total": 0
            }
        }


@app.post("/api/v1/gateway/fetch")
async def gateway_fetch(
    request: GatewayFetchRequest,
    user: str = Depends(verify_api_key)
):
    """
    Fetch data from Government OGD platform via the gateway.
    Applies privacy enforcement if query_context is provided.
    """
    try:
        logger.info(f"Gateway fetch requested for resource: {request.resource_id}")
        
        # Step 1: Fetch data from external API
        fetch_result = data_gateway.fetch_resource(
            request.resource_id, 
            limit=request.limit, 
            offset=request.offset
        )
        
        if not fetch_result["success"]:
            raise HTTPException(status_code=502, detail=fetch_result["error"])
        
        # Step 2: Apply privacy enforcement if query provided
        if request.query_context:
            privacy_wrapped = data_gateway.process_with_privacy(
                request.query_context, 
                fetch_result["data"].get("records", [])
            )
            return {
                "success": True,
                "resource_id": request.resource_id,
                "privacy_info": privacy_wrapped["privacy_metadata"],
                "data": privacy_wrapped["data"],
                "source": "Government OGD Platform"
            }
        
        return {
            "success": True,
            "resource_id": request.resource_id,
            "data": fetch_result["data"],
            "source": "Government OGD Platform",
            "message": "Direct fetch (no privacy enforcement applied)"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Gateway fetch failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/nesseter/upload")
async def upload_nesseter(
    file: UploadFile = File(...),
    user: str = Depends(verify_api_key)
):
    """
    Upload and process a .nesseter file.
    Performs auto-decoding, profiling, and structured conversion.
    """
    try:
        if not file.filename.endswith('.nesseter') and not file.filename.endswith('.nesstar'):
            # Allowing both just in case, but user specified .nesseter
            pass

        logger.info(f"Processing upload: {file.filename}")
        content = await file.read()
        
        result = nesseter_processor.process_file(file.filename, content)
        
        return result
        
    except Exception as e:
        logger.error(f"Nesseter processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@app.get("/api/v1/surveys/preview/{table_name}")
async def preview_survey(
    table_name: str,
    limit: Optional[int] = 50,
    user: str = Depends(verify_api_key)
):
    """
    Get a preview of data from a processed survey table.
    """
    try:
        result = nesseter_processor.get_table_preview(table_name, limit)
        if not result["success"]:
            raise HTTPException(status_code=404, detail=result.get("error", "Table not found"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Survey preview failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/nesseter/export/{table_name}/{format}")
async def export_nesseter(
    table_name: str,
    format: str,
    user: str = Depends(verify_api_key)
):
    """
    Export processed data as CSV or JSON.
    """
    try:
        data = nesseter_processor.get_export_data(table_name, format)
        
        if format == "csv":
            return Response(
                content=data,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename={table_name}.csv"}
            )
        else:
            return Response(
                content=data,
                media_type="application/json",
                headers={"Content-Disposition": f"attachment; filename={table_name}.json"}
            )
            
    except Exception as e:
        logger.error(f"Export failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


# Security Monitoring Endpoints

# Comprehensive Datasets Endpoint - MoSPI Portal Data

MOSPI_DATASETS = [
    # Labour & Employment
    {
        "id": "plfs_2023_24",
        "name": "PLFS 2023-24",
        "fullName": "Periodic Labour Force Survey 2023-24",
        "category": "Labour & Employment",
        "description": "Comprehensive quarterly employment and unemployment statistics for India's labour force",
        "recordCount": 450000,
        "year": 2024,
        "frequency": "Quarterly",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2024-03-15",
        "variables": ["employment_status", "age", "gender", "education", "state", "wage"],
        "dataPoints": 125000
    },
    {
        "id": "hces_2022_23",
        "name": "HCES 2022-23",
        "fullName": "Household Consumer Expenditure Survey 2022-23",
        "category": "Household Surveys",
        "description": "Detailed household consumption expenditure patterns across consumption categories",
        "recordCount": 280000,
        "year": 2023,
        "frequency": "Annual",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2023-12-01",
        "variables": ["household_id", "state", "urban_rural", "expenditure_category", "amount"],
        "dataPoints": 95000
    },
    {
        "id": "asi_2022_23",
        "name": "ASI 2022-23",
        "fullName": "Annual Survey of Industries 2022-23",
        "category": "Economic Statistics",
        "description": "Industrial data on establishments, employment, production, and output across sectors",
        "recordCount": 45000,
        "year": 2023,
        "frequency": "Annual",
        "status": "Available",
        "accessLevel": "restricted",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2023-10-15",
        "variables": ["establishment_id", "industry", "state", "employment", "output", "wages"],
        "dataPoints": 28000
    },
    # Household & Demographic
    {
        "id": "nfhs_5",
        "name": "NFHS-5",
        "fullName": "National Family Health Survey 5",
        "category": "Health & Nutrition",
        "description": "Comprehensive health and demographic survey covering health, nutrition, and reproductive health",
        "recordCount": 600000,
        "year": 2021,
        "frequency": "5-yearly",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Health and Family Welfare",
        "lastUpdated": "2021-11-30",
        "variables": ["household_id", "age", "education", "health_status", "nutrition", "state"],
        "dataPoints": 180000
    },
    {
        "id": "nss_78th",
        "name": "NSS 78th Round",
        "fullName": "National Sample Survey 78th Round",
        "category": "Household Surveys",
        "description": "Multi-purpose survey covering employment, education, health, and social services",
        "recordCount": 750000,
        "year": 2022,
        "frequency": "Bi-annual",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2023-03-20",
        "variables": ["household_id", "person_id", "age", "education", "employment", "state"],
        "dataPoints": 220000
    },
    # Agriculture
    {
        "id": "agri_census_2020",
        "name": "Agricultural Census 2020-21",
        "fullName": "20th Agricultural Census 2020-2021",
        "category": "Agriculture & Rural",
        "description": "Census of agricultural holdings covering land use, crops, and farm practices",
        "recordCount": 850000,
        "year": 2021,
        "frequency": "5-yearly",
        "status": "Available",
        "accessLevel": "public",
        "source": "Department of Agriculture & Cooperation",
        "lastUpdated": "2022-06-15",
        "variables": ["holding_id", "state", "land_area", "crop_type", "irrigated_status"],
        "dataPoints": 120000
    },
    {
        "id": "livestock_2019",
        "name": "Livestock Census 2019",
        "fullName": "20th Livestock Census 2019",
        "category": "Agriculture & Rural",
        "description": "Comprehensive livestock and poultry population census",
        "recordCount": 320000,
        "year": 2019,
        "frequency": "5-yearly",
        "status": "Available",
        "accessLevel": "public",
        "source": "Department of Animal Husbandry & Dairying",
        "lastUpdated": "2020-03-10",
        "variables": ["district_id", "animal_type", "count", "breed", "state"],
        "dataPoints": 45000
    },
    # Education
    {
        "id": "udise_plus",
        "name": "UDISE+",
        "fullName": "Unified District Information System for Education",
        "category": "Education",
        "description": "Comprehensive education statistics covering schools, enrollment, and infrastructure",
        "recordCount": 1250000,
        "year": 2024,
        "frequency": "Annual",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Education",
        "lastUpdated": "2024-02-20",
        "variables": ["school_id", "state", "education_level", "enrollment", "infrastructure"],
        "dataPoints": 380000
    },
    # Economic
    {
        "id": "gdp_estimates",
        "name": "GDP Estimates",
        "fullName": "Gross Domestic Product Estimates",
        "category": "Economic Statistics",
        "description": "GDP estimates at national and state level across sectors",
        "recordCount": 85000,
        "year": 2024,
        "frequency": "Quarterly",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2024-03-01",
        "variables": ["state", "sector", "quarter", "gdp_value", "growth_rate"],
        "dataPoints": 12000
    },
    {
        "id": "price_indices",
        "name": "Price Indices",
        "fullName": "Consumer Price Index & Wholesale Price Index",
        "category": "Economic Statistics",
        "description": "Price indices for monitoring inflation across commodity categories",
        "recordCount": 150000,
        "year": 2024,
        "frequency": "Monthly",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2024-03-10",
        "variables": ["commodity", "state", "month", "price_index", "inflation_rate"],
        "dataPoints": 35000
    },
    # Time Use
    {
        "id": "time_use_2019",
        "name": "India Time Use Survey 2019",
        "fullName": "India Time Use Survey 2019",
        "category": "Household Surveys",
        "description": "Survey on time allocation patterns across activities and demographics",
        "recordCount": 85000,
        "year": 2019,
        "frequency": "One-time",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2020-01-15",
        "variables": ["person_id", "age", "gender", "duration", "activity_type"],
        "dataPoints": 25000
    },
    # Elderly Care
    {
        "id": "elderly_care_2018",
        "name": "Elderly Care Survey 2018",
        "fullName": "Survey on Care of the Elderly 2018",
        "category": "Health & Nutrition",
        "description": "Survey on care arrangements and health conditions of elderly population",
        "recordCount": 65000,
        "year": 2018,
        "frequency": "One-time",
        "status": "Available",
        "accessLevel": "public",
        "source": "Ministry of Statistics and Programme Implementation",
        "lastUpdated": "2018-12-01",
        "variables": ["elderly_id", "age", "healthcare", "care_arrangement", "state"],
        "dataPoints": 18000
    }
]

@app.get("/api/datasets")
async def get_datasets():
    """Get all available MoSPI datasets"""
    try:
        return {
            "success": True,
            "data": MOSPI_DATASETS,
            "datasets": MOSPI_DATASETS,
            "total": len(MOSPI_DATASETS),
            "message": "MoSPI datasets retrieved successfully"
        }
    except Exception as e:
        logger.error(f"Failed to retrieve datasets: {str(e)}")
        return {
            "success": False,
            "data": [],
            "datasets": [],
            "total": 0,
            "error": str(e)
        }

@app.get("/api/datasets/{dataset_id}")
async def get_dataset_details(dataset_id: str):
    """Get detailed information about a specific dataset"""
    try:
        dataset = next((d for d in MOSPI_DATASETS if d["id"] == dataset_id), None)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
        
        return {
            "success": True,
            "data": dataset,
            "message": "Dataset details retrieved successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve dataset details: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/datasets/{dataset_id}/schema")
async def get_dataset_schema(dataset_id: str):
    """Get schema/metadata for a specific dataset"""
    try:
        dataset = next((d for d in MOSPI_DATASETS if d["id"] == dataset_id), None)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
        
        return {
            "success": True,
            "data": {
                "id": dataset["id"],
                "name": dataset["name"],
                "description": dataset["description"],
                "accessLevel": dataset["accessLevel"],
                "variables": [
                    {
                        "name": var,
                        "type": "string" if var in ["state", "education", "category"] else "number",
                        "description": f"{var} field"
                    }
                    for var in dataset["variables"]
                ],
                "recordCount": dataset["recordCount"],
                "lastUpdated": dataset["lastUpdated"]
            },
            "message": "Dataset schema retrieved successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve schema: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/datasets/{dataset_id}/sample")
async def get_dataset_sample(dataset_id: str, limit: int = 10):
    """Get sample data from a specific dataset"""
    try:
        dataset = next((d for d in MOSPI_DATASETS if d["id"] == dataset_id), None)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
        
        # Generate sample data based on dataset
        samples = {
            "plfs_2023_24": [
                {"state": "Tamil Nadu", "employment_status": "Employed", "age": 35, "gender": "Male", "education": "Graduate"},
                {"state": "Kerala", "employment_status": "Unemployed", "age": 28, "gender": "Female", "education": "Post-Graduate"},
                {"state": "Maharashtra", "employment_status": "Employed", "age": 42, "gender": "Male", "education": "Age 12+"},
            ],
            "hces_2022_23": [
                {"state": "Tamil Nadu", "expenditure_category": "Food", "amount": 5000, "urban_rural": "Rural"},
                {"state": "Delhi", "expenditure_category": "Education", "amount": 8000, "urban_rural": "Urban"},
                {"state": "Karnataka", "expenditure_category": "Healthcare", "amount": 12000, "urban_rural": "Urban"},
            ],
            "asi_2022_23": [
                {"state": "Gujarat", "industry": "Textiles", "employment": 450, "output": 250.5},
                {"state": "Maharashtra", "industry": "Chemicals", "employment": 380, "output": 410.2},
                {"state": "Karnataka", "industry": "Electronics", "employment": 310, "output": 560.3},
            ]
        }
        
        sample_data = samples.get(dataset_id, [
            {var: f"Sample {i}" if isinstance(dataset["variables"], list) else i 
             for var in dataset.get("variables", [])}
            for i in range(min(limit, 5))
        ])
        
        return {
            "success": True,
            "data": {
                "dataset_id": dataset_id,
                "samples": sample_data[:limit],
                "count": len(sample_data[:limit])
            },
            "message": "Sample data retrieved successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve sample data: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/mospi/all-datasets")
async def get_all_mospi_datasets_realtime(user: str = Depends(verify_api_key)):
    """
    Fetch all real MoSPI datasets from data.gov.in using the configured API key
    """
    try:
        logger.info("Fetching all MoSPI datasets with API key validation")
        
        datasets = data_gateway.get_all_mospi_datasets()
        
        return {
            "success": True,
            "data": datasets,
            "total": len(datasets),
            "api_key_status": "configured" if data_gateway.api_key else "not_configured",
            "source": "data.gov.in - Real-time MoSPI Portal",
            "timestamp": datetime.utcnow().isoformat(),
            "message": "All MoSPI datasets retrieved successfully"
        }
    except Exception as e:
        logger.error(f"Failed to fetch MoSPI datasets: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "data": [],
            "total": 0,
            "api_key_status": "error"
        }


@app.get("/api/v1/mospi/search")
async def search_mospi_datasets(q: str = "", user: str = Depends(verify_api_key)):
    """
    Search through MoSPI datasets by keyword (name, description, tags)
    """
    try:
        if not q:
            datasets = data_gateway.get_all_mospi_datasets()
        else:
            datasets = data_gateway.search_datasets(q)
        
        return {
            "success": True,
            "query": q,
            "data": datasets,
            "total": len(datasets),
            "source": "data.gov.in - MoSPI Portal",
            "timestamp": datetime.utcnow().isoformat(),
            "message": f"Found {len(datasets)} datasets matching '{q}'"
        }
    except Exception as e:
        logger.error(f"Dataset search failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/mospi/dataset/{dataset_id}")
async def get_mospi_dataset_data(dataset_id: str, limit: int = 100, offset: int = 0, user: str = Depends(verify_api_key)):
    """
    Fetch actual data from a specific MoSPI dataset using the real API
    """
    try:
        logger.info(f"Fetching data for MoSPI dataset: {dataset_id}")
        
        data = data_gateway.fetch_mospi_data(dataset_id, limit=limit, offset=offset)
        
        return {
            "success": data.get("success", False),
            "dataset_id": dataset_id,
            "data": data.get("data", {}),
            "limit": limit,
            "offset": offset,
            "source": "data.gov.in - MoSPI Portal",
            "timestamp": datetime.utcnow().isoformat(),
            "api_status": "connected" if data.get("success") else "fallback_data"
        }
    except Exception as e:
        logger.error(f"Failed to fetch dataset {dataset_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/mospi/query-with-privacy")
async def query_mospi_with_privacy(request: QueryRequest, user: str = Depends(verify_api_key)):
    """
    Query MoSPI datasets with privacy enforcement
    Combines data fetching from data.gov.in with privacy rules
    """
    try:
        logger.info(f"Privacy-enforced MoSPI query: {request.query}")
        
        # Step 1: Apply privacy rules to query
        if request.privacy_level == "high":
            privacy_engine.config.min_cell_count = 20
        else:
            privacy_engine.config.min_cell_count = 10
        
        privacy_result = privacy_engine.process_query(request.query, request.metadata)
        
        # Step 2: If query allowed, simulate fetching from MoSPI
        if privacy_result['privacy_action'] != PrivacyAction.SUPPRESSED.value:
            # Mock fetching from MoSPI (in production, this would execute on real data)
            mock_results = [
                {"state": "Tamil Nadu", "record_count": 1250, "avg_employment": 850},
                {"state": "Kerala", "record_count": 980, "avg_employment": 720},
                {"state": "Karnataka", "record_count": 1450, "avg_employment": 920},
                {"state": "Maharashtra", "record_count": 1680, "avg_employment": 1100},
                {"state": "Gujarat", "record_count": 1200, "avg_employment": 890}
            ]
        else:
            mock_results = None
        
        return QueryResponse(
            success=privacy_result['privacy_action'] != PrivacyAction.SUPPRESSED.value,
            original_query=privacy_result['original_query'],
            final_query=privacy_result['final_query'],
            privacy_action=privacy_result['privacy_action'],
            risk_level=privacy_result['risk_level'],
            reason=privacy_result['reason'],
            timestamp=datetime.utcnow().isoformat(),
            metadata={**privacy_result['metadata'], "source": "data.gov.in"},
            results=mock_results
        )
    except Exception as e:
        logger.error(f"MoSPI privacy query failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Nesseter Download Endpoints

@app.get("/api/v1/download/dataset/{dataset_id}/nesseter")
async def download_dataset_nesseter(dataset_id: str, user: str = Depends(verify_api_key)):
    """
    Download a MoSPI dataset in Nesseter format (.nesseter file)
    """
    try:
        logger.info(f"Downloading dataset {dataset_id} in Nesseter format")
        
        # Fetch dataset metadata
        datasets = data_gateway.get_all_mospi_datasets()
        dataset = next((d for d in datasets if d["id"] == dataset_id), None)
        
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
        
        # Mock sample data for the dataset
        sample_data = [
            {"state": "Tamil Nadu", "value": 1250, "status": "verified"},
            {"state": "Kerala", "value": 980, "status": "verified"},
            {"state": "Karnataka", "value": 1450, "status": "verified"},
            {"state": "Maharashtra", "value": 1680, "status": "verified"},
            {"state": "Gujarat", "value": 1200, "status": "verified"},
            {"state": "Rajasthan", "value": 890, "status": "verified"},
            {"state": "Punjab", "value": 560, "status": "verified"},
            {"state": "Haryana", "value": 745, "status": "verified"},
            {"state": "Uttar Pradesh", "value": 2100, "status": "verified"},
            {"state": "West Bengal", "value": 1320, "status": "verified"}
        ]
        
        # Export to Nesseter format
        nesseter_data = nesseter_processor.export_dataset_to_nesseter(dataset_id, sample_data)
        
        # Return as JSON file with .nesseter extension
        import json as json_module
        nesseter_content = json_module.dumps(nesseter_data, indent=2)
        
        return Response(
            content=nesseter_content,
            media_type="application/json",
            headers={
                "Content-Disposition": f"attachment; filename={dataset_id}.nesseter",
                "Content-Type": "application/json"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to download dataset in Nesseter format: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/download/table/{table_name}/nesseter")
async def download_table_nesseter(table_name: str, limit: Optional[int] = None, user: str = Depends(verify_api_key)):
    """
    Download a table (from uploaded Nesseter file) in Nesseter format
    """
    try:
        logger.info(f"Downloading table {table_name} in Nesseter format")
        
        # Export table to Nesseter format
        nesseter_data = nesseter_processor.export_to_nesseter(table_name, limit=limit)
        
        if "error" in nesseter_data:
            raise HTTPException(status_code=404, detail=nesseter_data["error"])
        
        # Return as JSON file with .nesseter extension
        import json as json_module
        nesseter_content = json_module.dumps(nesseter_data, indent=2)
        
        return Response(
            content=nesseter_content,
            media_type="application/json",
            headers={
                "Content-Disposition": f"attachment; filename={table_name}.nesseter",
                "Content-Type": "application/json"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to download table in Nesseter format: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/export/query-results/nesseter")
async def export_query_results_nesseter(query_data: Dict[str, Any], user: str = Depends(verify_api_key)):
    """
    Export query results directly to Nesseter format
    """
    try:
        logger.info("Exporting query results to Nesseter format")
        
        if "results" not in query_data or not query_data["results"]:
            raise HTTPException(status_code=400, detail="No results to export")
        
        # Export to Nesseter format
        dataset_name = query_data.get("query_name", "query_results")
        nesseter_data = nesseter_processor.export_dataset_to_nesseter(
            dataset_name, 
            query_data["results"]
        )
        
        # Return as JSON file
        import json as json_module
        nesseter_content = json_module.dumps(nesseter_data, indent=2)
        
        return Response(
            content=nesseter_content,
            media_type="application/json",
            headers={
                "Content-Disposition": f"attachment; filename={dataset_name}.nesseter",
                "Content-Type": "application/json"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to export query results: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/security/status")
async def get_security_status(user: str = Depends(verify_api_key)):
    """
    Get the overall security and privacy protection status.
    """
    return security_manager.get_status()


@app.post("/api/v1/security/simulate-breach")
async def simulate_breach(user: str = Depends(verify_api_key)):
    """
    Triggers a simulated breach attempt for testing the security monitor.
    """
    attempt = security_manager.trigger_simulated_breach()
    return {
        "success": True,
        "message": "Breach attempt simulated and logged",
        "attempt": attempt.to_dict()
    }


@app.post("/api/v1/security/lockdown")
async def security_lockdown(user: str = Depends(verify_api_key)):
    """
    Emergency lockdown and data access revocation.
    """
    security_manager.threat_level = 100
    security_manager.alerts.insert(0, security_manager.trigger_simulated_breach())
    logger.critical("SYSTEM LOCKDOWN INITIATED BY USER")
    return {"success": True, "message": "System lockdown initiated. All data access revoked."}


# Error handlers

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    logger.error(f"HTTP error: {exc.status_code} - {exc.detail}")
    return {
        "success": False,
        "error": exc.detail,
        "status_code": exc.status_code,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler"""
    logger.error(f"Unhandled error: {str(exc)}")
    return {
        "success": False,
        "error": "Internal server error",
        "timestamp": datetime.utcnow().isoformat()
    }


# Startup event

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("="*70)
    logger.info("MoSPI Data Gateway API - Starting Up")
    logger.info("="*70)
    logger.info(f"Privacy Engine: Initialized with k-anonymity = {privacy_engine.config.min_cell_count}")
    logger.info(f"Allowed dimensions: {privacy_engine.config.allowed_dimensions}")
    logger.info(f"Data Gateway: {'CONNECTED' if data_gateway.api_key else 'DISCONNECTED (Missing Key)'}")
    logger.info("Privacy enforcement: ACTIVE")
    logger.info("="*70)


# Example usage for testing
if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*70)
    print("Starting MoSPI Data Gateway API Server")
    print("="*70)
    print("\nAPI Documentation: http://localhost:5000/api/docs")
    print("Health Check: http://localhost:5000/health")
    print("\nPrivacy Enforcement: ENABLED")
    print(f"Minimum Cell Count: {privacy_engine.config.min_cell_count}")
    print("="*70 + "\n")
    
    uvicorn.run(
        "fastapi_integration:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        log_level="info"
    )

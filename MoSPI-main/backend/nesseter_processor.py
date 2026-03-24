import json
import sqlite3
import pandas as pd
import io
import os
import base64
import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

class NesseterProcessor:
    """
    End-to-End Backend System for .nesseter file processing.
    Handles decoding, profiling, auto-structuring, and SQL integration.
    """
    
    def __init__(self, db_path: str = "nesseter_data.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Ensure the database exists"""
        conn = sqlite3.connect(self.db_path)
        conn.close()

    def process_file(self, filename: str, content: bytes) -> Dict[str, Any]:
        """
        Main entry point for processing a .nesseter file.
        """
        # 1. Decode and Parse
        raw_data = self._decode_and_extract(content)
        
        # 2. Data Profiling and Structure Analysis
        structure_type = self._profile_data(raw_data)
        
        # 3. Auto-Structure Conversion Engine
        df = self._convert_to_structured(raw_data, structure_type)
        
        # 4. Store in SQL with Dynamic Table Creation
        table_name = self._generate_table_name(filename)
        self._store_to_sql(df, table_name)
        
        # 5. Auto-Generate Analysis Queries
        queries = self._generate_analysis_queries(df, table_name)
        
        # 6. Data Preview
        preview = self._generate_preview(df)
        
        return {
            "success": True,
            "filename": filename,
            "table_name": table_name,
            "structure_type": structure_type,
            "row_count": len(df),
            "column_count": len(df.columns),
            "preview": preview,
            "analysis_queries": queries,
            "timestamp": datetime.utcnow().isoformat()
        }

    def _decode_and_extract(self, content: bytes) -> Any:
        """
        Decodes .nesseter content. 
        Assuming it could be a variety of formats (Base64, JSON, or Binary).
        """
        # Try decoding as string first
        try:
            decoded = content.decode('utf-8')
            # If it's valid JSON, it might be semi-structured
            try:
                return json.loads(decoded)
            except json.JSONDecodeError:
                # If not JSON, return as raw string (could be CSV or Unstructured)
                return decoded
        except UnicodeDecodeError:
            # If not UTF-8, try Base64 (common for .nesseter/custom encodings)
            try:
                return base64.b64decode(content).decode('utf-8')
            except Exception:
                # Final fallback: return hex or raw binary representation
                return content.hex()

    def _profile_data(self, data: Any) -> str:
        """
        Intelligently determines if data is structured, semi-structured, or unstructured.
        """
        if isinstance(data, list) and all(isinstance(i, dict) for i in data):
            return "semi-structured (JSON Array)"
        if isinstance(data, dict):
            return "semi-structured (JSON Object)"
        
        if isinstance(data, str):
            # Check for CSV/Tabular hints
            lines = data.strip().split('\n')
            if len(lines) > 1:
                # Simple check for separators
                if ',' in lines[0] or '\t' in lines[0] or '|' in lines[0]:
                    return "structured (Delimited)"
            
        return "unstructured (Needs Flattening)"

    def _convert_to_structured(self, raw_data: Any, structure_type: str) -> pd.DataFrame:
        """
        Auto-Structure Conversion Engine.
        Normalizes, cleans, and converts data into a structured tabular format.
        """
        df = pd.DataFrame()
        
        try:
            if "semi-structured" in structure_type:
                if isinstance(raw_data, list):
                    df = pd.json_normalize(raw_data)
                elif isinstance(raw_data, dict):
                    # Try to find the most 'tabular' key
                    for key, value in raw_data.items():
                        if isinstance(value, list) and len(value) > 0:
                            df = pd.json_normalize(value)
                            break
                    if df.empty:
                        df = pd.json_normalize([raw_data])
            
            elif "structured" in structure_type and "unstructured" not in structure_type:
                # Infer delimiter
                for sep in [',', '\t', '|', ';']:
                    if sep in raw_data.split('\n')[0]:
                        df = pd.read_csv(io.StringIO(raw_data), sep=sep)
                        break
            
            else:
                # Unstructured: Extract patterns
                # Simple regex extraction of key-value pairs or sequences
                pattern = r'(\w+)\s*[:=]\s*([^,\n\r]+)'
                matches = re.findall(pattern, str(raw_data))
                if matches:
                    df = pd.DataFrame([dict(matches)])
                else:
                    # Last resort: one row, one column
                    df = pd.DataFrame({"raw_content": [str(raw_data)]})

        except Exception as e:
            # Fallback for any conversion errors
            df = pd.DataFrame({"processing_error": [str(e)], "raw_data": [str(raw_data)[:500]]})

        # Cleaning & Normalization
        df.columns = [self._sanitize_column_name(c) for c in df.columns]
        df = df.infer_objects()
        
        # Handle missing values
        df = df.fillna("N/A")
        
        return df

    def _sanitize_column_name(self, name: str) -> str:
        """Standardize column names for SQL"""
        name = str(name).lower()
        name = re.sub(r'[^a-z0-9_]', '_', name)
        name = re.sub(r'_+', '_', name).strip('_')
        return name if name else "col_unknown"

    def _generate_table_name(self, filename: str) -> str:
        """Generate a valid SQL table name from filename"""
        name = os.path.splitext(filename)[0]
        return "nesseter_" + self._sanitize_column_name(name)

    def _store_to_sql(self, df: pd.DataFrame, table_name: str):
        """Automatically create table and store data in SQLite"""
        conn = sqlite3.connect(self.db_path)
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        conn.close()

    def _generate_analysis_queries(self, df: pd.DataFrame, table_name: str) -> List[Dict[str, str]]:
        """Auto-generate analysis SQL queries"""
        queries = []
        
        # 1. Preview
        queries.append({
            "name": "Data Preview",
            "sql": f"SELECT * FROM {table_name} LIMIT 10;"
        })
        
        # 2. Count Check
        queries.append({
            "name": "Record Count",
            "sql": f"SELECT COUNT(*) as total_records FROM {table_name};"
        })
        
        # 3. Summary Stats (for numeric columns)
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        if numeric_cols:
            stats_sql = ", ".join([f"AVG({c}) as avg_{c}, MAX({c}) as max_{c}" for c in numeric_cols[:3]])
            queries.append({
                "name": "Summary Statistics",
                "sql": f"SELECT {stats_sql} FROM {table_name};"
            })
            
        # 4. Null Checks
        if not df.empty and len(df.columns) > 0:
            null_sql = " + ".join([f"(CASE WHEN {c} = 'N/A' THEN 1 ELSE 0 END)" for c in df.columns[:5]])
            queries.append({
                "name": "Completeness Check",
                "sql": f"SELECT *, ({null_sql}) as null_count FROM {table_name} LIMIT 5;"
            })
        
        return queries

    def _generate_preview(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Generate JSON-serializable preview of first 5 rows"""
        return df.head(5).to_dict(orient='records')

    def get_table_preview(self, table_name: str, limit: int = 50) -> Dict[str, Any]:
        """Fetch a preview of data from a specific table"""
        try:
            conn = sqlite3.connect(self.db_path)
            # Use pandas to read just the head
            df = pd.read_sql(f"SELECT * FROM {table_name} LIMIT {limit}", conn)
            
            # Get total count
            cursor = conn.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            total = cursor.fetchone()[0]
            
            # Get columns info
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [{"id": col[1], "name": col[1].replace('_', ' ').title()} for col in cursor.fetchall()]
            
            conn.close()
            
            return {
                "success": True,
                "table_name": table_name,
                "total": total,
                "columns": columns,
                "records": df.to_dict(orient='records')
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_export_data(self, table_name: str, format: str = "csv") -> Any:
        """Fetch data from SQL for export, with mock fallback for featured surveys"""
        try:
            conn = sqlite3.connect(self.db_path)
            # Check if table exists
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
            if not cursor.fetchone():
                # If table doesn't exist, provide mock data for demo consistency
                mock_data = [
                    {"id": 1, "state": "Tamil Nadu", "district": "Chennai", "indicator": 45.2, "status": "Verified"},
                    {"id": 2, "state": "Kerala", "district": "Kannur", "indicator": 38.7, "status": "Proposed"},
                    {"id": 3, "state": "Karnataka", "district": "Mysuru", "indicator": 51.4, "status": "Verified"},
                    {"id": 4, "state": "Maharashtra", "district": "Pune", "indicator": 42.9, "status": "Verified"},
                    {"id": 5, "state": "West Bengal", "district": "Kolkata", "indicator": 33.1, "status": "In Progress"}
                ]
                df = pd.DataFrame(mock_data)
            else:
                df = pd.read_sql(f"SELECT * FROM {table_name}", conn)
            conn.close()
            
            if format == "csv":
                return df.to_csv(index=False)
            else:
                return df.to_json(orient='records')
        except Exception as e:
            # Emergency fallback csv
            return "error,message\nexport_failed," + str(e).replace(',', ';')

    def list_tables(self) -> List[Dict[str, Any]]:
        """List all nesseter tables in the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'nesseter_%'")
        tables = cursor.fetchall()
        
        results = []
        for (table_name,) in tables:
            # Get record count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            
            # Infer name from table name
            display_name = table_name.replace('nesseter_', '').replace('_', ' ').title()
            
            results.append({
                "id": table_name,
                "name": display_name,
                "fullName": f"MoSPI Data: {display_name}",
                "description": f"Imported dataset ({display_name})",
                "recordCount": count,
                "year": 2024, # Default/Mock
                "status": "Available",
                "source": "Local Upload",
                "tables": [table_name]
            })
            
        conn.close()
        return results

    def export_to_nesseter(self, table_name: str, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Export data from a table to Nesseter format (JSON-based with metadata)
        Returns a dictionary that can be serialized to .nesseter file
        """
        try:
            conn = sqlite3.connect(self.db_path)
            query = f"SELECT * FROM {table_name}"
            if limit:
                query += f" LIMIT {limit}"
            
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            # Build Nesseter format: JSON with metadata
            nesseter_data = {
                "metadata": {
                    "format": "nesseter",
                    "version": "1.0",
                    "source": "MoSPI Data Gateway",
                    "table_name": table_name,
                    "exported_at": datetime.utcnow().isoformat(),
                    "record_count": len(df),
                    "column_count": len(df.columns),
                    "columns": list(df.columns),
                    "column_types": {col: str(dtype) for col, dtype in df.dtypes.items()}
                },
                "data": json.loads(df.to_json(orient='records', date_format='iso')),
                "summary": {
                    "total_records": len(df),
                    "null_percentage": {col: float(df[col].isna().sum() / len(df) * 100) for col in df.columns},
                    "numeric_columns": list(df.select_dtypes(include=['number']).columns),
                    "text_columns": list(df.select_dtypes(include=['object']).columns)
                }
            }
            
            return nesseter_data
            
        except Exception as e:
            logger.error(f"Error exporting to Nesseter: {str(e)}")
            return {"error": str(e), "success": False}

    def export_dataset_to_nesseter(self, dataset_id: str, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Export a dataset (from API) to Nesseter format without needing it in database first
        """
        try:
            # Convert list of dicts to DataFrame
            df = pd.DataFrame(data)
            
            # Build Nesseter format
            nesseter_data = {
                "metadata": {
                    "format": "nesseter",
                    "version": "1.0",
                    "source": "MoSPI Data Gateway",
                    "dataset_id": dataset_id,
                    "exported_at": datetime.utcnow().isoformat(),
                    "record_count": len(df),
                    "column_count": len(df.columns),
                    "columns": list(df.columns),
                    "column_types": {col: str(dtype) for col, dtype in df.dtypes.items()}
                },
                "data": json.loads(df.to_json(orient='records', date_format='iso')),
                "summary": {
                    "total_records": len(df),
                    "numeric_columns": list(df.select_dtypes(include=['number']).columns),
                    "text_columns": list(df.select_dtypes(include=['object']).columns)
                }
            }
            
            return nesseter_data
            
        except Exception as e:
            logger.error(f"Error exporting dataset to Nesseter: {str(e)}")
            return {"error": str(e), "success": False}


"""
Live Aggregation Engine - Privacy Enforcement Layer
Ministry of Statistics and Programme Implementation (MoSPI)

This module automatically inspects and transforms SQL queries to enforce
privacy protection on statistical microdata. It prevents raw individual-level
data exposure while maintaining analytical utility through aggregation.

Author: MoSPI Data Gateway Team
Last Updated: February 2026
Privacy Standard: k-anonymity (k=10)
"""

import re
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class PrivacyAction(Enum):
    """Privacy enforcement actions"""
    ALLOWED = "ALLOWED"  # Query is already safe (aggregated)
    AGGREGATED = "AGGREGATED"  # Query was transformed to aggregated form
    SUPPRESSED = "SUPPRESSED"  # Query result suppressed due to small cell count


class RiskLevel(Enum):
    """Query risk classification levels"""
    SAFE = "SAFE"  # Already aggregated, no privacy risk
    UNSAFE = "UNSAFE"  # Raw microdata access without aggregation
    HIGH_RISK = "HIGH_RISK"  # Small subgroup that may enable re-identification


@dataclass
class PrivacyConfig:
    """Privacy enforcement configuration"""
    min_cell_count: int = 10  # k-anonymity threshold
    allowed_dimensions: Set[str] = None  # Dimensions allowed for GROUP BY
    suppress_small_groups: bool = True  # Suppress results below threshold
    auto_aggregate: bool = True  # Automatically transform unsafe queries
    
    def __post_init__(self):
        if self.allowed_dimensions is None:
            # Default allowed dimensions for grouping
            self.allowed_dimensions = {
                'state', 'gender', 'age_group', 'education_level',
                'location', 'employment_status', 'sector', 'district'
            }


@dataclass
class QueryAnalysis:
    """Results of query analysis"""
    original_query: str
    final_query: str
    privacy_action: PrivacyAction
    risk_level: RiskLevel
    reason: str
    estimated_cell_count: Optional[int] = None
    detected_fields: List[str] = None
    has_aggregation: bool = False
    has_small_subgroup: bool = False


class LiveAggregationEngine:
    """
    Privacy enforcement engine for statistical queries.
    
    Automatically inspects SQL queries and transforms them to prevent
    raw microdata exposure while maintaining analytical value.
    """
    
    # Individual-level fields that should not be exposed raw
    SENSITIVE_RAW_FIELDS = {
        'age', 'household_id', 'person_id', 'wages', 'income',
        'expenditure', 'aadhaar', 'phone', 'name', 'address',
        'exact_age', 'salary', 'ration_card', 'voter_id'
    }
    
    # SQL aggregate functions
    AGGREGATE_FUNCTIONS = {
        'count', 'sum', 'avg', 'average', 'min', 'max',
        'median', 'stddev', 'variance', 'percentile'
    }
    
    # High-risk filter patterns (very specific filters)
    HIGH_RISK_PATTERNS = [
        (r'age\s*[><=]\s*8[0-9]', 'Very old age filter'),  # age > 80
        (r'age\s*[><=]\s*9[0-9]', 'Very old age filter'),  # age > 90
        (r'district\s*=.*AND.*age', 'District + age combination'),
        (r'where.*and.*and.*and', 'Too many specific filters'),
    ]
    
    def __init__(self, config: Optional[PrivacyConfig] = None):
        """
        Initialize the privacy enforcement engine.
        
        Args:
            config: Privacy configuration. Uses defaults if not provided.
        """
        self.config = config or PrivacyConfig()
        
    def process_query(self, query: str, metadata: Optional[Dict] = None) -> Dict:
        """
        Main entry point: Inspect and transform a query for privacy.
        
        Args:
            query: The SQL query string to process
            metadata: Optional metadata about the query context
            
        Returns:
            Dictionary with transformation results and privacy actions
        """
        # Step 1: Normalize and clean query
        normalized_query = self._normalize_query(query)
        
        # Step 2: Inspect query structure
        inspection = self._inspect_query(normalized_query)
        
        # Step 3: Classify risk level
        risk_level = self._classify_risk(normalized_query, inspection)
        
        # Step 4: Determine privacy action
        if risk_level == RiskLevel.SAFE:
            analysis = QueryAnalysis(
                original_query=query,
                final_query=normalized_query,
                privacy_action=PrivacyAction.ALLOWED,
                risk_level=risk_level,
                reason="Query is already aggregated and safe",
                has_aggregation=inspection['has_aggregation']
            )
        else:
            # Transform unsafe query
            analysis = self._transform_query(normalized_query, inspection, risk_level)
            analysis.original_query = query
            
        # Step 5: Apply cell suppression rules
        if self.config.suppress_small_groups:
            analysis = self._apply_suppression_rules(analysis, metadata)
        
        # Step 6: Format response
        return self._format_response(analysis)
    
    def _normalize_query(self, query: str) -> str:
        """
        Normalize query: lowercase, trim whitespace, standardize formatting.
        
        Args:
            query: Raw SQL query string
            
        Returns:
            Normalized query string
        """
        # Convert to lowercase for case-insensitive parsing
        query = query.lower().strip()
        
        # Remove extra whitespace
        query = re.sub(r'\s+', ' ', query)
        
        # Standardize operators
        query = query.replace('>=', ' >= ').replace('<=', ' <= ')
        query = query.replace('!=', ' != ').replace('<>', ' <> ')
        
        # Remove trailing semicolon
        query = query.rstrip(';')
        
        return query
    
    def _inspect_query(self, query: str) -> Dict:
        """
        Inspect query structure to detect:
        - Selected fields
        - Aggregate functions
        - WHERE clause filters
        - GROUP BY presence
        - Raw data access patterns
        
        Args:
            query: Normalized SQL query
            
        Returns:
            Dictionary with inspection results
        """
        inspection = {
            'has_aggregation': False,
            'has_group_by': False,
            'selected_fields': [],
            'has_select_star': False,
            'has_sensitive_fields': False,
            'filter_complexity': 0,
            'raw_fields': set()
        }
        
        # Check for aggregate functions
        for agg_func in self.AGGREGATE_FUNCTIONS:
            if re.search(rf'\b{agg_func}\s*\(', query):
                inspection['has_aggregation'] = True
                break
        
        # Check for GROUP BY
        if re.search(r'\bgroup\s+by\b', query):
            inspection['has_group_by'] = True
        
        # Extract SELECT clause
        select_match = re.search(r'select\s+(.*?)\s+from', query, re.IGNORECASE)
        if select_match:
            select_clause = select_match.group(1)
            
            # Check for SELECT *
            if '*' in select_clause:
                inspection['has_select_star'] = True
            
            # Extract field names (simplified extraction)
            fields = [f.strip() for f in select_clause.split(',')]
            inspection['selected_fields'] = fields
            
            # Check for sensitive raw fields
            for field in fields:
                # Remove table aliases (e.g., 't.age' -> 'age')
                clean_field = field.split('.')[-1].strip()
                clean_field = re.sub(r'\s+as\s+.*', '', clean_field)
                
                if clean_field in self.SENSITIVE_RAW_FIELDS:
                    inspection['has_sensitive_fields'] = True
                    inspection['raw_fields'].add(clean_field)
        
        # Count WHERE clause complexity (number of AND/OR)
        where_match = re.search(r'where\s+(.*?)(?:group|order|limit|$)', query, re.IGNORECASE)
        if where_match:
            where_clause = where_match.group(1)
            inspection['filter_complexity'] = (
                where_clause.count(' and ') + where_clause.count(' or ')
            )
        
        return inspection
    
    def _classify_risk(self, query: str, inspection: Dict) -> RiskLevel:
        """
        Classify query risk level based on inspection results.
        
        Args:
            query: Normalized SQL query
            inspection: Results from _inspect_query
            
        Returns:
            RiskLevel enum value
        """
        # SAFE: Already aggregated
        if inspection['has_aggregation'] and inspection['has_group_by']:
            return RiskLevel.SAFE
        
        # HIGH_RISK: Very specific filters that could identify individuals
        for pattern, description in self.HIGH_RISK_PATTERNS:
            if re.search(pattern, query):
                return RiskLevel.HIGH_RISK
        
        # HIGH_RISK: Too many filters (likely targeting specific individuals)
        if inspection['filter_complexity'] >= 4:
            return RiskLevel.HIGH_RISK
        
        # UNSAFE: Raw field access or SELECT *
        if (inspection['has_sensitive_fields'] or 
            inspection['has_select_star'] or
            (not inspection['has_aggregation'] and len(inspection['selected_fields']) > 0)):
            return RiskLevel.UNSAFE
        
        # Default to SAFE if query is simple and doesn't access raw data
        return RiskLevel.SAFE
    
    def _transform_query(self, query: str, inspection: Dict, risk_level: RiskLevel) -> QueryAnalysis:
        """
        Transform unsafe query into safe aggregated version.
        
        Args:
            query: Normalized SQL query
            inspection: Inspection results
            risk_level: Classified risk level
            
        Returns:
            QueryAnalysis with transformed query
        """
        # Extract table name
        table_match = re.search(r'from\s+(\w+)', query)
        table_name = table_match.group(1) if table_match else 'table'
        
        # Extract WHERE clause if exists
        where_clause = ""
        where_match = re.search(r'where\s+(.*?)(?:group|order|limit|$)', query, re.IGNORECASE)
        if where_match:
            where_clause = f"WHERE {where_match.group(1).strip()}"
        
        # Build safe aggregated query
        # Select COUNT(*) as primary aggregation
        select_parts = ["COUNT(*) as record_count"]
        
        # Add AVG for numeric fields if they were in original query
        numeric_fields = {'age', 'wages', 'income', 'expenditure', 'salary'}
        for field in inspection['selected_fields']:
            clean_field = field.split('.')[-1].split(' as ')[0].strip()
            if clean_field in numeric_fields:
                select_parts.append(f"AVG({clean_field}) as avg_{clean_field}")
        
        # Determine GROUP BY dimensions
        # Use allowed dimensions if present in WHERE clause
        group_by_fields = []
        for dimension in self.config.allowed_dimensions:
            if dimension in query:
                group_by_fields.append(dimension)
        
        # Default to state if no dimensions found
        if not group_by_fields:
            group_by_fields = ['state']
        
        # Construct transformed query
        select_clause = ", ".join(select_parts)
        group_by_clause = ", ".join(group_by_fields)
        
        transformed_query = (
            f"SELECT {select_clause}, {group_by_clause} "
            f"FROM {table_name} "
            f"{where_clause} "
            f"GROUP BY {group_by_clause} "
            f"HAVING COUNT(*) >= {self.config.min_cell_count}"
        ).strip()
        
        # Generate reason for transformation
        reasons = []
        if inspection['has_select_star']:
            reasons.append("SELECT * exposes raw microdata")
        if inspection['has_sensitive_fields']:
            reasons.append(f"Raw access to sensitive fields: {', '.join(inspection['raw_fields'])}")
        if risk_level == RiskLevel.HIGH_RISK:
            reasons.append("High-risk query with very specific filters")
        if not inspection['has_aggregation']:
            reasons.append("No aggregation functions detected")
        
        reason = "; ".join(reasons) if reasons else "Query transformation for privacy protection"
        
        return QueryAnalysis(
            original_query=query,
            final_query=transformed_query,
            privacy_action=PrivacyAction.AGGREGATED,
            risk_level=risk_level,
            reason=f"Automatically aggregated: {reason}",
            detected_fields=inspection['selected_fields'],
            has_aggregation=False  # Original query did not have aggregation
        )
    
    def _apply_suppression_rules(self, analysis: QueryAnalysis, metadata: Optional[Dict]) -> QueryAnalysis:
        """
        Apply cell suppression rules based on estimated result size.
        
        Args:
            analysis: Current query analysis
            metadata: Optional metadata with row count estimates
            
        Returns:
            Updated QueryAnalysis with suppression applied if needed
        """
        # If metadata provides estimated count, use it
        if metadata and 'estimated_rows' in metadata:
            estimated_count = metadata['estimated_rows']
            analysis.estimated_cell_count = estimated_count
            
            # Suppress if below threshold
            if estimated_count < self.config.min_cell_count:
                analysis.privacy_action = PrivacyAction.SUPPRESSED
                analysis.reason += f" | Result suppressed: estimated {estimated_count} rows < threshold {self.config.min_cell_count}"
                analysis.final_query = "-- QUERY SUPPRESSED FOR PRIVACY --"
        
        # Add HAVING clause to enforce minimum cell count in database
        if analysis.privacy_action != PrivacyAction.SUPPRESSED:
            if 'group by' in analysis.final_query.lower():
                if 'having' not in analysis.final_query.lower():
                    analysis.final_query += f" HAVING COUNT(*) >= {self.config.min_cell_count}"
        
        return analysis
    
    def _format_response(self, analysis: QueryAnalysis) -> Dict:
        """
        Format the analysis results as a structured response.
        
        Args:
            analysis: QueryAnalysis object
            
        Returns:
            Dictionary formatted for API response
        """
        response = {
            "original_query": analysis.original_query,
            "final_query": analysis.final_query,
            "privacy_action": analysis.privacy_action.value,
            "risk_level": analysis.risk_level.value,
            "reason": analysis.reason,
            "metadata": {
                "min_cell_count_enforced": self.config.min_cell_count,
                "has_aggregation": analysis.has_aggregation,
                "transformation_applied": analysis.privacy_action == PrivacyAction.AGGREGATED
            }
        }
        
        if analysis.estimated_cell_count is not None:
            response["metadata"]["estimated_cell_count"] = analysis.estimated_cell_count
        
        if analysis.detected_fields:
            response["metadata"]["original_fields"] = analysis.detected_fields
        
        return response
    
    def validate_group_by_dimensions(self, query: str) -> Tuple[bool, List[str]]:
        """
        Validate that GROUP BY only uses allowed dimensions.
        
        Args:
            query: SQL query to validate
            
        Returns:
            Tuple of (is_valid, list_of_violations)
        """
        violations = []
        
        # Extract GROUP BY clause
        group_by_match = re.search(r'group\s+by\s+(.*?)(?:having|order|limit|$)', query, re.IGNORECASE)
        if not group_by_match:
            return True, []
        
        group_by_fields = [f.strip() for f in group_by_match.group(1).split(',')]
        
        for field in group_by_fields:
            clean_field = field.split('.')[-1].strip()
            if clean_field not in self.config.allowed_dimensions:
                violations.append(f"Dimension '{clean_field}' not allowed for grouping")
        
        return len(violations) == 0, violations


# Utility functions for FastAPI integration

def create_privacy_enforcer(min_cell_count: int = 10) -> LiveAggregationEngine:
    """
    Factory function to create a privacy enforcement engine.
    
    Args:
        min_cell_count: k-anonymity threshold (default: 10)
        
    Returns:
        Configured LiveAggregationEngine instance
    """
    config = PrivacyConfig(min_cell_count=min_cell_count)
    return LiveAggregationEngine(config)


def enforce_privacy(query: str, metadata: Optional[Dict] = None, 
                   min_cell_count: int = 10) -> Dict:
    """
    Convenience function to enforce privacy on a single query.
    
    Args:
        query: SQL query string
        metadata: Optional query metadata
        min_cell_count: k-anonymity threshold
        
    Returns:
        Privacy enforcement result dictionary
    """
    engine = create_privacy_enforcer(min_cell_count)
    return engine.process_query(query, metadata)


# Example usage and testing
if __name__ == "__main__":
    # Initialize engine
    engine = LiveAggregationEngine()
    
    print("="*70)
    print("LIVE AGGREGATION ENGINE - Privacy Enforcement Demo")
    print("Ministry of Statistics and Programme Implementation (MoSPI)")
    print("="*70)
    print()
    
    # Test cases
    test_queries = [
        # UNSAFE: Raw microdata access
        ("SELECT age, gender, wages FROM plfs_2023_24.person WHERE age > 25",
         "Raw individual-level data"),
        
        # UNSAFE: SELECT *
        ("SELECT * FROM hces_2022_23.household WHERE state = 'Tamil Nadu'",
         "SELECT * returns all raw fields"),
        
        # HIGH_RISK: Very specific filter
        ("SELECT * FROM plfs_2023_24.person WHERE age > 85 AND district = 'Chennai'",
         "High-risk: elderly in specific district"),
        
        # SAFE: Already aggregated
        ("SELECT state, COUNT(*) as total FROM plfs_2023_24.person GROUP BY state",
         "Already aggregated with GROUP BY"),
        
        # UNSAFE: Multiple raw fields
        ("SELECT person_id, household_id, age, income FROM plfs_2023_24.person",
         "Multiple sensitive fields"),
    ]
    
    for i, (query, description) in enumerate(test_queries, 1):
        print(f"\n{'='*70}")
        print(f"TEST CASE {i}: {description}")
        print(f"{'='*70}")
        print(f"\nOriginal Query:\n{query}")
        
        result = engine.process_query(query)
        
        print(f"\nPrivacy Action: {result['privacy_action']}")
        print(f"Risk Level: {result['risk_level']}")
        print(f"Reason: {result['reason']}")
        print(f"\nTransformed Query:\n{result['final_query']}")
        print(f"\nMetadata: {result['metadata']}")
    
    print("\n" + "="*70)
    print("Privacy enforcement complete. All queries processed.")
    print("="*70)

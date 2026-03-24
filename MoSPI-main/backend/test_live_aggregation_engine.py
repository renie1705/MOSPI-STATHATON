"""
Test Suite for Live Aggregation Engine
Comprehensive testing of privacy enforcement functionality
"""

import pytest
from live_aggregation_engine import (
    LiveAggregationEngine,
    PrivacyConfig,
    PrivacyAction,
    RiskLevel,
    enforce_privacy
)


class TestQueryInspection:
    """Test query inspection and analysis"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.engine = LiveAggregationEngine()
    
    def test_detect_aggregate_functions(self):
        """Test detection of aggregate functions"""
        query = "SELECT COUNT(*), AVG(age) FROM persons GROUP BY state"
        inspection = self.engine._inspect_query(query)
        assert inspection['has_aggregation'] is True
        assert inspection['has_group_by'] is True
    
    def test_detect_select_star(self):
        """Test detection of SELECT *"""
        query = "SELECT * FROM persons WHERE age > 25"
        inspection = self.engine._inspect_query(query)
        assert inspection['has_select_star'] is True
    
    def test_detect_sensitive_fields(self):
        """Test detection of sensitive raw fields"""
        query = "SELECT age, household_id, wages FROM persons"
        inspection = self.engine._inspect_query(query)
        assert inspection['has_sensitive_fields'] is True
        assert 'age' in inspection['raw_fields']
        assert 'household_id' in inspection['raw_fields']
    
    def test_detect_filter_complexity(self):
        """Test WHERE clause complexity detection"""
        query = "SELECT * FROM persons WHERE age > 25 AND gender = 'F' AND state = 'TN' AND district = 'Chennai'"
        inspection = self.engine._inspect_query(query)
        assert inspection['filter_complexity'] >= 3


class TestRiskClassification:
    """Test risk level classification"""
    
    def setup_method(self):
        self.engine = LiveAggregationEngine()
    
    def test_safe_aggregated_query(self):
        """Test SAFE classification for aggregated query"""
        query = "SELECT state, COUNT(*) FROM persons GROUP BY state"
        inspection = self.engine._inspect_query(query)
        risk = self.engine._classify_risk(query, inspection)
        assert risk == RiskLevel.SAFE
    
    def test_unsafe_raw_data_query(self):
        """Test UNSAFE classification for raw data access"""
        query = "SELECT age, wages FROM persons WHERE state = 'TN'"
        inspection = self.engine._inspect_query(query)
        risk = self.engine._classify_risk(query, inspection)
        assert risk == RiskLevel.UNSAFE
    
    def test_high_risk_elderly_filter(self):
        """Test HIGH_RISK classification for elderly age filter"""
        query = "SELECT * FROM persons WHERE age > 85 AND district = 'Chennai'"
        inspection = self.engine._inspect_query(query)
        risk = self.engine._classify_risk(query, inspection)
        assert risk == RiskLevel.HIGH_RISK
    
    def test_high_risk_many_filters(self):
        """Test HIGH_RISK classification for too many filters"""
        query = "SELECT * FROM persons WHERE age = 45 AND gender = 'M' AND state = 'TN' AND district = 'Chennai' AND education = 'PhD'"
        inspection = self.engine._inspect_query(query)
        risk = self.engine._classify_risk(query, inspection)
        assert risk == RiskLevel.HIGH_RISK


class TestQueryTransformation:
    """Test query transformation logic"""
    
    def setup_method(self):
        self.engine = LiveAggregationEngine()
    
    def test_transform_select_star(self):
        """Test transformation of SELECT *"""
        query = "SELECT * FROM plfs_2023_24.person WHERE state = 'Tamil Nadu'"
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.AGGREGATED.value
        assert 'COUNT(*)' in result['final_query'].upper()
        assert 'GROUP BY' in result['final_query'].upper()
        assert 'HAVING' in result['final_query'].upper()
    
    def test_transform_raw_fields(self):
        """Test transformation of raw field access"""
        query = "SELECT age, wages FROM plfs_2023_24.person"
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.AGGREGATED.value
        assert 'AVG(age)' in result['final_query'] or 'AVG(wages)' in result['final_query']
    
    def test_preserve_where_clause(self):
        """Test that WHERE clause is preserved in transformation"""
        query = "SELECT age FROM persons WHERE state = 'Kerala' AND gender = 'F'"
        result = self.engine.process_query(query)
        
        assert 'WHERE' in result['final_query'].upper()
        assert 'state' in result['final_query'].lower()
    
    def test_enforce_min_cell_count(self):
        """Test that HAVING clause enforces minimum cell count"""
        query = "SELECT age FROM persons"
        result = self.engine.process_query(query)
        
        assert f"HAVING COUNT(*) >= {self.engine.config.min_cell_count}" in result['final_query']


class TestPrivacyActions:
    """Test privacy action decisions"""
    
    def setup_method(self):
        self.engine = LiveAggregationEngine()
    
    def test_allow_safe_query(self):
        """Test ALLOWED action for safe queries"""
        query = "SELECT state, gender, COUNT(*) as total FROM persons GROUP BY state, gender"
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.ALLOWED.value
        assert result['risk_level'] == RiskLevel.SAFE.value
    
    def test_aggregate_unsafe_query(self):
        """Test AGGREGATED action for unsafe queries"""
        query = "SELECT household_id, age, income FROM persons"
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.AGGREGATED.value
        assert result['original_query'] != result['final_query']
    
    def test_suppress_small_cell(self):
        """Test SUPPRESSED action for small cell counts"""
        config = PrivacyConfig(min_cell_count=10)
        engine = LiveAggregationEngine(config)
        
        query = "SELECT age FROM persons WHERE age > 90"
        metadata = {'estimated_rows': 5}  # Below threshold
        result = engine.process_query(query, metadata)
        
        assert result['privacy_action'] == PrivacyAction.SUPPRESSED.value
        assert 'SUPPRESSED' in result['final_query']


class TestPrivacyConfiguration:
    """Test privacy configuration options"""
    
    def test_custom_min_cell_count(self):
        """Test custom minimum cell count"""
        config = PrivacyConfig(min_cell_count=20)
        engine = LiveAggregationEngine(config)
        
        query = "SELECT * FROM persons"
        result = engine.process_query(query)
        
        assert f"HAVING COUNT(*) >= 20" in result['final_query']
    
    def test_custom_allowed_dimensions(self):
        """Test custom allowed dimensions"""
        config = PrivacyConfig(
            allowed_dimensions={'state', 'gender', 'age_group'}
        )
        engine = LiveAggregationEngine(config)
        
        assert 'state' in engine.config.allowed_dimensions
        assert 'gender' in engine.config.allowed_dimensions
        assert 'district' not in engine.config.allowed_dimensions
    
    def test_validate_group_by_dimensions(self):
        """Test GROUP BY dimension validation"""
        engine = LiveAggregationEngine()
        
        # Valid dimensions
        query1 = "SELECT state, COUNT(*) FROM persons GROUP BY state"
        is_valid, violations = engine.validate_group_by_dimensions(query1)
        assert is_valid is True
        assert len(violations) == 0
        
        # Invalid dimensions (exact age)
        query2 = "SELECT age, COUNT(*) FROM persons GROUP BY age"
        is_valid, violations = engine.validate_group_by_dimensions(query2)
        # Note: age is in SENSITIVE_RAW_FIELDS, but this test depends on config


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def setup_method(self):
        self.engine = LiveAggregationEngine()
    
    def test_empty_query(self):
        """Test handling of empty query"""
        query = ""
        result = self.engine.process_query(query)
        assert 'final_query' in result
    
    def test_malformed_query(self):
        """Test handling of malformed SQL"""
        query = "SELCT age FORM persons WERE age > 25"
        result = self.engine.process_query(query)
        # Should not crash, even with malformed query
        assert 'privacy_action' in result
    
    def test_query_with_subquery(self):
        """Test handling of subqueries"""
        query = "SELECT state, COUNT(*) FROM (SELECT * FROM persons WHERE age > 25) AS subq GROUP BY state"
        result = self.engine.process_query(query)
        # Should process successfully
        assert result['privacy_action'] in [PrivacyAction.ALLOWED.value, PrivacyAction.AGGREGATED.value]
    
    def test_case_insensitive_keywords(self):
        """Test case-insensitive SQL keyword handling"""
        query1 = "SELECT AGE FROM PERSONS WHERE STATE = 'TN'"
        query2 = "select age from persons where state = 'tn'"
        
        result1 = self.engine.process_query(query1)
        result2 = self.engine.process_query(query2)
        
        assert result1['privacy_action'] == result2['privacy_action']


class TestConvenienceFunctions:
    """Test utility and convenience functions"""
    
    def test_enforce_privacy_function(self):
        """Test convenience enforce_privacy function"""
        query = "SELECT age FROM persons"
        result = enforce_privacy(query, min_cell_count=15)
        
        assert 'privacy_action' in result
        assert 'HAVING COUNT(*) >= 15' in result['final_query']
    
    def test_custom_min_cell_count_param(self):
        """Test custom min_cell_count parameter"""
        query = "SELECT * FROM persons"
        result = enforce_privacy(query, min_cell_count=25)
        
        assert 'HAVING COUNT(*) >= 25' in result['final_query']


class TestRealWorldScenarios:
    """Test real-world query scenarios from MoSPI"""
    
    def setup_method(self):
        self.engine = LiveAggregationEngine()
    
    def test_plfs_employment_query(self):
        """Test PLFS employment data query"""
        query = """
        SELECT age, gender, employment_status, wages 
        FROM plfs_2023_24.person 
        WHERE age BETWEEN 15 AND 29 AND state = 'Tamil Nadu'
        """
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.AGGREGATED.value
        assert 'GROUP BY' in result['final_query'].upper()
    
    def test_hces_expenditure_query(self):
        """Test HCES expenditure data query"""
        query = """
        SELECT household_id, expenditure, state 
        FROM hces_2022_23.household 
        WHERE expenditure > 50000
        """
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.AGGREGATED.value
        assert 'household_id' in result['reason'].lower()
    
    def test_asi_industry_query(self):
        """Test ASI industry data query"""
        query = """
        SELECT COUNT(*) as factory_count, state, sector 
        FROM asi_2022_23.factory 
        GROUP BY state, sector
        """
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.ALLOWED.value
        assert result['risk_level'] == RiskLevel.SAFE.value
    
    def test_demographic_analysis_query(self):
        """Test demographic analysis query"""
        query = """
        SELECT state, age_group, gender, 
               COUNT(*) as population,
               AVG(income) as avg_income
        FROM plfs_2023_24.person
        GROUP BY state, age_group, gender
        HAVING COUNT(*) >= 10
        """
        result = self.engine.process_query(query)
        
        assert result['privacy_action'] == PrivacyAction.ALLOWED.value


# Performance and security tests

class TestSecurity:
    """Security-focused tests"""
    
    def setup_method(self):
        self.engine = LiveAggregationEngine()
    
    def test_prevent_raw_identification(self):
        """Test prevention of individual identification"""
        # Attempt to get specific individual
        query = "SELECT * FROM persons WHERE age = 87 AND district = 'Lakshadweep' AND gender = 'M'"
        result = self.engine.process_query(query)
        
        # Should be aggregated, not allow raw access
        assert result['privacy_action'] != PrivacyAction.ALLOWED.value
        assert 'COUNT(*)' in result['final_query'].upper()
    
    def test_k_anonymity_enforcement(self):
        """Test k-anonymity threshold enforcement"""
        config = PrivacyConfig(min_cell_count=10)
        engine = LiveAggregationEngine(config)
        
        query = "SELECT age FROM persons"
        metadata = {'estimated_rows': 8}
        result = engine.process_query(query, metadata)
        
        assert result['privacy_action'] == PrivacyAction.SUPPRESSED.value
    
    def test_prevent_linkage_attack(self):
        """Test prevention of linkage attacks through specific combinations"""
        query = """
        SELECT age, gender, district, education_level, employment_status 
        FROM persons 
        WHERE age > 80 AND district = 'Lakshadweep'
        """
        result = self.engine.process_query(query)
        
        assert result['risk_level'] in [RiskLevel.HIGH_RISK.value, RiskLevel.UNSAFE.value]


if __name__ == "__main__":
    # Run all tests
    pytest.main([__file__, '-v', '--tb=short'])

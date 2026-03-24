"""
Demo Script: Live Aggregation Engine in Action
Interactive demonstration of privacy enforcement capabilities
"""

import sys
from datetime import datetime
from live_aggregation_engine import LiveAggregationEngine, PrivacyConfig


def print_header():
    """Print demo header"""
    print("\n" + "="*80)
    print(" "*15 + "🔒 LIVE AGGREGATION ENGINE DEMO 🔒")
    print(" "*10 + "Ministry of Statistics and Programme Implementation")
    print("="*80)
    print()


def print_section(title):
    """Print section header"""
    print("\n" + "-"*80)
    print(f"  {title}")
    print("-"*80)


def print_query_result(result, show_details=True):
    """Pretty print query result"""
    print("\n📊 QUERY ANALYSIS RESULTS:")
    print(f"  • Privacy Action: {result['privacy_action']} ")
    print(f"  • Risk Level: {result['risk_level']}")
    print(f"  • Reason: {result['reason']}")
    
    if show_details:
        print(f"\n📝 Original Query:")
        print(f"  {result['original_query']}")
        print(f"\n✅ Final Query:")
        print(f"  {result['final_query']}")
        print(f"\n🔍 Metadata:")
        for key, value in result['metadata'].items():
            print(f"  • {key}: {value}")


def demo_basic_transformation():
    """Demo 1: Basic unsafe query transformation"""
    print_section("DEMO 1: Basic Unsafe Query Transformation")
    
    engine = LiveAggregationEngine()
    
    print("\n🎯 Scenario: Researcher wants raw employment data")
    print("📋 Input Query:")
    
    query = """
    SELECT age, gender, wages, employment_status 
    FROM plfs_2023_24.person 
    WHERE state = 'Tamil Nadu' AND age BETWEEN 25 AND 35
    """
    print(query)
    
    result = engine.process_query(query)
    print_query_result(result)
    
    print("\n💡 Explanation:")
    print("  The engine detected raw sensitive fields (age, wages) and automatically")
    print("  converted the query to an aggregated form with COUNT(*) and AVG().")
    print("  A HAVING clause was added to enforce k-anonymity (min 10 records).")


def demo_high_risk_detection():
    """Demo 2: High-risk query detection"""
    print_section("DEMO 2: High-Risk Query Detection")
    
    engine = LiveAggregationEngine()
    
    print("\n⚠️  Scenario: Very specific query targeting elderly in small district")
    print("📋 Input Query:")
    
    query = """
    SELECT * FROM plfs_2023_24.person 
    WHERE age > 85 AND district = 'Lakshadweep' AND gender = 'F'
    """
    print(query)
    
    result = engine.process_query(query)
    print_query_result(result)
    
    print("\n💡 Explanation:")
    print("  This query combines:")
    print("  1. Very old age (> 85) - rare demographic")
    print("  2. Small district (Lakshadweep)")
    print("  3. Gender filter")
    print("  → HIGH_RISK of individual re-identification")


def demo_safe_query():
    """Demo 3: Safe aggregated query"""
    print_section("DEMO 3: Safe Aggregated Query (Already Compliant)")
    
    engine = LiveAggregationEngine()
    
    print("\n✅ Scenario: Researcher submits properly aggregated query")
    print("📋 Input Query:")
    
    query = """
    SELECT state, gender, age_group,
           COUNT(*) as population,
           AVG(wages) as average_wages
    FROM plfs_2023_24.person
    GROUP BY state, gender, age_group
    HAVING COUNT(*) >= 10
    """
    print(query)
    
    result = engine.process_query(query)
    print_query_result(result, show_details=False)
    
    print("\n💡 Explanation:")
    print("  This query is already safe:")
    print("  • Uses aggregate functions (COUNT, AVG)")
    print("  • Groups by approved dimensions (state, gender, age_group)")
    print("  • Enforces minimum cell count (HAVING)")
    print("  → No transformation needed, query ALLOWED as-is")


def demo_cell_suppression():
    """Demo 4: Small cell suppression"""
    print_section("DEMO 4: Small Cell Suppression")
    
    engine = LiveAggregationEngine()
    
    print("\n🚫 Scenario: Query result has too few records (below threshold)")
    print("📋 Input Query:")
    
    query = """
    SELECT age, income FROM plfs_2023_24.person 
    WHERE age > 90 AND district = 'Lakshadweep'
    """
    print(query)
    
    # Simulate small cell count
    metadata = {'estimated_rows': 5}
    
    result = engine.process_query(query, metadata)
    print_query_result(result)
    
    print("\n💡 Explanation:")
    print("  Even after aggregation, this query would return only 5 records.")
    print(f"  Since 5 < {engine.config.min_cell_count} (threshold), the result is SUPPRESSED.")
    print("  This prevents potential re-identification through small groups.")


def demo_custom_config():
    """Demo 5: Custom privacy configuration"""
    print_section("DEMO 5: Custom Privacy Configuration")
    
    print("\n⚙️  Scenario: High-security environment requires stricter privacy")
    
    # Standard configuration
    standard_engine = LiveAggregationEngine(PrivacyConfig(min_cell_count=10))
    
    # Strict configuration
    strict_config = PrivacyConfig(
        min_cell_count=25,
        allowed_dimensions={'state', 'gender'},  # Only 2 dimensions
        suppress_small_groups=True
    )
    strict_engine = LiveAggregationEngine(strict_config)
    
    query = "SELECT age FROM plfs_2023_24.person WHERE state = 'Goa'"
    
    print("\n📊 Standard Privacy (k=10):")
    result1 = standard_engine.process_query(query)
    print(f"  Min Cell Count: 10")
    print(f"  Allowed Dimensions: {len(standard_engine.config.allowed_dimensions)} dimensions")
    
    print("\n📊 Strict Privacy (k=25):")
    result2 = strict_engine.process_query(query)
    print(f"  Min Cell Count: 25")
    print(f"  Allowed Dimensions: {len(strict_engine.config.allowed_dimensions)} dimensions")
    
    print("\n💡 Explanation:")
    print("  Privacy requirements can be adjusted based on data sensitivity:")
    print("  • Higher k-anonymity for sensitive topics (health, income)")
    print("  • Restricted dimensions for highly identifiable data")
    print("  • Complete flexibility in configuration")


def demo_real_world_scenarios():
    """Demo 6: Real-world MoSPI use cases"""
    print_section("DEMO 6: Real-World MoSPI Use Cases")
    
    engine = LiveAggregationEngine()
    
    scenarios = [
        {
            "title": "Youth Employment Analysis",
            "query": """SELECT person_id, age, employment_status 
                       FROM plfs_2023_24.person 
                       WHERE age BETWEEN 15 AND 29""",
            "user_type": "Policy Researcher"
        },
        {
            "title": "Household Expenditure Study",
            "query": """SELECT household_id, expenditure, state 
                       FROM hces_2022_23.household 
                       WHERE expenditure > 100000""",
            "user_type": "Economist"
        },
        {
            "title": "Gender Wage Gap Analysis",
            "query": """SELECT state, gender, COUNT(*) as workers, AVG(wages) as avg_wage
                       FROM plfs_2023_24.person 
                       WHERE employment_status = 'employed'
                       GROUP BY state, gender""",
            "user_type": "Gender Studies Researcher"
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n📌 Use Case {i}: {scenario['title']}")
        print(f"   User: {scenario['user_type']}")
        
        result = engine.process_query(scenario['query'])
        print(f"   → Privacy Action: {result['privacy_action']}")
        print(f"   → Risk Level: {result['risk_level']}")


def interactive_mode():
    """Interactive query testing mode"""
    print_section("INTERACTIVE MODE: Test Your Own Queries")
    
    engine = LiveAggregationEngine()
    
    print("\n🎮 Enter SQL queries to test privacy enforcement")
    print("   Type 'exit' to quit, 'examples' for sample queries\n")
    
    examples = [
        "SELECT * FROM persons WHERE age > 60",
        "SELECT state, COUNT(*) FROM persons GROUP BY state",
        "SELECT age, wages FROM persons WHERE district = 'Mumbai'"
    ]
    
    while True:
        try:
            query = input("\n💬 Enter query: ").strip()
            
            if query.lower() == 'exit':
                print("\n👋 Exiting interactive mode...")
                break
            
            if query.lower() == 'examples':
                print("\n📚 Example Queries:")
                for i, ex in enumerate(examples, 1):
                    print(f"   {i}. {ex}")
                continue
            
            if not query:
                continue
            
            result = engine.process_query(query)
            print_query_result(result)
            
        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Exiting...")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")


def main():
    """Main demo runner"""
    print_header()
    
    print("📅 Demo Date:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("🔧 Privacy Engine: Initialized")
    print("⚙️  Default Configuration: k-anonymity = 10\n")
    
    # Run all demos
    demo_basic_transformation()
    demo_high_risk_detection()
    demo_safe_query()
    demo_cell_suppression()
    demo_custom_config()
    demo_real_world_scenarios()
    
    # Interactive mode option
    print("\n" + "="*80)
    choice = input("\n🎮 Would you like to try interactive mode? (y/n): ").strip().lower()
    
    if choice == 'y':
        interactive_mode()
    
    # Final summary
    print("\n" + "="*80)
    print(" "*20 + "✅ DEMO COMPLETE")
    print("="*80)
    print("\n📚 Key Takeaways:")
    print("  1. All queries are automatically inspected for privacy risks")
    print("  2. Unsafe queries are transformed to safe aggregated versions")
    print("  3. Small cells (< k threshold) are suppressed automatically")
    print("  4. High-risk queries targeting specific individuals are blocked")
    print("  5. Already-safe queries are allowed without modification")
    print("\n🎯 Result: Zero raw microdata leakage while maintaining analytical utility")
    print("\n🇮🇳 Privacy-First Data Access for India 🇮🇳\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Demo interrupted. Goodbye!")
        sys.exit(0)

#!/usr/bin/env python3
"""
Example Usage of the Query System

This script demonstrates various ways to use the query system
programmatically.
"""

from query_system import QuerySystem


def example_basic_queries():
    """Basic query examples"""
    print("=" * 80)
    print("EXAMPLE 1: Basic Queries")
    print("=" * 80)

    system = QuerySystem("dam_electrical_logs.db")

    queries = [
        "How many days had delays?",
        "What is the status distribution?",
        "How many stakeholders are there?"
    ]

    for query in queries:
        print(f"\nQuery: {query}")
        print("-" * 80)
        result = system.query(query, include_statistics=False, include_fact_check=False)
        print(f"SQL: {result.sql}")
        print(f"Results: {result.results}")
        print(f"Answer: {result.natural_language_answer}")


def example_with_statistics():
    """Query with statistical analysis"""
    print("\n\n" + "=" * 80)
    print("EXAMPLE 2: Query with Statistics")
    print("=" * 80)

    system = QuerySystem("dam_electrical_logs.db")

    result = system.query(
        "Show me progress for each work package",
        include_statistics=True,
        include_fact_check=False
    )

    print(f"\nQuery: Show me progress for each work package")
    print(f"SQL: {result.sql}")
    print(f"\nResults (first 5):")
    for row in result.results[:5]:
        print(f"  {row}")

    print(f"\nStatistics:")
    if result.statistics:
        for col, stats in result.statistics.items():
            print(f"\n  {col}:")
            for key, value in stats.items():
                print(f"    {key}: {value}")


def example_with_fact_checking():
    """Query with fact-checking"""
    print("\n\n" + "=" * 80)
    print("EXAMPLE 3: Query with Fact-Checking")
    print("=" * 80)

    system = QuerySystem("dam_electrical_logs.db")

    result = system.query(
        "How many days had delays?",
        include_statistics=False,
        include_fact_check=True
    )

    print(f"\nQuery: How many days had delays?")
    print(f"Answer: {result.natural_language_answer}")

    print(f"\nFact-Check Results:")
    fc = result.fact_check
    print(f"  Confidence Score: {fc['confidence_score']:.2%}")
    print(f"  Checks Performed: {len(fc['checks_performed'])}")

    for check in fc['checks_performed']:
        status = "PASSED" if check['passed'] else "FAILED"
        print(f"    [{status}] {check['check_name']}: {check['message']}")


def example_full_pipeline():
    """Complete pipeline with all features"""
    print("\n\n" + "=" * 80)
    print("EXAMPLE 4: Full Pipeline (Statistics + Fact-Checking)")
    print("=" * 80)

    system = QuerySystem("dam_electrical_logs.db")

    result = system.query(
        "What is the status distribution?",
        include_statistics=True,
        include_fact_check=True
    )

    # Use the built-in display method
    print(system.display_result(result, verbose=True))


def example_custom_processing():
    """Custom processing of results"""
    print("\n\n" + "=" * 80)
    print("EXAMPLE 5: Custom Processing")
    print("=" * 80)

    system = QuerySystem("dam_electrical_logs.db")

    result = system.query("Show me logs from January")

    print(f"\nProcessing {len(result.results)} results...")

    # Custom processing
    if result.column_names and result.results:
        print(f"\nColumns: {result.column_names}")

        # Convert to dictionary format
        dict_results = []
        for row in result.results[:5]:  # First 5 only
            dict_row = dict(zip(result.column_names, row))
            dict_results.append(dict_row)

        print("\nResults as dictionaries:")
        for i, row_dict in enumerate(dict_results, 1):
            print(f"\n  Record {i}:")
            for key, value in row_dict.items():
                print(f"    {key}: {value}")


def example_error_handling():
    """Demonstrate error handling"""
    print("\n\n" + "=" * 80)
    print("EXAMPLE 6: Error Handling")
    print("=" * 80)

    try:
        system = QuerySystem("dam_electrical_logs.db")

        # This will work
        result = system.query("How many stakeholders?")
        print(f"Success: {result.natural_language_answer}")

    except FileNotFoundError:
        print("Error: Database file not found!")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print(" " * 20 + "QUERY SYSTEM EXAMPLES")
    print("=" * 80)

    # Run all examples
    example_basic_queries()
    example_with_statistics()
    example_with_fact_checking()
    example_full_pipeline()
    example_custom_processing()
    example_error_handling()

    print("\n" + "=" * 80)
    print("Examples completed!")
    print("=" * 80 + "\n")

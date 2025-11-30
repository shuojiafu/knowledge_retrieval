#!/usr/bin/env python3
"""
Interactive Query Interface for Dam Electrical Logs Database

This script provides a user-friendly command-line interface for querying
the database using natural language.
"""

import sys
from query_system import QuerySystem


def print_banner():
    """Print welcome banner"""
    print("\n" + "=" * 80)
    print(" " * 20 + "DAM ELECTRICAL LOGS QUERY SYSTEM")
    print("=" * 80)
    print("\nAsk questions about your project in natural language!")
    print("\nExample questions:")
    print("  - How many days had delays?")
    print("  - What is the status distribution?")
    print("  - Show me progress for each work package")
    print("  - How many stakeholders are involved?")
    print("  - Show me logs from January")
    print("  - What is the average progress in phase 2?")
    print("\nType 'help' for more options, 'quit' or 'exit' to leave")
    print("=" * 80 + "\n")


def print_help():
    """Print help information"""
    print("\n" + "=" * 80)
    print("HELP - Available Commands")
    print("=" * 80)
    print("\nQuery Commands:")
    print("  Just type your question in natural language")
    print("\nSpecial Commands:")
    print("  help       - Show this help message")
    print("  examples   - Show example queries")
    print("  schema     - Show database schema")
    print("  stats on   - Enable statistical analysis (default)")
    print("  stats off  - Disable statistical analysis")
    print("  check on   - Enable fact-checking (default)")
    print("  check off  - Disable fact-checking")
    print("  verbose    - Toggle verbose output")
    print("  quit/exit  - Exit the program")
    print("=" * 80 + "\n")


def print_examples():
    """Print example queries"""
    print("\n" + "=" * 80)
    print("EXAMPLE QUERIES")
    print("=" * 80)

    examples = {
        "Counting & Aggregation": [
            "How many days had delays?",
            "How many stakeholders are there?",
            "Count the number of work packages",
            "How many logs are in the database?"
        ],
        "Status & Progress": [
            "What is the status distribution?",
            "Show me progress for each work package",
            "Which days were on track?",
            "What is the overall status?"
        ],
        "Time-based Queries": [
            "Show me logs from January",
            "What happened in February?",
            "Show me logs between dates"
        ],
        "Phase & Stakeholder": [
            "What is the status of phase 1?",
            "Show stakeholder involvement",
            "Which stakeholders are most active?"
        ],
        "Statistics": [
            "What is the average progress?",
            "Show me statistics on delays",
            "Calculate mean progress by phase"
        ]
    }

    for category, queries in examples.items():
        print(f"\n{category}:")
        for query in queries:
            print(f"  - {query}")

    print("\n" + "=" * 80 + "\n")


def print_schema():
    """Print database schema"""
    from query_system import DatabaseSchema

    print("\n" + "=" * 80)
    print("DATABASE SCHEMA")
    print("=" * 80)
    print(DatabaseSchema.get_schema_prompt())
    print("=" * 80 + "\n")


def main():
    """Main interactive loop"""
    # Initialize query system
    try:
        system = QuerySystem("dam_electrical_logs.db")
    except Exception as e:
        print(f"Error: Could not connect to database: {e}")
        print("Make sure 'dam_electrical_logs.db' exists in the current directory.")
        sys.exit(1)

    # Configuration
    config = {
        "include_statistics": True,
        "include_fact_check": True,
        "verbose": True
    }

    # Print banner
    print_banner()

    # Main loop
    while True:
        try:
            # Get user input
            query = input("\n> ").strip()

            if not query:
                continue

            # Handle special commands
            query_lower = query.lower()

            if query_lower in ['quit', 'exit', 'q']:
                print("\nThank you for using the Dam Electrical Logs Query System!")
                break

            elif query_lower == 'help':
                print_help()
                continue

            elif query_lower == 'examples':
                print_examples()
                continue

            elif query_lower == 'schema':
                print_schema()
                continue

            elif query_lower == 'stats on':
                config['include_statistics'] = True
                print("Statistical analysis enabled.")
                continue

            elif query_lower == 'stats off':
                config['include_statistics'] = False
                print("Statistical analysis disabled.")
                continue

            elif query_lower == 'check on':
                config['include_fact_check'] = True
                print("Fact-checking enabled.")
                continue

            elif query_lower == 'check off':
                config['include_fact_check'] = False
                print("Fact-checking disabled.")
                continue

            elif query_lower == 'verbose':
                config['verbose'] = not config['verbose']
                print(f"Verbose mode: {'ON' if config['verbose'] else 'OFF'}")
                continue

            # Process query
            print("\nProcessing your query...")

            result = system.query(
                query,
                include_statistics=config['include_statistics'],
                include_fact_check=config['include_fact_check']
            )

            # Display results
            print(system.display_result(result, verbose=config['verbose']))

        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'quit' to exit or continue querying.")
            continue

        except Exception as e:
            print(f"\nError processing query: {e}")
            print("Please try rephrasing your question or type 'help' for assistance.")
            continue


if __name__ == "__main__":
    main()

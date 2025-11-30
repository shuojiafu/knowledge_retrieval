#!/usr/bin/env python3
"""
Interactive Query Interface with Azure OpenAI Integration

This is the same interactive interface, but uses Azure OpenAI for
intelligent query understanding instead of pattern matching.

Setup:
1. pip install openai
2. Set environment variables:
   export AZURE_OPENAI_ENDPOINT='https://your-resource.openai.azure.com/'
   export AZURE_OPENAI_API_KEY='your-api-key'
   export AZURE_OPENAI_DEPLOYMENT='gpt-4'
3. Run: python interactive_azure.py
"""

import sys
from azure_integration import setup_azure_query_system


def print_banner():
    """Print welcome banner"""
    print("\n" + "=" * 80)
    print(" " * 15 + "DAM ELECTRICAL LOGS QUERY SYSTEM")
    print(" " * 20 + "(Azure OpenAI Enabled)")
    print("=" * 80)
    print("\nAsk complex questions in natural language!")
    print("\nExample questions:")
    print("  - How many delay days are in each phase?")
    print("  - What is the status distribution by phase?")
    print("  - Show me progress for each work package")
    print("  - Which stakeholders from UtilityCorp worked on phase 1?")
    print("  - Show delays by month")
    print("  - What's the average progress in the design phase?")
    print("\nType 'help' for more options, 'quit' or 'exit' to leave")
    print("=" * 80 + "\n")


def print_help():
    """Print help information"""
    print("\n" + "=" * 80)
    print("HELP - Available Commands")
    print("=" * 80)
    print("\nQuery Commands:")
    print("  Just type your question in natural language")
    print("  Azure OpenAI will understand complex queries!")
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
    print("EXAMPLE QUERIES (Azure OpenAI understands these!)")
    print("=" * 80)

    examples = {
        "Aggregations by Group": [
            "How many delay days are in each phase?",
            "Show delays by month",
            "What's the status distribution by phase?",
            "Count work packages by discipline"
        ],
        "Complex Filtering": [
            "Which stakeholders from UtilityCorp worked on phase 1?",
            "Show me all work packages in the design phase",
            "List delays that happened in February",
            "What work packages had progress above 90%?"
        ],
        "Calculations & Statistics": [
            "What is the average progress for each work package?",
            "Show total progress by phase",
            "Calculate the percentage of delayed days",
            "What's the mean progress in the procurement phase?"
        ],
        "Multi-table Queries": [
            "Which stakeholders are most active?",
            "Show work package progress with stakeholder names",
            "List all issues and who resolved them",
            "What work did each stakeholder do in phase 2?"
        ],
        "Time-based Analysis": [
            "Show delays by week",
            "What happened in January?",
            "Compare progress between Q1 and Q2",
            "Show daily logs for the first week of each phase"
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

    # Initialize query system with Azure integration
    try:
        system = setup_azure_query_system("dam_electrical_logs.db")
    except Exception as e:
        print(f"Error: Could not initialize system: {e}")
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
            print("\nProcessing your query with Azure OpenAI...")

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

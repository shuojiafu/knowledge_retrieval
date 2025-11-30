"""
Azure OpenAI Integration for Natural Language to SQLwork_pac

This module integrates Azure OpenAI to convert natural language queries to SQL,
providing much better understanding of complex queries than pattern matching.

Setup:
1. Create .env file in project directory:
   AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
   AZURE_OPENAI_API_KEY=your-api-key-here
   AZURE_OPENAI_DEPLOYMENT=gpt-4

2. Install packages:
   pip install openai python-dotenv

3. The system automatically loads .env and uses Azure if configured
"""

import os
from typing import Optional
from query_system import NLToSQLConverter, DatabaseSchema

# Try to load .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv not installed, will use system environment variables
    pass


class AzureNLToSQLConverter(NLToSQLConverter):
    """
    Enhanced NL-to-SQL converter using Azure OpenAI.

    Automatically falls back to pattern-based approach if Azure is unavailable.
    """

    def __init__(self, db_path: str,
                 azure_endpoint: Optional[str] = None,
                 api_key: Optional[str] = None,
                 deployment_name: Optional[str] = None,
                 api_version: str = "2024-02-15-preview"):
        """
        Initialize Azure OpenAI converter.

        Args:
            db_path: Path to SQLite database
            azure_endpoint: Azure OpenAI endpoint (or set AZURE_OPENAI_ENDPOINT env var)
            api_key: API key (or set AZURE_OPENAI_API_KEY env var)
            deployment_name: Deployment name (or set AZURE_OPENAI_DEPLOYMENT env var)
            api_version: API version
        """
        super().__init__(db_path)

        # Get credentials from parameters or environment variables
        self.azure_endpoint = azure_endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
        self.api_key = api_key or os.getenv("AZURE_OPENAI_API_KEY")
        self.deployment_name = deployment_name or os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4")
        self.api_version = api_version

        # Check if Azure OpenAI is available
        self.azure_available = bool(self.azure_endpoint and self.api_key)

        if self.azure_available:
            try:
                from openai import AzureOpenAI
                self.client = AzureOpenAI(
                    azure_endpoint=self.azure_endpoint,
                    api_key=self.api_key,
                    api_version=self.api_version
                )
                print("✓ Azure OpenAI enabled - Using intelligent query understanding")
            except ImportError:
                print("⚠ Azure OpenAI SDK not installed. Run: pip install openai")
                print("  Falling back to pattern-based queries")
                self.azure_available = False
            except Exception as e:
                print(f"⚠ Azure OpenAI error: {e}")
                print("  Falling back to pattern-based queries")
                self.azure_available = False
        else:
            print("⚠ Azure OpenAI not configured (credentials missing)")
            print("  Using pattern-based queries")
            print("\n  To enable Azure OpenAI:")
            print("    export AZURE_OPENAI_ENDPOINT='https://your-resource.openai.azure.com/'")
            print("    export AZURE_OPENAI_API_KEY='your-api-key'")
            print("    export AZURE_OPENAI_DEPLOYMENT='gpt-4'")

    def generate_sql(self, natural_query: str, response_mode: str = 'concise') -> str:
        """
        Generate SQL using Azure OpenAI if available, else pattern matching.

        Args:
            natural_query: Natural language question
            response_mode: 'concise' for direct answer, 'full' for detailed context

        Returns:
            SQL query string
        """
        if self.azure_available:
            try:
                return self._generate_with_azure(natural_query, response_mode)
            except Exception as e:
                print(f"⚠ Azure OpenAI failed: {e}")
                print("  Falling back to pattern-based query")
                return super().generate_sql(natural_query, response_mode)
        else:
            # Use pattern-based from parent class
            return super().generate_sql(natural_query, response_mode)

    def _generate_with_azure(self, natural_query: str, response_mode: str = 'concise') -> str:
        """Generate SQL using Azure OpenAI"""

        prompt = self._build_prompt(natural_query, response_mode)

        response = self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert SQL developer specializing in project management databases. Convert natural language questions to SQLite queries.

CRITICAL RULES:
1. Return ONLY the SQL query, no explanations
2. Use SQLite syntax (not PostgreSQL or MySQL)
3. For "each X" or "by X" or "per X", use GROUP BY
4. Use LIKE '%text%' for partial text matching
5. Use strftime() for date operations
6. Always include appropriate JOINs for related tables
7. Use meaningful column aliases

IMPORTANT DATA STRUCTURE UNDERSTANDING:
- daily_log table: Contains high-level daily status (overall_status, notes)
- daily_log_item table: Contains DETAILED work items with specific issue_resolution_notes
- For delay REASONS, you MUST query daily_log_item.issue_resolution_notes (NOT daily_log.notes)
- issue_resolution_notes contains specific delay reasons like "Equipment delay", "Weather delay", etc.
- status column in daily_log_item shows: 'Blocked', 'In Progress', or 'Completed'
- overall_status in daily_log shows: 'On Track', 'Delay', 'Risk', or 'Ahead of Plan'

RESPONSE MODE RULES:
- CONCISE mode: Return only what the user asks for (e.g., just the main reason and count)
- FULL mode: Return the answer WITH all associated context (stakeholder names, phase names, dates, work package details, etc.)
- For FULL mode with "main reason" queries, include: issue_resolution_notes, stakeholder name, phase name, work package name, date, status
- For FULL mode with count queries, add GROUP BY to show breakdown by relevant dimensions

QUERY PATTERN EXAMPLES:
- "each phase" → GROUP BY phase_id
- "by stakeholder" → GROUP BY stakeholder_id
- "per month" → GROUP BY strftime('%Y-%m', date_column)
- "reasons for delay" → SELECT issue_resolution_notes FROM daily_log_item
- "main reason" → GROUP BY issue_resolution_notes and ORDER BY COUNT(*) DESC"""
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.0,  # Deterministic
            max_tokens=500
        )

        sql = response.choices[0].message.content.strip()
        sql = self._clean_sql(sql)

        return sql

    def _build_prompt(self, natural_query: str, response_mode: str = 'concise') -> str:
        """Build comprehensive prompt for Azure OpenAI"""

        schema_info = DatabaseSchema.get_schema_prompt()

        # Add response mode instruction
        mode_instruction = ""
        if response_mode == 'full':
            mode_instruction = """
RESPONSE MODE: FULL
- Include ALL associated information: stakeholder names, phase names, work package names, dates, descriptions
- Use JOINs to bring in related table data
- Provide comprehensive context, not just the direct answer
"""
        else:
            mode_instruction = """
RESPONSE MODE: CONCISE
- Return only the direct answer to the question
- Minimal JOINs unless necessary to answer the question
"""

        prompt = f"""{schema_info}

{mode_instruction}

EXAMPLE QUERIES (CONCISE MODE):

Question: How many days had delays?
SQL: SELECT COUNT(*) as delayed_days FROM daily_log WHERE overall_status LIKE '%Delay%'

Question: How many delay days are in each phase?
SQL: SELECT pp.name as phase_name, COUNT(*) as delayed_days FROM daily_log dl JOIN project_phase pp ON dl.phase_id = pp.phase_id WHERE dl.overall_status LIKE '%Delay%' GROUP BY dl.phase_id, pp.name ORDER BY dl.phase_id

Question: What is the main reason for delays in phase 1?
SQL: SELECT dli.issue_resolution_notes, COUNT(*) as occurrence_count FROM daily_log_item dli JOIN daily_log dl ON dli.log_id = dl.log_id WHERE dl.phase_id = 1 AND dli.issue_resolution_notes NOT LIKE '%No issues%' AND dli.issue_resolution_notes IS NOT NULL AND dli.issue_resolution_notes != '' GROUP BY dli.issue_resolution_notes ORDER BY occurrence_count DESC LIMIT 5

Question: What are all the delay reasons across the project?
SQL: SELECT issue_resolution_notes, COUNT(*) as count FROM daily_log_item WHERE issue_resolution_notes NOT LIKE '%No issues%' AND issue_resolution_notes IS NOT NULL AND issue_resolution_notes != '' GROUP BY issue_resolution_notes ORDER BY count DESC

Question: Show progress for each work package
SQL: SELECT wp.name as work_package, SUM(dli.progress_percent_change) as total_progress, COUNT(dli.item_id) as log_entries FROM daily_log_item dli JOIN work_package wp ON dli.work_package_id = wp.work_package_id GROUP BY dli.work_package_id, wp.name ORDER BY total_progress DESC

Question: Which stakeholders worked on phase 1?
SQL: SELECT DISTINCT s.name, s.type, s.organization FROM stakeholder s JOIN daily_log_item dli ON s.stakeholder_id = dli.stakeholder_id JOIN daily_log dl ON dli.log_id = dl.log_id WHERE dl.phase_id = 1

Question: Show work items that are blocked
SQL: SELECT dli.description, dli.issue_resolution_notes, s.name as stakeholder, wp.name as work_package FROM daily_log_item dli JOIN stakeholder s ON dli.stakeholder_id = s.stakeholder_id JOIN work_package wp ON dli.work_package_id = wp.work_package_id WHERE dli.status = 'Blocked'

Question: Show delays by month
SQL: SELECT strftime('%Y-%m', log_date) as month, COUNT(*) as delayed_days FROM daily_log WHERE overall_status LIKE '%Delay%' GROUP BY strftime('%Y-%m', log_date) ORDER BY month

EXAMPLE QUERIES (FULL MODE - with context):

Question: What is the main reason for delays in phase 1? (FULL MODE)
SQL: SELECT dli.issue_resolution_notes, s.name as stakeholder_name, s.organization, pp.name as phase_name, wp.name as work_package_name, dl.log_date, dli.status, dli.description FROM daily_log_item dli JOIN daily_log dl ON dli.log_id = dl.log_id JOIN stakeholder s ON dli.stakeholder_id = s.stakeholder_id JOIN project_phase pp ON dl.phase_id = pp.phase_id JOIN work_package wp ON dli.work_package_id = wp.work_package_id WHERE dl.phase_id = 1 AND dli.issue_resolution_notes NOT LIKE '%No issues%' AND dli.issue_resolution_notes IS NOT NULL AND dli.issue_resolution_notes != '' ORDER BY dl.log_date DESC

Question: Show all delays with full context (FULL MODE)
SQL: SELECT dl.log_date, pp.name as phase_name, dl.overall_status, wp.name as work_package_name, s.name as stakeholder_name, s.organization, dli.description, dli.issue_resolution_notes, dli.status FROM daily_log dl JOIN project_phase pp ON dl.phase_id = pp.phase_id LEFT JOIN daily_log_item dli ON dl.log_id = dli.log_id LEFT JOIN work_package wp ON dli.work_package_id = wp.work_package_id LEFT JOIN stakeholder s ON dli.stakeholder_id = s.stakeholder_id WHERE dl.overall_status LIKE '%Delay%' ORDER BY dl.log_date DESC

Question: Show blocked items (FULL MODE)
SQL: SELECT dli.description, dli.issue_resolution_notes, dli.status, s.name as stakeholder_name, s.type as stakeholder_role, s.organization, wp.name as work_package_name, wp.discipline, pp.name as phase_name, dl.log_date FROM daily_log_item dli JOIN stakeholder s ON dli.stakeholder_id = s.stakeholder_id JOIN work_package wp ON dli.work_package_id = wp.work_package_id JOIN daily_log dl ON dli.log_id = dl.log_id JOIN project_phase pp ON dl.phase_id = pp.phase_id WHERE dli.status = 'Blocked' ORDER BY dl.log_date DESC

Now convert this question to SQL in {response_mode.upper()} mode:

Question: {natural_query}
SQL:"""

        return prompt

    def _clean_sql(self, sql: str) -> str:
        """Clean SQL response from LLM"""

        # Remove markdown code blocks
        if sql.startswith("```sql"):
            sql = sql[6:]
        elif sql.startswith("```"):
            sql = sql[3:]

        if sql.endswith("```"):
            sql = sql[:-3]

        # Remove extra whitespace
        sql = sql.strip()

        # Remove trailing semicolon if present (optional for SQLite)
        if sql.endswith(';'):
            sql = sql[:-1]

        return sql


def setup_azure_query_system(db_path: str = "dam_electrical_logs.db"):
    """
    Create a QuerySystem with Azure OpenAI integration.

    Returns a QuerySystem that uses Azure for NL-to-SQL if configured,
    otherwise falls back to pattern-based queries.
    """
    from query_system import QuerySystem

    # Create system with Azure converter
    system = QuerySystem(db_path)
    system.nl_converter = AzureNLToSQLConverter(db_path)

    return system


# Example usage
if __name__ == "__main__":
    print("=" * 80)
    print("Azure OpenAI Integration Test")
    print("=" * 80)
    print()

    # Create system with Azure integration
    system = setup_azure_query_system()

    print()
    print("=" * 80)
    print("Testing Complex Query")
    print("=" * 80)

    # Test the query that failed with pattern matching
    test_query = "How many delay days are in each phase?"
    print(f"\nQuery: {test_query}")
    print("-" * 80)

    result = system.query(test_query)
    print(system.display_result(result))

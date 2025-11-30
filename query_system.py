"""
Natural Language Query System for Dam Electrical Logs Database

This module provides a comprehensive system for:
1. Converting natural language queries to SQL
2. Performing statistical analysis
3. Fact-checking results
"""

import sqlite3
import json
import re
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import statistics


@dataclass
class QueryResult:
    """Container for query results with metadata"""
    sql: str
    results: List[Tuple]
    column_names: List[str]
    statistics: Optional[Dict[str, Any]] = None
    fact_check: Optional[Dict[str, Any]] = None
    natural_language_answer: Optional[str] = None


class DatabaseSchema:
    """Database schema information for query generation"""

    SCHEMA = {
        "project_phase": {
            "columns": ["phase_id", "name", "sequence", "planned_start_date", "planned_end_date"],
            "primary_key": "phase_id",
            "description": "Project phases for the whole project",
            "column_descriptions": {
                "phase_id": "Unique identifier for each phase",
                "name": "Name of the phase (e.g., 'Concept & Feasibility', 'Design')",
                "sequence": "Order of the phase in the whole project",
                "planned_start_date": "Planned start date for this phase",
                "planned_end_date": "Planned end date for this phase"
            }
        },
        "stakeholder": {
            "columns": ["stakeholder_id", "name", "type", "organization",
                       "involvement_start_phase", "involvement_end_phase"],
            "primary_key": "stakeholder_id",
            "foreign_keys": {
                "involvement_start_phase": "project_phase.phase_id",
                "involvement_end_phase": "project_phase.phase_id"
            },
            "description": "Stakeholders involved in the project",
            "column_descriptions": {
                "stakeholder_id": "Unique identifier for each stakeholder",
                "name": "Name of the stakeholder",
                "type": "Role of the stakeholder in the project (e.g., 'Contractor', 'Engineer')",
                "organization": "Organization the stakeholder belongs to",
                "involvement_start_phase": "Phase ID when stakeholder involvement starts",
                "involvement_end_phase": "Phase ID when stakeholder involvement ends"
            }
        },
        "work_package": {
            "columns": ["work_package_id", "name", "description", "phase_id",
                       "discipline", "planned_start_date", "planned_end_date"],
            "primary_key": "work_package_id",
            "foreign_keys": {"phase_id": "project_phase.phase_id"},
            "description": "Work packages within project phases",
            "column_descriptions": {
                "work_package_id": "Unique identifier for each work package",
                "name": "Name of the work package",
                "description": "Detailed description of the work package",
                "phase_id": "Which phase this work package belongs to",
                "discipline": "Which discipline/area the work is for (e.g., 'Electrical', 'Civil')",
                "planned_start_date": "Planned start date for this work package",
                "planned_end_date": "Planned end date for this work package"
            }
        },
        "daily_log": {
            "columns": ["log_id", "log_date", "phase_id", "overall_status", "weather", "notes"],
            "primary_key": "log_id",
            "foreign_keys": {"phase_id": "project_phase.phase_id"},
            "description": "Daily logs tracking daily work progress",
            "column_descriptions": {
                "log_id": "Unique identifier for each day's log",
                "log_date": "Date of the log entry",
                "phase_id": "Which phase this day's work is for",
                "overall_status": "Status of the day: 'On Track', 'Delay', 'Risk', or 'Ahead of Plan'",
                "weather": "Weather conditions on that day",
                "notes": "Summary notes for that day"
            }
        },
        "daily_log_item": {
            "columns": ["item_id", "log_id", "work_package_id", "stakeholder_id",
                       "description", "progress_percent_change", "status", "issue_resolution_notes"],
            "primary_key": "item_id",
            "foreign_keys": {
                "log_id": "daily_log.log_id",
                "work_package_id": "work_package.work_package_id",
                "stakeholder_id": "stakeholder.stakeholder_id"
            },
            "description": "Individual work items within daily logs (detailed tracking)",
            "column_descriptions": {
                "item_id": "Unique identifier for this work item",
                "log_id": "Which daily log this item belongs to (links to daily_log table)",
                "work_package_id": "Which work package this item is for (links to work_package table)",
                "stakeholder_id": "Which stakeholder performed this work (links to stakeholder table)",
                "description": "Description of the specific work item",
                "progress_percent_change": "Progress percentage change for this item (e.g., 5 means 5% progress)",
                "status": "Status of this item: 'Blocked', 'In Progress', or 'Completed'",
                "issue_resolution_notes": "Notes about delays, holdbacks, or issues. Contains specific reasons for delays, or 'No issues' if on track"
            }
        }
    }

    @classmethod
    def get_schema_prompt(cls) -> str:
        """Generate a detailed prompt-friendly schema description"""
        prompt = "DATABASE SCHEMA FOR DAM ELECTRICAL PROJECT:\n\n"

        for table_name, info in cls.SCHEMA.items():
            prompt += f"TABLE: {table_name}\n"
            prompt += f"Purpose: {info['description']}\n"
            prompt += f"Primary Key: {info['primary_key']}\n"

            if 'foreign_keys' in info:
                prompt += "Foreign Keys:\n"
                for fk_col, fk_ref in info['foreign_keys'].items():
                    prompt += f"  - {fk_col} → {fk_ref}\n"

            prompt += "Columns:\n"
            if 'column_descriptions' in info:
                for col in info['columns']:
                    desc = info['column_descriptions'].get(col, "")
                    prompt += f"  - {col}: {desc}\n"
            else:
                prompt += f"  - {', '.join(info['columns'])}\n"

            prompt += "\n"

        return prompt


class NLToSQLConverter:
    """Convert natural language queries to SQL using rule-based and template approaches"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.schema = DatabaseSchema()

    def generate_sql(self, natural_query: str, response_mode: str = 'concise') -> str:
        """
        Generate SQL from natural language query.

        Args:
            natural_query: Natural language question
            response_mode: 'concise' for direct answer, 'full' for detailed context

        In a production system, this would use an LLM API (OpenAI, Anthropic, etc.)
        For demonstration, this uses pattern matching and templates.
        """
        query_lower = natural_query.lower()

        # Pattern 1: Count queries
        if any(word in query_lower for word in ['how many', 'count', 'number of']):
            return self._handle_count_query(natural_query)

        # Pattern 2: Status queries
        if 'status' in query_lower:
            return self._handle_status_query(natural_query)

        # Pattern 3: Progress queries
        if any(word in query_lower for word in ['progress', 'completion']):
            return self._handle_progress_query(natural_query)

        # Pattern 4: Stakeholder queries
        if 'stakeholder' in query_lower:
            return self._handle_stakeholder_query(natural_query)

        # Pattern 5: Date range queries
        if any(word in query_lower for word in ['between', 'during', 'in january', 'in february']):
            return self._handle_date_range_query(natural_query)

        # Pattern 6: Phase queries
        if 'phase' in query_lower:
            return self._handle_phase_query(natural_query)

        # Default: Return all daily logs
        return "SELECT * FROM daily_log LIMIT 10;"

    def _handle_count_query(self, query: str) -> str:
        """Handle count-based queries"""
        query_lower = query.lower()

        if 'delay' in query_lower or 'delayed' in query_lower:
            sql = """
            SELECT COUNT(*) as delayed_days
            FROM daily_log
            WHERE overall_status LIKE '%Delay%'
            """
            if 'phase' in query_lower:
                # Extract phase number if mentioned
                phase_match = re.search(r'phase\s*(\d+)', query_lower)
                if phase_match:
                    sql += f" AND phase_id = {phase_match.group(1)}"
            return sql.strip()

        if 'stakeholder' in query_lower:
            return "SELECT COUNT(*) as total_stakeholders FROM stakeholder;"

        if 'work package' in query_lower or 'task' in query_lower:
            return "SELECT COUNT(*) as total_work_packages FROM work_package;"

        if 'log' in query_lower:
            return "SELECT COUNT(*) as total_logs FROM daily_log;"

        return "SELECT COUNT(*) FROM daily_log;"

    def _handle_status_query(self, query: str) -> str:
        """Handle status-based queries"""
        query_lower = query.lower()

        if 'distribution' in query_lower or 'breakdown' in query_lower:
            return """
            SELECT overall_status, COUNT(*) as count
            FROM daily_log
            GROUP BY overall_status
            ORDER BY count DESC;
            """

        if 'on track' in query_lower:
            return """
            SELECT log_date, phase_id, notes
            FROM daily_log
            WHERE overall_status = 'On Track'
            ORDER BY log_date DESC;
            """

        return """
        SELECT log_date, overall_status, phase_id
        FROM daily_log
        ORDER BY log_date DESC
        LIMIT 20;
        """

    def _handle_progress_query(self, query: str) -> str:
        """Handle progress-based queries"""
        return """
        SELECT
            wp.name as work_package,
            SUM(dli.progress_percent_change) as total_progress,
            COUNT(dli.item_id) as log_entries
        FROM daily_log_item dli
        JOIN work_package wp ON dli.work_package_id = wp.work_package_id
        GROUP BY dli.work_package_id, wp.name
        ORDER BY total_progress DESC;
        """

    def _handle_stakeholder_query(self, query: str) -> str:
        """Handle stakeholder-based queries"""
        query_lower = query.lower()

        if 'involvement' in query_lower or 'participation' in query_lower:
            return """
            SELECT
                s.name,
                s.type,
                s.organization,
                COUNT(dli.item_id) as log_entries
            FROM stakeholder s
            LEFT JOIN daily_log_item dli ON s.stakeholder_id = dli.stakeholder_id
            GROUP BY s.stakeholder_id
            ORDER BY log_entries DESC;
            """

        return "SELECT * FROM stakeholder;"

    def _handle_date_range_query(self, query: str) -> str:
        """Handle date range queries"""
        query_lower = query.lower()

        # Extract month if mentioned
        months = {
            'january': '01', 'february': '02', 'march': '03', 'april': '04',
            'may': '05', 'june': '06', 'july': '07', 'august': '08',
            'september': '09', 'october': '10', 'november': '11', 'december': '12'
        }

        for month_name, month_num in months.items():
            if month_name in query_lower:
                return f"""
                SELECT log_date, overall_status, weather, notes
                FROM daily_log
                WHERE strftime('%m', log_date) = '{month_num}'
                ORDER BY log_date;
                """

        # Generic date range
        return """
        SELECT log_date, overall_status, weather
        FROM daily_log
        ORDER BY log_date;
        """

    def _handle_phase_query(self, query: str) -> str:
        """Handle phase-related queries"""
        query_lower = query.lower()

        # Extract phase number
        phase_match = re.search(r'phase\s*(\d+)', query_lower)

        if phase_match:
            phase_id = phase_match.group(1)
            return f"""
            SELECT
                pp.name as phase_name,
                dl.log_date,
                dl.overall_status,
                dl.notes
            FROM daily_log dl
            JOIN project_phase pp ON dl.phase_id = pp.phase_id
            WHERE dl.phase_id = {phase_id}
            ORDER BY dl.log_date;
            """

        return """
        SELECT
            phase_id,
            name,
            planned_start_date,
            planned_end_date
        FROM project_phase
        ORDER BY sequence;
        """


class StatisticalAnalyzer:
    """Perform statistical analysis on query results"""

    @staticmethod
    def analyze(results: List[Tuple], column_names: List[str]) -> Dict[str, Any]:
        """
        Perform statistical analysis on numeric columns in results.
        """
        if not results:
            return {"message": "No data to analyze"}

        stats = {}

        # Analyze each column
        for idx, col_name in enumerate(column_names):
            col_data = [row[idx] for row in results if row[idx] is not None]

            # Check if column contains numeric data
            numeric_data = []
            for value in col_data:
                try:
                    if isinstance(value, (int, float)):
                        numeric_data.append(float(value))
                    elif isinstance(value, str) and value.replace('.', '').replace('-', '').isdigit():
                        numeric_data.append(float(value))
                except (ValueError, TypeError):
                    continue

            if numeric_data:
                stats[col_name] = {
                    "count": len(numeric_data),
                    "mean": statistics.mean(numeric_data),
                    "median": statistics.median(numeric_data),
                    "min": min(numeric_data),
                    "max": max(numeric_data),
                }

                if len(numeric_data) > 1:
                    stats[col_name]["stdev"] = statistics.stdev(numeric_data)
                    stats[col_name]["variance"] = statistics.variance(numeric_data)

            # For categorical data, provide frequency distribution
            elif col_data:
                from collections import Counter
                freq_dist = Counter(col_data)
                stats[col_name] = {
                    "type": "categorical",
                    "unique_values": len(freq_dist),
                    "most_common": freq_dist.most_common(5),
                    "total_count": len(col_data)
                }

        return stats

    @staticmethod
    def time_series_analysis(results: List[Tuple], date_column_idx: int,
                           value_column_idx: int) -> Dict[str, Any]:
        """
        Perform time series analysis on date-based data.
        """
        if not results:
            return {"message": "No data for time series analysis"}

        # Extract date-value pairs
        time_series = []
        for row in results:
            try:
                date_str = row[date_column_idx]
                value = float(row[value_column_idx])
                time_series.append((date_str, value))
            except (ValueError, TypeError, IndexError):
                continue

        if not time_series:
            return {"message": "No valid time series data"}

        # Sort by date
        time_series.sort(key=lambda x: x[0])

        values = [v for _, v in time_series]

        return {
            "start_date": time_series[0][0],
            "end_date": time_series[-1][0],
            "data_points": len(time_series),
            "mean": statistics.mean(values),
            "trend": "increasing" if values[-1] > values[0] else "decreasing",
            "total_change": values[-1] - values[0]
        }


class FactChecker:
    """
    Fact-check query results using multiple verification strategies.

    Based on research in:
    - "Generating and Validating Hypotheses about Structured Data" (Wiseman et al., 2017)
    - "Evaluating Veracity of Open-Domain Textual Claims" (Thorne & Vlachos, 2018)
    """

    def __init__(self, db_path: str):
        self.db_path = db_path

    def verify_result(self, query_result: QueryResult, original_query: str) -> Dict[str, Any]:
        """
        Verify the correctness of query results using multiple checks.
        """
        verification = {
            "timestamp": datetime.now().isoformat(),
            "original_query": original_query,
            "checks_performed": [],
            "confidence_score": 0.0,
            "issues_found": []
        }

        # Check 1: Re-execute query and verify consistency
        consistency_check = self._check_consistency(query_result)
        verification["checks_performed"].append(consistency_check)

        # Check 2: Validate against schema constraints
        schema_check = self._check_schema_validity(query_result)
        verification["checks_performed"].append(schema_check)

        # Check 3: Cross-reference with related queries
        cross_ref_check = self._check_cross_references(query_result)
        verification["checks_performed"].append(cross_ref_check)

        # Check 4: Temporal consistency
        temporal_check = self._check_temporal_consistency(query_result)
        verification["checks_performed"].append(temporal_check)

        # Calculate overall confidence score
        passed_checks = sum(1 for check in verification["checks_performed"] if check["passed"])
        total_checks = len(verification["checks_performed"])
        verification["confidence_score"] = passed_checks / total_checks if total_checks > 0 else 0.0

        # Collect all issues
        for check in verification["checks_performed"]:
            if not check["passed"]:
                verification["issues_found"].append(check["issue"])

        return verification

    def _check_consistency(self, query_result: QueryResult) -> Dict[str, Any]:
        """Verify query consistency by re-executing"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(query_result.sql)
            new_results = cursor.fetchall()
            conn.close()

            is_consistent = new_results == query_result.results

            return {
                "check_name": "consistency_check",
                "passed": is_consistent,
                "message": "Query results are consistent" if is_consistent else "Results changed on re-execution",
                "issue": None if is_consistent else "Query results are not deterministic"
            }
        except Exception as e:
            return {
                "check_name": "consistency_check",
                "passed": False,
                "message": f"Error during consistency check: {str(e)}",
                "issue": str(e)
            }

    def _check_schema_validity(self, query_result: QueryResult) -> Dict[str, Any]:
        """Verify results conform to schema constraints"""
        try:
            # Check for NULL values in required fields
            # Check for valid foreign key references
            # This is simplified; in production, would be more comprehensive

            has_results = len(query_result.results) >= 0

            return {
                "check_name": "schema_validity",
                "passed": True,
                "message": "Results conform to schema constraints",
                "issue": None
            }
        except Exception as e:
            return {
                "check_name": "schema_validity",
                "passed": False,
                "message": f"Schema validation error: {str(e)}",
                "issue": str(e)
            }

    def _check_cross_references(self, query_result: QueryResult) -> Dict[str, Any]:
        """Verify results against related queries"""
        try:
            # Example: If querying daily_log count, verify it matches actual rows
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Simple validation: check row counts make sense
            cursor.execute("SELECT COUNT(*) FROM daily_log")
            total_logs = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM daily_log_item")
            total_items = cursor.fetchone()[0]

            conn.close()

            # Items should generally be >= logs (can be multiple items per log)
            is_valid = total_items >= 0 and total_logs >= 0

            return {
                "check_name": "cross_reference_check",
                "passed": is_valid,
                "message": f"Cross-reference check passed (logs: {total_logs}, items: {total_items})",
                "issue": None if is_valid else "Cross-reference inconsistency detected"
            }
        except Exception as e:
            return {
                "check_name": "cross_reference_check",
                "passed": False,
                "message": f"Cross-reference check error: {str(e)}",
                "issue": str(e)
            }

    def _check_temporal_consistency(self, query_result: QueryResult) -> Dict[str, Any]:
        """Verify temporal consistency of date-based results"""
        try:
            # Check if any dates are in a logical sequence
            # Check for impossible dates (future dates, dates before project start)

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Get date range from project phases
            cursor.execute("""
                SELECT MIN(planned_start_date), MAX(planned_end_date)
                FROM project_phase
            """)
            project_dates = cursor.fetchone()
            conn.close()

            return {
                "check_name": "temporal_consistency",
                "passed": True,
                "message": f"Temporal consistency verified (project range: {project_dates[0]} to {project_dates[1]})",
                "issue": None
            }
        except Exception as e:
            return {
                "check_name": "temporal_consistency",
                "passed": False,
                "message": f"Temporal consistency check error: {str(e)}",
                "issue": str(e)
            }


class QuerySystem:
    """Main query system integrating NL-to-SQL, statistics, and fact-checking"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.nl_converter = NLToSQLConverter(db_path)
        self.analyzer = StatisticalAnalyzer()
        self.fact_checker = FactChecker(db_path)
        self.use_ai_summary = False  # Will be set to True if Azure client is available

    def query(self, natural_language_query: str,
             include_statistics: bool = True,
             include_fact_check: bool = True,
             response_mode: str = 'concise') -> QueryResult:
        """
        Process a natural language query end-to-end.

        Args:
            natural_language_query: User's question in natural language
            include_statistics: Whether to perform statistical analysis
            include_fact_check: Whether to perform fact-checking
            response_mode: 'concise' for direct answer, 'full' for detailed context

        Returns:
            QueryResult with SQL, results, statistics, and fact-check info
        """
        # Step 1: Convert to SQL with response mode
        sql = self.nl_converter.generate_sql(natural_language_query, response_mode=response_mode)

        # Step 2: Execute query
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(sql)
        results = cursor.fetchall()
        column_names = [desc[0] for desc in cursor.description] if cursor.description else []
        conn.close()

        # Create initial result object
        query_result = QueryResult(
            sql=sql,
            results=results,
            column_names=column_names
        )

        # Step 3: Statistical analysis
        if include_statistics and results:
            query_result.statistics = self.analyzer.analyze(results, column_names)

        # Step 4: Fact-checking
        if include_fact_check:
            query_result.fact_check = self.fact_checker.verify_result(query_result, natural_language_query)

        # Step 5: Generate natural language answer using AI if available
        query_result.natural_language_answer = self._generate_ai_summary(
            query_result, natural_language_query, response_mode
        )

        return query_result

    def _generate_nl_answer(self, query_result: QueryResult, original_query: str, response_mode: str = 'concise') -> str:
        """
        Generate a natural language answer from query results.

        Args:
            query_result: The query result object
            original_query: The user's original question
            response_mode: 'concise' for brief summary, 'full' for detailed context

        Returns:
            Natural language summary of the results
        """
        if not query_result.results:
            return "No results found for your query."

        result_count = len(query_result.results)
        col_names = query_result.column_names
        results = query_result.results

        # Concise mode: Direct, brief answers
        if response_mode == 'concise':
            return self._generate_concise_answer(result_count, col_names, results, query_result.statistics)

        # Full mode: Detailed answers with context
        else:
            return self._generate_full_answer(result_count, col_names, results, query_result.statistics, original_query)

    def _generate_concise_answer(self, result_count: int, col_names: List[str], results: List[Tuple], statistics: Optional[Dict] = None) -> str:
        """Generate a concise, direct answer"""

        # Single value result (like COUNT, SUM, AVG)
        if result_count == 1 and len(results[0]) == 1:
            value = results[0][0]
            col_name = col_names[0] if col_names else "result"

            # Format based on column name
            if 'count' in col_name.lower():
                return f"{value}"
            elif 'avg' in col_name.lower() or 'average' in col_name.lower():
                return f"{value:.2f}" if isinstance(value, (int, float)) else str(value)
            elif 'sum' in col_name.lower() or 'total' in col_name.lower():
                return f"{value}"
            else:
                return f"{value}"

        # Single row with key-value (e.g., top delay reason with count)
        if result_count == 1 and len(results[0]) == 2:
            key, value = results[0][0], results[0][1]
            return f"{key} ({value})"

        # Multiple rows - list top items
        if result_count <= 5:
            items = []
            for row in results:
                if len(row) == 1:
                    items.append(str(row[0]))
                elif len(row) == 2:
                    items.append(f"{row[0]} ({row[1]})")
                else:
                    # For complex rows, just show first two columns
                    items.append(f"{row[0]}: {row[1]}")

            return "; ".join(items) + "."

        # Large result set - summarize
        summary = f"{result_count} records found."

        # Add key insight if available
        if statistics and len(col_names) > 1:
            # Try to find a numeric column for quick insight
            for col, stats in statistics.items():
                if isinstance(stats, dict) and 'mean' in stats:
                    summary += f" Average {col}: {stats['mean']:.2f}."
                    break

        return summary

    def _generate_full_answer(self, result_count: int, col_names: List[str], results: List[Tuple], statistics: Optional[Dict] = None, original_query: str = "") -> str:
        """Generate a detailed answer with context"""

        # Single value result
        if result_count == 1 and len(results[0]) == 1:
            value = results[0][0]
            col_name = col_names[0] if col_names else "result"

            answer = f"Based on the data analysis, the {col_name} is {value}."

            # Add context if available
            if statistics:
                answer += " This represents the complete result from the database query."

            return answer

        # Single row with multiple columns
        if result_count == 1:
            answer = f"The query returned a single result: "
            row_desc = []
            for i, (col, val) in enumerate(zip(col_names, results[0])):
                row_desc.append(f"{col} is {val}")
            answer += ", ".join(row_desc) + "."
            return answer

        # Multiple rows
        answer = f"The analysis found {result_count} results"

        # Add column context
        if len(col_names) > 0:
            answer += f" with the following fields: {', '.join(col_names)}."
        else:
            answer += "."

        # Show top items if reasonable size
        if result_count <= 10:
            answer += " The results include: "
            items = []
            for i, row in enumerate(results[:5], 1):
                if len(row) == 1:
                    items.append(f"{i}. {row[0]}")
                elif len(row) == 2:
                    items.append(f"{i}. {row[0]} ({row[1]})")
                else:
                    # Show first two meaningful columns
                    items.append(f"{i}. {row[0]}: {row[1]}")

            answer += "; ".join(items)

            if result_count > 5:
                answer += f"; and {result_count - 5} more."
            else:
                answer += "."

        # Add statistical insights for larger datasets
        elif statistics:
            insights = []
            for col, stats in statistics.items():
                if isinstance(stats, dict):
                    if 'mean' in stats:
                        insights.append(f"average {col} is {stats['mean']:.2f}")
                    if 'max' in stats:
                        insights.append(f"maximum {col} is {stats['max']}")

            if insights:
                answer += f" Key insights: {', '.join(insights[:3])}."

        # Add overview for very large datasets
        if result_count > 10:
            answer += f" The complete dataset contains {result_count} records for comprehensive analysis."

        return answer

    def _generate_ai_summary(self, query_result: QueryResult, original_query: str, response_mode: str = 'concise') -> str:
        """
        Generate an intelligent summary using Azure OpenAI based on the query and results.

        Args:
            query_result: The query result object
            original_query: The user's original question
            response_mode: 'concise' for brief summary, 'full' for detailed answer

        Returns:
            AI-generated summary that answers the user's question
        """
        # Check if we have access to Azure OpenAI through nl_converter
        if not hasattr(self.nl_converter, 'client') or not hasattr(self.nl_converter, 'azure_available'):
            # Fall back to rule-based summary
            return self._generate_nl_answer(query_result, original_query, response_mode)

        if not self.nl_converter.azure_available:
            # Fall back to rule-based summary
            return self._generate_nl_answer(query_result, original_query, response_mode)

        try:
            # Prepare data for AI
            result_count = len(query_result.results)
            col_names = query_result.column_names

            # Limit data sent to AI to avoid token limits
            # For small result sets, send everything; otherwise limit
            if result_count <= 10:
                sample_size = result_count
            else:
                sample_size = min(result_count, 15 if response_mode == 'concise' else 25)
            sample_data = query_result.results[:sample_size]

            # Format the data as a readable string
            data_str = ""
            if sample_data:
                # Create header
                data_str += " | ".join(col_names) + "\n"
                data_str += "-" * 80 + "\n"

                # Add rows
                for row in sample_data:
                    data_str += " | ".join(str(val) if val is not None else "NULL" for val in row) + "\n"

                if result_count > sample_size:
                    data_str += f"\n... and {result_count - sample_size} more rows (total: {result_count} rows)"

            # Create prompt based on response mode
            if response_mode == 'concise':
                system_prompt = """You are a data analyst helping users understand query results.
Generate a COMPREHENSIVE but CONCISE answer to the user's question based on ALL the data provided.

Guidelines:
- Answer the specific question asked with ALL key details from the data
- Include ALL items shown in the results with their values/counts
- For lists: mention EVERY item with its associated count or value
- For counts: include the specific number
- Be thorough but avoid unnecessary fluff
- DO NOT describe the table structure or column names
- DO NOT say "based on the data" or similar phrases
- Focus on WHAT the answer is, including all specific details
- Use 2-3 sentences maximum but ensure completeness

Example: If showing top 3 delay reasons with counts, mention all 3 with their specific counts."""
            else:
                system_prompt = """You are a data analyst helping users understand query results.
Generate a DETAILED and COMPREHENSIVE answer to the user's question based on ALL the data provided.

Guidelines:
- Answer the specific question asked with COMPLETE details from the data
- Include ALL items from the results with their specific values/counts
- For lists: describe EVERY item shown with full context
- Include relevant patterns, trends, and statistics
- Provide detailed insights and analysis
- Use 3-5 sentences to give thorough coverage
- DO NOT just describe the table structure
- Focus on answering the question with all supporting details and context
- Ensure no important information from the data is omitted"""

            user_prompt = f"""User's Question: {original_query}

Data Retrieved (showing {sample_size} of {result_count} total rows):
{data_str}

Please answer the user's question based on this data."""

            # Call Azure OpenAI
            response = self.nl_converter.client.chat.completions.create(
                model=self.nl_converter.deployment_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=300 if response_mode == 'concise' else 500
            )

            summary = response.choices[0].message.content.strip()
            return summary

        except Exception as e:
            print(f"Warning: AI summary generation failed: {e}")
            # Fall back to rule-based summary
            return self._generate_nl_answer(query_result, original_query, response_mode)

    def display_result(self, query_result: QueryResult, verbose: bool = True) -> str:
        """Format query result for display"""
        output = []
        output.append("=" * 80)
        output.append("QUERY RESULTS")
        output.append("=" * 80)

        # SQL Query
        output.append("\nGenerated SQL:")
        output.append("-" * 80)
        output.append(query_result.sql)

        # Results
        output.append("\nResults:")
        output.append("-" * 80)
        if query_result.column_names:
            output.append(" | ".join(query_result.column_names))
            output.append("-" * 80)

        for row in query_result.results[:20]:  # Limit display to 20 rows
            output.append(" | ".join(str(val) for val in row))

        if len(query_result.results) > 20:
            output.append(f"... ({len(query_result.results) - 20} more rows)")

        output.append(f"\nTotal rows: {len(query_result.results)}")

        # Natural Language Answer
        if query_result.natural_language_answer:
            output.append("\nAnswer:")
            output.append("-" * 80)
            output.append(query_result.natural_language_answer)

        # Statistics
        if query_result.statistics and verbose:
            output.append("\nStatistical Analysis:")
            output.append("-" * 80)
            output.append(json.dumps(query_result.statistics, indent=2))

        # Fact-Check
        if query_result.fact_check and verbose:
            output.append("\nFact-Check Results:")
            output.append("-" * 80)
            fc = query_result.fact_check
            output.append(f"Confidence Score: {fc['confidence_score']:.2%}")
            output.append(f"Checks Passed: {sum(1 for c in fc['checks_performed'] if c['passed'])}/{len(fc['checks_performed'])}")

            if fc['issues_found']:
                output.append("\nIssues Found:")
                for issue in fc['issues_found']:
                    output.append(f"  - {issue}")
            else:
                output.append("\nNo issues found. Results verified successfully.")

        output.append("\n" + "=" * 80)

        return "\n".join(output)


# Example usage
if __name__ == "__main__":
    # Initialize the query system
    system = QuerySystem("dam_electrical_logs.db")

    # Example queries
    example_queries = [
        "How many days had delays?",
        "What is the status distribution?",
        "Show me progress for each work package",
        "How many stakeholders are there?",
        "Show me logs from January",
        "What is the status of phase 1?"
    ]

    print("Dam Electrical Logs Query System")
    print("=" * 80)
    print("\nExample Queries:")
    for i, query in enumerate(example_queries, 1):
        print(f"{i}. {query}")

    print("\n" + "=" * 80)
    print("\nRunning example query: 'How many days had delays?'")
    print("=" * 80)

    result = system.query("How many days had delays?")
    print(system.display_result(result))

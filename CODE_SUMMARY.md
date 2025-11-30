# Code Summary - Infrastructure Knowledge Retrieval System

## System Overview

A natural language query system for dam electrical project database that:
- Converts questions to SQL using Azure OpenAI (GPT-4.1)
- Executes queries on SQLite database
- Provides fact-checking and confidence scoring
- Offers concise or full response modes
- Available via local web UI or public ngrok URL

---

## Architecture

```
User Question (Natural Language)
        ↓
Azure OpenAI (GPT-4.1) → Converts to SQL
        ↓
SQLite Database → Executes query
        ↓
Results Processing (Statistics, Fact-Check)
        ↓
Web UI Display (Summary + Table + SQL + Fact Check)
```

---

## Core Components

### 1. Database Schema (`dam_electrical_logs.db`)

**5 Tables:**

**project_phase** - Project phases
- `phase_id`: Unique identifier
- `name`: Phase name (e.g., "Concept & Feasibility")
- `sequence`: Order in project
- `planned_start_date`, `planned_end_date`: Timeline

**stakeholder** - People/organizations involved
- `stakeholder_id`: Unique identifier
- `name`: Stakeholder name
- `type`: Role (e.g., "Contractor", "Engineer")
- `organization`: Company/entity
- `involvement_start_phase`, `involvement_end_phase`: Participation period

**work_package** - Work units
- `work_package_id`: Unique identifier
- `name`: Work package name
- `description`: Details
- `phase_id`: Which phase (FK to project_phase)
- `discipline`: Area (e.g., "Electrical", "Civil")
- `planned_start_date`, `planned_end_date`: Timeline

**daily_log** - Daily summaries
- `log_id`: Unique identifier
- `log_date`: Date
- `phase_id`: Which phase (FK)
- `overall_status`: "On Track", "Delay", "Risk", "Ahead of Plan"
- `weather`: Weather conditions
- `notes`: Daily summary

**daily_log_item** - Detailed work items (CRITICAL for delays)
- `item_id`: Unique identifier
- `log_id`: Links to daily_log (FK)
- `work_package_id`: Links to work_package (FK)
- `stakeholder_id`: Links to stakeholder (FK)
- `description`: Work item details
- `progress_percent_change`: Progress made (e.g., 5%)
- `status`: "Blocked", "In Progress", "Completed"
- `issue_resolution_notes`: **Delay reasons stored here** (e.g., "Delay/Holdback: Equipment fault")

**Key Insight:** Delay details are in `daily_log_item.issue_resolution_notes`, not `daily_log.notes`

---

### 2. Query System (`query_system.py`)

**Main Classes:**

**DatabaseSchema** - Schema definitions
- Stores table structure with detailed column descriptions
- Generates schema prompts for Azure OpenAI
- Explicitly documents where delay reasons are stored

**NLToSQLConverter** - Pattern-based SQL generation (fallback)
- Simple pattern matching for basic queries
- Used when Azure unavailable

**StatisticalAnalyzer** - Data analysis
- Calculates mean, median, std dev
- Frequency distributions
- Time series analysis

**FactChecker** - 4-stage verification
1. Re-execution consistency
2. Schema conformance
3. Cross-reference validation
4. Temporal consistency
- Returns confidence score (0-100%)

**QuerySystem** - Main orchestrator
- Accepts: natural language query + response mode
- Returns: SQL, results, statistics, fact-check, summary

**Query Flow:**
```python
result = query_system.query(
    "What is the main reason for delays in phase 1?",
    response_mode='full',
    include_fact_check=True
)
# Returns: QueryResult with all data
```

---

### 3. Azure Integration (`azure_integration.py`)

**AzureNLToSQLConverter** - Intelligent SQL generation

**How it works:**
1. Loads `.env` file for Azure credentials
2. Builds comprehensive prompt with:
   - Complete database schema
   - Response mode instructions (concise/full)
   - Example queries
   - Critical data structure notes
3. Calls Azure OpenAI GPT-4.1
4. Cleans and returns SQL

**Response Modes:**

**Concise Mode:**
```python
# Instruction to Azure:
# "Return only the direct answer"
# "Minimal JOINs"

# Example SQL (concise):
SELECT dli.issue_resolution_notes, COUNT(*) as count
FROM daily_log_item dli
JOIN daily_log dl ON dli.log_id = dl.log_id
WHERE dl.phase_id = 1
GROUP BY dli.issue_resolution_notes
ORDER BY count DESC
LIMIT 1
```

**Full Mode:**
```python
# Instruction to Azure:
# "Include ALL associated information"
# "Use JOINs for stakeholders, phases, work packages, dates"

# Example SQL (full):
SELECT dli.issue_resolution_notes,
       s.name as stakeholder_name,
       s.organization,
       pp.name as phase_name,
       wp.name as work_package_name,
       dl.log_date,
       dli.status,
       dli.description
FROM daily_log_item dli
JOIN daily_log dl ON dli.log_id = dl.log_id
JOIN stakeholder s ON dli.stakeholder_id = s.stakeholder_id
JOIN project_phase pp ON dl.phase_id = pp.phase_id
JOIN work_package wp ON dli.work_package_id = wp.work_package_id
WHERE dl.phase_id = 1
ORDER BY dl.log_date DESC
```

**Azure Configuration (`.env`):**
```bash
AZURE_OPENAI_ENDPOINT=https://shuojia.openai.azure.com/
AZURE_OPENAI_API_KEY=your-key-here
AZURE_OPENAI_DEPLOYMENT=gpt-4.1
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

**Auto-fallback:** If Azure fails, automatically uses pattern-based queries

---

### 4. Web Application (`app.py`)

**Flask Routes:**

**`/` (GET)** - Main page
- Renders `index.html`
- Shows mode (Local/Public)
- Creates session ID for tracking

**`/query` (POST)** - Process queries
```python
# Request:
{
    "query": "What is the main reason for delays?",
    "response_mode": "full",
    "include_fact_check": true
}

# Response:
{
    "success": true,
    "sql": "SELECT ...",
    "results": {
        "columns": [...],
        "data": [...],
        "count": 15
    },
    "fact_check": {
        "confidence": 0.95,
        "checks_passed": 4,
        "total_checks": 4
    }
}
```

**`/logs` (GET)** - View query history
- Returns all logged queries
- Includes SQL, results count, confidence

**`/stats` (GET)** - Usage statistics
- Total queries
- Success/failure counts
- Average confidence score

**Query Logging:**
All queries saved to `query_logs.json`:
```json
{
  "timestamp": "2025-11-28T13:45:00",
  "query": "What is the main reason for delays?",
  "sql": "SELECT ...",
  "results_count": 15,
  "confidence": 0.95,
  "mode": "public",
  "session_id": "abc123"
}
```

---

### 5. Web UI (`templates/index.html`, `static/`)

**Display Order:**
1. **Summary** - Auto-generated overview
2. **Results Table** - The data
3. **Data Source** - Database/tables used
4. **SQL Query** - Generated SQL
5. **Fact Check** - Confidence score

**Summary Generation (`static/js/app.js`):**
```javascript
function displaySummary(data) {
    // Single value: "The query returned a single value: 67"
    // Main reason: "The main result is 'X' with 3 occurrence(s)"
    // Multiple rows: "Found 15 result(s) with 8 column(s): ..."

    // Smart detection:
    if (columns.includes('stakeholder'))
        summary += 'The results include stakeholder information. ';
    if (columns.includes('phase'))
        summary += 'The results show data across different project phases. ';
    // etc...
}
```

**Response Mode Selection:**
- Radio buttons: Concise / Full
- Changes SQL generation
- Updates table columns displayed

**Styling (`static/css/style.css`):**
- Professional blue theme (#2563eb)
- Card-based layout
- Responsive design
- Summary box with left accent border
- Syntax-highlighted SQL

---

## How It Works End-to-End

### Example Query: "What is the main reason for delays in phase 1?"

**Step 1: User Input**
- User types question in web UI
- Selects "Full" response mode
- Clicks "Execute Query"

**Step 2: Frontend Processing**
```javascript
// app.js
fetch('/query', {
    method: 'POST',
    body: JSON.stringify({
        query: "What is the main reason for delays in phase 1?",
        response_mode: "full"
    })
})
```

**Step 3: Flask Backend**
```python
# app.py
@app.route('/query', methods=['POST'])
def query():
    query_text = data.get('query')
    response_mode = data.get('response_mode')

    result = query_system.query(
        query_text,
        response_mode=response_mode
    )
```

**Step 4: Query System**
```python
# query_system.py
def query(self, natural_language_query, response_mode='full'):
    # Convert to SQL
    sql = self.nl_converter.generate_sql(natural_language_query, response_mode)
```

**Step 5: Azure OpenAI**
```python
# azure_integration.py
def _generate_with_azure(self, natural_query, response_mode):
    prompt = f"""
    DATABASE SCHEMA:
    [Full schema with column descriptions]

    RESPONSE MODE: FULL
    - Include ALL associated information
    - Use JOINs for stakeholders, phases, work packages

    Question: {natural_query}
    SQL:
    """

    response = azure_openai.chat.completions.create(
        model="gpt-4.1",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0
    )

    return clean_sql(response.choices[0].message.content)
```

**Generated SQL:**
```sql
SELECT dli.issue_resolution_notes,
       s.name as stakeholder_name,
       s.organization,
       pp.name as phase_name,
       wp.name as work_package_name,
       dl.log_date,
       dli.status,
       dli.description
FROM daily_log_item dli
JOIN daily_log dl ON dli.log_id = dl.log_id
JOIN stakeholder s ON dli.stakeholder_id = s.stakeholder_id
JOIN project_phase pp ON dl.phase_id = pp.phase_id
JOIN work_package wp ON dli.work_package_id = wp.work_package_id
WHERE dl.phase_id = 1
  AND dli.issue_resolution_notes NOT LIKE '%No issues%'
ORDER BY dl.log_date DESC
```

**Step 6: Execute SQL**
```python
# query_system.py
conn = sqlite3.connect("dam_electrical_logs.db")
cursor.execute(sql)
results = cursor.fetchall()
column_names = [desc[0] for desc in cursor.description]
```

**Step 7: Fact-Check**
```python
# query_system.py
fact_check = self.fact_checker.verify_result(query_result)
# Returns: {
#   "confidence_score": 0.95,
#   "checks_passed": 4,
#   "issues_found": []
# }
```

**Step 8: Return to Frontend**
```json
{
  "success": true,
  "sql": "SELECT dli.issue_resolution_notes...",
  "results": {
    "columns": ["issue_resolution_notes", "stakeholder_name", ...],
    "data": [
      ["Delay/Holdback: Test procedure...", "Owner's Electrical...", ...],
      ["Delay/Holdback: Unexpected...", "Planning & Scheduling", ...]
    ],
    "count": 15
  },
  "fact_check": {
    "confidence": 0.95,
    "checks_passed": 4
  }
}
```

**Step 9: Display in UI**
```javascript
// Summary
"Found 15 result(s) with 8 column(s): issue_resolution_notes,
stakeholder_name, organization, phase_name, work_package_name,
log_date, status, description. The results include stakeholder
information. The results show data across different project phases."

// Table (8 columns, 15 rows)

// Source
Database: dam_electrical_logs.db
Tables: Daily Log Item, Daily Log, Stakeholder, Project Phase, Work Package

// SQL
[The generated SQL query]

// Fact Check
Confidence: 95% (4/4 checks passed)
```

---

## Key Technical Details

### Why Azure OpenAI?
- Pattern matching can't handle: "each phase", "main reason", complex JOINs
- Azure OpenAI understands natural language nuances
- Generates correct GROUP BY, ORDER BY, multi-table JOINs

### Why issue_resolution_notes?
- `daily_log.notes` = high-level daily summary
- `daily_log_item.issue_resolution_notes` = specific delay reasons
- Azure is explicitly told to use `daily_log_item` for delay queries

### Fact-Checking Process
1. **Re-execution:** Run query again, compare results
2. **Schema check:** Verify results match column types
3. **Cross-reference:** Check against related data
4. **Temporal:** Ensure dates are logical

### Response Mode Implementation
- Same question, different SQL based on mode
- Concise: Answer only (minimal JOINs)
- Full: Answer + all context (maximum JOINs)
- Azure receives explicit instructions per mode

---

## Deployment

### Local Access
```bash
python app.py
# Access: http://127.0.0.1:5000
```

### Public Access (ngrok)
```bash
./run_public.sh
# Access: https://abc123.ngrok.io
```

**Script does:**
1. Sets `PUBLIC_MODE=true`
2. Starts Flask on port 5000
3. Launches ngrok tunnel
4. Shows public URL
5. Clean shutdown on Ctrl+C

---

## File Structure

```
knowledge_retrieval/
├── app.py                      # Flask web server
├── query_system.py             # Core query logic (25 KB)
├── azure_integration.py        # Azure OpenAI integration (8.5 KB)
├── dam_electrical_logs.db      # SQLite database (96 KB)
├── .env                        # Azure credentials (KEEP PRIVATE)
├── .gitignore                  # Protects .env
├── requirements.txt            # Dependencies (Flask, openai, python-dotenv)
├── run_public.sh              # Public access script
├── README.md                   # User documentation
├── CODE_SUMMARY.md            # This file
├── templates/
│   └── index.html             # Web UI template
├── static/
│   ├── css/style.css          # Styling
│   └── js/app.js              # Frontend logic
└── query_logs.json            # Query history
```

---

## Dependencies

```txt
flask>=3.0.0              # Web framework
openai>=1.0.0             # Azure OpenAI client
python-dotenv>=1.0.0      # Load .env file

# Included with Python:
sqlite3                   # Database
statistics                # Analysis
json, re, datetime        # Utilities
```

---

## Example Queries

### Simple
- "How many delays?"
- "Count of stakeholders"
- "Show blocked items"

### Complex (Need Azure OpenAI)
- "What is the main reason for delays in phase 1?"
- "Show all delay reasons with stakeholders"
- "Which work packages have the most progress?"
- "List delays by month with phase breakdown"

---

## Performance

| Component | Time |
|-----------|------|
| Azure OpenAI call | ~500ms |
| SQL execution | <50ms |
| Fact-checking | ~100ms |
| Total response | ~650ms |

**Cost:** ~$0.02 per query (Azure GPT-4.1)

---

## Security Notes

1. **API Keys:** Stored in `.env`, excluded from git
2. **Public Mode:** No authentication (add for production)
3. **SQL Injection:** Prevented by Azure generating queries (not user input)
4. **HTTPS:** ngrok provides automatic HTTPS
5. **Rate Limiting:** Not implemented (add for production)

---

## Testing

```python
# Test concise mode
result = system.query(
    "What is the main reason for delays in phase 1?",
    response_mode='concise'
)
# Returns: 2 columns (issue_resolution_notes, count)

# Test full mode
result = system.query(
    "What is the main reason for delays in phase 1?",
    response_mode='full'
)
# Returns: 8 columns (all context)
```

---

## Bottom Line

**What the system does:**
- Converts natural language → SQL → Results
- Uses Azure OpenAI for intelligent understanding
- Provides concise or full responses
- Fact-checks results
- Logs all queries
- Available locally or publicly via ngrok

**What makes it special:**
- No SQL knowledge required
- Understands "main reason", "each phase", etc.
- Knows where delay details are stored
- Auto-generates summaries
- Response modes for different needs
- One-command public deployment

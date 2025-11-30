# Infrastructure Knowledge Retrieval System

Ask questions about your dam electrical project in natural language and get SQL-powered answers.

## Quick Start

### Local Access (Private)
```bash
python app.py
```
Open: http://127.0.0.1:5000

### Public Access (Share with Others)
```bash
./run_public.sh
```
Share the ngrok URL (e.g., https://abc123.ngrok.io)

**First time using ngrok?**
1. Sign up: https://ngrok.com (free)
2. Get token: https://dashboard.ngrok.com/get-started/your-authtoken
3. Configure: `ngrok config add-authtoken YOUR_TOKEN`

---

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Configure Azure OpenAI (required)
# Create .env file with your credentials:
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_DEPLOYMENT=gpt-4.1
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

---

## Features

### Natural Language Queries
Ask questions without knowing SQL:
- "What is the main reason for delays in phase 1?"
- "Show all blocked items with stakeholders"
- "Which work packages have the most progress?"

### Response Modes

**Concise Mode** - Direct answer only
```
Query: "What is the main reason for delays?"
Result: 2 columns (delay reason, count)
```

**Full Mode** - Answer with complete context
```
Query: "What is the main reason for delays?"
Result: 8 columns (delay reason, stakeholder, organization, phase, work package, date, status, description)
```

### Display

Results show in this order:
1. **AI-Powered Summary** - Intelligent answer to your question based on the actual data
2. **Results Table** - The actual data
3. **Data Source** - Which database tables were queried
4. **SQL Query** - The generated SQL
5. **Fact Check** - Confidence score (if enabled)

**New Feature:** The summary is now AI-generated to directly answer your question using the query results, not just describe the table structure!

### AI-Powered Summaries (NEW!)

The system now uses Azure OpenAI to generate intelligent, comprehensive summaries that directly answer your question:

**Example:**
- **Question:** "What are the main reasons for delay?"
- **Table shows:** 5 rows with delay reasons and counts
- **Old summary:** "The analysis found 5 results with the following fields: issue_resolution_notes, occurrence_count..."
- **NEW AI summary:** "The main reasons for delay are unexpected equipment fault (9 occurrences) and late delivery from supplier, which appears in three instances with 9, 8, and 8 occurrences respectively, totaling 25 occurrences. Another significant reason is test procedure not approved, with 8 occurrences."

**Benefits:**
- Answers your actual question instead of describing the table
- Includes all important details from the data (counts, patterns, totals)
- Adapts to concise or full mode
- Falls back to rule-based summaries if AI is unavailable

### Fact-Checking

4-stage verification system:
- Re-execution consistency
- Schema validation
- Cross-reference checking
- Temporal logic
- Returns confidence score (0-100%)

---

## Database Structure

5 tables tracking dam electrical project:

- **project_phase** - Project phases (5 phases)
- **stakeholder** - People/organizations (28 stakeholders)
- **work_package** - Work units (15 packages)
- **daily_log** - Daily summaries (300 logs)
- **daily_log_item** - Detailed work items (357 items)

**Key:** Delay reasons are in `daily_log_item.issue_resolution_notes`

---

## How It Works

```
Your Question (Natural Language)
        ↓
Azure OpenAI GPT-4.1 → Converts to SQL
        ↓
SQLite Database → Executes query
        ↓
Results + Fact-Check + Summary
        ↓
Web UI Display
```

---

## Example Usage

### Simple Queries
```
"How many delays?"
"Count of stakeholders"
"Show blocked items"
```

### Complex Queries (Uses Azure OpenAI)
```
"What is the main reason for delays in phase 1?"
"Show all delay reasons with full context"
"Which stakeholders worked on each phase?"
"List delays by month with work packages"
```

---

## Technical Details

**Frontend:**
- Flask web server
- Professional UI with responsive design
- Real-time query statistics

**Backend:**
- Azure OpenAI (GPT-4.1) for natural language understanding
- SQLite database (96 KB)
- Automatic query logging to `query_logs.json`

**Cost:** ~$0.02 per query (Azure OpenAI)

**Performance:** ~650ms average response time

---

## Files

```
knowledge_retrieval/
├── app.py                  # Flask web server
├── query_system.py         # Core query logic
├── azure_integration.py    # Azure OpenAI integration
├── dam_electrical_logs.db  # SQLite database
├── .env                    # Azure credentials (KEEP PRIVATE)
├── run_public.sh          # Public access script
├── requirements.txt        # Dependencies
├── README.md              # This file
├── CODE_SUMMARY.md        # Technical documentation
├── templates/index.html   # Web UI
└── static/                # CSS & JavaScript
```

---

## API Endpoints

**`GET /`** - Main web interface

**`POST /query`** - Execute query
```json
{
  "query": "What is the main reason for delays?",
  "response_mode": "full",
  "include_fact_check": true
}
```

**`GET /logs`** - View query history

**`GET /stats`** - Usage statistics

---

## Configuration

### Local vs Public Mode

**Local (default):**
- Access only from your computer
- URL: http://127.0.0.1:5000

**Public (via ngrok):**
- Access from anywhere
- URL: https://abc123.ngrok.io
- Set via `PUBLIC_MODE=true` environment variable

### Response Modes

Toggle between **Concise** and **Full** in the web UI to control how much context is included in results.

---

## Security

- Azure API keys stored in `.env` (excluded from git via `.gitignore`)
- SQL injection prevented (Azure generates queries, not user input)
- HTTPS automatic via ngrok
- No authentication by default (add for production use)

---

## Troubleshooting

**Port 5000 already in use:**
```bash
lsof -ti:5000 | xargs kill -9
```

**ngrok not found:**
```bash
brew install ngrok
```

**Azure API errors:**
- Verify `.env` has correct credentials
- Check Azure OpenAI deployment is active

**Script permission denied:**
```bash
chmod +x run_public.sh
```

**Run script with path:**
```bash
./run_public.sh
```

---

## Documentation

- **README.md** (this file) - User guide
- **CODE_SUMMARY.md** - Technical implementation details

---

## Dependencies

```
flask>=3.0.0              # Web framework
openai>=1.0.0             # Azure OpenAI client
python-dotenv>=1.0.0      # Environment variables

# Included with Python:
sqlite3, statistics, json, re, datetime
```

---

## Support

For issues or questions:
- Check CODE_SUMMARY.md for technical details
- Verify .env configuration
- Review query_logs.json for errors

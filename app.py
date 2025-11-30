"""
Infrastructure Knowledge Retrieval System - Web UI
Flask-based web interface with query logging and local/public modes
"""

from flask import Flask, render_template, request, jsonify, session
from azure_integration import setup_azure_query_system
import json
import os
from datetime import datetime
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Initialize query system
query_system = setup_azure_query_system()

# Configuration
LOG_FILE = "query_logs.json"
SESSION_LOG_FILE = "session_queries.json"
PUBLIC_MODE = os.getenv("PUBLIC_MODE", "false").lower() == "true"

# Clear session query log on startup
if os.path.exists(SESSION_LOG_FILE):
    os.remove(SESSION_LOG_FILE)


def log_query(query_text, sql_generated, results_count, confidence, mode, error=None):
    """Log query to both permanent and session files"""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "query": query_text,
        "sql": sql_generated,
        "results_count": results_count,
        "confidence": confidence,
        "mode": mode,
        "error": error,
        "session_id": session.get("session_id", "unknown")
    }

    # Log to permanent file
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            logs = json.load(f)
    else:
        logs = []
    logs.append(log_entry)
    with open(LOG_FILE, 'w') as f:
        json.dump(logs, f, indent=2)

    # Log to session file (cleared on restart)
    if os.path.exists(SESSION_LOG_FILE):
        with open(SESSION_LOG_FILE, 'r') as f:
            session_logs = json.load(f)
    else:
        session_logs = []
    session_logs.append(log_entry)
    with open(SESSION_LOG_FILE, 'w') as f:
        json.dump(session_logs, f, indent=2)


@app.route('/')
def index():
    """Main page"""
    # Create session ID if doesn't exist
    if 'session_id' not in session:
        session['session_id'] = secrets.token_hex(8)

    mode = "Public" if PUBLIC_MODE else "Local"
    return render_template('index.html', mode=mode)


@app.route('/query', methods=['POST'])
def query():
    """Handle query request"""
    try:
        data = request.json
        query_text = data.get('query', '').strip()

        if not query_text:
            return jsonify({
                'error': 'Please enter a query'
            }), 400

        # Process query
        include_stats = data.get('include_statistics', True)
        include_check = data.get('include_fact_check', True)
        response_mode = data.get('response_mode', 'concise')

        result = query_system.query(
            query_text,
            include_statistics=include_stats,
            include_fact_check=include_check,
            response_mode=response_mode
        )

        # Prepare response
        response = {
            'success': True,
            'query': query_text,
            'sql': result.sql,
            'results': {
                'columns': result.column_names,
                'data': result.results,
                'count': len(result.results)
            },
            'answer': result.natural_language_answer,
            'statistics': result.statistics if include_stats else None,
            'fact_check': {
                'confidence': result.fact_check.get('confidence_score', 0) if include_check else None,
                'checks_passed': sum(1 for c in result.fact_check.get('checks_performed', []) if c['passed']) if include_check else None,
                'total_checks': len(result.fact_check.get('checks_performed', [])) if include_check else None,
                'issues': result.fact_check.get('issues_found', []) if include_check else []
            } if include_check else None
        }

        # Log query
        mode = "public" if PUBLIC_MODE else "local"
        log_query(
            query_text=query_text,
            sql_generated=result.sql,
            results_count=len(result.results),
            confidence=result.fact_check.get('confidence_score', 0) if include_check else None,
            mode=mode
        )

        return jsonify(response)

    except Exception as e:
        # Log error
        log_query(
            query_text=query_text if 'query_text' in locals() else "Unknown",
            sql_generated=None,
            results_count=0,
            confidence=0,
            mode="public" if PUBLIC_MODE else "local",
            error=str(e)
        )

        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/logs')
def view_logs():
    """View query logs (admin only in public mode)"""
    try:
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'r') as f:
                logs = json.load(f)
            return jsonify({
                'success': True,
                'logs': logs,
                'count': len(logs)
            })
        else:
            return jsonify({
                'success': True,
                'logs': [],
                'count': 0
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/stats')
def stats():
    """Get usage statistics for current session"""
    try:
        if not os.path.exists(SESSION_LOG_FILE):
            return jsonify({
                'total_queries': 0,
                'successful_queries': 0,
                'failed_queries': 0
            })

        with open(SESSION_LOG_FILE, 'r') as f:
            logs = json.load(f)

        successful = [l for l in logs if l.get('error') is None]
        failed = [l for l in logs if l.get('error') is not None]

        return jsonify({
            'total_queries': len(logs),
            'successful_queries': len(successful),
            'failed_queries': len(failed)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/history')
def history():
    """Get query history for current session"""
    try:
        if not os.path.exists(SESSION_LOG_FILE):
            return jsonify({
                'success': True,
                'history': []
            })

        with open(SESSION_LOG_FILE, 'r') as f:
            logs = json.load(f)

        # Return only successful queries, most recent first
        history = [
            {
                'timestamp': l['timestamp'],
                'query': l['query'],
                'results_count': l['results_count']
            }
            for l in reversed(logs)
            if l.get('error') is None
        ]

        return jsonify({
            'success': True,
            'history': history[:10]  # Return last 10 queries
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    # Local mode: run on localhost
    # Public mode: run on 0.0.0.0 (accessible from network)
    host = '0.0.0.0' if PUBLIC_MODE else '127.0.0.1'
    port = int(os.getenv('PORT', 5000))

    print(f"\n{'='*80}")
    print(f"Infrastructure Knowledge Retrieval System")
    print(f"{'='*80}")
    print(f"Mode: {'PUBLIC' if PUBLIC_MODE else 'LOCAL'}")
    print(f"URL: http://{host}:{port}")
    print(f"Logs: {os.path.abspath(LOG_FILE)}")
    print(f"{'='*80}\n")

    app.run(host=host, port=port, debug=True)

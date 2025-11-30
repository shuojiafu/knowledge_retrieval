// Load statistics and history on page load
document.addEventListener('DOMContentLoaded', function() {
    loadStatistics();
    loadHistory();
});

// Query form submission
document.getElementById('query-form').addEventListener('submit', async function(e) {
    e.preventDefault();

    const queryInput = document.getElementById('query-input');
    const submitBtn = document.getElementById('submit-btn');
    const btnText = submitBtn.querySelector('.btn-text');
    const loader = submitBtn.querySelector('.loader');

    const query = queryInput.value.trim();
    if (!query) return;

    const includeFactCheck = document.getElementById('include-fact-check').checked;
    const responseMode = document.querySelector('input[name="response-mode"]:checked').value;

    // Disable button and show loader
    submitBtn.disabled = true;
    btnText.textContent = 'Processing...';
    loader.style.display = 'inline-block';

    // Hide previous results/errors
    document.getElementById('results-section').style.display = 'none';
    document.getElementById('error-section').style.display = 'none';

    try {
        const response = await fetch('/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                query: query,
                include_statistics: false,
                include_fact_check: includeFactCheck,
                response_mode: responseMode
            })
        });

        const data = await response.json();

        if (data.success) {
            displayResults(data);
            loadStatistics(); // Refresh stats
            loadHistory(); // Refresh history
        } else {
            displayError(data.error || 'An error occurred');
        }

    } catch (error) {
        displayError('Network error: ' + error.message);
    } finally {
        // Re-enable button
        submitBtn.disabled = false;
        btnText.textContent = 'Execute Query';
        loader.style.display = 'none';
    }
});

function displayResults(data) {
    // Show results section
    document.getElementById('results-section').style.display = 'block';

    // Display summary (from backend natural language answer)
    const summaryText = document.getElementById('summary-text');
    if (data.answer) {
        summaryText.textContent = data.answer;
    } else {
        // Fallback if no answer provided
        summaryText.textContent = `Found ${data.results.count} result(s).`;
    }

    // Display results table
    displayTable(data.results);

    // Display source information
    displaySource(data.sql, data.results.count);

    // Display SQL (moved to after results)
    document.getElementById('sql-display').textContent = data.sql;

    // Display fact-check if available
    if (data.fact_check && data.fact_check.confidence !== null) {
        const factCheckSection = document.getElementById('fact-check-section');
        factCheckSection.style.display = 'block';

        const confidence = Math.round(data.fact_check.confidence * 100);
        const confidenceBar = document.getElementById('confidence-bar');
        const confidenceText = document.getElementById('confidence-text');

        confidenceBar.style.width = confidence + '%';
        confidenceText.textContent = confidence + '%';

        document.getElementById('checks-passed').textContent = data.fact_check.checks_passed || 0;
        document.getElementById('checks-total').textContent = data.fact_check.total_checks || 0;

        // Display issues
        const issuesList = document.getElementById('issues-list');
        issuesList.innerHTML = '';
        if (data.fact_check.issues && data.fact_check.issues.length > 0) {
            data.fact_check.issues.forEach(issue => {
                const issueDiv = document.createElement('div');
                issueDiv.className = 'issue-item';
                issueDiv.textContent = issue;
                issuesList.appendChild(issueDiv);
            });
        }
    } else {
        document.getElementById('fact-check-section').style.display = 'none';
    }
}

function displaySummary(data) {
    const summaryText = document.getElementById('summary-text');
    const results = data.results;
    const columns = results.columns;
    const rowCount = results.count;
    const rows = results.data;

    let summary = '';

    if (rowCount === 0) {
        summary = 'No results found for your query.';
    } else if (rowCount === 1 && columns.length === 1) {
        // Single value result
        summary = `The query returned: ${results.data[0][0]}.`;
    } else if (rowCount === 1 && columns.length === 2) {
        // Likely a main reason query with count
        const value = results.data[0][0];
        const count = results.data[0][1];
        summary = `The main result is "${value}" with ${count} occurrence(s).`;
    } else if (rowCount <= 3 && columns.length === 2 &&
               (columns[1].toLowerCase().includes('count') ||
                columns[1].toLowerCase().includes('total') ||
                columns[1].toLowerCase().includes('occurrence'))) {
        // Top results with counts (e.g., top 3 delay reasons)
        summary = `Found ${rowCount} result(s). `;
        rows.forEach((row, idx) => {
            summary += `${idx + 1}. "${row[0]}" (${row[1]}${getCountLabel(columns[1])}); `;
        });
    } else {
        // Multiple rows - provide actual data summary
        summary = `Found ${rowCount} result(s). `;

        // Summarize based on data content
        const insights = generateDataInsights(rows, columns);
        summary += insights;

        // Add top items if reasonable size
        if (rowCount <= 5 && columns.length <= 3) {
            summary += ' Details: ';
            rows.slice(0, 3).forEach((row, idx) => {
                const rowSummary = row.slice(0, 2).filter(v => v !== null).join(': ');
                summary += `${idx + 1}. ${rowSummary}; `;
            });
            if (rowCount > 3) {
                summary += `and ${rowCount - 3} more...`;
            }
        }
    }

    summaryText.textContent = summary;
}

function getCountLabel(columnName) {
    const lower = columnName.toLowerCase();
    if (lower.includes('days')) return ' days';
    if (lower.includes('items')) return ' items';
    if (lower.includes('count') || lower.includes('occurrence')) return ' times';
    return '';
}

function generateDataInsights(rows, columns) {
    let insights = '';

    // Check for numeric columns and calculate stats
    for (let colIdx = 0; colIdx < columns.length; colIdx++) {
        const colName = columns[colIdx];
        const values = rows.map(row => row[colIdx]).filter(v => v !== null && !isNaN(v));

        if (values.length > 0 && values.length === rows.length) {
            // Numeric column
            const sum = values.reduce((a, b) => a + b, 0);
            const avg = sum / values.length;
            const max = Math.max(...values);
            const min = Math.min(...values);

            if (colName.toLowerCase().includes('count') ||
                colName.toLowerCase().includes('total') ||
                colName.toLowerCase().includes('occurrence')) {
                insights += `Total ${colName}: ${sum}. `;
                if (values.length > 1) {
                    insights += `Range: ${min}-${max}. `;
                }
            } else if (colName.toLowerCase().includes('progress') ||
                       colName.toLowerCase().includes('percent')) {
                insights += `Average ${colName}: ${avg.toFixed(1)}%. `;
                insights += `Range: ${min.toFixed(1)}%-${max.toFixed(1)}%. `;
            }
        }
    }

    // Check for unique values in first column
    if (columns.length > 0 && rows.length > 0) {
        const firstCol = rows.map(row => row[0]);
        const uniqueCount = new Set(firstCol.filter(v => v !== null)).size;

        if (columns[0].toLowerCase().includes('phase')) {
            insights += `Covering ${uniqueCount} phase(s). `;
        } else if (columns[0].toLowerCase().includes('stakeholder')) {
            insights += `Involving ${uniqueCount} stakeholder(s). `;
        } else if (columns[0].toLowerCase().includes('package')) {
            insights += `Across ${uniqueCount} work package(s). `;
        }
    }

    return insights;
}

function displaySource(sql, recordCount) {
    // Extract table names from SQL query
    const tablePattern = /FROM\s+(\w+)|JOIN\s+(\w+)/gi;
    const tables = new Set();
    let match;

    while ((match = tablePattern.exec(sql)) !== null) {
        const tableName = match[1] || match[2];
        tables.add(tableName);
    }

    // Map table abbreviations to full names
    const tableMap = {
        'daily_log': 'Daily Log',
        'dl': 'Daily Log',
        'project_phase': 'Project Phase',
        'pp': 'Project Phase',
        'work_package': 'Work Package',
        'wp': 'Work Package',
        'stakeholder': 'Stakeholder',
        's': 'Stakeholder',
        'daily_log_item': 'Daily Log Item',
        'dli': 'Daily Log Item'
    };

    const tableNames = Array.from(tables).map(t => tableMap[t] || t).join(', ');

    document.getElementById('source-tables').textContent = tableNames || 'Unknown';
    document.getElementById('source-records').textContent = recordCount;
}

function displayTable(results) {
    const tableHead = document.getElementById('table-head');
    const tableBody = document.getElementById('table-body');
    const resultCount = document.getElementById('result-count');

    // Clear existing content
    tableHead.innerHTML = '';
    tableBody.innerHTML = '';

    // Set count
    resultCount.textContent = results.count;

    if (results.count === 0) {
        tableBody.innerHTML = '<tr><td colspan="100" style="text-align: center; padding: 2rem; color: var(--text-secondary);">No results found</td></tr>';
        return;
    }

    // Create header row
    const headerRow = document.createElement('tr');
    results.columns.forEach(column => {
        const th = document.createElement('th');
        th.textContent = column;
        headerRow.appendChild(th);
    });
    tableHead.appendChild(headerRow);

    // Create data rows
    results.data.forEach(row => {
        const tr = document.createElement('tr');
        row.forEach(cell => {
            const td = document.createElement('td');
            td.textContent = cell !== null ? cell : 'NULL';
            tr.appendChild(td);
        });
        tableBody.appendChild(tr);
    });
}

function displayError(message) {
    document.getElementById('error-section').style.display = 'block';
    document.getElementById('error-message').textContent = message;
}

async function loadStatistics() {
    try {
        const response = await fetch('/stats');
        const data = await response.json();

        if (data.total_queries !== undefined) {
            document.getElementById('total-queries').textContent = data.total_queries;
            document.getElementById('successful-queries').textContent = data.successful_queries;
            document.getElementById('failed-queries').textContent = data.failed_queries;
        }
    } catch (error) {
        console.error('Failed to load statistics:', error);
    }
}

async function loadHistory() {
    try {
        const response = await fetch('/history');
        const data = await response.json();

        const historyList = document.getElementById('history-list');

        if (data.success && data.history.length > 0) {
            historyList.innerHTML = '';
            data.history.forEach(item => {
                const historyItem = document.createElement('div');
                historyItem.className = 'history-item';
                historyItem.onclick = () => {
                    document.getElementById('query-input').value = item.query;
                };

                const timestamp = new Date(item.timestamp);
                const timeStr = timestamp.toLocaleTimeString();

                historyItem.innerHTML = `
                    <div class="history-query">${item.query}</div>
                    <div class="history-meta">
                        <span>${timeStr}</span>
                        <span>${item.results_count} results</span>
                    </div>
                `;

                historyList.appendChild(historyItem);
            });
        } else {
            historyList.innerHTML = '<p class="no-history">No queries yet. Try asking a question!</p>';
        }
    } catch (error) {
        console.error('Failed to load history:', error);
    }
}

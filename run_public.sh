#!/bin/bash

# Infrastructure Knowledge Retrieval System - Public Access with ngrok
# This script runs the Flask app and creates a public URL using ngrok

echo "========================================================================"
echo "Infrastructure Knowledge Retrieval System - Public Access"
echo "========================================================================"
echo ""

# Check if ngrok is installed
if ! command -v ngrok &> /dev/null; then
    echo "Error: ngrok is not installed."
    echo "Please install ngrok from https://ngrok.com/download"
    echo ""
    echo "Installation:"
    echo "  1. Download ngrok"
    echo "  2. Sign up for free account at https://ngrok.com"
    echo "  3. Get your auth token"
    echo "  4. Run: ngrok config add-authtoken YOUR_TOKEN"
    exit 1
fi

# Set environment to public mode
export PUBLIC_MODE=true

echo "Starting Flask application..."
echo ""

# Start Flask app in background
python app.py &
FLASK_PID=$!

# Wait for Flask to start
echo "Waiting for Flask to start..."
sleep 3

# Check if Flask is running
if ! ps -p $FLASK_PID > /dev/null; then
    echo "Error: Flask failed to start"
    exit 1
fi

echo "Flask app is running (PID: $FLASK_PID)"
echo ""

# Start ngrok
echo "Starting ngrok tunnel..."
echo "========================================================================"
echo ""
echo "Your public URLs will appear below:"
echo ""

# Run ngrok (this will block and show the URLs)
ngrok http 5000

# When ngrok is stopped (Ctrl+C), clean up Flask
echo ""
echo "Stopping Flask application..."
kill $FLASK_PID
echo "Done!"

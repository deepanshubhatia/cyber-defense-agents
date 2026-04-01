#!/bin/bash
# Start Vulnerable App for Testing

cd "$(dirname "$0")/vulnerable_app" || exit 1

echo "Starting Vulnerable Web Application..."
echo "====================================="
echo ""
echo "📝 Vulnerable App will run on: http://localhost:5000"
echo "⚠️  This app is INTENTIONALLY VULNERABLE for testing"
echo ""
echo "In another terminal, start the main API server:"
echo "  python api_server.py"
echo ""
echo "Then open dashboard:"
echo "  http://localhost:8000/api/dashboard"
echo ""
echo "Or run real web demo:"
echo "  python real_web_demo.py"
echo ""
echo "Press Ctrl+C to stop"
echo "====================================="
echo ""

python app.py


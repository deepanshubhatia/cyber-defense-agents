#!/bin/bash
# Quick startup script for LLM-integrated app

set -e

REPO_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$REPO_DIR"

echo "=========================================="
echo "LLM-Integrated Cyber Defense Agents"
echo "=========================================="
echo ""

# Check if Ollama is running
echo "🔍 Checking Ollama status..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama is running"
else
    echo "⚠️  Ollama is NOT running"
    echo ""
    echo "Start Ollama in another terminal:"
    echo "  ollama serve"
    echo ""
    echo "Or download/install from: https://ollama.ai"
    echo ""
fi

# Check if required models exist
echo ""
echo "📦 Checking for Ollama models..."
MODELS=$(curl -s http://localhost:11434/api/tags 2>/dev/null | grep -o '"name":"[^"]*"' | cut -d'"' -f4 || echo "")

if [ -z "$MODELS" ]; then
    echo "⚠️  No models found"
    echo ""
    echo "Download a model:"
    echo "  ollama pull mistral     # Recommended (balanced)"
    echo "  ollama pull neural-chat # Faster (less capable)"
    echo "  ollama pull llama2      # Most capable (slower)"
    echo ""
else
    echo "✅ Available models:"
    echo "$MODELS" | sed 's/^/   • /'
fi

echo ""
echo "=========================================="
echo "Starting FastAPI Server"
echo "=========================================="
echo ""
echo "Server will run on: http://localhost:8000"
echo "Dashboard will be at: http://localhost:8000/api/dashboard"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start the API server
python api_server.py


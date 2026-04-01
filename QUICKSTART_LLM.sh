#!/bin/bash
# Quick Start Guide for LLM Integration

echo "==================================================================="
echo "   CYBER DEFENSE AGENTS - LLM INTEGRATION QUICK START"
echo "==================================================================="
echo ""

# Step 1: Check dependencies
echo "Step 1: Installing dependencies..."
pip install httpx>=0.24.0 tenacity>=8.0
echo "✓ Dependencies installed"
echo ""

# Step 2: Download Ollama
echo "Step 2: Setting up Ollama"
echo ""
echo "Please download and install Ollama from: https://ollama.ai"
echo ""
echo "After installation, pull a model (choose one):"
echo "  - ollama pull mistral      (recommended - best balance)"
echo "  - ollama pull neural-chat  (fastest)"
echo "  - ollama pull llama2       (highest quality)"
echo ""
echo "Then start Ollama:"
echo "  ollama serve"
echo ""

# Step 3: Verify installation
echo "Step 3: Verifying installation..."
echo ""
echo "Check if Ollama is running (in another terminal):"
echo "  curl http://localhost:11434/api/tags"
echo ""
echo "This should return JSON with available models"
echo ""

# Step 4: Environment variables (optional)
echo "Step 4: Optional - Configure via environment variables"
echo ""
echo "export OLLAMA_HOST=localhost      # Default: localhost"
echo "export OLLAMA_PORT=11434          # Default: 11434"
echo "export OLLAMA_MODEL=mistral       # Default: mistral"
echo "export OLLAMA_TIMEOUT=30          # Default: 30 seconds"
echo "export OLLAMA_ENABLE_FALLBACK=true  # Fallback to rule-based if LLM unavailable"
echo ""

# Step 5: Test it
echo "Step 5: Test the integration"
echo ""
echo "Run this Python code to verify:"
echo ""
cat << 'EOF'
import asyncio
from config.llm_config import get_config
from llm.ollama_client import get_ollama_client

# Check configuration
config = get_config()
print(f"Ollama Host: {config.base_url}")
print(f"Model: {config.model}")

# Test connection
client = get_ollama_client()
health = asyncio.run(client.health_check(force=True))
print(f"Ollama Health: {health}")

if health:
    print("✓ LLM integration is ready!")
else:
    print("✗ Ollama is not available")
    print("  - Make sure Ollama is running: 'ollama serve'")
    print("  - Or disable LLM: use_llm=False parameter")
EOF
echo ""

# Step 6: Usage
echo "==================================================================="
echo "Step 6: Using LLM in your code"
echo "==================================================================="
echo ""
echo "All agents now support LLM by default:"
echo ""
cat << 'EOF'
from agents.red_team import RedTeamAgent
from agents.blue_team import BlueTeamAgent
from agents.judge import JudgeAgent
from agents.real_defense_engine import RealDefenseEngine

# These will try LLM first, fall back to rule-based if unavailable
red_team = RedTeamAgent("RedTeam_1")
blue_team = BlueTeamAgent("BlueTeam_1")
judge = JudgeAgent("Judge_1")
engine = RealDefenseEngine("vulnerable_app.log")

# Or disable LLM for specific agents
red_team = RedTeamAgent("RedTeam_1", use_llm=False)
EOF
echo ""

# Step 7: Troubleshooting
echo "==================================================================="
echo "TROUBLESHOOTING"
echo "==================================================================="
echo ""
echo "httpx not installed:"
echo "  pip install httpx>=0.24.0"
echo ""
echo "Ollama not running:"
echo "  ollama serve"
echo ""
echo "Port 11434 in use:"
echo "  OLLAMA_PORT=11435 ollama serve"
echo ""
echo "Want to test without LLM:"
echo "  agent = RedTeamAgent('name', use_llm=False)"
echo ""

echo "==================================================================="
echo "DOCUMENTATION"
echo "==================================================================="
echo ""
echo "For detailed information, see:"
echo "  - LLM_INTEGRATION_GUIDE.md (complete guide)"
echo "  - LLM_IMPLEMENTATION_SUMMARY.md (technical summary)"
echo ""
echo "Happy analyzing!"
echo ""


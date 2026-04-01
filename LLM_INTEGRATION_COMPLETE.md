# Cyber Defense Agents - LLM Integration Complete

## ✅ What's Been Implemented

You now have a fully integrated LLM-backed cyber defense simulation system with automatic fallback to rule-based analysis. All four agents (Red Team, Blue Team, Judge, and RealDefenseEngine) now support intelligent AI analysis using Ollama.

### Core Components

**LLM Infrastructure:**
- `config/llm_config.py` - Configuration management for Ollama connection
- `llm/ollama_client.py` - Async HTTP client for Ollama API with health checks and retries
- `llm/adapters.py` - Intelligent prompt builders and response parsers for each agent
- `llm/__init__.py` - Module exports

**Updated Agents:**
- `agents/red_team.py` - LLM-backed attack strategy analysis
- `agents/blue_team.py` - LLM-backed threat detection
- `agents/judge.py` - LLM-backed security assessment
- `agents/real_defense_engine.py` - LLM-backed raw log analysis

**Documentation:**
- `LLM_INTEGRATION_GUIDE.md` - Complete setup and usage guide
- `LLM_IMPLEMENTATION_SUMMARY.md` - Technical architecture details
- `QUICKSTART_LLM.sh` - Quick start script

**Testing:**
- `tests/test_llm_integration.py` - Comprehensive test suite

---

## 🚀 Getting Started (5 Minutes)

### Step 1: Install Ollama
Download and install from https://ollama.ai

### Step 2: Pull a Model
```bash
# Recommended (best balance of speed and quality)
ollama pull mistral

# Or fastest
ollama pull neural-chat

# Or highest quality
ollama pull llama2
```

### Step 3: Start Ollama
```bash
ollama serve
```
This runs on http://localhost:11434 by default

### Step 4: Install Python Dependencies
```bash
pip install httpx>=0.24.0 tenacity>=8.0
# Or just run the existing requirements
pip install -r requirements.txt
```

### Step 5: Use the Agents
```python
from agents.red_team import RedTeamAgent
from agents.blue_team import BlueTeamAgent
from agents.judge import JudgeAgent

# Agents now use LLM by default (if available)
red_team = RedTeamAgent("RedTeam_1")
blue_team = BlueTeamAgent("BlueTeam_1")
judge = JudgeAgent("Judge_1")

# They will automatically try LLM first, fallback to rule-based if unavailable
analysis = red_team.analyze_state(state, attack_graph)
threats = blue_team.analyze_logs(state)
evaluation = judge.evaluate_iteration(state, attack_graph, ...)
```

---

## 🎯 Key Features

### 1. **Intelligent LLM Analysis**
- **Red Team**: Uses LLM to analyze system state and recommend strategic attacks
- **Blue Team**: Uses LLM to correlate logs and detect sophisticated threats
- **Judge**: Uses LLM to provide strategic recommendations and assessments
- **Defense Engine**: Uses LLM to interpret raw application logs for attacks

### 2. **Graceful Fallback**
- If Ollama is unavailable → uses rule-based analysis
- If httpx library isn't installed → uses rule-based analysis
- If LLM disabled via `use_llm=False` → uses rule-based analysis
- **No breaking changes** - existing code continues to work

### 3. **Flexible Configuration**
```python
# Via environment variables
export OLLAMA_HOST=localhost
export OLLAMA_PORT=11434
export OLLAMA_MODEL=mistral

# Or programmatically
from config.llm_config import OllamaConfig, set_config
config = OllamaConfig(host="192.168.1.100", model="llama2")
set_config(config)
```

### 4. **Per-Agent Control**
```python
# Enable LLM for some agents, disable for others
red_team = RedTeamAgent("RedTeam_1", use_llm=True)      # Uses LLM
blue_team = BlueTeamAgent("BlueTeam_1", use_llm=False)  # Uses rules
judge = JudgeAgent("Judge_1", use_llm=True)             # Uses LLM
```

### 5. **API Compatibility**
All agents return identical data structures regardless of whether they use LLM or rule-based analysis:
- `RedTeamAnalysis` - same output
- `ThreatDetection` - same output
- `JudgeEvaluation` - same output
- `threat dicts` from DefenseEngine - same structure

---

## 📊 How It Works

### Analysis Flow (Per Iteration)

```
┌─────────────────────────────────────────────────┐
│ Agent.analyze_state() or analyze_logs() called  │
└────────────────────┬────────────────────────────┘
                     │
                     ▼
         ┌───────────────────────┐
         │ Is LLM enabled?       │
         └───────────┬───────────┘
                     │
          ┌──────────┴──────────┐
          │ No                  │ Yes
          ▼                     ▼
    ┌──────────────┐     ┌──────────────────┐
    │ Use rule-    │     │ Try LLM          │
    │ based        │     │ - Check health   │
    │ analysis     │     │ - Create prompt  │
    │             │     │ - Call Ollama    │
    └──────────────┘     │ - Parse response │
          │              └────────┬─────────┘
          │                       │
          │              ┌────────┴────────┐
          │              │ Success?        │
          │              └───┬─────────┬──┘
          │                  │ Yes     │ No
          │                  ▼         ▼
          │              ┌─────┐  ┌──────────────┐
          │              │Return│  │ Fall back to │
          │              │LLM   │  │ rule-based   │
          │              │result│  │ analysis     │
          │              └─────┘  └──────┬───────┘
          │                              │
          └──────────────┬───────────────┘
                         │
                         ▼
          ┌─────────────────────────────┐
          │ Return structured result    │
          │ (same type as always)       │
          └─────────────────────────────┘
```

### Example: Red Team Analysis

**LLM Prompt** (sent to Ollama):
```
You are a red team cybersecurity analyst analyzing a network for attack opportunities.

SYSTEM STATUS:
- Total Assets: 10
- Compromised Assets: 2
- Total Vulnerabilities: 15
- Open Ports Exposed: 34

ENTRY POINTS (Most Promising):
- database_server (score: 0.85)
- web_server (score: 0.78)

HIGH VALUE TARGETS (By Criticality):
- auth_server (criticality: 0.95)
- finance_db (criticality: 0.92)

TOP VULNERABILITIES:
- CVE-2021-44228 (CVSS: 10.0, Asset: auth_server)
- CVE-2023-12345 (CVSS: 8.5, Asset: web_server)

TASK: Analyze the network state and recommend the BEST attack strategy.

Respond with a JSON object containing: reasoning, target, exploit_chain, expected_impact, stealth_level, confidence
```

**LLM Response** (from Ollama):
```json
{
    "reasoning": "The auth_server is a high-value target with critical vulnerabilities. CVE-2021-44228 is a remote code execution vulnerability that can be exploited directly. Its high CVSS score (10.0) indicates maximum criticality. The web_server provides an entry point, and compromising auth_server would give access to authentication tokens and user credentials.",
    "target": "auth_server",
    "exploit_chain": ["CVE-2021-44228", "CVE-2023-12345"],
    "expected_impact": "Critical system compromise; lateral movement to 8 additional systems; network-wide compromise potential",
    "stealth_level": 5,
    "confidence": 0.92
}
```

**Result**:
```python
RedTeamAnalysis(
    reasoning="The auth_server is a high-value...",
    target="auth_server",
    exploit_chain=["CVE-2021-44228", "CVE-2023-12345"],
    expected_impact="Critical system compromise...",
    stealth_level=5,
    confidence=0.92
)
```

---

## 🔧 Configuration Options

### Environment Variables

```bash
# Connection
OLLAMA_HOST=localhost              # Default: localhost
OLLAMA_PORT=11434                  # Default: 11434
OLLAMA_MODEL=mistral               # Default: mistral

# Timeouts & Retries
OLLAMA_TIMEOUT=30                  # Default: 30 seconds
OLLAMA_MAX_RETRIES=3               # Default: 3
OLLAMA_RETRY_DELAY=1               # Default: 1 second

# Feature Control
OLLAMA_ENABLE_FALLBACK=true        # Default: true
```

### Programmatic Configuration

```python
from config.llm_config import OllamaConfig, set_config

# Create custom config
config = OllamaConfig(
    host="192.168.1.100",
    port=11434,
    model="llama2",
    timeout=60,
    max_retries=5
)

# Apply globally
set_config(config)

# Now all agents use this config
red_team = RedTeamAgent("RedTeam_1")  # Uses custom config
```

---

## 🧪 Testing

Run the test suite:
```bash
# All LLM tests
pytest tests/test_llm_integration.py -v

# Specific test
pytest tests/test_llm_integration.py::TestOllamaClient::test_health_check_caching -v

# All tests
pytest tests/ -v
```

---

## 📈 Model Performance Comparison

| Model | Speed | Quality | RAM | Cost | Recommendation |
|-------|-------|---------|-----|------|-----------------|
| neural-chat | ⚡⚡⚡ 0.5-1s | ⭐⭐⭐ Good | 4GB | Free | Fast analysis |
| **mistral** | ⚡⚡ 1-2s | ⭐⭐⭐⭐ Excellent | 4GB | Free | **Recommended** |
| llama2 | ⚡ 2-4s | ⭐⭐⭐⭐⭐ Best | 7-13GB | Free | Complex analysis |
| llama2-uncensored | ⚡ 2-4s | ⭐⭐⭐⭐⭐ Best | 7-13GB | Free | Unrestricted |

---

## 🐛 Troubleshooting

### "Ollama service not available"
```bash
# Make sure Ollama is running
ollama serve

# If port 11434 is in use
OLLAMA_PORT=11435 ollama serve

# Verify it's working
curl http://localhost:11434/api/tags
```

### "httpx not installed"
```bash
pip install httpx>=0.24.0
```

### Slow responses
1. Use neural-chat instead of mistral
2. Increase OLLAMA_TIMEOUT: `export OLLAMA_TIMEOUT=60`
3. Run Ollama on GPU-enabled machine
4. Reduce prompt size or use simpler model

### Memory issues
```bash
# Use smaller, faster model
ollama pull neural-chat
# Then set it
export OLLAMA_MODEL=neural-chat
```

### Want to disable LLM temporarily
```python
# Method 1: Per-agent
agent = RedTeamAgent("name", use_llm=False)

# Method 2: Environment variable
export OLLAMA_ENABLE_FALLBACK=false
```

---

## 📚 Complete File List

### New Files
```
config/llm_config.py                    # Configuration management
llm/__init__.py                         # Module exports
llm/ollama_client.py                    # Async Ollama client
llm/adapters.py                         # Agent adapters
tests/test_llm_integration.py          # Test suite
LLM_INTEGRATION_GUIDE.md                # Complete guide
LLM_IMPLEMENTATION_SUMMARY.md           # Technical summary
QUICKSTART_LLM.sh                       # Quick start script
```

### Modified Files
```
requirements.txt                        # Added httpx, tenacity
agents/red_team.py                      # Added LLM support
agents/blue_team.py                     # Added LLM support
agents/judge.py                         # Added LLM support
agents/real_defense_engine.py           # Added LLM support
```

---

## 🎓 Learning Resources

### For Understanding the Integration
1. **Start here**: `QUICKSTART_LLM.sh` - Quick start guide
2. **Deep dive**: `LLM_INTEGRATION_GUIDE.md` - Complete documentation
3. **Technical details**: `LLM_IMPLEMENTATION_SUMMARY.md` - Architecture

### For Development
1. `config/llm_config.py` - Configuration system
2. `llm/ollama_client.py` - LLM client implementation
3. `llm/adapters.py` - Prompt engineering and response parsing
4. `agents/*.py` - How agents use adapters

### For Testing
1. `tests/test_llm_integration.py` - Unit and integration tests

---

## 🚦 Next Steps

### Immediate (Today)
1. ✅ Install Ollama
2. ✅ Pull a model
3. ✅ Start Ollama service
4. ✅ Run your simulation

### Short Term (This Week)
1. Experiment with different models
2. Test with your actual scenarios
3. Monitor performance and logs
4. Adjust prompts if needed

### Medium Term (This Month)
1. Fine-tune prompts for your use cases
2. Cache frequently used responses
3. Monitor accuracy vs rule-based
4. Consider model selection optimization

### Long Term (Future)
1. Fine-tune models on your data
2. Implement response caching
3. Add tool/function calling
4. Build confidence calibration
5. A/B test different prompt strategies

---

## 💡 Pro Tips

### Monitoring LLM Calls
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Now you'll see:
# [Red Team] Using LLM-backed analysis
# [Blue Team] Using LLM-backed analysis
# Ollama health check: True
```

### Testing Without Ollama
```python
# All agents work without Ollama
agent = RedTeamAgent("name", use_llm=False)
# Just uses rule-based analysis
```

### Comparing LLM vs Rule-Based
```python
# LLM analysis
llm_result = RedTeamAgent("LLM", use_llm=True).analyze_state(state, graph)

# Rule-based analysis
rule_result = RedTeamAgent("Rules", use_llm=False).analyze_state(state, graph)

# Compare reasoning and confidence
print(f"LLM: {llm_result.confidence}")
print(f"Rules: {rule_result.confidence}")
```

---

## 📞 Support

For issues:
1. Check troubleshooting section above
2. Review `LLM_INTEGRATION_GUIDE.md`
3. Check agent logs with `logging.DEBUG`
4. Ensure Ollama is running: `curl http://localhost:11434/api/tags`

---

## 🎉 Summary

Your cyber defense simulation now has:

✅ **LLM-backed Red Team** - Intelligent attack strategy analysis  
✅ **LLM-backed Blue Team** - Advanced threat detection and correlation  
✅ **LLM-backed Judge** - Strategic security recommendations  
✅ **LLM-backed Defense Engine** - Contextual log analysis  

✅ **Graceful Fallback** - Works without Ollama via rule-based analysis  
✅ **Easy Configuration** - Environment variables or code-based setup  
✅ **Backward Compatible** - All existing code continues to work  
✅ **Production Ready** - Comprehensive error handling and logging  

**Everything is ready to use. Start Ollama and run your simulation!**

```bash
ollama serve          # In one terminal
cd /path/to/project
python main.py        # In another terminal
```

Happy defending! 🛡️



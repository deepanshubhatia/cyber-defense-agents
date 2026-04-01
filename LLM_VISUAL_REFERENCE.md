# LLM Integration - Visual Quick Reference

## System Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                    Your Simulation (main.py)                        │
├──────────────────────────────────────────────────────────────────────┤
│  for each iteration:                                                 │
│    1. red_team.analyze_state()      →  RedTeamAnalysis             │
│    2. blue_team.analyze_logs()      →  List[ThreatDetection]       │
│    3. judge.evaluate_iteration()    →  JudgeEvaluation             │
│    4. defense_engine.analyze_logs() →  List[Dict]                  │
└─────────────────────────────────────────────────────────────────────┘
                            ↓ ↓ ↓ ↓
┌──────────────────────────────────────────────────────────────────────┐
│                       Agent Layer                                   │
│  ┌──────────────┬──────────────┬────────┬──────────────────────┐   │
│  │ RedTeam      │ BlueTeam     │ Judge  │ DefenseEngine        │   │
│  │ (analyze_    │ (analyze_    │(eval_  │ (analyze_logs)       │   │
│  │  state)      │  logs)       │iter)   │                      │   │
│  └──────┬───────┴──────┬───────┴───┬────┴──────────┬───────────┘   │
└─────────┼──────────────┼───────────┼──────────────┼────────────────┘
          │              │           │              │
          │ use_llm=True?│           │              │
          │ (default)    │           │              │
          ▼              ▼           ▼              ▼
    ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
    │Adapter   │  │Adapter   │  │Adapter   │  │Adapter   │
    │(Red)     │  │(Blue)    │  │(Judge)   │  │(Defense) │
    └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘
         │             │             │             │
         └─────────────┼─────────────┼─────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │  OllamaClient                │
        │  - Health checks             │
        │  - HTTP requests to API      │
        │  - Retry logic               │
        │  - Response parsing          │
        └──────────┬───────────────────┘
                   │
         ┌─────────┴──────────┐
         │                    │
    ┌────▼──────┐      ┌──────▼────┐
    │ Ollama    │      │ Rule-Based │
    │ Available │      │ Fallback   │
    │ (Use LLM) │      │ (Disabled) │
    └───────────┘      └────────────┘
```

## Decision Tree: LLM or Rule-Based?

```
┌─────────────────────────────────┐
│ agent.analyze_state() called    │
└──────────────┬──────────────────┘
               │
        ┌──────▼──────┐
        │ use_llm=True?
        └──┬──────┬──┘
           │ No   │ Yes
           │      └──────────────┐
           │                     │
    ┌──────▼──────┐         ┌────▼────────────┐
    │ Use Rule-   │         │ HAS_LLM import? │
    │ Based       │         └────┬────────┬───┘
    │ Analysis    │              │ No     │ Yes
    └─────────────┘         ┌────▼────┐  │
           │                │ Use Rule │  │
           │                │ Based    │  │
           │                └──────────┘  │
           │                             │
           │                    ┌────────▼─────┐
           │                    │httpx module? │
           │                    └───┬────┬────┘
           │                        │ No │ Yes
           │                   ┌────▼┐   │
           │                   │Rule │   │
           │                   │Base │   │
           │                   └─────┘   │
           │                          ┌──▼──────────┐
           │                          │Ollama       │
           │                          │available?   │
           │                          └──┬───┬─────┘
           │                             │No │ Yes
           │                        ┌────▼┐  │
           │                        │Rule │  │
           │                        │Base │  │
           │                        └─────┘  │
           │                              ┌──▼────────┐
           │                              │Call LLM   │
           │                              │API        │
           │                              └──┬───┬───┘
           │                                 │OK │Error
           │                             ┌───▼┐┌─▼───┐
           │                             │LLM ││Rule │
           │                             │    ││Base │
           │                             └────┘└─────┘
           │
           └──────────────────────┬──────────────────┘
                                  │
                      ┌───────────▼───────────┐
                      │ Return structured    │
                      │ result (same type)   │
                      └──────────────────────┘
```

## Setup Checklist

### ✅ Pre-Setup
- [ ] Have 8GB+ RAM available
- [ ] Have macOS/Linux/Windows with Ollama support
- [ ] Have ~4GB disk space for model

### ✅ Installation (15 minutes)
```bash
# 1. Download Ollama
# Go to https://ollama.ai and download installer

# 2. Install Ollama
# Run the installer and follow prompts

# 3. Pull a model
ollama pull mistral          # ~2 minutes, 4GB

# 4. Start Ollama (keep running)
ollama serve                 # In one terminal

# 5. Install Python deps (in another terminal)
cd /your/project
pip install httpx>=0.24.0
pip install -r requirements.txt

# 6. Verify it works
curl http://localhost:11434/api/tags
# Should return JSON with models list
```

### ✅ Usage (immediate)
```python
# Your existing code just works now!
from agents.red_team import RedTeamAgent

# Enable LLM (default)
agent = RedTeamAgent("name")

# Or disable if needed
agent = RedTeamAgent("name", use_llm=False)

# Use as normal
analysis = agent.analyze_state(state, graph)
print(f"Target: {analysis.target}")
print(f"Confidence: {analysis.confidence:.1%}")
```

## File Organization

```
your_project/
├── config/
│   ├── llm_config.py           ← NEW: Configuration
│   └── ...
├── llm/                         ← NEW: LLM module
│   ├── __init__.py              ← NEW: Module exports
│   ├── ollama_client.py          ← NEW: Ollama client
│   └── adapters.py              ← NEW: Agent adapters
├── agents/
│   ├── red_team.py              ← MODIFIED: Added LLM support
│   ├── blue_team.py             ← MODIFIED: Added LLM support
│   ├── judge.py                 ← MODIFIED: Added LLM support
│   ├── real_defense_engine.py   ← MODIFIED: Added LLM support
│   └── ...
├── tests/
│   ├── test_llm_integration.py  ← NEW: Tests
│   └── ...
├── LLM_INTEGRATION_GUIDE.md     ← NEW: Full guide
├── LLM_INTEGRATION_COMPLETE.md  ← NEW: This file
├── QUICKSTART_LLM.sh            ← NEW: Quick start
├── requirements.txt              ← MODIFIED: Added deps
└── main.py
```

## Common Commands

### Start Ollama
```bash
ollama serve
# Or on specific port:
OLLAMA_PORT=11435 ollama serve
```

### Test LLM Connection
```bash
# Check health
curl http://localhost:11434/api/tags

# Should return JSON like:
# {"models":[{"name":"mistral:latest","size":4294967296}]}
```

### Run Your Simulation
```bash
python main.py
# Agents will automatically use LLM if available
```

### Run Tests
```bash
pytest tests/test_llm_integration.py -v
```

### Disable LLM Temporarily
```python
# In your code
agent = RedTeamAgent("name", use_llm=False)

# Or via env var
export OLLAMA_ENABLE_FALLBACK=false
```

## Agent Capabilities

### Red Team (Attack Analysis)
| Input | LLM Output | Rule-Based Output |
|-------|-----------|------------------|
| System state | Intelligent target selection based on criticality & accessibility | Heuristic-based target scoring |
| Vulnerability list | Strategic exploit chain considering propagation | Top 2 vulnerabilities by CVSS |
| Asset graph | Stealth level optimized for success history | Fixed stealth level |
| | **Result**: Better attack strategies | **Result**: Reliable baseline |

### Blue Team (Threat Detection)
| Input | LLM Output | Rule-Based Output |
|-------|-----------|------------------|
| Raw logs | Contextual threat correlation across assets | Pattern-matched signature hits |
| System state | Intelligent severity assessment | Predefined severity per threat type |
| Asset status | Contextual confidence scoring | Confidence = pattern density |
| | **Result**: Better threat correlation | **Result**: Fast, deterministic |

### Judge (Assessment)
| Input | LLM Output | Rule-Based Output |
|-------|-----------|------------------|
| Metrics dict | Strategic recommendations | Predefined recommendation rules |
| System state | Insightful weakness analysis | Statistical weakness detection |
| Attack result | Contextual security summary | Templated summary text |
| | **Result**: Better guidance | **Result**: Consistent metrics |

### Defense Engine (Log Analysis)
| Input | LLM Output | Rule-Based Output |
|-------|-----------|------------------|
| Raw logs | Attack type classification | Regex signature matching |
| HTTP requests | Source IP extraction | IP regex extraction |
| App errors | Confidence & severity scoring | Predefined scores per type |
| | **Result**: Contextual analysis | **Result**: Fast baseline |

## Performance Expectations

### Speed (per analysis)
- **neural-chat**: 0.5-1 second (fastest)
- **mistral**: 1-2 seconds (recommended)
- **llama2**: 2-4 seconds (highest quality)
- **Rule-based**: <100ms (always fast)

### Quality
- **LLM**: Better correlation, context awareness
- **Rule-based**: Deterministic, proven baseline

### Resource Usage
- **Ollama**: ~2-4GB RAM per model
- **LLM client**: ~50MB overhead
- **Rule-based**: Negligible

## Monitoring & Debugging

### Enable Debug Logging
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# You'll see:
# [Red Team] Using LLM-backed analysis
# [Blue Team] Using LLM-backed analysis
# Ollama health check: True
# LLM analysis failed, falling back to rule-based: timeout
```

### Check Ollama Status
```bash
# In Python:
from llm.ollama_client import get_ollama_client
import asyncio

client = get_ollama_client()
health = asyncio.run(client.health_check(force=True))
print(f"Ollama is {'✓ healthy' if health else '✗ unavailable'}")
```

### Test Agent Configuration
```python
from config.llm_config import get_config
from llm.ollama_client import get_ollama_client

config = get_config()
print(f"Host: {config.base_url}")
print(f"Model: {config.model}")
print(f"Timeout: {config.timeout}s")

client = get_ollama_client()
is_healthy = asyncio.run(client.health_check())
print(f"Health: {'✓' if is_healthy else '✗'}")
```

## Troubleshooting Flow

```
Issue: "Ollama service not available"
├─ Check: Is Ollama running?
│  ├─ No  → ollama serve
│  └─ Yes → Check port
├─ Check: Is port 11434 in use?
│  ├─ Yes → OLLAMA_PORT=11435 ollama serve
│  └─ No  → Check firewall
└─ Check: curl http://localhost:11434/api/tags
   ├─ Works → Ollama is OK
   └─ Fails → Restart Ollama

Issue: "httpx not installed"
└─ pip install httpx>=0.24.0

Issue: "Slow LLM responses"
├─ Use faster model: ollama pull neural-chat
├─ Or disable LLM: use_llm=False
└─ Or increase timeout: OLLAMA_TIMEOUT=60

Issue: "Out of memory"
├─ Use smaller model
├─ Close other apps
├─ Or disable LLM: use_llm=False
└─ Or run Ollama on GPU machine
```

## Environment Variables Reference

```bash
# Connection settings
OLLAMA_HOST=localhost               # Ollama server host
OLLAMA_PORT=11434                   # Ollama server port
OLLAMA_MODEL=mistral                # Model to use

# Timeout & Retry settings
OLLAMA_TIMEOUT=30                   # Request timeout (seconds)
OLLAMA_MAX_RETRIES=3                # Number of retries
OLLAMA_RETRY_DELAY=1                # Delay between retries (seconds)

# Feature control
OLLAMA_ENABLE_FALLBACK=true         # Allow fallback to rule-based

# Example usage
export OLLAMA_HOST=192.168.1.100
export OLLAMA_MODEL=llama2
python main.py
```

## Success Indicators

✅ **LLM Working:**
- Logs show: `[Agent] Using LLM-backed analysis`
- Analysis includes detailed reasoning from LLM
- curl to `http://localhost:11434/api/tags` works
- No timeout or connection errors

✅ **Fallback Working:**
- Agent still produces output even if LLM fails
- Analysis includes rule-based reasoning
- No exceptions thrown
- System continues normally

✅ **System Healthy:**
- All agents produce analysis
- Metrics are calculated
- Judge provides recommendations
- Defense engine detects threats

## Next: Optimization

Once basics work, consider:

1. **Prompt Tuning** - Refine prompts in `llm/adapters.py`
2. **Model Selection** - Test different models for your workload
3. **Caching** - Cache LLM responses for identical prompts
4. **Parallel Processing** - Run multiple agent analyses concurrently
5. **Monitoring** - Track LLM metrics and fallback rates

---

**Start here**: https://ollama.ai  
**Run tests**: `pytest tests/test_llm_integration.py -v`  
**Check docs**: See `LLM_INTEGRATION_GUIDE.md` for details

🚀 **You're ready to go!**



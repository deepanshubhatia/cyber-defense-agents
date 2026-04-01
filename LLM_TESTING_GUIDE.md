# Testing the LLM-Integrated Cyber Defense Agents
## Complete Testing Guide

---

## Quick Start (TL;DR)

**Terminal 1** - Start Ollama LLM (if not already running):
```bash
ollama serve
# Keep this running in background
```

**Terminal 2** - Start the FastAPI server:
```bash
python api_server.py
# Server runs on http://localhost:8000
```

**Terminal 3** - Visit in browser:
```
http://localhost:8000/api/dashboard
```

**That's it!** You should see the dashboard with LLM-powered analysis.

---

## Detailed Setup

### Prerequisites

1. **Ollama Running**
   ```bash
   ollama serve
   ```
   This must be running before starting the API server. It provides the LLM backend.

2. **Python Dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   Already installed, but verify if you have issues.

3. **Environment** (Optional, for custom LLM settings)
   ```bash
   # Set custom Ollama port (default: 11434)
   export OLLAMA_PORT=11434
   
   # Set Ollama host (default: localhost)
   export OLLAMA_HOST=localhost
   ```

### Step 1: Start Ollama (Terminal 1)

```bash
ollama serve
```

**Expected output**:
```
time=2026-03-31T21:00:00.000Z level=INFO msg="Listening on 127.0.0.1:11434"
```

**What it does**: Provides the LLM backend for Red Team, Blue Team, and Judge agents

**Models available**:
- `mistral` (recommended, 4GB, balanced)
- `neural-chat` (faster, 4GB)
- `llama2` (most capable, 7-13GB)

**Check if model is available**:
```bash
ollama list
```

**Download a model** (if needed):
```bash
ollama pull mistral
# or
ollama pull neural-chat
```

### Step 2: Start FastAPI Server (Terminal 2)

```bash
cd /Users/deepanshubhatia/PycharmProjects/cyber-defesnse-agents
python api_server.py
```

**Expected output**:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete
```

**What it does**:
- Starts FastAPI server on port 8000
- Initializes agents with LLM support
- Exposes REST API and WebSocket endpoints
- Serves dashboard HTML

**Verify server is running**:
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy"}
```

### Step 3: Open Dashboard (Browser or Terminal 3)

**Option A: Open in Browser**
```
http://localhost:8000/api/dashboard
```

**Option B: From Command Line**
```bash
open http://localhost:8000/api/dashboard  # macOS
xdg-open http://localhost:8000/api/dashboard  # Linux
start http://localhost:8000/api/dashboard  # Windows
```

---

## Testing LLM Integration

### Test 1: Verify LLM is Working

**Check Ollama Health**:
```bash
curl http://localhost:11434/api/tags
```

**Expected response**:
```json
{
  "models": [
    {
      "name": "mistral:latest",
      "modified_at": "2026-03-31T20:00:00.000Z",
      "size": 4000000000,
      "digest": "..."
    }
  ]
}
```

**Check Red Team LLM**:
```bash
curl -X POST http://localhost:8000/api/test/red-team
```

**Check Blue Team LLM**:
```bash
curl -X POST http://localhost:8000/api/test/blue-team
```

**Check Judge LLM**:
```bash
curl -X POST http://localhost:8000/api/test/judge
```

### Test 2: Run Dashboard Simulation with LLM

1. **Open dashboard**: `http://localhost:8000/api/dashboard`
2. **Click "Start Simulation"** button
3. **Watch console output** for LLM analysis:

**You should see**:
- `[Red Team] Using LLM-backed analysis` - Red Team using LLM
- `[Blue Team] Using LLM-backed analysis` - Blue Team using LLM
- `[Judge] Evaluating with LLM-backed analysis` - Judge using LLM

**If you see**:
- `LLM analysis failed, falling back to rule-based` - LLM not available, using fallback

### Test 3: Monitor Real-Time LLM Calls

**Enable Debug Logging**:

Create `test_llm_debug.py`:
```python
import logging
logging.basicConfig(level=logging.DEBUG)

from agents.red_team import RedTeamAgent
from agents.blue_team import BlueTeamAgent
from agents.judge import JudgeAgent
from environment.simulator import CyberEnvironment

# Initialize with debug logging
env = CyberEnvironment()
env.initialize()

red_team = RedTeamAgent("RedTeam_1", use_llm=True)
blue_team = BlueTeamAgent("BlueTeam_1", use_llm=True)
judge = JudgeAgent("Judge_1", use_llm=True)

print("✅ Agents initialized with LLM support")
print("\nLLM Debug Info:")
print(f"Red Team LLM: {red_team.use_llm}")
print(f"Blue Team LLM: {blue_team.use_llm}")
print(f"Judge LLM: {judge.use_llm}")
```

**Run it**:
```bash
python test_llm_debug.py 2>&1 | grep -E "(LLM|ollama|using)"
```

---

## Testing Different Scenarios

### Scenario 1: LLM-Backed Analysis (Default)

**What happens**:
1. Red Team uses LLM to analyze vulnerabilities
2. Blue Team uses LLM to detect threats
3. Judge uses LLM to evaluate effectiveness

**Expected console output**:
```
[Red Team] Using LLM-backed analysis
[Red Team] Target: web_server
[Red Team] Exploit chain: [...CVE details...]
[Red Team] Confidence: 0.85

[Blue Team] Using LLM-backed analysis
[Blue Team] Detected: SQL Injection attempt
[Blue Team] Confidence: 0.92

[Judge] Attack score: 75/100
[Judge] Defense score: 65/100
```

### Scenario 2: Fallback to Rule-Based (if LLM unavailable)

**What happens**:
1. If Ollama is down, system falls back gracefully
2. Uses rule-based analysis instead
3. No loss of functionality

**To test**:
```bash
# Stop Ollama
# Then start simulation - should fall back automatically
```

**Expected console output**:
```
LLM analysis failed, falling back to rule-based: Connection error
[Red Team] Using rule-based analysis (LLM fallback)
[Blue Team] Using rule-based analysis (LLM fallback)
```

### Scenario 3: Performance Comparison

Create `test_llm_performance.py`:
```python
import time
from environment.simulator import CyberEnvironment
from agents.red_team import RedTeamAgent
from graph.attack_graph import AttackGraph

env = CyberEnvironment()
env.initialize()
state = env.get_current_state()

red_team = RedTeamAgent("RedTeam_Test", use_llm=True)
attack_graph = AttackGraph()
attack_graph.build_from_state(state)

# Test LLM-backed analysis
print("🚀 Starting LLM-backed analysis...")
start = time.time()
result = red_team.analyze_state(state, attack_graph)
llm_time = time.time() - start

print(f"⏱️  LLM Analysis Time: {llm_time:.2f} seconds")
print(f"📊 Confidence: {result.confidence:.2f}")
print(f"🎯 Target: {result.target}")
print(f"🔗 Exploit Chain: {result.exploit_chain}")
```

**Run it**:
```bash
python test_llm_performance.py
```

---

## Troubleshooting

### Issue 1: "404 File not found" on `/api/simulation/stream`

**Problem**: You're running Python HTTP server instead of FastAPI

**Solution**:
```bash
# WRONG ❌
python -m http.server 8080

# RIGHT ✅
python api_server.py
```

### Issue 2: "Connection refused" on Ollama port 11434

**Problem**: Ollama not running

**Solution**:
```bash
# Terminal 1
ollama serve

# Then keep it running and start API server in Terminal 2
```

**Check if Ollama is running**:
```bash
curl http://localhost:11434/api/tags
```

### Issue 3: LLM responses are slow (5+ seconds)

**Problem**: Using large model or GPU unavailable

**Solutions**:
```bash
# Use faster model
ollama pull neural-chat
# Then in config: model = "neural-chat"

# Or check Ollama is using GPU
ollama list

# Or increase timeout
export OLLAMA_TIMEOUT=30
```

### Issue 4: "LLM analysis failed" messages

**Problem**: LLM responses timing out or failing

**Solution**:
```bash
# Check Ollama is responsive
ollama list

# Check logs
tail -f /var/log/ollama.log  # macOS/Linux

# Restart Ollama
pkill ollama
ollama serve

# Verify with curl
curl -X POST http://localhost:11434/api/generate \
  -d '{"model": "mistral", "prompt": "Hello", "stream": false}'
```

### Issue 5: High memory usage

**Problem**: Large LLM model using too much RAM

**Solution**:
```bash
# Use smaller model
ollama pull neural-chat

# Or limit memory
export OLLAMA_MEMORY=4000  # MB

# Check current usage
ollama list
```

---

## API Endpoints for Testing

### Health Check
```bash
curl http://localhost:8000/health
```

### Start Simulation
```bash
curl -X POST http://localhost:8000/api/start \
  -H "Content-Type: application/json" \
  -d '{"max_iterations": 10}'
```

### Stop Simulation
```bash
curl -X POST http://localhost:8000/api/stop
```

### Get Dashboard
```bash
curl http://localhost:8000/api/dashboard
```

### Test Red Team LLM
```bash
curl -X POST http://localhost:8000/api/test/red-team \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Test Blue Team LLM
```bash
curl -X POST http://localhost:8000/api/test/blue-team \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Test Judge LLM
```bash
curl -X POST http://localhost:8000/api/test/judge \
  -H "Content-Type: application/json" \
  -d '{}'
```

---

## Dashboard Features with LLM

### Red Team Panel
- Shows vulnerabilities analyzed by LLM
- Confidence scores from LLM reasoning
- Exploit chains selected by LLM
- Expected impact assessed by LLM

### Blue Team Panel
- Threats detected by LLM analysis
- Confidence in detection from LLM
- Severity assessed by LLM
- Defense recommendations from LLM

### Judge Panel
- Attack effectiveness scored by LLM
- Defense effectiveness scored by LLM
- Risk assessment from LLM reasoning
- Recommendations from LLM

### Console Output
- Color-coded LLM messages
- Real-time LLM reasoning capture
- Fallback notifications if LLM unavailable

---

## Testing Best Practices

### ✅ DO:
- Start Ollama first, API server second
- Use the dashboard (cleaner interface)
- Watch console logs for LLM debug info
- Test with `neural-chat` for speed
- Enable debug logging for detailed analysis

### ❌ DON'T:
- Use Python HTTP server (won't work)
- Forget to start Ollama
- Run multiple simulations simultaneously (slow)
- Expect instant responses (LLM takes 1-4 seconds per query)
- Use `llama2` model on machines with <8GB RAM

---

## Performance Expectations

| Metric | Value |
|--------|-------|
| LLM Response Time | 0.5-4 seconds |
| Red Team Analysis | 1-3 seconds |
| Blue Team Analysis | 1-2 seconds |
| Judge Evaluation | 1-2 seconds |
| Full Iteration | 4-10 seconds |
| Fallback (rule-based) | <0.5 seconds |

---

## Success Checklist

- [ ] Ollama running (Terminal 1)
- [ ] API server running (Terminal 2)
- [ ] Dashboard loads (http://localhost:8000/api/dashboard)
- [ ] Simulation starts successfully
- [ ] Console shows LLM analysis messages
- [ ] Red Team finds vulnerabilities
- [ ] Blue Team detects threats
- [ ] Judge evaluates effectiveness
- [ ] Analysis section shows after completion
- [ ] No 404 errors in console

If all checks pass ✅ **LLM integration is working!**

---

## Next Steps

1. **Run a full simulation** with LLM enabled
2. **Monitor console output** for LLM messages
3. **Check performance** and adjust model if needed
4. **Review analysis** for quality of reasoning
5. **Test fallback** by stopping Ollama mid-simulation

---

## Additional Resources

- **Ollama Docs**: https://ollama.ai
- **FastAPI Docs**: http://localhost:8000/docs (when server running)
- **Project LLM Guide**: LLM_INTEGRATION_GUIDE.md
- **API Documentation**: api/routes.py

---

**Questions?** Check the logs:
```bash
# Terminal with API server
# Should show: [Red Team] Using LLM-backed analysis
# Should show: [Blue Team] Using LLM-backed analysis
```



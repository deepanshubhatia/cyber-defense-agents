# Quick Reference: Testing LLM-Integrated App

## TL;DR - 3 Terminal Setup

**Terminal 1** (Ollama LLM):
```bash
ollama serve
```

**Terminal 2** (FastAPI Server):
```bash
cd /Users/deepanshubhatia/PycharmProjects/cyber-defesnse-agents
python api_server.py
```

**Terminal 3** (Open Dashboard):
```bash
# Then open in browser:
http://localhost:8000/api/dashboard
```

---

## Quick Test Commands

### Check Ollama is Running
```bash
curl http://localhost:11434/api/tags
```

### Check API Server
```bash
curl http://localhost:8000/health
```

### Test Red Team LLM
```bash
curl -X POST http://localhost:8000/api/test/red-team
```

### Test Blue Team LLM
```bash
curl -X POST http://localhost:8000/api/test/blue-team
```

### Test Judge LLM
```bash
curl -X POST http://localhost:8000/api/test/judge
```

---

## Dashboard Usage

1. **Open**: `http://localhost:8000/api/dashboard`
2. **Click**: "Start Simulation" button
3. **Watch**: Real-time LLM analysis in console
4. **See**: Red Team vulnerabilities, Blue Team defenses, Judge evaluation
5. **View**: Final analysis with recommendations

---

## Troubleshooting

### 404 on /api/simulation/stream
- ✅ **Solution**: You're using correct FastAPI server
- ❌ **Wrong**: Using Python HTTP server (`python -m http.server`)

### Ollama not found
- ✅ **Solution**: Start Ollama first (`ollama serve`)
- ❌ **Wrong**: Trying to run without Ollama

### Slow responses (5+ seconds)
- ✅ **Solution**: Using large model or CPU only
- **Try**: `export OLLAMA_TIMEOUT=30` before starting

### No LLM messages in console
- ✅ **Check**: Ollama is running
- ✅ **Check**: Model is downloaded (`ollama list`)
- ✅ **Check**: Terminal logs show: `[Red Team] Using LLM-backed analysis`

---

## Expected Console Output

When LLM is working, you should see:
```
[Red Team] Using LLM-backed analysis
[Blue Team] Using LLM-backed analysis
[Judge] Evaluating with LLM-backed analysis
```

If LLM fails, you'll see:
```
LLM analysis failed, falling back to rule-based
[Red Team] Using rule-based analysis (LLM fallback)
```

---

## File Locations

| Item | Location |
|------|----------|
| API Server | `api_server.py` |
| Routes | `api/routes.py` |
| Test Endpoints | `api/routes.py` (lines 650+) |
| Dashboard | `web_dashboard/templates/dashboard.html` |
| LLM Client | `llm/ollama_client.py` |
| LLM Adapters | `llm/adapters.py` |

---

## Test Endpoints Reference

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Check API health |
| `/api/dashboard` | GET | Load dashboard |
| `/api/start` | POST | Start simulation |
| `/api/stop` | POST | Stop simulation |
| `/api/run-iteration` | POST | Run single iteration |
| `/api/test/red-team` | POST | Test Red Team LLM |
| `/api/test/blue-team` | POST | Test Blue Team LLM |
| `/api/test/judge` | POST | Test Judge LLM |

---

## Full Setup with Verification

```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Run tests (while Ollama is running)
python test_llm_setup.py

# This will tell you:
# ✅ Ollama status
# ✅ API server status
# ✅ Dashboard accessibility
# ✅ Simulation startup
# ✅ LLM agent integration
```

---

## Performance Tips

- **Fast model** (neural-chat): 0.5-2s per analysis
- **Balanced model** (mistral): 1-4s per analysis  
- **Best model** (llama2): 2-5s per analysis

---

**Need more help?** See: `LLM_TESTING_GUIDE.md`



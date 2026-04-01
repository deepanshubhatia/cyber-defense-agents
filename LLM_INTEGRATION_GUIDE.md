"""
LLM-Backed Cyber Defense Agents Integration Guide

This document explains how the agents use LLM (via Ollama) for intelligent analysis
instead of purely rule-based detection.
"""

# ============================================================================
# OVERVIEW
# ============================================================================

The system integrates Ollama LLM for intelligent threat analysis across multiple agents:

1. **Red Team Agent** - Uses LLM to analyze attack opportunities and generate strategies
2. **Blue Team Agent** - Uses LLM for threat detection and correlation analysis
3. **Judge Agent** - Uses LLM to generate strategic recommendations and security assessments
4. **RealDefenseEngine** - Uses LLM to contextualize and interpret raw log files


# ============================================================================
# SETUP
# ============================================================================

## 1. Install Ollama

Download and install Ollama from: https://ollama.ai

## 2. Pull a Model

Run one of these commands based on your preference:

```bash
# Recommended: Fast and capable
ollama pull mistral

# Alternative: Smaller and faster (for slower machines)
ollama pull neural-chat

# Alternative: Very capable but slower
ollama pull llama2
```

## 3. Start Ollama Service

```bash
ollama serve
```

Ollama will start on `http://localhost:11434` by default.

## 4. Install Python Dependencies

```bash
pip install httpx tenacity
```

These are already in requirements.txt, but you can install separately if needed.


# ============================================================================
# CONFIGURATION
# ============================================================================

The LLM integration can be configured via environment variables:

```bash
# Ollama connection settings
export OLLAMA_HOST=localhost              # Default: localhost
export OLLAMA_PORT=11434                  # Default: 11434
export OLLAMA_MODEL=mistral               # Default: mistral
export OLLAMA_TIMEOUT=30                  # Default: 30 seconds

# Retry settings
export OLLAMA_MAX_RETRIES=3               # Default: 3
export OLLAMA_RETRY_DELAY=1               # Default: 1 second

# Feature toggle
export OLLAMA_ENABLE_FALLBACK=true        # Default: true (allows fallback to rule-based)
```

Or programmatically in Python:

```python
from config.llm_config import OllamaConfig, set_config

config = OllamaConfig(
    host="localhost",
    port=11434,
    model="mistral",
    timeout=30,
    enable_fallback=True
)
set_config(config)
```


# ============================================================================
# AGENT USAGE
# ============================================================================

## Red Team Agent

```python
from agents.red_team import RedTeamAgent
from environment.simulator import CyberEnvironment
from graph.attack_graph import AttackGraph

# Initialize with LLM support (enabled by default)
red_team = RedTeamAgent("RedTeam_1", use_llm=True)

# The analyze_state method will automatically use LLM
# If Ollama is unavailable, it falls back to rule-based analysis
analysis = red_team.analyze_state(state, attack_graph)

print(f"Target: {analysis.target}")
print(f"Reasoning: {analysis.reasoning}")
print(f"Confidence: {analysis.confidence:.1%}")
```

## Blue Team Agent

```python
from agents.blue_team import BlueTeamAgent

# Initialize with LLM support (enabled by default)
blue_team = BlueTeamAgent("BlueTeam_1", use_llm=True)

# Analyze logs for threats
threats = blue_team.analyze_logs(state)

for threat in threats:
    print(f"Type: {threat.threat_type}")
    print(f"Confidence: {threat.confidence:.1%}")
    print(f"Indicators: {threat.indicators}")
```

## Judge Agent

```python
from agents.judge import JudgeAgent

# Initialize with LLM support (enabled by default)
judge = JudgeAgent("Judge_1", use_llm=True)

# Evaluate iteration
evaluation = judge.evaluate_iteration(
    state, 
    attack_graph, 
    attack_success=True,
    defense_applied=True,
    iteration=10
)

print(f"Recommendations: {evaluation.recommendations}")
print(f"Weaknesses: {evaluation.weaknesses}")
print(f"Summary: {evaluation.summary}")
```

## RealDefenseEngine

```python
from agents.real_defense_engine import RealDefenseEngine

# Initialize with LLM support (enabled by default)
engine = RealDefenseEngine("vulnerable_app.log", use_llm=True)

# Analyze logs for threats
threats = engine.analyze_logs()

for threat in threats:
    print(f"Type: {threat['type']}")
    print(f"Confidence: {threat['confidence']:.1%}")
    print(f"LLM Analysis: {threat.get('llm_analysis', False)}")
```


# ============================================================================
# DISABLING LLM
# ============================================================================

If you want to use the system without LLM (rule-based only):

```python
# Disable when initializing agent
red_team = RedTeamAgent("RedTeam_1", use_llm=False)
blue_team = BlueTeamAgent("BlueTeam_1", use_llm=False)
judge = JudgeAgent("Judge_1", use_llm=False)
engine = RealDefenseEngine("app.log", use_llm=False)
```

Or disable via environment variable:

```bash
export OLLAMA_ENABLE_FALLBACK=false
```

The agents will gracefully fall back to their rule-based analysis if:
- LLM is disabled via `use_llm=False` parameter
- httpx library is not installed
- Ollama service is unavailable
- LLM request times out or fails


# ============================================================================
# UNDERSTANDING THE ANALYSIS FLOW
# ============================================================================

### Red Team - Attack Strategy Analysis

1. LLM Analyzes:
   - Current system state and asset criticality
   - Available entry points
   - Known vulnerabilities and their CVSS scores
   - High-value targets

2. LLM Generates:
   - Optimal attack target selection with reasoning
   - Exploit chain recommendations
   - Stealth level assessment
   - Expected impact estimation
   - Confidence score

3. Output Structure:
   ```python
   RedTeamAnalysis(
       reasoning="Strategic reasoning for target selection",
       target="asset_id",
       exploit_chain=["CVE-XXXX-XXXXX", "CVE-YYYY-YYYYY"],
       expected_impact="Description of impact",
       stealth_level=6,  # 1-10
       confidence=0.85   # 0.0-1.0
   )
   ```

### Blue Team - Threat Detection & Correlation

1. LLM Analyzes:
   - Recent system logs
   - Asset status and security state
   - Detected attack patterns
   - Log severity levels

2. LLM Generates:
   - Threat classifications (SQL Injection, XSS, etc.)
   - Confidence scores for each threat
   - Affected assets identification
   - Key indicators of compromise
   - Severity assessment

3. Output Structure:
   ```python
   ThreatDetection(
       threat_type="SQL_INJECTION",
       confidence=0.92,
       affected_assets=["web_server_1"],
       indicators=["SQL syntax in URL", "Database error logs"],
       severity=AttackSeverity.CRITICAL
   )
   ```

### Judge - Security Assessment & Recommendations

1. LLM Analyzes:
   - Attack and defense scores
   - Detection rates and response times
   - Residual risk levels
   - Vulnerability status
   - Overall security posture

2. LLM Generates:
   - Strategic defense recommendations
   - Key weaknesses identification
   - Overall security assessment summary

3. Output Structure:
   ```python
   JudgeEvaluation(
       metrics=EvaluationMetrics(...),
       recommendations=[
           "Implement parameterized SQL queries",
           "Deploy WAF rules for XSS protection",
           "Establish incident response procedures"
       ],
       weaknesses=[
           "Unpatched critical vulnerabilities",
           "Slow threat detection response time"
       ],
       summary="Overall security assessment..."
   )
   ```

### RealDefenseEngine - Log Analysis & Threat Interpretation

1. LLM Analyzes:
   - Raw application log entries
   - Attack patterns in HTTP requests/responses
   - SQL errors and database logs
   - Authentication failures

2. LLM Generates:
   - Attack type classification
   - Source IP identification
   - Confidence scores
   - Severity assessment
   - Key indicators

3. Output Structure:
   ```python
   {
       "type": "SQL_INJECTION",
       "source": "192.168.1.100",
       "confidence": 0.95,
       "severity": "Critical",
       "indicators": ["UNION SELECT in payload", "Database error response"],
       "raw_log": "Full log line that triggered detection",
       "llm_analysis": True
   }
   ```


# ============================================================================
# MONITORING & LOGGING
# ============================================================================

The system logs all LLM-related operations. Enable debug logging to see details:

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('llm')

# Now you'll see messages like:
# [Red Team] Using LLM-backed analysis
# [Blue Team] Using LLM-backed analysis
# [Defense Engine] Using LLM-backed analysis
# Ollama health check: True
# LLM analysis failed, falling back to rule-based: <error>
```


# ============================================================================
# PERFORMANCE CONSIDERATIONS
# ============================================================================

### Model Selection Impact

**mistral** (Recommended)
- Speed: ~1-2 seconds per request
- Quality: Very good
- Size: 4GB
- Use: General purpose analysis

**neural-chat**
- Speed: ~0.5-1 second per request
- Quality: Good
- Size: 4GB
- Use: Fast inference when latency critical

**llama2**
- Speed: ~2-4 seconds per request
- Quality: Excellent
- Size: 7-13GB
- Use: When highest quality needed

### Optimization Tips

1. **Batch Requests**: Multiple analyses can run concurrently
2. **Cache Responses**: Same prompt = same response (implement optional Redis caching)
3. **Timeout Settings**: Adjust OLLAMA_TIMEOUT based on your model and hardware
4. **Retry Strategy**: Use OLLAMA_MAX_RETRIES for unreliable connections


# ============================================================================
# TROUBLESHOOTING
# ============================================================================

### "httpx not installed" or "HAS_LLM = False"

Solution: Install httpx
```bash
pip install httpx>=0.24.0
```

### "Ollama service not available"

Solution: Start Ollama
```bash
ollama serve
```

Check it's running:
```bash
curl http://localhost:11434/api/tags
```

### LLM Response Parsing Error

The system logs this and falls back to rule-based analysis. Check:
1. Model response format is valid JSON
2. Ollama model is correctly loaded
3. Prompt wasn't cut off due to size limits

### Slow LLM Requests

1. Use a faster model (neural-chat instead of mistral)
2. Reduce prompt size
3. Increase OLLAMA_TIMEOUT if network is slow
4. Run Ollama on GPU-enabled machine

### Memory Issues

If Ollama crashes with OOM:
1. Use smaller model (neural-chat or smaller-sized version)
2. Ensure system has sufficient RAM (recommend 8GB+)
3. Close other applications


# ============================================================================
# ADVANCED USAGE
# ============================================================================

### Custom Ollama Client Configuration

```python
from llm.ollama_client import OllamaClient
from config.llm_config import OllamaConfig

custom_config = OllamaConfig(
    host="192.168.1.100",  # Remote Ollama server
    port=11434,
    model="llama2",
    timeout=60,
    max_retries=5
)

client = OllamaClient(custom_config)
is_healthy = client.health_check()
```

### Direct LLM Adapter Usage

```python
from llm.adapters import RedTeamAnalysisAdapter
from llm.ollama_client import get_ollama_client

client = get_ollama_client()
adapter = RedTeamAnalysisAdapter(client)

# Async usage
import asyncio
result = asyncio.run(adapter.analyze(state, attack_graph))
```

### Health Check and Monitoring

```python
from llm.ollama_client import get_ollama_client

client = get_ollama_client()

# Check health
is_healthy = await client.health_check(force=True)

# Set callback for health changes
def on_health_change(is_healthy):
    print(f"Ollama health: {is_healthy}")

client.set_health_check_callback(on_health_change)
```


# ============================================================================
# ARCHITECTURE
# ============================================================================

```
┌─────────────────────────────────────────────────────────────┐
│                      Agent Layer                            │
│  ┌─────────────┬──────────────┬────────┬──────────────────┐ │
│  │  RedTeam    │  BlueTeam    │ Judge  │ RealDefenseEngine│ │
│  └──────┬──────┴──────┬───────┴───┬────┴────────┬─────────┘ │
│         │             │           │             │            │
└─────────┼─────────────┼───────────┼─────────────┼────────────┘
          │             │           │             │
          v             v           v             v
┌─────────────────────────────────────────────────────────────┐
│                    Adapter Layer                            │
│  ┌─────────────┬──────────────┬────────┬──────────────────┐ │
│  │ RedTeam     │ BlueTeam     │ Judge  │ DefenseEngine    │ │
│  │ Adapter     │ Adapter      │Adapter │ Adapter          │ │
│  └──────┬──────┴──────┬───────┴───┬────┴────────┬─────────┘ │
│         │ (Converts state to prompts and responses to types) │
└─────────┼─────────────┼───────────┼─────────────┼────────────┘
          │             │           │             │
          v             v           v             v
┌─────────────────────────────────────────────────────────────┐
│                 OllamaClient Layer                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  - Health checks                                     │  │
│  │  - Async HTTP requests to Ollama                    │  │
│  │  - Retry logic and timeout handling                 │  │
│  │  - JSON response parsing                            │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
          │
          v
┌─────────────────────────────────────────────────────────────┐
│              Ollama Service (External)                      │
│  http://localhost:11434                                    │
│  - Runs LLM model                                          │
│  - Processes prompts                                       │
│  - Returns JSON responses                                  │
└─────────────────────────────────────────────────────────────┘
```

### Fallback Flow

When LLM analysis fails or is unavailable:

```
Agent.analyze_state()
    ├─ Try: LLM-backed analysis
    │   ├─ Check HAS_LLM and use_llm flags
    │   ├─ Create event loop
    │   ├─ Call async adapter method
    │   └─ Parse LLM response
    │
    └─ Fallback (on exception or None result):
        └─ Rule-based analysis
            └─ Return typed result
```


# ============================================================================
# FUTURE ENHANCEMENTS
# ============================================================================

Potential improvements for the LLM integration:

1. **Response Caching**: Cache LLM responses for identical prompts within a session
2. **Batch Processing**: Process multiple agents in parallel async calls
3. **Fine-tuning**: Fine-tune models on cyber security datasets
4. **Specialized Models**: Use specialized models for each agent type
5. **Chain-of-Thought**: Implement chain-of-thought prompting for better reasoning
6. **Tools/Function Calling**: Give LLM access to attack graph queries and metrics
7. **Confidence Calibration**: Learn confidence thresholds from historical data
8. **Prompt Versioning**: Version control prompts for A/B testing different approaches
9. **Cost Optimization**: Use cheaper models for simple decisions, expensive for complex
10. **Real-time Feedback Loop**: Learn from judge evaluations to improve agent prompts


# ============================================================================
# TESTING
# ============================================================================

Run tests for LLM integration:

```bash
# Run all LLM tests
pytest tests/test_llm_integration.py -v

# Test specific components
pytest tests/test_llm_integration.py::test_ollama_client_health -v
pytest tests/test_llm_integration.py::test_red_team_llm_adapter -v
pytest tests/test_llm_integration.py::test_fallback_to_rule_based -v
```



Autonomous Cyber Defense Arena (Red Team vs Blue Team AI)

🧠 1. Overview

This project implements a multi-agent autonomous cybersecurity simulation system where AI agents simulate real-world attack and defense scenarios.

The system includes:

Red Team (Attack Agents)
Blue Team (Defense Agents)
Judge Agent (Evaluator)
Environment Simulator (Cyber Range)
Attack Graph Engine
Memory System

The system operates in iterative cycles where attacks and defenses evolve dynamically.

🎯 2. Core Objectives
Simulate realistic cyber attack-defense scenarios
Build a stateful, agent-driven system (not a chatbot)
Demonstrate adversarial reasoning and decision-making
Generate structured, explainable security insights
🏗️ 3. High-Level Architecture
Components
3.1 Environment Layer

Simulates a cyber infrastructure with:

Assets (servers, services)
Vulnerabilities (CVEs)
Logs
System state

Handles:

Attack execution
Defense application
State transitions
3.2 Agent Layer
🔴 Red Team Agents
Identify vulnerabilities
Plan attack chains
Execute exploits
🔵 Blue Team Agents
Analyze logs
Detect threats
Respond with mitigations
⚖️ Judge Agent
Evaluates attack and defense effectiveness
Produces risk scores and recommendations
3.3 Attack Graph Engine
Graph-based modeling using NetworkX
Nodes = assets
Edges = exploit paths
Enables attack path discovery and reasoning
3.4 Memory Layer
Short-Term Memory
Current simulation state
Active threats
Long-Term Memory
Historical attack patterns
Defense effectiveness
3.5 API Layer
FastAPI backend
REST endpoints for simulation control
WebSocket for real-time agent reasoning
🧪 4. Offline Simulation (No External APIs)

The system must work fully offline before integrating real-world data.

4.1 Synthetic Environment Input
{
  "assets": [
    {"id": "web_server", "tech": "Apache 2.4.49", "open_ports": [80, 443]},
    {"id": "db_server", "tech": "MySQL 5.7", "open_ports": [3306]}
  ],
  "vulnerabilities": [
    {
      "cve": "CVE-2021-41773",
      "component": "web_server",
      "severity": 9.8,
      "type": "Path Traversal"
    }
  ]
}
4.2 Simulation Rules
CVE severity determines exploit success probability
Defense actions reduce exploit success
Compromise propagates via attack graph
4.3 Log Simulation
[
  {"timestamp": "10:01", "event": "GET /../../etc/passwd"},
  {"timestamp": "10:02", "event": "Privilege escalation attempt"}
]
4.4 Environment API
get_current_state()
apply_attack(action)
apply_defense(action)
generate_logs()

🔁 5. Multi-Agent Execution Loop

Each simulation iteration follows:

Red Team generates attack plan
Environment executes attack
Logs are generated
Blue Team analyzes logs
Blue Team applies defense
Environment updates state
Judge evaluates outcome
Stop Conditions
System fully compromised
System secured
Maximum iterations reached

🧠 6. Agent Definitions

🔴 Red Team Agent
Goal

Maximize impact while minimizing detection.

Input
System state
Vulnerabilities
Attack graph
Output
{
  "target": "web_server",
  "exploit_chain": ["CVE-2021-41773"],
  "expected_impact": "Full system compromise"
}
Prompt
You are an expert penetration tester.

Given:
- System architecture
- Known vulnerabilities
- Current system state

Your goal:
- Maximize impact
- Minimize detection

Output:
1. Attack chain
2. Why this path is optimal
3. Expected impact

Think step-by-step like a real attacker.

🔵 Blue Team Agent
Goal

Detect and mitigate threats early.

Input
Logs
System state
Output
{
  "detected_threats": ["Path Traversal"],
  "confidence_score": 0.85,
  "mitigation_plan": ["Patch Apache", "Block suspicious requests"]
}
Prompt
You are a SOC analyst.

Given:
- System logs
- Current system state

Your goal:
- Detect attacks early
- Minimize damage

Output:
1. Detected threats
2. Confidence level
3. Immediate actions
4. Long-term fixes

Logs may be incomplete.

⚖️ Judge Agent
Goal

Evaluate system performance objectively.

Metrics
Attack success rate
Defense effectiveness
Time to detection
Residual risk
Output
{
  "attack_score": 8,
  "defense_score": 6,
  "residual_risk": "High",
  "recommendations": ["Improve detection latency"]
}
Prompt
You are a cybersecurity auditor.

Evaluate:
- Attack effectiveness
- Defense quality

Output:
- Scores (0–10)
- Weaknesses
- Recommendations

Be objective and critical.

🕸️ 7. Attack Graph Engine
Responsibilities
Build graph from vulnerabilities
Identify optimal attack paths
Update graph after defenses
Example
G.add_edge("web_server", "db_server", exploit="privilege escalation")

🧠 8. Memory Design
Short-Term
Current compromised nodes
Active threats
Long-Term
Attack history
Defense outcomes

📊 9. Evaluation Metrics
Attack success rate
Defense success rate
False positives
Time to detection
Risk reduction percentage

🖥️ 10. API Design
REST Endpoints
/start-simulation
/run-iteration
/get-state
WebSocket
/stream
Red Team reasoning
Blue Team analysis
Judge evaluation

🧱 11. Folder Structure
project/
│
├── agents/
│   ├── red_team.py
│   ├── blue_team.py
│   ├── judge.py
│
├── environment/
│   ├── simulator.py
│   ├── state.py
│
├── graph/
│   ├── attack_graph.py
│
├── memory/
│   ├── short_term.py
│   ├── long_term.py
│
├── evaluation/
│   ├── metrics.py
│
├── api/
│   ├── routes.py
│   ├── websocket.py
│
├── config/
├── tests/
├── main.py
└── dockerfile

🚀 12. Development Phases
Phase 1
Environment simulator
Attack graph
Basic agents
Phase 2
Multi-agent loop
Judge evaluation
Phase 3
Streaming + visualization
Phase 4
Real-world integration (CVE, logs)

⚠️ 13. Design Principles
Build deterministic systems first
Prioritize state over prompts
Ensure structured outputs
Focus on explainability
Avoid chatbot-style implementations


🔥 14. Differentiators
Adversarial multi-agent system
Dynamic attack-defense evolution
Graph-based reasoning
Realistic simulation environment
Decision-grade outputs
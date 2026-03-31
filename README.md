# Autonomous Cyber Defense Arena

A multi-agent simulation system for training and evaluating AI agents in cyber attack-defense scenarios.

## Overview

This system simulates realistic cyber security scenarios where AI agents learn to:
- **Red Team**: Identify vulnerabilities and plan attack chains
- **Blue Team**: Analyze logs and deploy defensive measures
- **Judge**: Evaluate attack/defense effectiveness and provide recommendations

## Features

- **Attack Graph Engine**: Graph-based modeling of exploit paths using NetworkX
- **Multi-Agent System**: Autonomous Red Team vs Blue Team agents
- **Memory System**: Short-term and long-term learning capabilities
- **Evaluation Framework**: Comprehensive metrics and performance tracking
- **API Layer**: FastAPI REST endpoints and WebSocket streaming
- **Offline Operation**: Works without external APIs or data sources

## Architecture

```
project/
├── agents/          # Red Team, Blue Team, Judge agents
├── environment/     # Cyber range simulator
├── graph/          # Attack graph engine
├── memory/         # Short-term and long-term memory
├── evaluation/     # Metrics and evaluation
├── api/            # REST API and WebSocket
├── config/         # Configuration files
├── tests/          # Test suite
└── main.py         # Main orchestration script
```

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd cyber-defense-arena

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Run a Simulation

```bash
# Run with default settings
python main.py

# Run with custom configuration
python main.py --config config/custom_env.json --iterations 50

# Interactive mode
python main.py --interactive
```

### Run API Server

```bash
python api_server.py
```

Then access:
- API documentation: http://localhost:8000/docs
- WebSocket stream: ws://localhost:8000/ws/stream

## Configuration

Create a custom environment configuration:

```json
{
  "assets": [
    {
      "id": "web_server",
      "name": "Web Server",
      "tech": "Apache 2.4.49",
      "open_ports": [80, 443],
      "criticality": 8,
      "connected_to": ["db_server"]
    }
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
```

## API Endpoints

- `POST /api/start` - Start a new simulation
- `POST /api/stop` - Stop current simulation
- `GET /api/state` - Get current system state
- `POST /api/run-iteration` - Run single iteration
- `POST /api/run-auto?count=10` - Run multiple iterations
- `GET /api/metrics` - Get current metrics
- `GET /api/attack-graph` - Get attack graph data
- `GET /api/memory` - Get memory state
- `GET /api/explanation/{red|blue|judge}` - Get agent explanations

## Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=. --cov-report=html

# Run specific test
pytest tests/test_environment.py -v
```

## Design Principles

1. **Deterministic First**: Build deterministic systems before adding randomness
2. **State Over Prompts**: Prioritize state management over prompt engineering
3. **Structured Outputs**: All agents produce structured, explainable outputs
4. **Explainability**: Every decision is traceable and explainable
5. **No Chatbots**: Focus on decision-making agents, not conversational AI

## License

MIT License - See LICENSE file for details

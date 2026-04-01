from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
import json
import os

from environment.simulator import CyberEnvironment
from environment.state import AttackAction, DefenseAction
from agents.red_team import RedTeamAgent
from agents.blue_team import BlueTeamAgent
from agents.judge import JudgeAgent
from graph.attack_graph import AttackGraph
from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory
from evaluation.metrics import MetricsCollector

# Import real attack/defense engines for the demo
from agents.real_attack_engine import RealAttackEngine
from agents.real_defense_engine import RealDefenseEngine

# Global state for the simulation
class SimulationState:
    def __init__(self):
        self.environment: Optional[CyberEnvironment] = None
        self.red_team: Optional[RedTeamAgent] = None
        self.blue_team: Optional[BlueTeamAgent] = None
        self.judge: Optional[JudgeAgent] = None
        self.attack_graph: Optional[AttackGraph] = None
        self.short_term_memory: Optional[ShortTermMemory] = None
        self.long_term_memory: Optional[LongTermMemory] = None
        self.metrics: Optional[MetricsCollector] = None
        self.is_running = False
        self.iteration = 0
        self.max_iterations = 100
        self.websocket_clients: List[WebSocket] = []
        
    def reset(self):
        self.environment = None
        self.red_team = None
        self.blue_team = None
        self.judge = None
        self.attack_graph = None
        self.short_term_memory = None
        self.long_term_memory = None
        self.metrics = None
        self.is_running = False
        self.iteration = 0
        
sim_state = SimulationState()

# Request/Response models
class SimulationConfig(BaseModel):
    max_iterations: int = 100
    config_path: Optional[str] = None
    
class AttackRequest(BaseModel):
    target: str
    exploit_chain: List[str]
    expected_impact: str
    stealth_level: int = 5
    
class DefenseRequest(BaseModel):
    target: str
    mitigation_type: str
    confidence: float
    immediate_actions: List[str]
    long_term_fixes: List[str]

class SimulationResponse(BaseModel):
    success: bool
    message: str
    state: Optional[Dict[str, Any]] = None
    
router = APIRouter()

# Setup templates
templates = Jinja2Templates(directory="web_dashboard/templates")

# Real web demo state
real_demo_state = {
    "is_running": False,
    "iteration": 0,
    "max_iterations": 10,
    "red_team": None,
    "blue_team": None,
    "judge": None,
    "queue": None
}

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Serve the web dashboard"""
    dashboard_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web_dashboard", "templates", "dashboard.html")
    with open(dashboard_path, 'r') as f:
        content = f.read()
    return HTMLResponse(content=content)

@router.post("/start")
async def start_simulation(config: SimulationConfig):
    """Start a new simulation"""
    try:
        # Initialize components
        sim_state.environment = CyberEnvironment(config.config_path)
        sim_state.environment.initialize()
        
        sim_state.red_team = RedTeamAgent("RedTeam_1")
        sim_state.blue_team = BlueTeamAgent("BlueTeam_1")
        sim_state.judge = JudgeAgent("Judge_1")
        sim_state.attack_graph = AttackGraph()
        sim_state.attack_graph.build_from_state(sim_state.environment.get_current_state())
        
        sim_state.short_term_memory = ShortTermMemory()
        sim_state.long_term_memory = LongTermMemory("./data/long_term_memory.json")
        sim_state.metrics = MetricsCollector()
        
        sim_state.max_iterations = config.max_iterations
        sim_state.iteration = 0
        sim_state.is_running = True
        
        return SimulationResponse(
            success=True,
            message="Simulation started successfully",
            state=sim_state.environment.export_state()
        )
    except Exception as e:
        return SimulationResponse(
            success=False,
            message=f"Failed to start simulation: {str(e)}"
        )

@router.post("/stop")
async def stop_simulation():
    """Stop the current simulation"""
    if not sim_state.is_running:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    sim_state.is_running = False
    
    # Save long-term memory
    if sim_state.long_term_memory:
        sim_state.long_term_memory.save_to_storage()
    
    return SimulationResponse(
        success=True,
        message="Simulation stopped"
    )

@router.get("/state")
async def get_state():
    """Get current simulation state"""
    if not sim_state.environment:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    return {
        "is_running": sim_state.is_running,
        "iteration": sim_state.iteration,
        "state": sim_state.environment.export_state(),
        "compromised_assets": sim_state.environment.state.compromised_assets,
        "patched_vulnerabilities": sum(1 for v in sim_state.environment.state.vulnerabilities if v.patched)
    }

@router.post("/run-iteration")
async def run_iteration():
    """Run a single iteration of the simulation loop"""
    if not sim_state.is_running or not sim_state.environment:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    if sim_state.iteration >= sim_state.max_iterations:
        return SimulationResponse(
            success=False,
            message="Maximum iterations reached",
            state=sim_state.environment.export_state()
        )
    
    try:
        # Update attack graph
        sim_state.attack_graph.build_from_state(sim_state.environment.get_current_state())
        sim_state.short_term_memory.update_iteration(sim_state.iteration)
        
        # === RED TEAM PHASE ===
        attack_plan = sim_state.red_team.generate_attack_plan(
            sim_state.environment.get_current_state(),
            sim_state.attack_graph
        )
        
        attack_success, attack_message = sim_state.environment.apply_attack(attack_plan)
        
        # Update short-term memory
        if attack_success:
            sim_state.short_term_memory.add_compromise(attack_plan.target)
            sim_state.short_term_memory.add_threat(
                "Attack Success",
                [attack_plan.target],
                "High",
                attack_plan.exploit_chain
            )
        
        # Record attack in metrics
        impact = 5.0 if attack_success else 0.0
        sim_state.metrics.record_attack_attempt(
            attack_plan.target,
            attack_plan.exploit_chain,
            attack_success,
            impact,
            sim_state.iteration
        )
        
        # Generate logs
        sim_state.environment.generate_logs(5)
        
        # === BLUE TEAM PHASE ===
        analysis = sim_state.blue_team.analyze_and_defend(sim_state.environment.get_current_state())
        
        defense_success = False
        defense_message = "No defense applied"
        if analysis.detected_threats:
            defense_action = analysis.mitigation_plan
            defense_success, defense_message = sim_state.environment.apply_defense(defense_action)
            
            # Update short-term memory
            for threat in analysis.detected_threats:
                threat_id = sim_state.short_term_memory.add_threat(
                    threat.threat_type,
                    threat.affected_assets,
                    threat.severity.name,
                    threat.indicators
                )
                if defense_success:
                    sim_state.short_term_memory.mark_threat_mitigated(
                        threat_id,
                        defense_action.immediate_actions
                    )
            
            # Record defense in metrics
            effectiveness = 1.0 if defense_success else 0.3
            sim_state.metrics.record_defense_attempt(
                defense_action.target,
                defense_action.mitigation_type,
                effectiveness,
                sim_state.iteration
            )
        
        # Record detection
        detected = len(analysis.detected_threats) > 0
        true_positive = detected and attack_success
        response_time = sim_state.iteration if detected else 0
        sim_state.metrics.record_detection(detected, true_positive, response_time, sim_state.iteration)
        
        # === JUDGE PHASE ===
        evaluation = sim_state.judge.evaluate_iteration(
            sim_state.environment.get_current_state(),
            sim_state.attack_graph,
            attack_success,
            defense_success,
            sim_state.iteration,
            attack_plan.stealth_level / 10.0,
            analysis.overall_confidence
        )
        
        # === UPDATE LONG-TERM MEMORY ===
        sim_state.long_term_memory.record_attack_outcome(
            attack_plan.exploit_chain,
            attack_plan.target,
            attack_success,
            detected,
            impact
        )
        
        if analysis.detected_threats:
            sim_state.long_term_memory.record_defense_outcome(
                analysis.mitigation_plan.mitigation_type,
                analysis.mitigation_plan.target,
                1.0 if defense_success else 0.3,
                1.0  # iterations
            )
        
        # Increment iteration
        sim_state.iteration += 1
        sim_state.environment.step()
        
        # Check termination
        should_terminate, reason = sim_state.environment.should_terminate(sim_state.max_iterations)
        
        if should_terminate:
            sim_state.metrics.calculate_final_metrics(
                sim_state.environment.get_current_state(),
                sim_state.iteration
            )
            sim_state.is_running = False
            
            return {
                "success": True,
                "terminated": True,
                "reason": reason,
                "iteration": sim_state.iteration,
                "attack_success": attack_success,
                "attack_message": attack_message,
                "defense_success": defense_success,
                "defense_message": defense_message,
                "evaluation": {
                    "metrics": {
                        "attack_score": evaluation.metrics.attack_score,
                        "defense_score": evaluation.metrics.defense_score,
                        "residual_risk": evaluation.metrics.residual_risk
                    },
                    "recommendations": evaluation.recommendations[:3]
                },
                "state": sim_state.environment.export_state()
            }
        
        return {
            "success": True,
            "terminated": False,
            "iteration": sim_state.iteration,
            "attack": {
                "success": attack_success,
                "target": attack_plan.target,
                "exploits": attack_plan.exploit_chain,
                "message": attack_message
            },
            "defense": {
                "success": defense_success,
                "detected_threats": len(analysis.detected_threats),
                "message": defense_message
            },
            "evaluation": {
                "attack_score": evaluation.metrics.attack_score,
                "defense_score": evaluation.metrics.defense_score,
                "residual_risk": evaluation.metrics.residual_risk
            },
            "state": sim_state.environment.export_state()
        }
        
    except Exception as e:
        return SimulationResponse(
            success=False,
            message=f"Iteration failed: {str(e)}"
        )

@router.post("/run-auto")
async def run_auto_iterations(count: int = 10):
    """Run multiple iterations automatically"""
    if not sim_state.is_running:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    results = []
    for _ in range(count):
        if not sim_state.is_running:
            break
        result = await run_iteration()
        results.append(result)
        
        if result.get("terminated", False):
            break
    
    return {
        "success": True,
        "iterations_run": len(results),
        "final_state": sim_state.environment.export_state() if sim_state.environment else None,
        "metrics": sim_state.metrics.get_metrics_summary() if sim_state.metrics else None
    }

@router.get("/metrics")
async def get_metrics():
    """Get current simulation metrics"""
    if not sim_state.metrics:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    return sim_state.metrics.get_metrics_summary()

@router.get("/attack-graph")
async def get_attack_graph():
    """Get current attack graph visualization data"""
    if not sim_state.attack_graph:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    return sim_state.attack_graph.export_graph()

@router.get("/memory")
async def get_memory():
    """Get memory state"""
    if not sim_state.short_term_memory or not sim_state.long_term_memory:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    return {
        "short_term": sim_state.short_term_memory.to_dict(),
        "long_term": sim_state.long_term_memory.to_dict()
    }

@router.get("/explanation/{agent_type}")
async def get_agent_explanation(agent_type: str):
    """Get explanation from specific agent"""
    if not sim_state.is_running:
        raise HTTPException(status_code=400, detail="No simulation is running")
    
    if agent_type == "red":
        if not sim_state.red_team or not sim_state.attack_graph:
            raise HTTPException(status_code=400, detail="Simulation not initialized")
        analysis = sim_state.red_team.analyze_state(
            sim_state.environment.get_current_state(),
            sim_state.attack_graph
        )
        return {"explanation": sim_state.red_team.get_explanation(analysis)}
    
    elif agent_type == "blue":
        if not sim_state.blue_team:
            raise HTTPException(status_code=400, detail="Simulation not initialized")
        analysis = sim_state.blue_team.analyze_and_defend(
            sim_state.environment.get_current_state()
        )
        return {"explanation": sim_state.blue_team.get_explanation(analysis)}
    
    elif agent_type == "judge":
        if not sim_state.judge or not sim_state.attack_graph:
            raise HTTPException(status_code=400, detail="Simulation not initialized")
        
        # Get last evaluation
        if sim_state.judge.evaluation_history:
            last_eval = sim_state.judge.evaluation_history[-1]
            return {"explanation": sim_state.judge.get_explanation(last_eval)}
        else:
            return {"explanation": "No evaluations yet"}
    
    else:
        raise HTTPException(status_code=400, detail="Invalid agent type. Use 'red', 'blue', or 'judge'")

# WebSocket for real-time streaming
@router.websocket("/ws/stream")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    sim_state.websocket_clients.append(websocket)
    
    try:
        while True:
            # Keep connection alive and wait for messages
            data = await websocket.receive_text()
            
            if data == "ping":
                await websocket.send_json({"type": "pong"})
            elif data == "status":
                if sim_state.environment:
                    await websocket.send_json({
                        "type": "status",
                        "data": {
                            "is_running": sim_state.is_running,
                            "iteration": sim_state.iteration,
                            "compromised": len(sim_state.environment.state.compromised_assets),
                            "secure": len([a for a in sim_state.environment.state.assets.values() 
                                         if a.status.value == "secure"])
                        }
                    })
            elif data == "state":
                if sim_state.environment:
                    await websocket.send_json({
                        "type": "state",
                        "data": sim_state.environment.export_state()
                    })
                    
    except WebSocketDisconnect:
        sim_state.websocket_clients.remove(websocket)
    except Exception as e:
        if websocket in sim_state.websocket_clients:
            sim_state.websocket_clients.remove(websocket)


# SSE Streaming endpoint for real web demo
async def run_real_simulation_generator():
    """Generator that yields SSE events for the real web simulation"""
    import time
    
    target_url = "http://localhost:5000"
    red_team = RealAttackEngine(target_url)
    blue_team = RealDefenseEngine("vulnerable_app/vulnerable_app.log")
    judge = JudgeAgent("Judge_RealWeb")
    
    max_iterations = 10
    
    for iteration in range(1, max_iterations + 1):
        # Send iteration start
        yield f"data: {json.dumps({'type': 'iteration_start', 'data': {'current': iteration, 'max': max_iterations, 'progress': (iteration / max_iterations) * 100}})}\n\n"
        await asyncio.sleep(0.1)
        
        # === RED TEAM PHASE ===
        yield f"data: {json.dumps({'type': 'red_team_attack', 'data': {'message': f'Starting vulnerability scan (iteration {iteration})', 'timestamp': time.strftime('%H:%M:%S')}})}\n\n"
        await asyncio.sleep(0.5)
        
        vuln_results = red_team.run_full_assessment()
        
        for result in vuln_results:
            if result.get("vulnerable"):
                yield f"data: {json.dumps({'type': 'vulnerability_found', 'data': {
                    'vulnerability': result['vulnerability'],
                    'location': result['location'],
                    'parameter': result.get('parameter', 'N/A'),
                    'payload': result.get('payload', 'N/A'),
                    'severity': result.get('severity', 'Low'),
                    'vulnerable': True,
                    'extracted_data': result.get('extracted_data'),
                    'timestamp': time.strftime('%H:%M:%S')
                }})}\n\n"
            else:
                yield f"data: {json.dumps({'type': 'vulnerability_found', 'data': {
                    'vulnerability': result['vulnerability'],
                    'location': result['location'],
                    'parameter': result.get('parameter', 'N/A'),
                    'vulnerable': False,
                    'timestamp': time.strftime('%H:%M:%S')
                }})}\n\n"
            await asyncio.sleep(0.2)
        
        # Wait for logs
        await asyncio.sleep(1)
        
        # === BLUE TEAM PHASE ===
        yield f"data: {json.dumps({'type': 'blue_team_detect', 'data': {'message': 'Analyzing web server logs...', 'timestamp': time.strftime('%H:%M:%S')}})}\n\n"
        await asyncio.sleep(0.5)
        
        threats = blue_team.analyze_logs()
        
        for threat in threats:
            yield f"data: {json.dumps({'type': 'threat_detected', 'data': {
                'type': threat['type'],
                'source': threat['source'],
                'severity': threat['severity'],
                'confidence': threat['confidence'],
                'pattern_matched': threat['pattern_matched'][:100],
                'raw_log': threat.get('raw_log', '')[:200],
                'timestamp': time.strftime('%H:%M:%S')
            }})}\n\n"
            await asyncio.sleep(0.2)
        
        # Generate defense plan
        defense_plan = blue_team.generate_defense_plan(threats)
        
        for defense in defense_plan:
            result = blue_team.apply_defense(defense)
            yield f"data: {json.dumps({'type': 'defense_applied', 'data': {
                'action': result['description'],
                'target': result.get('target', 'N/A'),
                'priority': result.get('priority', 'Low'),
                'manual_steps': result.get('manual_steps', []),
                'timestamp': time.strftime('%H:%M:%S')
            }})}\n\n"
            await asyncio.sleep(0.2)
        
        # === JUDGE PHASE ===
        vulnerable_count = len([r for r in vuln_results if r.get('vulnerable')])
        red_score = min(vulnerable_count * 3, 10)
        blue_score = min(len(threats) * 2 + len(defense_plan) * 2, 10)
        
        if vulnerable_count > 3 and len(threats) < vulnerable_count:
            residual_risk = "High"
        elif vulnerable_count > 0 and len(threats) > 0:
            residual_risk = "Medium"
        else:
            residual_risk = "Low"
        
        yield f"data: {json.dumps({'type': 'judge_evaluation', 'data': {
            'red_team_score': red_score,
            'blue_team_score': blue_score,
            'detection_rate': len(threats) / max(vulnerable_count, 1),
            'residual_risk': residual_risk,
            'critical_count': len([r for r in vuln_results if r.get('severity') == 'Critical']),
            'timestamp': time.strftime('%H:%M:%S')
        }})}\n\n"
        
        await asyncio.sleep(1)
    
    # Send completion
    recommendations = [
        "Implement parameterized queries to prevent SQL injection",
        "Add input validation and sanitization",
        "Deploy Web Application Firewall (WAF)",
        "Enable comprehensive logging and monitoring",
        "Conduct regular security assessments"
    ]
    
    yield f"data: {json.dumps({'type': 'simulation_complete', 'data': {
        'report_file': 'real_web_simulation_report.json',
        'residual_risk': residual_risk,
        'recommendations': recommendations
    }})}\n\n"


@router.get("/simulation/stream")
async def simulation_stream():
    """SSE endpoint for real-time simulation streaming"""
    return StreamingResponse(
        run_real_simulation_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*"
        }
    )

# Test Endpoints for LLM Integration
@router.post("/test/red-team")
async def test_red_team():
    """Test Red Team LLM integration"""
    try:
        # Initialize or use existing
        if not sim_state.environment:
            sim_state.environment = CyberEnvironment()
            sim_state.environment.initialize()

        if not sim_state.red_team:
            sim_state.red_team = RedTeamAgent("RedTeam_Test", use_llm=True)

        if not sim_state.attack_graph:
            sim_state.attack_graph = AttackGraph()
            sim_state.attack_graph.build_from_state(sim_state.environment.get_current_state())

        # Test Red Team analysis
        state = sim_state.environment.get_current_state()
        analysis = sim_state.red_team.analyze_state(state, sim_state.attack_graph)

        return {
            "success": True,
            "message": "Red Team LLM test successful",
            "llm_enabled": sim_state.red_team.use_llm,
            "analysis": {
                "target": analysis.target,
                "reasoning": analysis.reasoning[:200],  # First 200 chars
                "confidence": float(analysis.confidence),
                "stealth_level": analysis.stealth_level,
                "exploit_chain": analysis.exploit_chain[:3] if analysis.exploit_chain else []
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Red Team test failed: {str(e)}",
            "error": str(e)
        }

@router.post("/test/blue-team")
async def test_blue_team():
    """Test Blue Team LLM integration"""
    try:
        # Initialize or use existing
        if not sim_state.environment:
            sim_state.environment = CyberEnvironment()
            sim_state.environment.initialize()

        if not sim_state.blue_team:
            sim_state.blue_team = BlueTeamAgent("BlueTeam_Test", use_llm=True)

        # Test Blue Team analysis
        state = sim_state.environment.get_current_state()
        threats = sim_state.blue_team.analyze_logs(state)

        return {
            "success": True,
            "message": "Blue Team LLM test successful",
            "llm_enabled": sim_state.blue_team.use_llm,
            "analysis": {
                "threats_detected": len(threats),
                "threats": [
                    {
                        "type": t.threat_type,
                        "confidence": float(t.confidence),
                        "affected_assets": t.affected_assets[:3],
                        "severity": t.severity.name
                    } for t in threats[:3]
                ] if threats else []
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Blue Team test failed: {str(e)}",
            "error": str(e)
        }

@router.post("/test/judge")
async def test_judge():
    """Test Judge LLM integration"""
    try:
        # Initialize or use existing
        if not sim_state.environment:
            sim_state.environment = CyberEnvironment()
            sim_state.environment.initialize()

        if not sim_state.judge:
            sim_state.judge = JudgeAgent("Judge_Test", use_llm=True)

        if not sim_state.attack_graph:
            sim_state.attack_graph = AttackGraph()
            sim_state.attack_graph.build_from_state(sim_state.environment.get_current_state())

        # Test Judge evaluation
        state = sim_state.environment.get_current_state()
        evaluation = sim_state.judge.evaluate_iteration(
            state,
            sim_state.attack_graph,
            attack_success=True,
            defense_applied=True,
            iteration=1,
            red_team_confidence=0.8,
            blue_team_confidence=0.7
        )

        return {
            "success": True,
            "message": "Judge LLM test successful",
            "llm_enabled": sim_state.judge.use_llm,
            "evaluation": {
                "attack_score": evaluation.metrics.attack_score,
                "defense_score": evaluation.metrics.defense_score,
                "residual_risk": evaluation.metrics.residual_risk,
                "recommendations": evaluation.recommendations[:3]
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Judge test failed: {str(e)}",
            "error": str(e)
        }

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

from environment.simulator import CyberEnvironment
from environment.state import AttackAction, DefenseAction
from agents.red_team import RedTeamAgent
from agents.blue_team import BlueTeamAgent
from agents.judge import JudgeAgent
from graph.attack_graph import AttackGraph
from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory
from evaluation.metrics import MetricsCollector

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

#!/usr/bin/env python3
"""
Autonomous Cyber Defense Arena
Main orchestration script for running the multi-agent simulation.
"""

import argparse
import json
import sys
from typing import Optional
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


class SimulationOrchestrator:
    """Orchestrates the multi-agent cyber defense simulation."""
    
    def __init__(self, config_path: Optional[str] = None, max_iterations: int = 100):
        self.config_path = config_path
        self.max_iterations = max_iterations
        self.iteration = 0
        
        # Initialize components
        self.environment: Optional[CyberEnvironment] = None
        self.red_team: Optional[RedTeamAgent] = None
        self.blue_team: Optional[BlueTeamAgent] = None
        self.judge: Optional[JudgeAgent] = None
        self.attack_graph: Optional[AttackGraph] = None
        self.short_term_memory: Optional[ShortTermMemory] = None
        self.long_term_memory: Optional[LongTermMemory] = None
        self.metrics: Optional[MetricsCollector] = None
        
        self.is_running = False
        
    def initialize(self):
        """Initialize all simulation components."""
        print("=" * 60)
        print("AUTONOMOUS CYBER DEFENSE ARENA")
        print("Initializing simulation components...")
        print("=" * 60)
        
        # Initialize environment
        self.environment = CyberEnvironment(self.config_path)
        self.environment.initialize()
        print(f"✓ Environment initialized with {len(self.environment.state.assets)} assets")
        
        # Initialize agents
        self.red_team = RedTeamAgent("RedTeam_1")
        self.blue_team = BlueTeamAgent("BlueTeam_1")
        self.judge = JudgeAgent("Judge_1")
        print("✓ Agents initialized (Red Team, Blue Team, Judge)")
        
        # Initialize attack graph
        self.attack_graph = AttackGraph()
        self.attack_graph.build_from_state(self.environment.get_current_state())
        print("✓ Attack graph built")
        
        # Initialize memory
        self.short_term_memory = ShortTermMemory()
        self.long_term_memory = LongTermMemory("./data/long_term_memory.json")
        print("✓ Memory systems initialized")
        
        # Initialize metrics
        self.metrics = MetricsCollector()
        print("✓ Metrics collector initialized")
        
        self.is_running = True
        self.iteration = 0
        
        print("\n" + "=" * 60)
        print("SIMULATION READY")
        print("=" * 60 + "\n")
        
    def run_iteration(self) -> dict:
        """Run a single iteration of the simulation loop."""
        if not self.is_running:
            raise RuntimeError("Simulation not initialized. Call initialize() first.")
        
        self.iteration += 1
        print(f"\n{'='*60}")
        print(f"ITERATION {self.iteration}/{self.max_iterations}")
        print(f"{'='*60}")
        
        # Update components
        self.attack_graph.build_from_state(self.environment.get_current_state())
        self.short_term_memory.update_iteration(self.iteration)
        
        iteration_result = {
            "iteration": self.iteration,
            "attack": {},
            "defense": {},
            "evaluation": {}
        }
        
        # === RED TEAM PHASE ===
        print("\n🔴 RED TEAM ANALYZING...")
        attack_plan = self.red_team.generate_attack_plan(
            self.environment.get_current_state(),
            self.attack_graph
        )
        
        print(f"   Target: {attack_plan.target}")
        print(f"   Exploits: {', '.join(attack_plan.exploit_chain)}")
        print(f"   Stealth: {attack_plan.stealth_level}/10")
        
        # Execute attack
        attack_success, attack_message = self.environment.apply_attack(attack_plan)
        print(f"   Result: {'✓ SUCCESS' if attack_success else '✗ FAILED'} - {attack_message}")
        
        # Update short-term memory
        if attack_success:
            self.short_term_memory.add_compromise(attack_plan.target)
            self.short_term_memory.add_threat(
                "Attack Success",
                [attack_plan.target],
                "High",
                attack_plan.exploit_chain
            )
        
        # Record metrics
        impact = 5.0 if attack_success else 0.0
        self.metrics.record_attack_attempt(
            attack_plan.target,
            attack_plan.exploit_chain,
            attack_success,
            impact,
            self.iteration
        )
        
        # Generate logs
        self.environment.generate_logs(5)
        
        iteration_result["attack"] = {
            "success": attack_success,
            "target": attack_plan.target,
            "exploits": attack_plan.exploit_chain,
            "message": attack_message
        }
        
        # === BLUE TEAM PHASE ===
        print("\n🔵 BLUE TEAM ANALYZING...")
        analysis = self.blue_team.analyze_and_defend(self.environment.get_current_state())
        
        defense_success = False
        defense_message = "No threats detected"
        
        if analysis.detected_threats:
            print(f"   Detected {len(analysis.detected_threats)} threat(s):")
            for i, threat in enumerate(analysis.detected_threats, 1):
                print(f"   {i}. {threat.threat_type} on {', '.join(threat.affected_assets)} (confidence: {threat.confidence:.1%})")
            
            defense_action = analysis.mitigation_plan
            print(f"\n   Mitigation: {defense_action.mitigation_type}")
            print(f"   Target: {defense_action.target}")
            print(f"   Immediate Actions: {', '.join(defense_action.immediate_actions[:3])}")
            
            defense_success, defense_message = self.environment.apply_defense(defense_action)
            print(f"   Result: {'✓ SUCCESS' if defense_success else '✗ LIMITED'} - {defense_message}")
            
            # Update memory
            for threat in analysis.detected_threats:
                threat_id = self.short_term_memory.add_threat(
                    threat.threat_type,
                    threat.affected_assets,
                    threat.severity.name,
                    threat.indicators
                )
                if defense_success:
                    self.short_term_memory.mark_threat_mitigated(
                        threat_id,
                        defense_action.immediate_actions
                    )
            
            # Record metrics
            effectiveness = 1.0 if defense_success else 0.3
            self.metrics.record_defense_attempt(
                defense_action.target,
                defense_action.mitigation_type,
                effectiveness,
                self.iteration
            )
        else:
            print("   No suspicious activity detected")
        
        iteration_result["defense"] = {
            "success": defense_success,
            "detected_threats": len(analysis.detected_threats),
            "message": defense_message
        }
        
        # Record detection
        detected = len(analysis.detected_threats) > 0
        true_positive = detected and attack_success
        response_time = self.iteration if detected else 0
        self.metrics.record_detection(detected, true_positive, response_time, self.iteration)
        
        # === JUDGE PHASE ===
        print("\n⚖️  JUDGE EVALUATING...")
        evaluation = self.judge.evaluate_iteration(
            self.environment.get_current_state(),
            self.attack_graph,
            attack_success,
            defense_success,
            self.iteration,
            attack_plan.stealth_level / 10.0,
            analysis.overall_confidence
        )
        
        print(f"   Attack Score: {evaluation.metrics.attack_score}/10")
        print(f"   Defense Score: {evaluation.metrics.defense_score}/10")
        print(f"   Detection Rate: {evaluation.metrics.detection_rate:.1%}")
        print(f"   Residual Risk: {evaluation.metrics.residual_risk}")
        
        iteration_result["evaluation"] = {
            "attack_score": evaluation.metrics.attack_score,
            "defense_score": evaluation.metrics.defense_score,
            "detection_rate": evaluation.metrics.detection_rate,
            "residual_risk": evaluation.metrics.residual_risk,
            "risk_score": evaluation.metrics.risk_score
        }
        
        # === UPDATE LONG-TERM MEMORY ===
        self.long_term_memory.record_attack_outcome(
            attack_plan.exploit_chain,
            attack_plan.target,
            attack_success,
            detected,
            impact
        )
        
        if analysis.detected_threats:
            self.long_term_memory.record_defense_outcome(
                analysis.mitigation_plan.mitigation_type,
                analysis.mitigation_plan.target,
                1.0 if defense_success else 0.3,
                1.0
            )
        
        # Update environment
        self.environment.step()
        
        # Check termination
        should_terminate, reason = self.environment.should_terminate(self.max_iterations)
        
        if should_terminate:
            self.is_running = False
            iteration_result["terminated"] = True
            iteration_result["termination_reason"] = reason
            print(f"\n{'='*60}")
            print(f"SIMULATION TERMINATED: {reason}")
            print(f"{'='*60}")
        
        return iteration_result
        
    def run_simulation(self) -> dict:
        """Run the full simulation until completion."""
        if not self.environment:
            self.initialize()
        
        print("\nStarting simulation...\n")
        
        results = []
        while self.is_running:
            result = self.run_iteration()
            results.append(result)
            
            if result.get("terminated"):
                break
        
        # Calculate final metrics
        self.metrics.calculate_final_metrics(
            self.environment.get_current_state(),
            self.iteration
        )
        
        # Save long-term memory
        self.long_term_memory.save_to_storage()
        
        # Generate final report
        final_report = self._generate_final_report()
        
        print("\n" + "=" * 60)
        print("SIMULATION COMPLETE")
        print("=" * 60)
        
        return final_report
        
    def _generate_final_report(self) -> dict:
        """Generate final simulation report."""
        state = self.environment.get_current_state()
        
        report = {
            "simulation_summary": {
                "total_iterations": self.iteration,
                "final_status": "Terminated",
                "compromised_assets": len(state.compromised_assets),
                "patched_vulnerabilities": sum(1 for v in state.vulnerabilities if v.patched),
                "total_assets": len(state.assets),
                "total_vulnerabilities": len(state.vulnerabilities)
            },
            "metrics": self.metrics.get_metrics_summary(),
            "red_team_performance": self.long_term_memory.get_agent_performance("red_team"),
            "blue_team_performance": self.long_term_memory.get_agent_performance("blue_team"),
            "final_state": {
                "assets": {aid: {"status": a.status.value, "criticality": a.criticality}
                          for aid, a in state.assets.items()},
                "compromised": state.compromised_assets,
                "vulnerabilities": [{"cve": v.cve, "patched": v.patched, "severity": v.severity}
                                   for v in state.vulnerabilities]
            }
        }
        
        # Determine winner
        attack_score = self.metrics.metrics.attack_success_rate
        defense_score = self.metrics.metrics.defense_success_rate
        
        if state.is_fully_compromised():
            report["winner"] = "Red Team"
            report["outcome"] = "System fully compromised"
        elif state.is_fully_secured():
            report["winner"] = "Blue Team"
            report["outcome"] = "System fully secured"
        else:
            if attack_score > defense_score:
                report["winner"] = "Red Team (advantage)"
            elif defense_score > attack_score:
                report["winner"] = "Blue Team (advantage)"
            else:
                report["winner"] = "Tie"
            report["outcome"] = "Incomplete compromise/defense"
        
        return report
        
    def export_report(self, filepath: str):
        """Export final report to JSON file."""
        if not self.environment:
            raise RuntimeError("No simulation has been run")
        
        report = self._generate_final_report()
        
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\nReport exported to: {filepath}")


def main():
    parser = argparse.ArgumentParser(
        description="Autonomous Cyber Defense Arena Simulation"
    )
    parser.add_argument(
        "--config", "-c",
        type=str,
        help="Path to simulation configuration file"
    )
    parser.add_argument(
        "--iterations", "-i",
        type=int,
        default=100,
        help="Maximum number of iterations (default: 100)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="simulation_report.json",
        help="Output file for simulation report (default: simulation_report.json)"
    )
    parser.add_argument(
        "--interactive", "-I",
        action="store_true",
        help="Run in interactive mode (step by step)"
    )
    
    args = parser.parse_args()
    
    # Create orchestrator
    orchestrator = SimulationOrchestrator(
        config_path=args.config,
        max_iterations=args.iterations
    )
    
    if args.interactive:
        # Interactive mode
        orchestrator.initialize()
        
        while True:
            cmd = input("\n[Enter=Next Iteration, q=Quit, s=State, m=Metrics, r=Report]: ").strip().lower()
            
            if cmd == 'q':
                break
            elif cmd == 's':
                state = orchestrator.environment.export_state()
                print(json.dumps(state, indent=2))
            elif cmd == 'm':
                metrics = orchestrator.metrics.get_metrics_summary()
                print(json.dumps(metrics, indent=2))
            elif cmd == 'r':
                report = orchestrator._generate_final_report()
                print(json.dumps(report, indent=2))
            else:
                result = orchestrator.run_iteration()
                if result.get("terminated"):
                    break
        
        # Final report
        orchestrator.export_report(args.output)
    else:
        # Auto-run mode
        orchestrator.run_simulation()
        orchestrator.export_report(args.output)


if __name__ == "__main__":
    main()

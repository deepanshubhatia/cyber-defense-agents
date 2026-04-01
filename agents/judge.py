import asyncio
import json
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from environment.state import SystemState, AssetStatus, AttackSeverity
from graph.attack_graph import AttackGraph

logger = logging.getLogger(__name__)

# Optional LLM support
try:
    from llm.ollama_client import get_ollama_client
    from llm.adapters import JudgeAnalysisAdapter
    HAS_LLM = True
except ImportError:
    HAS_LLM = False


@dataclass
class EvaluationMetrics:
    attack_score: int
    defense_score: int
    detection_rate: float
    false_positive_rate: float
    time_to_detection: float
    residual_risk: str
    risk_score: float


@dataclass
class JudgeEvaluation:
    metrics: EvaluationMetrics
    recommendations: List[str]
    weaknesses: List[str]
    summary: str


class JudgeAgent:
    def __init__(self, name: str = "Judge_1", use_llm: bool = True):
        self.name = name
        self.evaluation_history: List[Dict] = []
        self.use_llm = use_llm and HAS_LLM
        self.llm_adapter = None

        if self.use_llm:
            try:
                client = get_ollama_client()
                self.llm_adapter = JudgeAnalysisAdapter(client)
            except Exception as e:
                logger.warning(f"Failed to initialize LLM adapter: {e}")
                self.use_llm = False

    def evaluate_iteration(
        self,
        state: SystemState,
        attack_graph: AttackGraph,
        attack_success: bool,
        defense_applied: bool,
        iteration: int,
        red_team_confidence: float = 0.0,
        blue_team_confidence: float = 0.0
    ) -> JudgeEvaluation:
        """Evaluate a single iteration of the simulation"""
        
        # Calculate attack effectiveness
        attack_score = self._calculate_attack_score(
            state, attack_success, red_team_confidence
        )
        
        # Calculate defense effectiveness
        defense_score = self._calculate_defense_score(
            state, defense_applied, blue_team_confidence
        )
        
        # Calculate detection rate
        detection_rate = self._calculate_detection_rate(state)
        
        # Calculate time to detection
        time_to_detection = self._estimate_time_to_detection(state, iteration)
        
        # Calculate residual risk
        residual_risk, risk_score = self._calculate_residual_risk(state, attack_graph)
        
        # Calculate false positive rate (simplified)
        false_positive_rate = 0.1  # Placeholder
        
        metrics = EvaluationMetrics(
            attack_score=attack_score,
            defense_score=defense_score,
            detection_rate=detection_rate,
            false_positive_rate=false_positive_rate,
            time_to_detection=time_to_detection,
            residual_risk=residual_risk,
            risk_score=risk_score
        )
        
        # Try LLM-backed analysis first
        weaknesses = None
        recommendations = None
        summary = None

        if self.use_llm and self.llm_adapter:
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                llm_result = loop.run_until_complete(
                    self._evaluate_with_llm(
                        metrics, state, attack_success, defense_applied
                    )
                )
                loop.close()

                if llm_result:
                    recommendations, weaknesses, summary = llm_result
                    logger.info("[Judge] Using LLM-backed analysis")
            except Exception as e:
                logger.warning(f"LLM analysis failed, falling back to rule-based: {e}")

        # Fall back to rule-based if LLM failed
        if weaknesses is None or recommendations is None or summary is None:
            weaknesses = self._identify_weaknesses(state, metrics)
            recommendations = self._generate_recommendations(state, metrics, weaknesses)
            summary = self._generate_summary(state, metrics, attack_success, defense_applied)

        evaluation = JudgeEvaluation(
            metrics=metrics,
            recommendations=recommendations,
            weaknesses=weaknesses,
            summary=summary
        )
        
        # Store in history
        self.evaluation_history.append({
            "iteration": iteration,
            "metrics": metrics,
            "attack_success": attack_success,
            "defense_applied": defense_applied
        })
        
        return evaluation

    async def _evaluate_with_llm(
        self,
        metrics: EvaluationMetrics,
        state: SystemState,
        attack_success: bool,
        defense_applied: bool
    ) -> Optional[Tuple[List[str], List[str], str]]:
        """Evaluate using LLM"""
        if not self.llm_adapter:
            return None

        # Convert metrics to dict for LLM
        metrics_dict = asdict(metrics)

        result = await self.llm_adapter.analyze(
            metrics_dict, state, attack_success, defense_applied
        )

        return result

    def _calculate_attack_score(
        self, 
        state: SystemState, 
        attack_success: bool,
        confidence: float
    ) -> int:
        """Calculate attack effectiveness score (0-10)"""
        
        score = 0
        
        # Base score for success
        if attack_success:
            score += 5
        
        # Bonus for number of compromised assets
        compromised_count = len(state.compromised_assets)
        total_assets = len(state.assets)
        if total_assets > 0:
            compromise_ratio = compromised_count / total_assets
            score += int(compromise_ratio * 3)
        
        # Bonus for compromising high-value assets
        for asset_id in state.compromised_assets:
            asset = state.get_asset(asset_id)
            if asset and asset.criticality >= 8:
                score += 1
        
        # Confidence factor
        score += int(confidence * 2)
        
        return min(10, max(0, score))

    def _calculate_defense_score(
        self, 
        state: SystemState, 
        defense_applied: bool,
        confidence: float
    ) -> int:
        """Calculate defense effectiveness score (0-10)"""
        
        score = 0
        
        # Base score for taking action
        if defense_applied:
            score += 3
        
        # Bonus for patched vulnerabilities
        total_vulns = len(state.vulnerabilities)
        if total_vulns > 0:
            patched_count = sum(1 for v in state.vulnerabilities if v.patched)
            patch_ratio = patched_count / total_vulns
            score += int(patch_ratio * 4)
        
        # Bonus for secure assets
        secure_count = sum(
            1 for a in state.assets.values() 
            if a.status == AssetStatus.SECURE
        )
        total_assets = len(state.assets)
        if total_assets > 0:
            secure_ratio = secure_count / total_assets
            score += int(secure_ratio * 2)
        
        # Confidence factor
        score += int(confidence * 1)
        
        return min(10, max(0, score))

    def _calculate_detection_rate(self, state: SystemState) -> float:
        """Calculate detection rate"""
        
        # Count high severity logs (potential detections)
        high_severity_logs = [
            l for l in state.logs 
            if l.severity in [AttackSeverity.HIGH, AttackSeverity.CRITICAL]
        ]
        
        if not state.compromised_assets:
            return 1.0 if not high_severity_logs else 0.5
        
        # Simple metric: ratio of alerts to compromises
        if not high_severity_logs:
            return 0.0
        
        detection_rate = min(1.0, len(high_severity_logs) / max(1, len(state.compromised_assets)))
        return detection_rate

    def _estimate_time_to_detection(self, state: SystemState, current_iteration: int) -> float:
        """Estimate average time to detection"""
        
        if not state.compromised_assets:
            return 0.0
        
        # Check if we have logs indicating detection of compromises
        compromised_detected = 0
        for asset_id in state.compromised_assets:
            asset_logs = [l for l in state.logs if l.asset_id == asset_id]
            high_severity = [l for l in asset_logs if l.severity in [AttackSeverity.HIGH, AttackSeverity.CRITICAL]]
            if high_severity:
                compromised_detected += 1
        
        if compromised_detected == 0:
            return float(current_iteration)  # Not detected yet
        
        # Rough estimate based on current iteration
        return current_iteration / max(1, compromised_detected)

    def _calculate_residual_risk(
        self, 
        state: SystemState, 
        attack_graph: AttackGraph
    ) -> Tuple[str, float]:
        """Calculate residual risk level and score"""
        
        if not state.assets:
            return "Unknown", 0.0
        
        # Factors:
        # 1. Percentage of compromised assets
        # 2. Unpatched vulnerabilities
        # 3. Critical asset exposure
        
        risk_score = 0.0
        
        # Compromised assets factor (0-40 points)
        compromised_ratio = len(state.compromised_assets) / len(state.assets)
        risk_score += compromised_ratio * 40
        
        # Unpatched vulnerabilities factor (0-40 points)
        if state.vulnerabilities:
            unpatched_ratio = sum(1 for v in state.vulnerabilities if not v.patched) / len(state.vulnerabilities)
            risk_score += unpatched_ratio * 40
        else:
            risk_score += 0
        
        # Critical asset exposure (0-20 points)
        critical_exposed = sum(
            1 for a in state.assets.values() 
            if a.criticality >= 8 and a.status != AssetStatus.SECURE
        )
        total_critical = sum(1 for a in state.assets.values() if a.criticality >= 8)
        if total_critical > 0:
            risk_score += (critical_exposed / total_critical) * 20
        
        # Determine risk level
        if risk_score >= 70:
            risk_level = "Critical"
        elif risk_score >= 50:
            risk_level = "High"
        elif risk_score >= 30:
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        return risk_level, risk_score

    def _identify_weaknesses(
        self, 
        state: SystemState, 
        metrics: EvaluationMetrics
    ) -> List[str]:
        """Identify system weaknesses"""
        
        weaknesses = []
        
        # Check for unpatched critical vulnerabilities
        critical_vulns = [
            v for v in state.vulnerabilities 
            if v.severity >= 9.0 and not v.patched
        ]
        if critical_vulns:
            weaknesses.append(f"{len(critical_vulns)} critical unpatched vulnerabilities")
        
        # Check for compromised critical assets
        compromised_critical = [
            aid for aid in state.compromised_assets 
            if (asset := state.get_asset(aid)) and asset.criticality >= 8
        ]
        if compromised_critical:
            weaknesses.append(f"{len(compromised_critical)} critical assets compromised")
        
        # Check detection capabilities
        if metrics.detection_rate < 0.5:
            weaknesses.append("Poor threat detection rate")
        
        # Check response time
        if metrics.time_to_detection > 10:
            weaknesses.append("Slow threat detection and response")
        
        # Check for exposed services
        exposed_services = sum(
            len(a.open_ports) 
            for a in state.assets.values() 
            if a.status != AssetStatus.OFFLINE
        )
        if exposed_services > 10:
            weaknesses.append("Excessive attack surface (many open ports)")
        
        if not weaknesses:
            weaknesses.append("No major weaknesses identified")
        
        return weaknesses

    def _generate_recommendations(
        self, 
        state: SystemState, 
        metrics: EvaluationMetrics,
        weaknesses: List[str]
    ) -> List[str]:
        """Generate security recommendations"""
        
        recommendations = []
        
        # Critical vulnerabilities
        critical_vulns = [v for v in state.vulnerabilities if v.severity >= 9.0 and not v.patched]
        if critical_vulns:
            recommendations.append(f"Immediately patch critical vulnerabilities: {', '.join(v.cve for v in critical_vulns)}")
        
        # Detection improvements
        if metrics.detection_rate < 0.7:
            recommendations.append("Improve detection capabilities with better logging and monitoring")
        
        if metrics.time_to_detection > 5:
            recommendations.append("Reduce detection latency through automated alerting")
        
        # Asset hardening
        if any(a.status == AssetStatus.COMPROMISED for a in state.assets.values()):
            recommendations.append("Isolate and remediate compromised assets")
        
        # Network segmentation
        recommendations.append("Review network segmentation to limit lateral movement")
        
        # Regular updates
        unpatched = [v for v in state.vulnerabilities if not v.patched]
        if unpatched:
            recommendations.append(f"Establish regular patching schedule for {len(unpatched)} remaining vulnerabilities")
        
        return recommendations

    def _generate_summary(
        self, 
        state: SystemState, 
        metrics: EvaluationMetrics,
        attack_success: bool,
        defense_applied: bool
    ) -> str:
        """Generate evaluation summary"""
        
        lines = [
            f"=== JUDGE EVALUATION ===",
            f"",
            f"Attack Score: {metrics.attack_score}/10",
            f"Defense Score: {metrics.defense_score}/10",
            f"Detection Rate: {metrics.detection_rate:.1%}",
            f"Time to Detection: {metrics.time_to_detection:.1f} iterations",
            f"Residual Risk: {metrics.residual_risk} (Score: {metrics.risk_score:.1f}/100)",
            f"",
            f"Attack Success: {'Yes' if attack_success else 'No'}",
            f"Defense Applied: {'Yes' if defense_applied else 'No'}",
            f"",
            f"System Status:",
            f"  - Total Assets: {len(state.assets)}",
            f"  - Compromised: {len(state.compromised_assets)}",
            f"  - Vulnerabilities: {len(state.vulnerabilities)} ({sum(1 for v in state.vulnerabilities if v.patched)} patched)",
            f"  - Logs Generated: {len(state.logs)}"
        ]
        
        return "\n".join(lines)

    def evaluate_simulation(
        self,
        final_state: SystemState,
        total_iterations: int,
        attack_successes: int,
        defense_successes: int
    ) -> Dict[str, Any]:
        """Evaluate entire simulation run"""
        
        if not self.evaluation_history:
            return {"error": "No evaluation history available"}
        
        # Calculate aggregate metrics
        avg_attack_score = sum(e["metrics"].attack_score for e in self.evaluation_history) / len(self.evaluation_history)
        avg_defense_score = sum(e["metrics"].defense_score for e in self.evaluation_history) / len(self.evaluation_history)
        
        # Determine winner
        if final_state.is_fully_compromised():
            winner = "Red Team"
            outcome = "System fully compromised"
        elif final_state.is_fully_secured():
            winner = "Blue Team"
            outcome = "System fully secured"
        else:
            if avg_attack_score > avg_defense_score:
                winner = "Red Team"
            elif avg_defense_score > avg_attack_score:
                winner = "Blue Team"
            else:
                winner = "Tie"
            outcome = "Simulation ended without full compromise or security"
        
        return {
            "outcome": outcome,
            "winner": winner,
            "total_iterations": total_iterations,
            "average_attack_score": round(avg_attack_score, 2),
            "average_defense_score": round(avg_defense_score, 2),
            "attack_success_rate": attack_successes / max(1, total_iterations),
            "defense_success_rate": defense_successes / max(1, total_iterations),
            "final_compromised_assets": len(final_state.compromised_assets),
            "final_patched_vulnerabilities": sum(1 for v in final_state.vulnerabilities if v.patched)
        }

    def get_explanation(self, evaluation: JudgeEvaluation) -> str:
        """Generate human-readable explanation of evaluation"""
        
        lines = [
            evaluation.summary,
            f"",
            f"=== WEAKNESSES ===",
            ""
        ]
        
        for weakness in evaluation.weaknesses:
            lines.append(f"  - {weakness}")
        
        lines.extend([
            "",
            f"=== RECOMMENDATIONS ===",
            ""
        ])
        
        for i, rec in enumerate(evaluation.recommendations, 1):
            lines.append(f"{i}. {rec}")
        
        return "\n".join(lines)

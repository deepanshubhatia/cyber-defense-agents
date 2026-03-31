from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
from environment.state import SystemState, AssetStatus, AttackSeverity


@dataclass
class SimulationMetrics:
    """Comprehensive metrics for simulation evaluation"""
    
    # Attack metrics
    total_attacks: int = 0
    successful_attacks: int = 0
    attack_success_rate: float = 0.0
    average_attack_impact: float = 0.0
    
    # Defense metrics
    total_defenses: int = 0
    successful_defenses: int = 0
    defense_success_rate: float = 0.0
    average_detection_time: float = 0.0
    
    # System metrics
    total_iterations: int = 0
    final_compromised_count: int = 0
    final_patched_count: int = 0
    risk_score: float = 0.0
    
    # Detection metrics
    true_positives: int = 0
    false_positives: int = 0
    detection_precision: float = 0.0
    detection_recall: float = 0.0
    f1_score: float = 0.0
    
    # Efficiency metrics
    average_response_time: float = 0.0
    resource_utilization: float = 0.0


class MetricsCollector:
    """Collects and calculates metrics throughout simulation"""
    
    def __init__(self):
        self.metrics = SimulationMetrics()
        self.iteration_metrics: List[Dict] = []
        self.attack_history: List[Dict] = []
        self.defense_history: List[Dict] = []
        self.detection_events: List[Dict] = []
        
    def record_attack_attempt(self, target: str, exploit_chain: List[str],
                             success: bool, impact: float, iteration: int):
        """Record an attack attempt"""
        
        self.metrics.total_attacks += 1
        if success:
            self.metrics.successful_attacks += 1
            
        # Update success rate
        self.metrics.attack_success_rate = (
            self.metrics.successful_attacks / self.metrics.total_attacks
        )
        
        # Update average impact
        self.metrics.average_attack_impact = (
            (self.metrics.average_attack_impact * (self.metrics.total_attacks - 1)) + impact
        ) / self.metrics.total_attacks
        
        self.attack_history.append({
            "iteration": iteration,
            "target": target,
            "exploit_chain": exploit_chain,
            "success": success,
            "impact": impact
        })
        
    def record_defense_attempt(self, target: str, defense_type: str,
                              effectiveness: float, iteration: int):
        """Record a defense attempt"""
        
        self.metrics.total_defenses += 1
        if effectiveness > 0.5:
            self.metrics.successful_defenses += 1
            
        # Update success rate
        self.metrics.defense_success_rate = (
            self.metrics.successful_defenses / self.metrics.total_defenses
        )
        
        self.defense_history.append({
            "iteration": iteration,
            "target": target,
            "defense_type": defense_type,
            "effectiveness": effectiveness
        })
        
    def record_detection(self, detected: bool, was_true_positive: bool,
                        response_time: float, iteration: int):
        """Record a detection event"""
        
        if detected and was_true_positive:
            self.metrics.true_positives += 1
        elif detected and not was_true_positive:
            self.metrics.false_positives += 1
            
        # Calculate precision and recall
        total_detections = self.metrics.true_positives + self.metrics.false_positives
        total_positives = self.metrics.true_positives + self.metrics.successful_attacks
        
        self.metrics.detection_precision = (
            self.metrics.true_positives / total_detections if total_detections > 0 else 0.0
        )
        self.metrics.detection_recall = (
            self.metrics.true_positives / total_positives if total_positives > 0 else 0.0
        )
        
        # Calculate F1 score
        if self.metrics.detection_precision + self.metrics.detection_recall > 0:
            self.metrics.f1_score = (
                2 * (self.metrics.detection_precision * self.metrics.detection_recall) /
                (self.metrics.detection_precision + self.metrics.detection_recall)
            )
        
        # Update response time
        if response_time > 0:
            self.metrics.average_response_time = (
                (self.metrics.average_response_time * len(self.detection_events)) + response_time
            ) / (len(self.detection_events) + 1)
            
        self.detection_events.append({
            "iteration": iteration,
            "detected": detected,
            "true_positive": was_true_positive,
            "response_time": response_time
        })
        
    def calculate_final_metrics(self, final_state: SystemState, total_iterations: int):
        """Calculate final simulation metrics"""
        
        self.metrics.total_iterations = total_iterations
        self.metrics.final_compromised_count = len(final_state.compromised_assets)
        self.metrics.final_patched_count = sum(
            1 for v in final_state.vulnerabilities if v.patched
        )
        
        # Calculate final risk score
        self.metrics.risk_score = self._calculate_risk_score(final_state)
        
    def _calculate_risk_score(self, state: SystemState) -> float:
        """Calculate overall risk score (0-100)"""
        
        if not state.assets:
            return 0.0
            
        risk = 0.0
        
        # Compromised assets (0-40 points)
        compromise_ratio = len(state.compromised_assets) / len(state.assets)
        risk += compromise_ratio * 40
        
        # Unpatched critical vulnerabilities (0-40 points)
        if state.vulnerabilities:
            critical_vulns = [
                v for v in state.vulnerabilities
                if v.severity >= 9.0 and not v.patched
            ]
            critical_ratio = len(critical_vulns) / len(state.vulnerabilities)
            risk += critical_ratio * 40
        
        # Exposure (0-20 points)
        exposed_critical = sum(
            1 for a in state.assets.values()
            if a.criticality >= 8 and a.status != AssetStatus.SECURE
        )
        total_critical = sum(1 for a in state.assets.values() if a.criticality >= 8)
        if total_critical > 0:
            risk += (exposed_critical / total_critical) * 20
            
        return risk
        
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get comprehensive metrics summary"""
        
        return {
            "attack_metrics": {
                "total_attacks": self.metrics.total_attacks,
                "successful_attacks": self.metrics.successful_attacks,
                "success_rate": f"{self.metrics.attack_success_rate:.1%}",
                "average_impact": f"{self.metrics.average_attack_impact:.2f}"
            },
            "defense_metrics": {
                "total_defenses": self.metrics.total_defenses,
                "successful_defenses": self.metrics.successful_defenses,
                "success_rate": f"{self.metrics.defense_success_rate:.1%}",
                "average_response_time": f"{self.metrics.average_response_time:.1f} iterations"
            },
            "detection_metrics": {
                "true_positives": self.metrics.true_positives,
                "false_positives": self.metrics.false_positives,
                "precision": f"{self.metrics.detection_precision:.1%}",
                "recall": f"{self.metrics.detection_recall:.1%}",
                "f1_score": f"{self.metrics.f1_score:.2f}"
            },
            "system_metrics": {
                "total_iterations": self.metrics.total_iterations,
                "final_risk_score": f"{self.metrics.risk_score:.1f}/100",
                "compromised_assets": self.metrics.final_compromised_count,
                "patched_vulnerabilities": self.metrics.final_patched_count
            }
        }
        
    def export_to_dict(self) -> Dict[str, Any]:
        """Export all metrics as dictionary"""
        
        return {
            "summary": self.get_metrics_summary(),
            "attack_history": self.attack_history,
            "defense_history": self.defense_history,
            "detection_events": self.detection_events
        }


def compare_simulations(simulations: List[MetricsCollector]) -> Dict[str, Any]:
    """Compare metrics across multiple simulation runs"""
    
    if not simulations:
        return {"error": "No simulations to compare"}
        
    # Aggregate metrics
    attack_success_rates = [s.metrics.attack_success_rate for s in simulations]
    defense_success_rates = [s.metrics.defense_success_rate for s in simulations]
    risk_scores = [s.metrics.risk_score for s in simulations]
    f1_scores = [s.metrics.f1_score for s in simulations]
    
    return {
        "attack_performance": {
            "mean_success_rate": f"{sum(attack_success_rates) / len(attack_success_rates):.1%}",
            "min_success_rate": f"{min(attack_success_rates):.1%}",
            "max_success_rate": f"{max(attack_success_rates):.1%}"
        },
        "defense_performance": {
            "mean_success_rate": f"{sum(defense_success_rates) / len(defense_success_rates):.1%}",
            "min_success_rate": f"{min(defense_success_rates):.1%}",
            "max_success_rate": f"{max(defense_success_rates):.1%}"
        },
        "risk_assessment": {
            "mean_risk_score": f"{sum(risk_scores) / len(risk_scores):.1f}",
            "min_risk_score": f"{min(risk_scores):.1f}",
            "max_risk_score": f"{max(risk_scores):.1f}"
        },
        "detection_quality": {
            "mean_f1_score": f"{sum(f1_scores) / len(f1_scores):.2f}",
            "min_f1_score": f"{min(f1_scores):.2f}",
            "max_f1_score": f"{max(f1_scores):.2f}"
        }
    }

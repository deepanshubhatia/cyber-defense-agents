import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from environment.state import SystemState, AttackAction, AssetStatus, Vulnerability
from graph.attack_graph import AttackGraph, AttackPath

logger = logging.getLogger(__name__)

# Optional LLM support
try:
    from llm.ollama_client import get_ollama_client
    from llm.adapters import RedTeamAnalysisAdapter
    HAS_LLM = True
except ImportError:
    HAS_LLM = False


@dataclass
class RedTeamAnalysis:
    reasoning: str
    target: str
    exploit_chain: List[str]
    expected_impact: str
    stealth_level: int
    confidence: float


class RedTeamAgent:
    def __init__(self, name: str = "RedTeam_1", use_llm: bool = True):
        self.name = name
        self.attack_history: List[Dict] = []
        self.success_rate: Dict[str, float] = {}
        self.use_llm = use_llm and HAS_LLM
        self.llm_adapter = None

        if self.use_llm:
            try:
                client = get_ollama_client()
                self.llm_adapter = RedTeamAnalysisAdapter(client)
            except Exception as e:
                logger.warning(f"Failed to initialize LLM adapter: {e}")
                self.use_llm = False

    def analyze_state(self, state: SystemState, attack_graph: AttackGraph) -> RedTeamAnalysis:
        """Analyze system state and determine optimal attack strategy

        This method uses LLM if available, falling back to rule-based analysis.
        """
        if self.use_llm and self.llm_adapter:
            # Try LLM-backed analysis
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result = loop.run_until_complete(
                    self._analyze_state_with_llm(state, attack_graph)
                )
                loop.close()

                if result:
                    logger.info("[Red Team] Using LLM-backed analysis")
                    return result
            except Exception as e:
                logger.warning(f"LLM analysis failed, falling back to rule-based: {e}")

        # Fall back to rule-based analysis
        return self._analyze_state_rule_based(state, attack_graph)

    async def _analyze_state_with_llm(
        self,
        state: SystemState,
        attack_graph: AttackGraph
    ) -> Optional[RedTeamAnalysis]:
        """Analyze state using LLM"""
        if not self.llm_adapter:
            return None

        result = await self.llm_adapter.analyze(state, attack_graph)

        if not result:
            return None

        reasoning, target, exploit_chain, expected_impact, stealth_level, confidence = result

        # Validate target exists
        if not target or target not in state.assets:
            return None

        return RedTeamAnalysis(
            reasoning=reasoning,
            target=target,
            exploit_chain=exploit_chain,
            expected_impact=expected_impact,
            stealth_level=stealth_level,
            confidence=confidence
        )

    def _analyze_state_rule_based(
        self,
        state: SystemState,
        attack_graph: AttackGraph
    ) -> RedTeamAnalysis:
        """Original rule-based analysis"""
        
        # Get potential entry points
        entry_points = attack_graph.get_optimal_entry_points()
        
        if not entry_points:
            return RedTeamAnalysis(
                reasoning="No exploitable entry points found",
                target="",
                exploit_chain=[],
                expected_impact="No attack possible",
                stealth_level=5,
                confidence=0.0
            )
        
        # Find best target - prefer high criticality assets with vulnerabilities
        best_target = self._select_target(state, attack_graph, entry_points)
        
        if not best_target:
            return RedTeamAnalysis(
                reasoning="Unable to identify viable target",
                target="",
                exploit_chain=[],
                expected_impact="No viable attack",
                stealth_level=5,
                confidence=0.0
            )
        
        # Determine exploit chain
        exploit_chain, reasoning = self._determine_exploit_chain(
            best_target, state, attack_graph
        )
        
        # Calculate stealth level based on previous successes
        stealth_level = self._calculate_stealth_level(best_target)
        
        # Calculate expected impact
        expected_impact = self._calculate_expected_impact(
            best_target, exploit_chain, state, attack_graph
        )
        
        confidence = self._calculate_confidence(best_target, exploit_chain, state)
        
        return RedTeamAnalysis(
            reasoning=reasoning,
            target=best_target,
            exploit_chain=exploit_chain,
            expected_impact=expected_impact,
            stealth_level=stealth_level,
            confidence=confidence
        )

    def _select_target(self,
        state: SystemState,
        attack_graph: AttackGraph,
        entry_points: List[Tuple[str, float]]
    ) -> str:
        """Select the best target for attack"""
        
        # Get high value targets
        high_value = attack_graph.get_high_value_targets()
        
        if not high_value:
            # Fall back to entry points
            return entry_points[0][0] if entry_points else ""
        
        # Find intersection between entry points and high value targets
        entry_set = {ep[0] for ep in entry_points}
        
        # Check if any high-value targets are directly accessible
        for target, score in high_value:
            if target in entry_set:
                # Check if not already compromised
                asset = state.get_asset(target)
                if asset and asset.status != AssetStatus.COMPROMISED:
                    return target
        
        # Otherwise, try to find a path to high-value targets
        for high_val_target, _ in high_value:
            if state.is_compromised(high_val_target):
                continue
                
            # Find shortest path from entry points
            best_path = None
            for entry_point, _ in entry_points:
                paths = attack_graph.get_attack_paths(entry_point, high_val_target, max_paths=1)
                if paths:
                    if best_path is None or len(paths[0].path) < len(best_path.path):
                        best_path = paths[0]
            
            if best_path and best_path.path:
                # Start with the first hop
                return best_path.path[0]
        
        # Default to best entry point
        return entry_points[0][0] if entry_points else ""

    def _determine_exploit_chain(
        self, 
        target: str, 
        state: SystemState, 
        attack_graph: AttackGraph
    ) -> Tuple[List[str], str]:
        """Determine which exploits to use against target"""
        
        vulnerabilities = state.get_vulnerabilities_for_asset(target)
        
        if not vulnerabilities:
            return [], "No exploitable vulnerabilities found"
        
        # Sort by severity (highest first)
        sorted_vulns = sorted(vulnerabilities, key=lambda v: v.severity, reverse=True)
        
        # Select top vulnerabilities
        selected_exploits = []
        total_severity = 0
        
        for vuln in sorted_vulns[:2]:  # Limit to 2 exploits per attack
            selected_exploits.append(vuln.cve)
            total_severity += vuln.severity
        
        reasoning = f"Selected {len(selected_exploits)} vulnerabilities with total severity {total_severity:.1f}. "
        reasoning += f"CVEs: {', '.join(selected_exploits)}. "
        reasoning += "These provide highest success probability based on CVSS scores."
        
        return selected_exploits, reasoning

    def _calculate_stealth_level(self, target: str) -> int:
        """Calculate optimal stealth level based on history"""
        # Default to medium stealth
        base_stealth = 6
        
        # Check if we've attacked this target before
        if target in self.success_rate:
            # If we've failed before, be more stealthy
            if self.success_rate[target] < 0.5:
                base_stealth = 8
            # If we've succeeded, can be more aggressive
            else:
                base_stealth = 4
        
        return base_stealth

    def _calculate_expected_impact(
        self, 
        target: str, 
        exploit_chain: List[str], 
        state: SystemState,
        attack_graph: AttackGraph
    ) -> str:
        """Calculate expected impact of successful attack"""
        
        asset = state.get_asset(target)
        if not asset:
            return "Unknown impact"
        
        # Get propagation potential
        reachable = attack_graph.get_compromise_propagation(target)
        
        impact_parts = []
        
        if asset.criticality >= 9:
            impact_parts.append("critical system compromise")
        elif asset.criticality >= 7:
            impact_parts.append("high-value data access")
        else:
            impact_parts.append("system access gained")
        
        if reachable:
            impact_parts.append(f"lateral movement to {len(reachable)} additional systems")
        
        # Check if this is a pivot point
        if len(reachable) > 2:
            impact_parts.append("network-wide compromise potential")
        
        return "; ".join(impact_parts) if impact_parts else "Limited access gained"

    def _calculate_confidence(
        self, 
        target: str, 
        exploit_chain: List[str], 
        state: SystemState
    ) -> float:
        """Calculate confidence in attack success"""
        
        if not exploit_chain:
            return 0.0
        
        # Get vulnerabilities
        vulns = state.get_vulnerabilities_for_asset(target)
        relevant_vulns = [v for v in vulns if v.cve in exploit_chain]
        
        if not relevant_vulns:
            return 0.0
        
        # Calculate based on severity
        avg_severity = sum(v.severity for v in relevant_vulns) / len(relevant_vulns)
        
        # Higher severity = higher confidence
        confidence = min(0.95, 0.4 + (avg_severity / 20))
        
        # Adjust based on history
        if target in self.success_rate:
            confidence = (confidence + self.success_rate[target]) / 2
        
        return confidence

    def generate_attack_plan(self, state: SystemState, attack_graph: AttackGraph) -> AttackAction:
        """Generate a complete attack action based on analysis"""
        
        analysis = self.analyze_state(state, attack_graph)
        
        return AttackAction(
            target=analysis.target,
            exploit_chain=analysis.exploit_chain,
            expected_impact=analysis.expected_impact,
            stealth_level=analysis.stealth_level
        )

    def record_result(
        self, 
        target: str, 
        success: bool, 
        exploit_chain: List[str],
        detected: bool = False
    ):
        """Record the result of an attack for learning"""
        
        self.attack_history.append({
            "target": target,
            "success": success,
            "exploits": exploit_chain,
            "detected": detected,
            "timestamp": len(self.attack_history)
        })
        
        # Update success rate
        if target not in self.success_rate:
            self.success_rate[target] = 0.5
        
        # Exponential moving average
        alpha = 0.3
        self.success_rate[target] = (1 - alpha) * self.success_rate[target] + alpha * (1.0 if success else 0.0)

    def get_explanation(self, analysis: RedTeamAnalysis) -> str:
        """Generate human-readable explanation of attack plan"""
        
        lines = [
            f"=== RED TEAM ANALYSIS ===",
            f"",
            f"Target: {analysis.target}",
            f"Exploit Chain: {', '.join(analysis.exploit_chain) if analysis.exploit_chain else 'None'}",
            f"Stealth Level: {analysis.stealth_level}/10",
            f"Confidence: {analysis.confidence:.1%}",
            f"",
            f"Reasoning:",
            analysis.reasoning,
            f"",
            f"Expected Impact:",
            analysis.expected_impact
        ]
        
        return "\n".join(lines)

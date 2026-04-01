import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from environment.state import SystemState, DefenseAction, LogEntry, AssetStatus, AttackSeverity

logger = logging.getLogger(__name__)

# Optional LLM support
try:
    from llm.ollama_client import get_ollama_client
    from llm.adapters import BlueTeamAnalysisAdapter
    HAS_LLM = True
except ImportError:
    HAS_LLM = False


@dataclass
class ThreatDetection:
    threat_type: str
    confidence: float
    affected_assets: List[str]
    indicators: List[str]
    severity: AttackSeverity


@dataclass
class BlueTeamAnalysis:
    reasoning: str
    detected_threats: List[ThreatDetection]
    mitigation_plan: DefenseAction
    overall_confidence: float


class BlueTeamAgent:
    def __init__(self, name: str = "BlueTeam_1", use_llm: bool = True):
        self.name = name
        self.detection_history: List[Dict] = []
        self.false_positive_rate: float = 0.1
        self.detection_latency: List[int] = []  # iterations to detect
        self.use_llm = use_llm and HAS_LLM
        self.llm_adapter = None

        if self.use_llm:
            try:
                client = get_ollama_client()
                self.llm_adapter = BlueTeamAnalysisAdapter(client)
            except Exception as e:
                logger.warning(f"Failed to initialize LLM adapter: {e}")
                self.use_llm = False

    def analyze_logs(self, state: SystemState) -> List[ThreatDetection]:
        """Analyze logs for potential threats

        This method uses LLM if available, falling back to rule-based analysis.
        """
        if self.use_llm and self.llm_adapter:
            # Try LLM-backed analysis
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result = loop.run_until_complete(
                    self._analyze_logs_with_llm(state)
                )
                loop.close()

                if result:
                    logger.info("[Blue Team] Using LLM-backed analysis")
                    return result
            except Exception as e:
                logger.warning(f"LLM analysis failed, falling back to rule-based: {e}")

        # Fall back to rule-based analysis
        return self._analyze_logs_rule_based(state)

    async def _analyze_logs_with_llm(self, state: SystemState) -> Optional[List[ThreatDetection]]:
        """Analyze logs using LLM"""
        if not self.llm_adapter:
            return None

        # Get recent logs as strings
        recent_logs = state.get_recent_logs(100)
        log_strings = [f"{log.timestamp} {log.asset_id}: {log.event}" for log in recent_logs]

        result = await self.llm_adapter.analyze(log_strings, state)

        if not result:
            return None

        threats, overall_confidence = result

        # Convert to ThreatDetection objects
        threat_objects = []
        for threat_type, confidence, indicators, severity_str in threats:
            # Map severity string to enum
            severity_map = {
                "Low": AttackSeverity.LOW,
                "Medium": AttackSeverity.MEDIUM,
                "High": AttackSeverity.HIGH,
                "Critical": AttackSeverity.CRITICAL,
            }
            severity = severity_map.get(severity_str, AttackSeverity.MEDIUM)

            threat_objects.append(ThreatDetection(
                threat_type=threat_type,
                confidence=confidence,
                affected_assets=list(state.assets.keys()),  # Could be refined
                indicators=indicators,
                severity=severity
            ))

        return threat_objects

    def _analyze_logs_rule_based(self, state: SystemState) -> List[ThreatDetection]:
        """Original rule-based log analysis"""

        threats = []
        recent_logs = state.get_recent_logs(100)
        
        # Group logs by asset
        asset_logs: Dict[str, List[LogEntry]] = {}
        for log in recent_logs:
            if log.asset_id not in asset_logs:
                asset_logs[log.asset_id] = []
            asset_logs[log.asset_id].append(log)
        
        # Analyze each asset's logs
        for asset_id, logs in asset_logs.items():
            asset_threats = self._analyze_asset_logs(asset_id, logs, state)
            threats.extend(asset_threats)
        
        # Cross-asset correlation
        correlated_threats = self._correlate_threats(threats, state)
        
        return correlated_threats

    def _analyze_asset_logs(
        self, 
        asset_id: str, 
        logs: List[LogEntry], 
        state: SystemState
    ) -> List[ThreatDetection]:
        """Analyze logs from a specific asset"""
        
        threats = []
        
        # Pattern matching for known attack signatures
        high_severity_logs = [l for l in logs if l.severity in [AttackSeverity.HIGH, AttackSeverity.CRITICAL]]
        
        # Look for suspicious patterns
        suspicious_events = self._extract_suspicious_events(logs)
        
        if suspicious_events:
            # Calculate confidence based on number and severity of events
            event_count = len(suspicious_events)
            severity_score = sum(1 if e[1] == AttackSeverity.HIGH else 2 for e in suspicious_events)
            
            confidence = min(0.95, 0.4 + (event_count * 0.15) + (severity_score * 0.1))
            
            threat = ThreatDetection(
                threat_type="Suspicious Activity",
                confidence=confidence,
                affected_assets=[asset_id],
                indicators=[e[0] for e in suspicious_events],
                severity=AttackSeverity.HIGH if severity_score > 2 else AttackSeverity.MEDIUM
            )
            threats.append(threat)
        
        # Check for repeated failed attempts
        failed_auth_logs = [l for l in logs if "failed" in l.event.lower() or "denied" in l.event.lower()]
        if len(failed_auth_logs) > 5:
            threat = ThreatDetection(
                threat_type="Brute Force Attempt",
                confidence=0.75,
                affected_assets=[asset_id],
                indicators=["Multiple failed authentication attempts"],
                severity=AttackSeverity.MEDIUM
            )
            threats.append(threat)
        
        # Check asset status
        asset = state.get_asset(asset_id)
        if asset and asset.status == AssetStatus.COMPROMISED:
            threat = ThreatDetection(
                threat_type="Confirmed Compromise",
                confidence=1.0,
                affected_assets=[asset_id],
                indicators=["Asset marked as compromised"],
                severity=AttackSeverity.CRITICAL
            )
            threats.append(threat)
        
        return threats

    def _extract_suspicious_events(self, logs: List[LogEntry]) -> List[Tuple[str, AttackSeverity]]:
        """Extract suspicious events from logs"""
        
        suspicious_patterns = [
            ("path traversal", AttackSeverity.HIGH),
            ("sql injection", AttackSeverity.CRITICAL),
            ("privilege escalation", AttackSeverity.CRITICAL),
            ("port scan", AttackSeverity.MEDIUM),
            ("buffer overflow", AttackSeverity.HIGH),
            ("malware", AttackSeverity.CRITICAL),
        ]
        
        suspicious_events = []
        for log in logs:
            event_lower = log.event.lower()
            for pattern, severity in suspicious_patterns:
                if pattern in event_lower:
                    suspicious_events.append((log.event, severity))
        
        return suspicious_events

    def _correlate_threats(
        self, 
        threats: List[ThreatDetection], 
        state: SystemState
    ) -> List[ThreatDetection]:
        """Correlate threats across multiple assets"""
        
        if len(threats) < 2:
            return threats
        
        # Group by threat type
        by_type: Dict[str, List[ThreatDetection]] = {}
        for threat in threats:
            if threat.threat_type not in by_type:
                by_type[threat.threat_type] = []
            by_type[threat.threat_type].append(threat)
        
        correlated = []
        
        # Merge similar threats
        for threat_type, similar_threats in by_type.items():
            if len(similar_threats) > 1:
                # Merge into single threat with higher confidence
                all_assets = []
                all_indicators = []
                for t in similar_threats:
                    all_assets.extend(t.affected_assets)
                    all_indicators.extend(t.indicators)
                
                merged_threat = ThreatDetection(
                    threat_type=f"Correlated {threat_type}",
                    confidence=min(0.95, max(t.confidence for t in similar_threats) + 0.1),
                    affected_assets=list(set(all_assets)),
                    indicators=list(set(all_indicators)),
                    severity=max((t.severity for t in similar_threats), key=lambda s: s.value)
                )
                correlated.append(merged_threat)
            else:
                correlated.extend(similar_threats)
        
        return correlated

    def generate_defense_plan(self, threats: List[ThreatDetection], state: SystemState) -> DefenseAction:
        """Generate defense action based on detected threats"""
        
        if not threats:
            return DefenseAction(
                target="",
                mitigation_type="No Action",
                confidence=0.0,
                immediate_actions=[],
                long_term_fixes=["Continue monitoring"]
            )
        
        # Sort threats by confidence and severity
        sorted_threats = sorted(
            threats, 
            key=lambda t: (t.confidence, t.severity.value), 
            reverse=True
        )
        
        # Select primary target
        primary_threat = sorted_threats[0]
        primary_asset = primary_threat.affected_assets[0]
        
        # Determine immediate actions
        immediate_actions = self._determine_immediate_actions(primary_threat, state)
        
        # Determine long-term fixes
        long_term_fixes = self._determine_long_term_fixes(primary_threat, state)
        
        # Calculate overall confidence
        overall_confidence = sum(t.confidence for t in threats) / len(threats)
        
        return DefenseAction(
            target=primary_asset,
            mitigation_type=primary_threat.threat_type,
            confidence=overall_confidence,
            immediate_actions=immediate_actions,
            long_term_fixes=long_term_fixes
        )

    def _determine_immediate_actions(
        self, 
        threat: ThreatDetection, 
        state: SystemState
    ) -> List[str]:
        """Determine immediate defensive actions"""
        
        actions = []
        
        if threat.severity == AttackSeverity.CRITICAL:
            actions.append(f"Isolate affected asset: {threat.affected_assets[0]}")
            actions.append("Activate incident response team")
        
        if threat.severity in [AttackSeverity.HIGH, AttackSeverity.CRITICAL]:
            actions.append(f"Block suspicious traffic to {threat.affected_assets[0]}")
            actions.append("Increase logging verbosity")
        
        if "Path Traversal" in threat.threat_type or "traversal" in str(threat.indicators).lower():
            actions.append("Patch path traversal vulnerabilities")
        
        if "SQL Injection" in threat.threat_type or "sql" in str(threat.indicators).lower():
            actions.append("Enable WAF rules for SQL injection")
        
        if "Compromise" in threat.threat_type:
            actions.append("Contain compromised asset")
            actions.append("Revoke credentials for affected accounts")
        
        # If no specific actions, add general monitoring
        if not actions:
            actions.append("Monitor asset for suspicious activity")
        
        return actions

    def _determine_long_term_fixes(
        self, 
        threat: ThreatDetection, 
        state: SystemState
    ) -> List[str]:
        """Determine long-term defensive fixes"""
        
        fixes = []
        
        # Check for unpatched vulnerabilities
        for asset_id in threat.affected_assets:
            vulns = state.get_vulnerabilities_for_asset(asset_id)
            for vuln in vulns:
                fixes.append(f"Patch {vuln.cve} on {asset_id}")
        
        # General improvements
        if threat.confidence > 0.8:
            fixes.append("Update security policies")
            fixes.append("Conduct security awareness training")
        
        fixes.append("Review and update detection rules")
        fixes.append("Implement additional monitoring")
        
        return fixes

    def analyze_and_defend(self, state: SystemState) -> BlueTeamAnalysis:
        """Complete analysis and defense generation"""
        
        # Analyze logs for threats
        threats = self.analyze_logs(state)
        
        # Generate defense plan
        defense_action = self.generate_defense_plan(threats, state)
        
        # Generate reasoning
        reasoning = self._generate_reasoning(threats, defense_action, state)
        
        # Calculate overall confidence
        overall_confidence = defense_action.confidence if threats else 0.0
        
        return BlueTeamAnalysis(
            reasoning=reasoning,
            detected_threats=threats,
            mitigation_plan=defense_action,
            overall_confidence=overall_confidence
        )

    def _generate_reasoning(
        self, 
        threats: List[ThreatDetection], 
        defense: DefenseAction, 
        state: SystemState
    ) -> str:
        """Generate human-readable reasoning"""
        
        if not threats:
            return "No suspicious activity detected. System appears secure."
        
        lines = [
            f"Detected {len(threats)} potential threat(s):",
            ""
        ]
        
        for i, threat in enumerate(threats, 1):
            lines.append(f"{i}. {threat.threat_type}")
            lines.append(f"   - Confidence: {threat.confidence:.1%}")
            lines.append(f"   - Affected Assets: {', '.join(threat.affected_assets)}")
            lines.append(f"   - Severity: {threat.severity.name}")
            if threat.indicators:
                lines.append(f"   - Indicators: {', '.join(threat.indicators[:3])}")
            lines.append("")
        
        lines.append(f"Primary Defense Target: {defense.target}")
        lines.append(f"Mitigation Type: {defense.mitigation_type}")
        lines.append(f"Confidence: {defense.confidence:.1%}")
        
        return "\n".join(lines)

    def record_detection_result(
        self, 
        detected: bool, 
        was_true_positive: bool, 
        iterations_to_detect: int = 0
    ):
        """Record detection result for metrics"""
        
        self.detection_history.append({
            "detected": detected,
            "true_positive": was_true_positive,
            "iterations_to_detect": iterations_to_detect
        })
        
        if iterations_to_detect > 0:
            self.detection_latency.append(iterations_to_detect)
        
        # Update false positive rate
        if detected and not was_true_positive:
            self.false_positive_rate = (self.false_positive_rate * 0.9) + (0.1 * 1.0)
        elif detected and was_true_positive:
            self.false_positive_rate = (self.false_positive_rate * 0.9) + (0.1 * 0.0)

    def get_explanation(self, analysis: BlueTeamAnalysis) -> str:
        """Generate human-readable explanation of defense plan"""
        
        lines = [
            f"=== BLUE TEAM ANALYSIS ===",
            f"",
            f"Overall Confidence: {analysis.overall_confidence:.1%}",
            f"",
            f"Reasoning:",
            analysis.reasoning,
            f"",
            f"=== MITIGATION PLAN ===",
            f"",
            f"Target: {analysis.mitigation_plan.target}",
            f"Type: {analysis.mitigation_plan.mitigation_type}",
            f"Confidence: {analysis.mitigation_plan.confidence:.1%}",
            f"",
            f"Immediate Actions:"
        ]
        
        for action in analysis.mitigation_plan.immediate_actions:
            lines.append(f"  - {action}")
        
        lines.append("")
        lines.append("Long-term Fixes:")
        
        for fix in analysis.mitigation_plan.long_term_fixes:
            lines.append(f"  - {fix}")
        
        return "\n".join(lines)

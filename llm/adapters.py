"""Adapters to convert agent state to LLM prompts and back"""

import json
import logging
from typing import Optional, Tuple, List
from datetime import datetime

from llm.ollama_client import OllamaClient, LLMResponse
from environment.state import SystemState, AttackSeverity
from graph.attack_graph import AttackGraph

logger = logging.getLogger(__name__)


class RedTeamAnalysisAdapter:
    """Adapter for Red Team LLM analysis"""

    def __init__(self, client: OllamaClient):
        self.client = client

    async def analyze(
        self,
        state: SystemState,
        attack_graph: AttackGraph
    ) -> Optional[Tuple[str, str, List[str], str, int, float]]:
        """Analyze state and generate attack recommendation via LLM

        Returns:
            Tuple of (reasoning, target, exploit_chain, expected_impact, stealth_level, confidence)
            or None if LLM unavailable
        """
        # Build comprehensive prompt
        prompt = self._build_analysis_prompt(state, attack_graph)

        # Call LLM
        response = await self.client.generate(
            prompt,
            max_tokens=800,
            temperature=0.7
        )

        if not response:
            return None

        # Parse response
        return self._parse_response(response)

    def _build_analysis_prompt(self, state: SystemState, attack_graph: AttackGraph) -> str:
        """Build the analysis prompt for Red Team"""

        # Get system overview
        asset_count = len(state.assets)
        compromised_count = len(state.compromised_assets)
        vuln_count = len(state.vulnerabilities)
        open_ports = sum(len(a.open_ports) for a in state.assets.values())

        # Get entry points
        entry_points = attack_graph.get_optimal_entry_points()
        entry_points_str = "\n".join([f"- {ep[0]} (score: {ep[1]:.2f})" for ep in entry_points[:5]])

        # Get high value targets
        high_value = attack_graph.get_high_value_targets()
        high_value_str = "\n".join([f"- {hv[0]} (criticality: {hv[1]:.2f})" for hv in high_value[:5]])

        # Get vulnerabilities
        vulns_str = ""
        for vuln in state.vulnerabilities[:10]:
            vulns_str += f"- {vuln.cve} (CVSS: {vuln.severity:.1f}, Asset: {vuln.asset_id})\n"

        prompt = f"""You are a red team cybersecurity analyst analyzing a network for attack opportunities.

SYSTEM STATUS:
- Total Assets: {asset_count}
- Compromised Assets: {compromised_count}
- Total Vulnerabilities: {vuln_count}
- Open Ports Exposed: {open_ports}

ENTRY POINTS (Most Promising):
{entry_points_str if entry_points_str else "None identified"}

HIGH VALUE TARGETS (By Criticality):
{high_value_str if high_value_str else "None identified"}

TOP VULNERABILITIES:
{vulns_str if vulns_str else "None identified"}

TASK: Analyze the network state and recommend the BEST attack strategy. Consider:
1. Which target is most exploitable (has vulnerabilities) and valuable (high criticality)
2. What exploit chain would work best
3. What stealth techniques to use
4. What the expected impact would be

Respond with a JSON object containing:
{{
    "reasoning": "Detailed reasoning for target selection",
    "target": "Best target asset ID",
    "exploit_chain": ["CVE-XXXX-XXXXX", "exploit_name"],
    "expected_impact": "Description of expected impact",
    "stealth_level": 5,
    "confidence": 0.75
}}

Only respond with valid JSON, no other text."""

        return prompt

    def _parse_response(self, response: LLMResponse) -> Optional[Tuple[str, str, List[str], str, int, float]]:
        """Parse LLM response into tuple"""
        try:
            data = response.try_parse_json()
            if not data:
                logger.error("Failed to parse LLM response as JSON")
                return None

            return (
                data.get("reasoning", ""),
                data.get("target", ""),
                data.get("exploit_chain", []),
                data.get("expected_impact", ""),
                data.get("stealth_level", 5),
                data.get("confidence", 0.5)
            )
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return None


class BlueTeamAnalysisAdapter:
    """Adapter for Blue Team LLM analysis"""

    def __init__(self, client: OllamaClient):
        self.client = client

    async def analyze(
        self,
        logs: List,
        state: SystemState
    ) -> Optional[Tuple[List[Tuple[str, float, List[str], str]], float]]:
        """Analyze logs for threats via LLM

        Returns:
            Tuple of ([(threat_type, confidence, indicators, severity), ...], overall_confidence)
            or None if LLM unavailable
        """
        # Build prompt from logs
        prompt = self._build_analysis_prompt(logs, state)

        # Call LLM
        response = await self.client.generate(
            prompt,
            max_tokens=1000,
            temperature=0.6
        )

        if not response:
            return None

        # Parse response
        return self._parse_response(response)

    def _build_analysis_prompt(self, logs: List, state: SystemState) -> str:
        """Build the analysis prompt for Blue Team"""

        # Format recent logs
        logs_str = ""
        for log in logs[-20:]:  # Last 20 logs
            logs_str += f"[{log.timestamp}] {log.asset_id}: {log.event} (severity: {log.severity.name})\n"

        # Get asset overview
        total_assets = len(state.assets)
        compromised = len(state.compromised_assets)
        secure = sum(1 for a in state.assets.values() if a.status.name == "SECURE")

        prompt = f"""You are a blue team cybersecurity analyst reviewing system logs for threats.

SYSTEM STATUS:
- Total Assets: {total_assets}
- Compromised Assets: {compromised}
- Secure Assets: {secure}

RECENT LOGS (Last 20 entries):
{logs_str if logs_str else "No logs available"}

TASK: Analyze the logs for security threats. For each threat you identify, consider:
1. The type of attack (SQL injection, XSS, privilege escalation, brute force, etc.)
2. Your confidence in the detection (0.0 to 1.0)
3. Which assets are affected
4. Key indicators of compromise

Respond with a JSON object containing:
{{
    "threats": [
        {{
            "type": "Threat type",
            "confidence": 0.85,
            "affected_assets": ["asset_id"],
            "indicators": ["indicator 1", "indicator 2"],
            "severity": "HIGH"
        }}
    ],
    "overall_confidence": 0.75,
    "summary": "Brief summary of threat landscape"
}}

Only respond with valid JSON, no other text."""

        return prompt

    def _parse_response(self, response: LLMResponse) -> Optional[Tuple[List[Tuple[str, float, List[str], str]], float]]:
        """Parse LLM response into tuple"""
        try:
            data = response.try_parse_json()
            if not data:
                logger.error("Failed to parse LLM response as JSON")
                return None

            threats = []
            for threat in data.get("threats", []):
                threats.append((
                    threat.get("type", "Unknown"),
                    threat.get("confidence", 0.5),
                    threat.get("indicators", []),
                    threat.get("severity", "MEDIUM")
                ))

            overall_confidence = data.get("overall_confidence", 0.5)
            return (threats, overall_confidence)
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return None


class JudgeAnalysisAdapter:
    """Adapter for Judge LLM analysis"""

    def __init__(self, client: OllamaClient):
        self.client = client

    async def analyze(
        self,
        metrics_dict: dict,
        state: SystemState,
        attack_success: bool,
        defense_applied: bool
    ) -> Optional[Tuple[List[str], List[str], str]]:
        """Generate judge recommendations via LLM

        Returns:
            Tuple of (recommendations, weaknesses, summary)
            or None if LLM unavailable
        """
        # Build prompt
        prompt = self._build_analysis_prompt(metrics_dict, state, attack_success, defense_applied)

        # Call LLM
        response = await self.client.generate(
            prompt,
            max_tokens=1200,
            temperature=0.7
        )

        if not response:
            return None

        # Parse response
        return self._parse_response(response)

    def _build_analysis_prompt(
        self,
        metrics_dict: dict,
        state: SystemState,
        attack_success: bool,
        defense_applied: bool
    ) -> str:
        """Build the analysis prompt for Judge"""

        # Format metrics
        metrics_str = json.dumps(metrics_dict, indent=2, default=str)

        # System overview
        asset_count = len(state.assets)
        compromised_count = len(state.compromised_assets)
        vuln_count = len(state.vulnerabilities)
        unpatched = sum(1 for v in state.vulnerabilities if not v.patched)

        prompt = f"""You are a cybersecurity judge evaluating the effectiveness of a defense system.

EVALUATION METRICS:
{metrics_str}

SYSTEM STATUS:
- Total Assets: {asset_count}
- Compromised: {compromised_count}
- Total Vulnerabilities: {vuln_count}
- Unpatched: {unpatched}
- Attack Result: {'SUCCESS' if attack_success else 'FAILED'}
- Defense Applied: {'YES' if defense_applied else 'NO'}

TASK: Evaluate the system's security posture based on the metrics and status. Provide:
1. Strategic recommendations to improve defense
2. Key weaknesses in the current defense
3. A brief summary of overall security health

Consider factors like:
- Detection effectiveness
- Response time
- Residual risk
- Asset protection
- Vulnerability management

Respond with a JSON object containing:
{{
    "recommendations": [
        "Recommendation 1",
        "Recommendation 2",
        "Recommendation 3"
    ],
    "weaknesses": [
        "Weakness 1",
        "Weakness 2"
    ],
    "summary": "Overall assessment and strategic advice"
}}

Only respond with valid JSON, no other text."""

        return prompt

    def _parse_response(self, response: LLMResponse) -> Optional[Tuple[List[str], List[str], str]]:
        """Parse LLM response into tuple"""
        try:
            data = response.try_parse_json()
            if not data:
                logger.error("Failed to parse LLM response as JSON")
                return None

            return (
                data.get("recommendations", []),
                data.get("weaknesses", []),
                data.get("summary", "")
            )
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return None


class DefenseEngineAnalysisAdapter:
    """Adapter for RealDefenseEngine LLM analysis"""

    def __init__(self, client: OllamaClient):
        self.client = client

    async def analyze(self, log_lines: List[str]) -> Optional[List[dict]]:
        """Analyze raw logs for threats via LLM

        Returns:
            List of threat dicts or None if LLM unavailable
        """
        # Build prompt
        prompt = self._build_analysis_prompt(log_lines)

        # Call LLM
        response = await self.client.generate(
            prompt,
            max_tokens=1500,
            temperature=0.6
        )

        if not response:
            return None

        # Parse response
        return self._parse_response(response)

    def _build_analysis_prompt(self, log_lines: List[str]) -> str:
        """Build the analysis prompt for DefenseEngine"""

        # Format logs
        logs_str = "\n".join(log_lines[-30:])  # Last 30 lines

        prompt = f"""You are a security analyst examining raw application logs for attack indicators.

RAW LOG ENTRIES:
{logs_str if logs_str else "No logs available"}

TASK: Identify potential security threats in these logs. For each threat found:
1. Classify the attack type (SQL Injection, XSS, Command Injection, Directory Traversal, Brute Force, etc.)
2. Extract the source IP/endpoint if visible
3. Rate confidence in the detection (0.0-1.0)
4. Determine severity level (Low, Medium, High, Critical)
5. Cite the specific log lines that indicate the threat

Respond with a JSON array of threat objects:
[
    {{
        "type": "SQL_INJECTION",
        "source": "192.168.1.100",
        "confidence": 0.85,
        "severity": "Critical",
        "indicators": ["log line snippet", "another indicator"],
        "raw_log": "Full log line that triggered detection"
    }}
]

Only respond with valid JSON, no other text."""

        return prompt

    def _parse_response(self, response: LLMResponse) -> Optional[List[dict]]:
        """Parse LLM response into list of threat dicts"""
        try:
            data = response.try_parse_json()
            if not isinstance(data, list):
                logger.error("Expected JSON array from LLM")
                return None

            threats = []
            for threat in data:
                threats.append({
                    "type": threat.get("type", "UNKNOWN"),
                    "source": threat.get("source", "unknown"),
                    "confidence": threat.get("confidence", 0.5),
                    "severity": threat.get("severity", "Medium"),
                    "indicators": threat.get("indicators", []),
                    "raw_log": threat.get("raw_log", "")
                })

            return threats
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return None


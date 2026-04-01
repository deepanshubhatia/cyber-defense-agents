from typing import Dict, List, Optional, Any, Tuple
import re
from datetime import datetime
import time
import asyncio
import logging

logger = logging.getLogger(__name__)

# Optional LLM support
try:
    from llm.ollama_client import get_ollama_client
    from llm.adapters import DefenseEngineAnalysisAdapter
    HAS_LLM = True
except ImportError:
    HAS_LLM = False


class RealDefenseEngine:
    """Engine for detecting and defending against real web attacks"""
    
    def __init__(self, log_file: str = "vulnerable_app.log", use_llm: bool = True):
        self.log_file = log_file
        self.last_position = 0
        self.detected_threats: List[Dict] = []
        self.active_defenses: List[Dict] = []
        self.use_llm = use_llm and HAS_LLM
        self.llm_adapter = None

        if self.use_llm:
            try:
                client = get_ollama_client()
                self.llm_adapter = DefenseEngineAnalysisAdapter(client)
            except Exception as e:
                logger.warning(f"Failed to initialize LLM adapter: {e}")
                self.use_llm = False

        # Attack signatures for detection
        self.signatures = {
            "SQL_INJECTION": [
                r"(\b(union|select|insert|update|delete|drop|create|alter|exec|execute)\b.*\b(from|where|table)\b)",
                r"('\s*or\s*'1'\s*=\s*'1)",
                r"('\s*--)",
                r"(\b\d+\s*=\s*\d+)",
                r"(\|\|.*\|\|)",
            ],
            "XSS": [
                r"(<script[^>]*>.*?<\/script>)",
                r"(javascript:)",
                r"(on\w+\s*=)",
                r"(<iframe[^>]*>)",
                r"(alert\s*\()",
            ],
            "COMMAND_INJECTION": [
                r"(;\s*\w+)",
                r"(\|\s*\w+)",
                r"(\`.*?\`)",
                r"(\$\(.*\))",
                r"(cat\s+/etc/passwd)",
                r"(id\s*;)",
            ],
            "DIRECTORY_TRAVERSAL": [
                r"(\.\./)",
                r"(\.\.\\)",
                r"(%2e%2e/)",
                r"(\.\.//\.\.//)",
            ],
            "BRUTE_FORCE": [
                r"(Failed login attempt)",
            ],
            "PRIVILEGE_ESCALATION": [
                r"(Successful login:.*admin)",
            ]
        }
        
        # Defense actions
        self.defense_actions = {
            "BLOCK_IP": "Block the attacker's IP address",
            "SANITIZE_INPUT": "Sanitize user input",
            "PATCH_SQL": "Implement parameterized queries",
            "PATCH_XSS": "Implement output encoding",
            "DISABLE_FUNCTION": "Disable dangerous functions",
            "ADD_WAF": "Deploy Web Application Firewall",
            "MONITOR_CLOSELY": "Enable enhanced monitoring",
            "ALERT_ADMIN": "Send alert to security team",
            "RESTRICT_ACCESS": "Restrict access to sensitive endpoints",
            "IMPLEMENT_RATE_LIMITING": "Add rate limiting to prevent brute force"
        }
    
    def analyze_logs(self, lines_to_read: int = 100) -> List[Dict]:
        """Analyze log file for attack patterns

        This method uses LLM if available, falling back to signature-based detection.
        """
        # First, get raw log lines
        raw_lines = self._read_new_logs()

        if not raw_lines:
            return []

        # Try LLM-backed analysis first
        if self.use_llm and self.llm_adapter:
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                threats = loop.run_until_complete(
                    self._analyze_logs_with_llm(raw_lines)
                )
                loop.close()

                if threats:
                    logger.info("[Defense Engine] Using LLM-backed analysis")
                    # Store threats
                    for threat in threats:
                        self.detected_threats.append(threat)
                    return threats
            except Exception as e:
                logger.warning(f"LLM analysis failed, falling back to signature-based: {e}")

        # Fall back to signature-based detection
        return self._analyze_logs_rule_based(raw_lines)

    async def _analyze_logs_with_llm(self, raw_lines: List[str]) -> Optional[List[Dict]]:
        """Analyze logs using LLM"""
        if not self.llm_adapter:
            return None

        result = await self.llm_adapter.analyze(raw_lines)

        if not result:
            return None

        # Convert LLM output to threat dicts
        threats = []
        for threat_info in result:
            threat = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": threat_info.get("type", "UNKNOWN"),
                "source": threat_info.get("source", "unknown"),
                "confidence": threat_info.get("confidence", 0.5),
                "severity": threat_info.get("severity", "Medium"),
                "indicators": threat_info.get("indicators", []),
                "raw_log": threat_info.get("raw_log", ""),
                "llm_analysis": True
            }
            threats.append(threat)

        return threats

    def _read_new_logs(self) -> List[str]:
        """Read new log lines from file"""
        try:
            with open(self.log_file, 'r') as f:
                f.seek(self.last_position)
                lines = f.readlines()
                self.last_position = f.tell()
            return [line.strip() for line in lines if line.strip()]
        except FileNotFoundError:
            return []
        except Exception as e:
            logger.error(f"Error reading logs: {e}")
            return []

    def _analyze_logs_rule_based(self, raw_lines: List[str]) -> List[Dict]:
        """Original signature-based log analysis"""
        threats = []

        for line in raw_lines:
            # Check each signature category
            for threat_type, patterns in self.signatures.items():
                for pattern in patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        threat = {
                            "timestamp": self._extract_timestamp(line),
                            "type": threat_type,
                            "source": self._extract_ip(line),
                            "pattern_matched": pattern,
                            "raw_log": line,
                            "confidence": self._calculate_confidence(threat_type, line),
                            "severity": self._calculate_severity(threat_type),
                            "llm_analysis": False
                        }
                        threats.append(threat)
                        self.detected_threats.append(threat)
                        print(f"[Blue Team] Threat Detected: {threat_type} from {threat['source']}")
                        break
        
        return threats
    
    def generate_defense_plan(self, threats: List[Dict]) -> List[Dict]:
        """Generate defense actions based on detected threats"""
        if not threats:
            return []
        
        # Group threats by type
        threats_by_type = {}
        for threat in threats:
            threat_type = threat["type"]
            if threat_type not in threats_by_type:
                threats_by_type[threat_type] = []
            threats_by_type[threat_type].append(threat)
        
        defense_plan = []
        
        for threat_type, threat_list in threats_by_type.items():
            # Get unique IPs
            source_ips = list(set([t["source"] for t in threat_list]))
            high_confidence_threats = [t for t in threat_list if t["confidence"] > 0.7]
            
            actions = []
            
            if threat_type == "SQL_INJECTION":
                actions = [
                    {"action": "BLOCK_IP", "target": source_ips, "priority": "Critical"},
                    {"action": "PATCH_SQL", "target": ["/login"], "priority": "High"},
                    {"action": "ADD_WAF", "target": ["/login"], "priority": "Medium"},
                ]
            elif threat_type == "XSS":
                actions = [
                    {"action": "SANITIZE_INPUT", "target": ["/search"], "priority": "High"},
                    {"action": "PATCH_XSS", "target": ["/search"], "priority": "High"},
                ]
            elif threat_type == "COMMAND_INJECTION":
                actions = [
                    {"action": "BLOCK_IP", "target": source_ips, "priority": "Critical"},
                    {"action": "DISABLE_FUNCTION", "target": ["/ping"], "priority": "Critical"},
                    {"action": "RESTRICT_ACCESS", "target": ["/ping"], "priority": "High"},
                ]
            elif threat_type == "DIRECTORY_TRAVERSAL":
                actions = [
                    {"action": "RESTRICT_ACCESS", "target": ["/profile"], "priority": "High"},
                    {"action": "PATCH_INPUT_VALIDATION", "target": ["/profile"], "priority": "High"},
                ]
            elif threat_type == "BRUTE_FORCE":
                actions = [
                    {"action": "IMPLEMENT_RATE_LIMITING", "target": ["/login"], "priority": "High"},
                    {"action": "BLOCK_IP", "target": source_ips, "priority": "Medium"},
                ]
            
            defense_plan.extend(actions)
            self.active_defenses.extend(actions)
        
        return defense_plan
    
    def apply_defense(self, action: Dict) -> Dict:
        """Apply a defense action (returns instructions for manual application)"""
        action_type = action["action"]
        target = action["target"]
        
        result = {
            "action": action_type,
            "target": target,
            "status": "RECOMMENDED",
            "description": self.defense_actions.get(action_type, "Unknown defense"),
            "manual_steps": self._get_defense_steps(action_type, target)
        }
        
        print(f"[Blue Team] Defense Applied: {action_type} on {target}")
        
        return result
    
    def _get_defense_steps(self, action_type: str, target: List[str]) -> List[str]:
        """Get specific steps to implement a defense"""
        steps = []
        
        if action_type == "BLOCK_IP":
            steps = [f"Add iptables rule: iptables -A INPUT -s {ip} -j DROP" for ip in target]
        elif action_type == "PATCH_SQL":
            steps = [
                "Replace string concatenation with parameterized queries",
                "Use prepared statements in /login endpoint",
                "Example: cursor.execute('SELECT * FROM users WHERE username=? AND password=?', (username, password))"
            ]
        elif action_type == "PATCH_XSS":
            steps = [
                "Use template autoescaping",
                "Implement Content Security Policy (CSP) headers",
                "Sanitize all user input before rendering"
            ]
        elif action_type == "DISABLE_FUNCTION":
            steps = [
                f"Remove dangerous functions from {target}",
                "Replace subprocess.call with safe alternatives",
                "Implement command whitelist"
            ]
        elif action_type == "ADD_WAF":
            steps = [
                "Deploy ModSecurity WAF",
                "Configure OWASP Core Rule Set",
                "Set up monitoring and alerting"
            ]
        elif action_type == "IMPLEMENT_RATE_LIMITING":
            steps = [
                "Add Flask-Limiter to application",
                "Configure rate limits: 5 requests per minute per IP",
                "Add CAPTCHA after multiple failures"
            ]
        
        return steps
    
    def _extract_timestamp(self, log_line: str) -> str:
        """Extract timestamp from log line"""
        match = re.match(r'(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})', log_line)
        if match:
            return match.group(1)
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def _extract_ip(self, log_line: str) -> str:
        """Extract IP address from log line"""
        # Look for IP in format xxx.xxx.xxx.xxx
        match = re.search(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', log_line)
        if match:
            return match.group(1)
        # Look for "from X" pattern
        match = re.search(r'from\s+(\S+)', log_line)
        if match:
            return match.group(1)
        return "unknown"
    
    def _calculate_confidence(self, threat_type: str, log_line: str) -> float:
        """Calculate confidence score based on pattern match strength"""
        confidence = 0.5
        
        # Increase confidence based on multiple indicators
        if "error" in log_line.lower():
            confidence += 0.1
        if "SQL" in log_line or "sqlite" in log_line.lower():
            confidence += 0.2
        if "Executing query:" in log_line:
            confidence += 0.3
        if "POST" in log_line:
            confidence += 0.1
            
        return min(confidence, 1.0)
    
    def _calculate_severity(self, threat_type: str) -> str:
        """Calculate severity based on threat type"""
        severity_map = {
            "SQL_INJECTION": "Critical",
            "COMMAND_INJECTION": "Critical",
            "DIRECTORY_TRAVERSAL": "High",
            "XSS": "High",
            "BRUTE_FORCE": "Medium",
            "PRIVILEGE_ESCALATION": "Critical"
        }
        return severity_map.get(threat_type, "Low")
    
    def get_active_threats(self) -> List[Dict]:
        """Get all detected threats"""
        return self.detected_threats
    
    def get_active_defenses(self) -> List[Dict]:
        """Get all applied defenses"""
        return self.active_defenses
    
    def clear_threats(self):
        """Clear all detected threats"""
        self.detected_threats = []
    
    def monitor_continuous(self, duration: int = 60) -> List[Dict]:
        """Monitor logs continuously for a duration (seconds)"""
        print(f"[Blue Team] Starting continuous monitoring for {duration} seconds...")
        
        all_threats = []
        start_time = time.time()
        
        while time.time() - start_time < duration:
            threats = self.analyze_logs()
            if threats:
                all_threats.extend(threats)
                # Generate defense plan for new threats
                defense_plan = self.generate_defense_plan(threats)
                for defense in defense_plan:
                    self.apply_defense(defense)
            time.sleep(2)
        
        return all_threats

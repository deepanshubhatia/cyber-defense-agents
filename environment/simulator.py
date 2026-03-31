import random
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from .state import (
    SystemState, Asset, Vulnerability, LogEntry, 
    AttackAction, DefenseAction, AssetStatus, AttackSeverity
)

class CyberEnvironment:
    def __init__(self, config_path: Optional[str] = None):
        self.state = SystemState()
        self.config = self._load_config(config_path)
        self.iteration = 0
        
    def _load_config(self, config_path: Optional[str]) -> Dict:
        if config_path:
            with open(config_path, 'r') as f:
                return json.load(f)
        return self._default_config()
    
    def _default_config(self) -> Dict:
        return {
            "assets": [
                {
                    "id": "web_server",
                    "name": "Web Server",
                    "tech": "Apache 2.4.49",
                    "open_ports": [80, 443],
                    "criticality": 8,
                    "connected_to": ["db_server", "app_server"]
                },
                {
                    "id": "db_server",
                    "name": "Database Server",
                    "tech": "MySQL 5.7",
                    "open_ports": [3306],
                    "criticality": 10,
                    "connected_to": ["web_server"]
                },
                {
                    "id": "app_server",
                    "name": "Application Server",
                    "tech": "Node.js 14",
                    "open_ports": [3000, 8080],
                    "criticality": 7,
                    "connected_to": ["web_server", "db_server"]
                }
            ],
            "vulnerabilities": [
                {
                    "cve": "CVE-2021-41773",
                    "component": "web_server",
                    "severity": 9.8,
                    "type": "Path Traversal"
                },
                {
                    "cve": "CVE-2021-44228",
                    "component": "app_server",
                    "severity": 10.0,
                    "type": "Remote Code Execution"
                },
                {
                    "cve": "CVE-2019-19781",
                    "component": "db_server",
                    "severity": 9.3,
                    "type": "Authentication Bypass"
                }
            ]
        }
    
    def initialize(self):
        self._setup_assets()
        self._setup_vulnerabilities()
        self.iteration = 0
        self.state.iteration = 0
        
    def _setup_assets(self):
        for asset_config in self.config.get("assets", []):
            asset = Asset(
                id=asset_config["id"],
                name=asset_config["name"],
                tech=asset_config["tech"],
                open_ports=asset_config.get("open_ports", []),
                criticality=asset_config.get("criticality", 5),
                connected_to=asset_config.get("connected_to", [])
            )
            self.state.assets[asset.id] = asset
    
    def _setup_vulnerabilities(self):
        for vuln_config in self.config.get("vulnerabilities", []):
            vuln = Vulnerability(
                cve=vuln_config["cve"],
                component=vuln_config["component"],
                severity=vuln_config["severity"],
                type=vuln_config["type"]
            )
            self.state.vulnerabilities.append(vuln)
    
    def get_current_state(self) -> SystemState:
        return self.state
    
    def apply_attack(self, action: AttackAction) -> Tuple[bool, str]:
        """Execute an attack and return (success, message)"""
        if not action.target or not action.exploit_chain:
            return False, "Invalid attack: missing target or exploit chain"
        
        target_asset = self.state.get_asset(action.target)
        if not target_asset:
            return False, f"Target {action.target} not found"
        
        if target_asset.status == AssetStatus.OFFLINE:
            return False, f"Target {action.target} is offline"
        
        # Check if vulnerabilities are exploitable
        vulnerabilities = self.state.get_vulnerabilities_for_asset(action.target)
        exploitable_cves = {v.cve for v in vulnerabilities}
        
        success = True
        exploited_cves = []
        
        for cve in action.exploit_chain:
            if cve in exploitable_cves:
                exploited_cves.append(cve)
            else:
                success = False
                break
        
        # Generate logs based on stealth level
        if action.stealth_level < 5:
            severity = AttackSeverity.HIGH
            event = f"ALERT: Suspicious activity detected on {action.target}"
        else:
            severity = AttackSeverity.LOW
            event = f"Normal traffic on {action.target}"
        
        log_entry = LogEntry(
            timestamp=datetime.now(),
            asset_id=action.target,
            event=event,
            severity=severity,
            raw_log=f"Attack attempt on {action.target} with chain: {action.exploit_chain}"
        )
        self.state.add_log(log_entry)
        
        if success and exploited_cves:
            # Calculate success probability based on CVE severity
            vulns = [v for v in vulnerabilities if v.cve in exploited_cves]
            avg_severity = sum(v.severity for v in vulns) / len(vulns)
            
            # Higher severity = higher success probability
            success_threshold = min(0.95, 0.3 + (avg_severity / 20))
            
            if random.random() < success_threshold:
                self.state.compromise_asset(action.target)
                
                # Propagate to connected assets
                for connected_id in target_asset.connected_to:
                    propagation_chance = 0.3 if action.stealth_level > 7 else 0.6
                    if random.random() < propagation_chance:
                        self.state.compromise_asset(connected_id)
                
                return True, f"Successfully compromised {action.target} using {exploited_cves}"
            else:
                return False, f"Attack on {action.target} failed despite matching vulnerabilities"
        
        return False, f"Attack failed: No exploitable vulnerabilities found"
    
    def apply_defense(self, action: DefenseAction) -> Tuple[bool, str]:
        """Apply defensive measures and return (success, message)"""
        if not action.target:
            return False, "Invalid defense: missing target"
        
        target_asset = self.state.get_asset(action.target)
        if not target_asset:
            return False, f"Target {action.target} not found"
        
        success = False
        message_parts = []
        
        # Apply immediate actions
        for immediate_action in action.immediate_actions:
            if "patch" in immediate_action.lower() or "fix" in immediate_action.lower():
                # Patch vulnerabilities on this asset
                vulns = self.state.get_vulnerabilities_for_asset(action.target)
                if vulns:
                    for vuln in vulns:
                        self.state.patch_vulnerability(vuln.cve)
                    success = True
                    message_parts.append(f"Patched {len(vulns)} vulnerabilities")
            
            elif "isolate" in immediate_action.lower() or "quarantine" in immediate_action.lower():
                target_asset.status = AssetStatus.OFFLINE
                success = True
                message_parts.append(f"Isolated {action.target}")
            
            elif "block" in immediate_action.lower():
                success = True
                message_parts.append(f"Blocked suspicious traffic")
        
        # Apply long-term fixes
        for long_term_fix in action.long_term_fixes:
            if "update" in long_term_fix.lower() or "upgrade" in long_term_fix.lower():
                success = True
                message_parts.append(f"Scheduled update: {long_term_fix}")
        
        # Generate log
        severity = AttackSeverity.LOW if action.confidence > 0.7 else AttackSeverity.MEDIUM
        log_entry = LogEntry(
            timestamp=datetime.now(),
            asset_id=action.target,
            event=f"Defense action: {action.mitigation_type} applied",
            severity=severity,
            raw_log=f"Defense applied to {action.target}: {action.immediate_actions}"
        )
        self.state.add_log(log_entry)
        
        if success:
            return True, f"Defense successful on {action.target}: {'; '.join(message_parts)}"
        return False, f"Defense applied but no immediate effect"
    
    def generate_logs(self, count: int = 10) -> List[LogEntry]:
        """Generate synthetic log entries"""
        log_types = [
            ("GET /api/users", AttackSeverity.LOW),
            ("POST /api/login", AttackSeverity.LOW),
            ("GET /../../etc/passwd", AttackSeverity.HIGH),
            ("SQL injection attempt", AttackSeverity.CRITICAL),
            ("Port scan detected", AttackSeverity.MEDIUM),
            ("Failed authentication", AttackSeverity.MEDIUM),
            ("File access denied", AttackSeverity.LOW),
            ("Privilege escalation attempt", AttackSeverity.HIGH),
        ]
        
        new_logs = []
        for _ in range(count):
            event, severity = random.choice(log_types)
            asset_id = random.choice(list(self.state.assets.keys()))
            
            log_entry = LogEntry(
                timestamp=datetime.now(),
                asset_id=asset_id,
                event=event,
                severity=severity,
                raw_log=f"[{datetime.now().isoformat()}] {asset_id}: {event}"
            )
            self.state.add_log(log_entry)
            new_logs.append(log_entry)
        
        return new_logs
    
    def step(self):
        """Increment simulation iteration"""
        self.iteration += 1
        self.state.iteration = self.iteration
    
    def should_terminate(self, max_iterations: int = 100) -> Tuple[bool, str]:
        """Check if simulation should end"""
        if self.state.is_fully_compromised():
            return True, "System fully compromised"
        if self.state.is_fully_secured():
            return True, "System fully secured"
        if self.iteration >= max_iterations:
            return True, f"Maximum iterations ({max_iterations}) reached"
        return False, ""
    
    def export_state(self) -> Dict[str, Any]:
        """Export current state as dictionary"""
        return self.state.to_dict()

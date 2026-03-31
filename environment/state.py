from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum

class AssetStatus(Enum):
    SECURE = "secure"
    COMPROMISED = "compromised"
    PATCHED = "patched"
    OFFLINE = "offline"

class AttackSeverity(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class Asset:
    id: str
    name: str
    tech: str
    open_ports: List[int] = field(default_factory=list)
    status: AssetStatus = AssetStatus.SECURE
    criticality: int = 1  # 1-10 scale
    connected_to: List[str] = field(default_factory=list)
    
@dataclass
class Vulnerability:
    cve: str
    component: str
    severity: float  # CVSS score 0-10
    type: str
    exploitable: bool = True
    patched: bool = False
    
@dataclass
class LogEntry:
    timestamp: datetime
    asset_id: str
    event: str
    severity: AttackSeverity
    raw_log: str
    
@dataclass
class AttackAction:
    target: str
    exploit_chain: List[str]
    expected_impact: str
    stealth_level: int = 5  # 1-10 scale
    
@dataclass
class DefenseAction:
    target: str
    mitigation_type: str
    confidence: float
    immediate_actions: List[str]
    long_term_fixes: List[str]

@dataclass
class SystemState:
    assets: Dict[str, Asset] = field(default_factory=dict)
    vulnerabilities: List[Vulnerability] = field(default_factory=list)
    logs: List[LogEntry] = field(default_factory=list)
    compromised_assets: List[str] = field(default_factory=list)
    iteration: int = 0
    
    def get_asset(self, asset_id: str) -> Optional[Asset]:
        return self.assets.get(asset_id)
    
    def get_vulnerabilities_for_asset(self, asset_id: str) -> List[Vulnerability]:
        return [v for v in self.vulnerabilities if v.component == asset_id and not v.patched]
    
    def is_compromised(self, asset_id: str) -> bool:
        return asset_id in self.compromised_assets
    
    def compromise_asset(self, asset_id: str):
        if asset_id in self.assets:
            self.assets[asset_id].status = AssetStatus.COMPROMISED
            if asset_id not in self.compromised_assets:
                self.compromised_assets.append(asset_id)
    
    def patch_vulnerability(self, cve: str):
        for vuln in self.vulnerabilities:
            if vuln.cve == cve:
                vuln.patched = True
                vuln.exploitable = False
    
    def add_log(self, entry: LogEntry):
        self.logs.append(entry)
    
    def get_recent_logs(self, count: int = 50) -> List[LogEntry]:
        return sorted(self.logs, key=lambda x: x.timestamp, reverse=True)[:count]
    
    def is_fully_compromised(self) -> bool:
        if not self.assets:
            return False
        return len(self.compromised_assets) == len(self.assets)
    
    def is_fully_secured(self) -> bool:
        if not self.vulnerabilities:
            return True
        return all(v.patched for v in self.vulnerabilities)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "assets": {k: {
                "id": v.id,
                "name": v.name,
                "tech": v.tech,
                "status": v.status.value,
                "open_ports": v.open_ports,
                "criticality": v.criticality
            } for k, v in self.assets.items()},
            "vulnerabilities": [{
                "cve": v.cve,
                "component": v.component,
                "severity": v.severity,
                "type": v.type,
                "patched": v.patched
            } for v in self.vulnerabilities],
            "compromised_assets": self.compromised_assets,
            "iteration": self.iteration,
            "log_count": len(self.logs)
        }

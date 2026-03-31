from typing import Dict, List, Optional, Any, Deque
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from environment.state import LogEntry, AssetStatus


@dataclass
class ThreatState:
    """Represents current active threat in short-term memory"""
    threat_type: str
    affected_assets: List[str]
    severity: str
    detected_at: datetime
    status: str = "active"  # active, mitigated, contained
    mitigation_actions: List[str] = field(default_factory=list)


@dataclass
class CompromiseState:
    """Represents compromised asset in short-term memory"""
    asset_id: str
    compromised_at: datetime
    entry_points: List[str] = field(default_factory=list)
    propagation_potential: int = 0


class ShortTermMemory:
    """
    Short-term memory for active simulation state.
    Tracks current threats, compromised assets, and recent events.
    """
    
    def __init__(self, max_log_history: int = 1000, max_threat_history: int = 100):
        self.active_threats: Dict[str, ThreatState] = {}
        self.compromised_assets: Dict[str, CompromiseState] = {}
        self.recent_logs: Deque[Dict] = deque(maxlen=max_log_history)
        self.threat_history: Deque[Dict] = deque(maxlen=max_threat_history)
        self.current_iteration: int = 0
        self.iteration_start_time: Optional[datetime] = None
        
    def update_iteration(self, iteration: int):
        """Update current iteration timestamp"""
        self.current_iteration = iteration
        self.iteration_start_time = datetime.now()
        
    def add_threat(self, threat_type: str, affected_assets: List[str], 
                   severity: str, indicators: Optional[List[str]] = None):
        """Add new active threat to memory"""
        threat_id = f"threat_{self.current_iteration}_{len(self.active_threats)}"
        
        threat = ThreatState(
            threat_type=threat_type,
            affected_assets=affected_assets,
            severity=severity,
            detected_at=datetime.now(),
            status="active",
            mitigation_actions=[]
        )
        
        self.active_threats[threat_id] = threat
        
        # Add to history
        self.threat_history.append({
            "threat_id": threat_id,
            "threat_type": threat_type,
            "affected_assets": affected_assets,
            "severity": severity,
            "iteration": self.current_iteration,
            "indicators": indicators or []
        })
        
        return threat_id
        
    def add_compromise(self, asset_id: str, entry_points: Optional[List[str]] = None):
        """Record asset compromise"""
        if asset_id not in self.compromised_assets:
            compromise = CompromiseState(
                asset_id=asset_id,
                compromised_at=datetime.now(),
                entry_points=entry_points or [],
                propagation_potential=0
            )
            self.compromised_assets[asset_id] = compromise
            
    def mark_threat_mitigated(self, threat_id: str, actions: List[str]):
        """Mark threat as mitigated"""
        if threat_id in self.active_threats:
            self.active_threats[threat_id].status = "mitigated"
            self.active_threats[threat_id].mitigation_actions = actions
            
    def add_log_entry(self, log_entry: LogEntry):
        """Add log entry to recent history"""
        self.recent_logs.append({
            "timestamp": log_entry.timestamp.isoformat(),
            "asset_id": log_entry.asset_id,
            "event": log_entry.event,
            "severity": log_entry.severity.value,
            "iteration": self.current_iteration
        })
        
    def get_active_threats(self, severity_filter: Optional[str] = None) -> List[ThreatState]:
        """Get list of active threats, optionally filtered by severity"""
        threats = [t for t in self.active_threats.values() if t.status == "active"]
        
        if severity_filter:
            threats = [t for t in threats if t.severity == severity_filter]
            
        return threats
        
    def get_compromised_assets(self) -> List[str]:
        """Get list of currently compromised asset IDs"""
        return list(self.compromised_assets.keys())
        
    def get_recent_logs(self, count: int = 50) -> List[Dict]:
        """Get recent log entries"""
        return list(self.recent_logs)[-count:]
        
    def get_threats_by_asset(self, asset_id: str) -> List[ThreatState]:
        """Get threats affecting specific asset"""
        return [t for t in self.active_threats.values() 
                if asset_id in t.affected_assets and t.status == "active"]
                
    def clear_mitigated_threats(self, older_than_minutes: int = 30):
        """Clear old mitigated threats from active memory"""
        cutoff = datetime.now() - timedelta(minutes=older_than_minutes)
        to_remove = []
        
        for threat_id, threat in self.active_threats.items():
            if threat.status == "mitigated" and threat.detected_at < cutoff:
                to_remove.append(threat_id)
                
        for threat_id in to_remove:
            del self.active_threats[threat_id]
            
    def to_dict(self) -> Dict[str, Any]:
        """Export current state as dictionary"""
        return {
            "current_iteration": self.current_iteration,
            "active_threats": {
                tid: {
                    "threat_type": t.threat_type,
                    "affected_assets": t.affected_assets,
                    "severity": t.severity,
                    "status": t.status,
                    "detected_at": t.detected_at.isoformat()
                }
                for tid, t in self.active_threats.items()
            },
            "compromised_assets": {
                aid: {
                    "compromised_at": c.compromised_at.isoformat(),
                    "entry_points": c.entry_points
                }
                for aid, c in self.compromised_assets.items()
            },
            "log_count": len(self.recent_logs),
            "threat_count": len(self.threat_history)
        }
        
    def clear(self):
        """Clear all short-term memory"""
        self.active_threats.clear()
        self.compromised_assets.clear()
        self.recent_logs.clear()
        self.threat_history.clear()
        self.current_iteration = 0
        self.iteration_start_time = None

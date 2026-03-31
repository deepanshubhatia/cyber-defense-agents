from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path


@dataclass
class AttackPattern:
    """Represents a learned attack pattern"""
    pattern_id: str
    attack_chain: List[str]
    target_types: List[str]
    success_rate: float
    detection_rate: float
    first_seen: datetime
    last_seen: datetime
    frequency: int = 0


@dataclass
class DefensePattern:
    """Represents a learned defense pattern"""
    defense_id: str
    defense_type: str
    target_types: List[str]
    effectiveness: float
    first_used: datetime
    last_used: datetime
    use_count: int = 0


class LongTermMemory:
    """
    Long-term memory for historical patterns and outcomes.
    Tracks attack patterns, defense effectiveness, and historical performance.
    """
    
    def __init__(self, storage_path: Optional[str] = None):
        self.attack_patterns: Dict[str, AttackPattern] = {}
        self.defense_patterns: Dict[str, DefensePattern] = {}
        self.historical_outcomes: List[Dict] = []
        self.agent_performance: Dict[str, Dict] = {
            "red_team": {"total_attacks": 0, "successful_attacks": 0, "avg_impact": 0.0},
            "blue_team": {"total_defenses": 0, "successful_defenses": 0, "avg_response_time": 0.0}
        }
        self.storage_path = Path(storage_path) if storage_path else None
        
        if self.storage_path:
            self._load_from_storage()
            
    def record_attack_outcome(self, attack_chain: List[str], target: str,
                             success: bool, detected: bool, impact: float):
        """Record outcome of an attack for pattern learning"""
        
        # Create pattern signature
        pattern_key = f"{target}:{','.join(sorted(attack_chain))}"
        
        if pattern_key not in self.attack_patterns:
            self.attack_patterns[pattern_key] = AttackPattern(
                pattern_id=pattern_key,
                attack_chain=attack_chain,
                target_types=[target],
                success_rate=1.0 if success else 0.0,
                detection_rate=1.0 if detected else 0.0,
                first_seen=datetime.now(),
                last_seen=datetime.now(),
                frequency=1
            )
        else:
            pattern = self.attack_patterns[pattern_key]
            pattern.frequency += 1
            pattern.last_seen = datetime.now()
            
            # Update success rate with exponential moving average
            alpha = 0.3
            pattern.success_rate = (1 - alpha) * pattern.success_rate + alpha * (1.0 if success else 0.0)
            pattern.detection_rate = (1 - alpha) * pattern.detection_rate + alpha * (1.0 if detected else 0.0)
            
        # Record historical outcome
        self.historical_outcomes.append({
            "timestamp": datetime.now().isoformat(),
            "type": "attack",
            "target": target,
            "attack_chain": attack_chain,
            "success": success,
            "detected": detected,
            "impact": impact
        })
        
        # Update agent performance
        self.agent_performance["red_team"]["total_attacks"] += 1
        if success:
            self.agent_performance["red_team"]["successful_attacks"] += 1
            
        current_avg = self.agent_performance["red_team"]["avg_impact"]
        total = self.agent_performance["red_team"]["total_attacks"]
        self.agent_performance["red_team"]["avg_impact"] = ((current_avg * (total - 1)) + impact) / total
        
    def record_defense_outcome(self, defense_type: str, target: str,
                              effectiveness: float, response_time: float):
        """Record outcome of a defense action"""
        
        pattern_key = f"{defense_type}:{target}"
        
        if pattern_key not in self.defense_patterns:
            self.defense_patterns[pattern_key] = DefensePattern(
                defense_id=pattern_key,
                defense_type=defense_type,
                target_types=[target],
                effectiveness=effectiveness,
                first_used=datetime.now(),
                last_used=datetime.now(),
                use_count=1
            )
        else:
            pattern = self.defense_patterns[pattern_key]
            pattern.use_count += 1
            pattern.last_used = datetime.now()
            
            # Update effectiveness with exponential moving average
            alpha = 0.3
            pattern.effectiveness = (1 - alpha) * pattern.effectiveness + alpha * effectiveness
            
        # Record historical outcome
        self.historical_outcomes.append({
            "timestamp": datetime.now().isoformat(),
            "type": "defense",
            "defense_type": defense_type,
            "target": target,
            "effectiveness": effectiveness,
            "response_time": response_time
        })
        
        # Update agent performance
        self.agent_performance["blue_team"]["total_defenses"] += 1
        if effectiveness > 0.5:
            self.agent_performance["blue_team"]["successful_defenses"] += 1
            
        current_avg = self.agent_performance["blue_team"]["avg_response_time"]
        total = self.agent_performance["blue_team"]["total_defenses"]
        self.agent_performance["blue_team"]["avg_response_time"] = ((current_avg * (total - 1)) + response_time) / total
        
    def get_effective_attack_patterns(self, min_success_rate: float = 0.5,
                                     limit: int = 5) -> List[AttackPattern]:
        """Get most effective attack patterns"""
        
        patterns = [p for p in self.attack_patterns.values() 
                     if p.success_rate >= min_success_rate]
        return sorted(patterns, key=lambda p: p.success_rate, reverse=True)[:limit]
        
    def get_effective_defense_patterns(self, min_effectiveness: float = 0.5,
                                      limit: int = 5) -> List[DefensePattern]:
        """Get most effective defense patterns"""
        
        patterns = [p for p in self.defense_patterns.values()
                   if p.effectiveness >= min_effectiveness]
        return sorted(patterns, key=lambda p: p.effectiveness, reverse=True)[:limit]
        
    def get_attack_success_rate(self, attack_chain: List[str]) -> float:
        """Get historical success rate for specific attack chain"""
        
        matching_patterns = [
            p for p in self.attack_patterns.values()
            if set(p.attack_chain) == set(attack_chain)
        ]
        
        if matching_patterns:
            return sum(p.success_rate for p in matching_patterns) / len(matching_patterns)
        return 0.5  # Default to 50% if no history
        
    def get_defense_effectiveness(self, defense_type: str, target_type: str) -> float:
        """Get historical effectiveness of defense type against target"""
        
        matching_patterns = [
            p for p in self.defense_patterns.values()
            if p.defense_type == defense_type and target_type in p.target_types
        ]
        
        if matching_patterns:
            return sum(p.effectiveness for p in matching_patterns) / len(matching_patterns)
        return 0.5  # Default to 50% if no history
        
    def get_agent_performance(self, agent_type: str) -> Dict:
        """Get performance metrics for specific agent type"""
        
        if agent_type not in self.agent_performance:
            return {}
            
        performance = self.agent_performance[agent_type].copy()
        
        if agent_type == "red_team":
            total = performance["total_attacks"]
            if total > 0:
                performance["success_rate"] = performance["successful_attacks"] / total
            else:
                performance["success_rate"] = 0.0
                
        elif agent_type == "blue_team":
            total = performance["total_defenses"]
            if total > 0:
                performance["success_rate"] = performance["successful_defenses"] / total
            else:
                performance["success_rate"] = 0.0
                
        return performance
        
    def get_recommended_attack_chain(self, target: str) -> Optional[List[str]]:
        """Get recommended attack chain based on historical success"""
        
        # Find patterns targeting similar assets
        matching_patterns = [
            p for p in self.attack_patterns.values()
            if target in p.target_types or any(t.startswith(target.split('_')[0]) 
                                              for t in p.target_types)
        ]
        
        if matching_patterns:
            best_pattern = max(matching_patterns, key=lambda p: p.success_rate)
            return best_pattern.attack_chain
            
        return None
        
    def get_recommended_defense(self, threat_type: str) -> Optional[str]:
        """Get recommended defense based on historical effectiveness"""
        
        # Find patterns for similar threats
        matching_patterns = [
            p for p in self.defense_patterns.values()
            if threat_type.lower() in p.defense_type.lower()
        ]
        
        if matching_patterns:
            best_pattern = max(matching_patterns, key=lambda p: p.effectiveness)
            return best_pattern.defense_type
            
        return None
        
    def save_to_storage(self):
        """Save memory to persistent storage"""
        
        if not self.storage_path:
            return
            
        data = {
            "attack_patterns": {
                k: {
                    "pattern_id": v.pattern_id,
                    "attack_chain": v.attack_chain,
                    "target_types": v.target_types,
                    "success_rate": v.success_rate,
                    "detection_rate": v.detection_rate,
                    "first_seen": v.first_seen.isoformat(),
                    "last_seen": v.last_seen.isoformat(),
                    "frequency": v.frequency
                }
                for k, v in self.attack_patterns.items()
            },
            "defense_patterns": {
                k: {
                    "defense_id": v.defense_id,
                    "defense_type": v.defense_type,
                    "target_types": v.target_types,
                    "effectiveness": v.effectiveness,
                    "first_used": v.first_used.isoformat(),
                    "last_used": v.last_used.isoformat(),
                    "use_count": v.use_count
                }
                for k, v in self.defense_patterns.items()
            },
            "agent_performance": self.agent_performance
        }
        
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.storage_path, 'w') as f:
            json.dump(data, f, indent=2)
            
    def _load_from_storage(self):
        """Load memory from persistent storage"""
        
        if not self.storage_path or not self.storage_path.exists():
            return
            
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
                
            # Load attack patterns
            for k, v in data.get("attack_patterns", {}).items():
                self.attack_patterns[k] = AttackPattern(
                    pattern_id=v["pattern_id"],
                    attack_chain=v["attack_chain"],
                    target_types=v["target_types"],
                    success_rate=v["success_rate"],
                    detection_rate=v["detection_rate"],
                    first_seen=datetime.fromisoformat(v["first_seen"]),
                    last_seen=datetime.fromisoformat(v["last_seen"]),
                    frequency=v["frequency"]
                )
                
            # Load defense patterns
            for k, v in data.get("defense_patterns", {}).items():
                self.defense_patterns[k] = DefensePattern(
                    defense_id=v["defense_id"],
                    defense_type=v["defense_type"],
                    target_types=v["target_types"],
                    effectiveness=v["effectiveness"],
                    first_used=datetime.fromisoformat(v["first_used"]),
                    last_used=datetime.fromisoformat(v["last_used"]),
                    use_count=v["use_count"]
                )
                
            # Load agent performance
            self.agent_performance = data.get("agent_performance", self.agent_performance)
            
        except Exception as e:
            print(f"Error loading long-term memory: {e}")
            
    def to_dict(self) -> Dict[str, Any]:
        """Export current state as dictionary"""
        
        return {
            "attack_patterns_count": len(self.attack_patterns),
            "defense_patterns_count": len(self.defense_patterns),
            "historical_outcomes_count": len(self.historical_outcomes),
            "agent_performance": self.agent_performance,
            "top_attack_patterns": [
                {
                    "chain": p.attack_chain,
                    "success_rate": p.success_rate,
                    "frequency": p.frequency
                }
                for p in self.get_effective_attack_patterns(limit=3)
            ],
            "top_defense_patterns": [
                {
                    "type": p.defense_type,
                    "effectiveness": p.effectiveness,
                    "use_count": p.use_count
                }
                for p in self.get_effective_defense_patterns(limit=3)
            ]
        }

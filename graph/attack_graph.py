from typing import Dict, List, Optional, Tuple, Set, Any
from dataclasses import dataclass, field
import networkx as nx
from networkx.algorithms import shortest_path, has_path
from environment.state import Asset, Vulnerability, SystemState


@dataclass
class AttackPath:
    path: List[str]
    exploits: List[str]
    total_severity: float
    estimated_success: float
    impact_score: int


class AttackGraph:
    def __init__(self):
        self.graph = nx.DiGraph()
        self.vulnerability_map: Dict[str, List[Vulnerability]] = {}
        self.exploit_edges: Dict[Tuple[str, str], List[str]] = {}

    def build_from_state(self, state: SystemState):
        """Build attack graph from current system state"""
        self.graph.clear()
        self.vulnerability_map.clear()
        self.exploit_edges.clear()

        # Add nodes for all assets
        for asset_id, asset in state.assets.items():
            self.graph.add_node(
                asset_id,
                criticality=asset.criticality,
                status=asset.status.value,
                tech=asset.tech
            )

        # Map vulnerabilities to components
        for vuln in state.vulnerabilities:
            if vuln.component not in self.vulnerability_map:
                self.vulnerability_map[vuln.component] = []
            self.vulnerability_map[vuln.component].append(vuln)

        # Build edges based on connections and vulnerabilities
        for asset_id, asset in state.assets.items():
            # Add edges to connected assets
            for connected_id in asset.connected_to:
                if connected_id in state.assets:
                    edge_key = (asset_id, connected_id)
                    
                    # Find vulnerabilities that can bridge these assets
                    source_vulns = self.vulnerability_map.get(asset_id, [])
                    vuln_exploits = [v.cve for v in source_vulns if v.exploitable]
                    
                    if vuln_exploits:
                        self.graph.add_edge(
                            asset_id, connected_id,
                            exploits=vuln_exploits,
                            weight=self._calculate_edge_weight(source_vulns)
                        )
                        self.exploit_edges[edge_key] = vuln_exploits

    def _calculate_edge_weight(self, vulnerabilities: List[Vulnerability]) -> float:
        """Calculate edge weight based on vulnerability severity"""
        if not vulnerabilities:
            return float('inf')
        avg_severity = sum(v.severity for v in vulnerabilities) / len(vulnerabilities)
        return max(0.1, 10 - avg_severity)  # Lower weight = more severe/easier to exploit

    def get_attack_paths(self, source: str, target: str, max_paths: int = 5) -> List[AttackPath]:
        """Find possible attack paths between two assets"""
        paths = []
        
        try:
            # Use all_simple_paths for complete enumeration
            simple_paths = list(nx.all_simple_paths(self.graph, source, target, cutoff=5))
            
            for path_nodes in simple_paths[:max_paths]:
                path_vulns = []
                total_severity = 0
                
                for i in range(len(path_nodes) - 1):
                    edge_data = self.graph.get_edge_data(path_nodes[i], path_nodes[i + 1])
                    if edge_data and 'exploits' in edge_data:
                        for exploit in edge_data['exploits']:
                            if exploit not in path_vulns:
                                path_vulns.append(exploit)
                    
                    # Calculate severity for this hop
                    vulns = self.vulnerability_map.get(path_nodes[i], [])
                    total_severity += sum(v.severity for v in vulns)

                if path_vulns:
                    attack_path = AttackPath(
                        path=path_nodes,
                        exploits=path_vulns,
                        total_severity=total_severity,
                        estimated_success=self._calculate_success_probability(path_vulns),
                        impact_score=self._calculate_impact_score(path_nodes)
                    )
                    paths.append(attack_path)
                    
        except nx.NetworkXNoPath:
            pass

        return sorted(paths, key=lambda p: (p.estimated_success, p.impact_score), reverse=True)

    def _calculate_success_probability(self, exploits: List[str]) -> float:
        """Estimate probability of successful attack"""
        total_vulns = []
        for component, vulns in self.vulnerability_map.items():
            for vuln in vulns:
                if vuln.cve in exploits:
                    total_vulns.append(vuln)

        if not total_vulns:
            return 0.0

        avg_severity = sum(v.severity for v in total_vulns) / len(total_vulns)
        return min(0.95, 0.3 + (avg_severity / 20))

    def _calculate_impact_score(self, path: List[str]) -> int:
        """Calculate potential impact of following this path"""
        impact = 0
        for node in path:
            node_data = self.graph.nodes.get(node, {})
            impact += node_data.get('criticality', 1)
        return impact

    def get_optimal_entry_points(self) -> List[Tuple[str, float]]:
        """Find best entry points for attacks based on vulnerability exposure"""
        entry_points = []
        
        for node in self.graph.nodes():
            vulns = self.vulnerability_map.get(node, [])
            if vulns and any(v.exploitable for v in vulns):
                avg_severity = sum(v.severity for v in vulns) / len(vulns)
                reachable = len(list(nx.descendants(self.graph, node)))
                
                # Score based on severity and reachability
                score = avg_severity * (1 + reachable * 0.2)
                entry_points.append((node, score))

        return sorted(entry_points, key=lambda x: x[1], reverse=True)

    def get_high_value_targets(self) -> List[Tuple[str, int]]:
        """Identify high-value targets based on criticality"""
        targets = []
        
        for node, data in self.graph.nodes(data=True):
            criticality = data.get('criticality', 1)
            if criticality >= 8:  # High criticality threshold
                # Count how many paths lead to this node
                predecessors = len(list(self.graph.predecessors(node)))
                score = criticality * (1 + predecessors)
                targets.append((node, score))

        return sorted(targets, key=lambda x: x[1], reverse=True)

    def update_after_defense(self, patched_cves: List[str]):
        """Update graph after vulnerabilities are patched"""
        edges_to_remove = []
        
        for edge, exploits in self.exploit_edges.items():
            remaining_exploits = [e for e in exploits if e not in patched_cves]
            if not remaining_exploits:
                edges_to_remove.append(edge)
            else:
                self.exploit_edges[edge] = remaining_exploits
                if self.graph.has_edge(*edge):
                    self.graph[edge[0]][edge[1]]['exploits'] = remaining_exploits

        # Remove edges that no longer have exploitable paths
        for edge in edges_to_remove:
            if self.graph.has_edge(*edge):
                self.graph.remove_edge(*edge)
            if edge in self.exploit_edges:
                del self.exploit_edges[edge]

    def get_compromise_propagation(self, compromised_asset: str) -> List[str]:
        """Predict which assets could be compromised from a given asset"""
        if compromised_asset not in self.graph:
            return []

        reachable = list(nx.descendants(self.graph, compromised_asset))
        return reachable

    def export_graph(self) -> Dict[str, Any]:
        """Export graph as dictionary for serialization"""
        return {
            "nodes": [
                {"id": n, **self.graph.nodes[n]}
                for n in self.graph.nodes()
            ],
            "edges": [
                {"source": u, "target": v, **data}
                for u, v, data in self.graph.edges(data=True)
            ],
            "vulnerability_map": {
                k: [{"cve": v.cve, "severity": v.severity, "type": v.type}
                    for v in vulns]
                for k, vulns in self.vulnerability_map.items()
            }
        }

    def is_reachable(self, source: str, target: str) -> bool:
        """Check if target is reachable from source"""
        if source not in self.graph or target not in self.graph:
            return False
        return has_path(self.graph, source, target)

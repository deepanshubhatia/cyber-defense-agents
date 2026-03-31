import pytest
from graph.attack_graph import AttackGraph, AttackPath
from environment.state import SystemState, Asset, Vulnerability


class TestAttackGraph:
    def test_graph_initialization(self):
        graph = AttackGraph()
        assert graph.graph is not None
        assert len(graph.graph.nodes()) == 0
        
    def test_build_from_state(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", connected_to=["db"])
        state.assets["db"] = Asset(id="db", name="DB", tech="MySQL", connected_to=["web"])
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-1", component="web", severity=9.0, type="Test"
        ))
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        assert len(graph.graph.nodes()) == 2
        assert graph.graph.has_edge("web", "db")
        
    def test_get_attack_paths(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", connected_to=["app"])
        state.assets["app"] = Asset(id="app", name="App", tech="Node", connected_to=["db"])
        state.assets["db"] = Asset(id="db", name="DB", tech="MySQL")
        
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-1", component="web", severity=9.0, type="Test"
        ))
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-2", component="app", severity=8.0, type="Test"
        ))
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        paths = graph.get_attack_paths("web", "db", max_paths=5)
        
        # Should find path: web -> app -> db
        assert len(paths) > 0
        assert paths[0].path[0] == "web"
        assert paths[0].path[-1] == "db"
        
    def test_get_optimal_entry_points(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache")
        state.assets["db"] = Asset(id="db", name="DB", tech="MySQL")
        
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-1", component="web", severity=9.8, type="Critical"
        ))
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-2", component="db", severity=5.0, type="Low"
        ))
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        entry_points = graph.get_optimal_entry_points()
        
        assert len(entry_points) > 0
        # web should be ranked higher due to higher severity vulnerability
        assert entry_points[0][0] == "web"
        
    def test_get_high_value_targets(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", criticality=5)
        state.assets["db"] = Asset(id="db", name="DB", tech="MySQL", criticality=10)
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        targets = graph.get_high_value_targets()
        
        assert len(targets) > 0
        assert targets[0][0] == "db"  # db has higher criticality
        
    def test_update_after_defense(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", connected_to=["db"])
        state.assets["db"] = Asset(id="db", name="DB", tech="MySQL")
        
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-1", component="web", severity=9.0, type="Test"
        ))
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        assert graph.graph.has_edge("web", "db")
        
        # Patch the vulnerability
        graph.update_after_defense(["CVE-1"])
        
        # Edge should be removed since no more exploitable path
        assert not graph.graph.has_edge("web", "db")
        
    def test_export_graph(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache")
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        exported = graph.export_graph()
        
        assert "nodes" in exported
        assert "edges" in exported
        assert len(exported["nodes"]) == 1

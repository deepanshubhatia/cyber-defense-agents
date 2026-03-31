import pytest
from agents.red_team import RedTeamAgent
from agents.blue_team import BlueTeamAgent
from agents.judge import JudgeAgent
from environment.state import SystemState, Asset, Vulnerability, AssetStatus, AttackSeverity
from graph.attack_graph import AttackGraph


class TestRedTeamAgent:
    def test_agent_initialization(self):
        agent = RedTeamAgent("TestRed")
        assert agent.name == "TestRed"
        assert len(agent.attack_history) == 0
        
    def test_analyze_state_finds_target(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", criticality=8)
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-1", component="web", severity=9.0, type="Test"
        ))
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        agent = RedTeamAgent()
        analysis = agent.analyze_state(state, graph)
        
        assert analysis.target != ""
        assert len(analysis.exploit_chain) > 0
        assert analysis.confidence > 0
        
    def test_generate_attack_plan(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", criticality=8)
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-1", component="web", severity=9.0, type="Test"
        ))
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        agent = RedTeamAgent()
        action = agent.generate_attack_plan(state, graph)
        
        assert action.target != ""
        assert len(action.exploit_chain) > 0
        assert action.stealth_level >= 1 and action.stealth_level <= 10
        
    def test_record_result(self):
        agent = RedTeamAgent()
        agent.record_result("target1", True, ["CVE-1"], False)
        agent.record_result("target1", True, ["CVE-1"], False)
        agent.record_result("target1", False, ["CVE-1"], True)
        
        assert len(agent.attack_history) == 3
        assert "target1" in agent.success_rate
        assert agent.success_rate["target1"] < 1.0  # Should have decreased after failure


class TestBlueTeamAgent:
    def test_agent_initialization(self):
        agent = BlueTeamAgent("TestBlue")
        assert agent.name == "TestBlue"
        assert len(agent.detection_history) == 0
        
    def test_analyze_logs_detects_threats(self):
        from environment.state import LogEntry
        from datetime import datetime
        
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache")
        
        # Add suspicious logs
        log = LogEntry(
            timestamp=datetime.now(),
            asset_id="web",
            event="path traversal attempt detected",
            severity=AttackSeverity.HIGH,
            raw_log="test"
        )
        state.add_log(log)
        
        agent = BlueTeamAgent()
        threats = agent.analyze_logs(state)
        
        assert len(threats) > 0
        assert threats[0].threat_type == "Suspicious Activity"
        
    def test_generate_defense_plan(self):
        from agents.blue_team import ThreatDetection
        
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache")
        
        threats = [
            ThreatDetection(
                threat_type="Path Traversal",
                confidence=0.9,
                affected_assets=["web"],
                indicators=["suspicious pattern"],
                severity=AttackSeverity.HIGH
            )
        ]
        
        agent = BlueTeamAgent()
        defense = agent.generate_defense_plan(threats, state)
        
        assert defense.target == "web"
        assert len(defense.immediate_actions) > 0
        assert "patch" in str(defense.immediate_actions).lower()
        
    def test_analyze_and_defend(self):
        from environment.state import LogEntry
        from datetime import datetime
        
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache")
        
        # Add suspicious log
        log = LogEntry(
            timestamp=datetime.now(),
            asset_id="web",
            event="SQL injection attempt",
            severity=AttackSeverity.CRITICAL,
            raw_log="test"
        )
        state.add_log(log)
        
        agent = BlueTeamAgent()
        analysis = agent.analyze_and_defend(state)
        
        assert len(analysis.detected_threats) > 0
        assert analysis.mitigation_plan.target != ""


class TestJudgeAgent:
    def test_agent_initialization(self):
        agent = JudgeAgent("TestJudge")
        assert agent.name == "TestJudge"
        assert len(agent.evaluation_history) == 0
        
    def test_evaluate_iteration(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", criticality=8)
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        agent = JudgeAgent()
        evaluation = agent.evaluate_iteration(
            state, graph, True, True, 1, 0.8, 0.9
        )
        
        assert 0 <= evaluation.metrics.attack_score <= 10
        assert 0 <= evaluation.metrics.defense_score <= 10
        assert len(evaluation.recommendations) > 0
        assert len(evaluation.weaknesses) > 0
        
    def test_calculate_risk_score(self):
        state = SystemState()
        state.assets["web"] = Asset(id="web", name="Web", tech="Apache", criticality=8)
        state.assets["db"] = Asset(id="db", name="DB", tech="MySQL", criticality=10)
        state.vulnerabilities.append(Vulnerability(
            cve="CVE-1", component="web", severity=9.8, type="Critical"
        ))
        
        graph = AttackGraph()
        graph.build_from_state(state)
        
        agent = JudgeAgent()
        evaluation = agent.evaluate_iteration(
            state, graph, True, False, 1, 0.8, 0.5
        )
        
        # Should have higher risk when attack succeeds and defense fails
        assert evaluation.metrics.risk_score > 0
        assert evaluation.metrics.residual_risk in ["Low", "Medium", "High", "Critical"]

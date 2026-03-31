import pytest
from environment.simulator import CyberEnvironment
from environment.state import AttackAction, DefenseAction, AssetStatus


class TestCyberEnvironment:
    def test_environment_initialization(self):
        env = CyberEnvironment()
        env.initialize()
        
        assert len(env.state.assets) == 3  # Default config has 3 assets
        assert len(env.state.vulnerabilities) == 3  # Default config has 3 vulnerabilities
        assert env.iteration == 0
        
    def test_get_current_state(self):
        env = CyberEnvironment()
        env.initialize()
        
        state = env.get_current_state()
        assert state is not None
        assert len(state.assets) == 3
        
    def test_apply_attack_success(self):
        env = CyberEnvironment()
        env.initialize()
        
        # Attack with valid vulnerability
        action = AttackAction(
            target="web_server",
            exploit_chain=["CVE-2021-41773"],
            expected_impact="Test",
            stealth_level=5
        )
        
        success, message = env.apply_attack(action)
        
        # Should succeed with high probability (CVE-2021-41773 has severity 9.8)
        assert success == True
        assert "web_server" in message
        
    def test_apply_attack_invalid_target(self):
        env = CyberEnvironment()
        env.initialize()
        
        action = AttackAction(
            target="nonexistent",
            exploit_chain=["CVE-2021-41773"],
            expected_impact="Test"
        )
        
        success, message = env.apply_attack(action)
        
        assert success == False
        assert "not found" in message
        
    def test_apply_defense_success(self):
        env = CyberEnvironment()
        env.initialize()
        
        # Compromise asset first
        action = AttackAction(
            target="web_server",
            exploit_chain=["CVE-2021-41773"],
            expected_impact="Test"
        )
        env.apply_attack(action)
        
        # Apply defense
        defense = DefenseAction(
            target="web_server",
            mitigation_type="Patch",
            confidence=0.9,
            immediate_actions=["patch"],
            long_term_fixes=["monitor"]
        )
        
        success, message = env.apply_defense(defense)
        
        assert success == True
        assert "Patched" in message
        
    def test_generate_logs(self):
        env = CyberEnvironment()
        env.initialize()
        
        initial_log_count = len(env.state.logs)
        new_logs = env.generate_logs(10)
        
        assert len(new_logs) == 10
        assert len(env.state.logs) == initial_log_count + 10
        
    def test_should_terminate_fully_compromised(self):
        env = CyberEnvironment()
        env.initialize()
        
        # Compromise all assets
        for asset_id in list(env.state.assets.keys()):
            env.state.compromise_asset(asset_id)
        
        should_terminate, reason = env.should_terminate(100)
        
        assert should_terminate == True
        assert "fully compromised" in reason
        
    def test_should_terminate_max_iterations(self):
        env = CyberEnvironment()
        env.initialize()
        
        env.iteration = 100
        env.state.iteration = 100
        
        should_terminate, reason = env.should_terminate(100)
        
        assert should_terminate == True
        assert "Maximum iterations" in reason
        
    def test_export_state(self):
        env = CyberEnvironment()
        env.initialize()
        
        state_dict = env.export_state()
        
        assert "assets" in state_dict
        assert "vulnerabilities" in state_dict
        assert "compromised_assets" in state_dict
        assert "iteration" in state_dict

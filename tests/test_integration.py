import pytest
import json
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import SimulationOrchestrator


class TestEndToEndSimulation:
    """End-to-end integration tests for the complete simulation system"""
    
    def test_full_simulation_run(self):
        """Test running a complete simulation"""
        orchestrator = SimulationOrchestrator(max_iterations=20)
        orchestrator.initialize()
        
        # Run simulation
        result = orchestrator.run_simulation()
        
        # Verify result structure
        assert "simulation_summary" in result
        assert "metrics" in result
        assert "winner" in result
        assert "outcome" in result
        
        # Verify simulation completed
        assert orchestrator.iteration > 0
        assert orchestrator.iteration <= 20
        
    def test_simulation_metrics_calculated(self):
        """Test that metrics are properly calculated"""
        orchestrator = SimulationOrchestrator(max_iterations=15)
        orchestrator.initialize()
        orchestrator.run_simulation()
        
        metrics = orchestrator.metrics.get_metrics_summary()
        
        # Check attack metrics
        assert "attack_metrics" in metrics
        assert "total_attacks" in metrics["attack_metrics"]
        assert "successful_attacks" in metrics["attack_metrics"]
        
        # Check defense metrics
        assert "defense_metrics" in metrics
        assert "total_defenses" in metrics["defense_metrics"]
        
        # Check system metrics
        assert "system_metrics" in metrics
        assert "total_iterations" in metrics["system_metrics"]
        
    def test_simulation_state_persistence(self):
        """Test that simulation state is properly maintained"""
        orchestrator = SimulationOrchestrator(max_iterations=10)
        orchestrator.initialize()
        
        # Run a few iterations
        for _ in range(3):
            if not orchestrator.is_running:
                break
            orchestrator.run_iteration()
        
        # Check state is maintained
        assert orchestrator.iteration == 3 or not orchestrator.is_running
        assert orchestrator.environment is not None
        assert len(orchestrator.environment.state.assets) > 0
        
    def test_simulation_export_report(self):
        """Test that simulation report can be exported"""
        orchestrator = SimulationOrchestrator(max_iterations=5)
        orchestrator.initialize()
        orchestrator.run_simulation()
        
        # Export to temp file
        temp_file = "/tmp/test_simulation_report.json"
        orchestrator.export_report(temp_file)
        
        # Verify file exists and is valid JSON
        assert os.path.exists(temp_file)
        with open(temp_file, 'r') as f:
            data = json.load(f)
        
        assert "simulation_summary" in data
        assert "metrics" in data
        assert "final_state" in data
        
        # Cleanup
        os.remove(temp_file)
        
    def test_multiple_simulations_comparison(self):
        """Test running and comparing multiple simulations"""
        from evaluation.metrics import compare_simulations
        
        simulations = []
        for _ in range(2):
            orchestrator = SimulationOrchestrator(max_iterations=10)
            orchestrator.initialize()
            orchestrator.run_simulation()
            simulations.append(orchestrator.metrics)
        
        comparison = compare_simulations(simulations)
        
        assert "attack_performance" in comparison
        assert "defense_performance" in comparison
        assert "risk_assessment" in comparison
        
    def test_interactive_mode_step_by_step(self):
        """Test step-by-step iteration"""
        orchestrator = SimulationOrchestrator(max_iterations=10)
        orchestrator.initialize()
        
        # Run iterations one by one
        for i in range(5):
            if not orchestrator.is_running:
                break
            result = orchestrator.run_iteration()
            
            # Check result structure
            assert "iteration" in result
            assert "attack" in result
            assert "defense" in result
            assert "evaluation" in result
            
            # Verify iteration number
            assert result["iteration"] == i + 1


class TestIntegrationComponents:
    """Integration tests between different components"""
    
    def test_environment_agent_integration(self):
        """Test that agents can interact with environment"""
        from environment.simulator import CyberEnvironment
        from agents.red_team import RedTeamAgent
        from graph.attack_graph import AttackGraph
        
        # Initialize
        env = CyberEnvironment()
        env.initialize()
        
        agent = RedTeamAgent()
        graph = AttackGraph()
        graph.build_from_state(env.get_current_state())
        
        # Generate attack
        action = agent.generate_attack_plan(env.get_current_state(), graph)
        
        # Apply to environment
        success, message = env.apply_attack(action)
        
        # Verify interaction worked
        assert action.target != ""
        assert isinstance(success, bool)
        assert isinstance(message, str)
        
    def test_memory_system_integration(self):
        """Test memory system works throughout simulation"""
        from memory.short_term import ShortTermMemory
        from memory.long_term import LongTermMemory
        
        stm = ShortTermMemory()
        ltm = LongTermMemory()
        
        # Simulate some events
        stm.update_iteration(1)
        stm.add_threat("Test", ["asset1"], "High")
        stm.add_compromise("asset1")
        
        # Verify short-term memory
        assert len(stm.get_active_threats()) == 1
        assert len(stm.get_compromised_assets()) == 1
        
        # Record in long-term
        ltm.record_attack_outcome(["CVE-1"], "asset1", True, True, 5.0)
        ltm.record_defense_outcome("Patch", "asset1", 0.8, 1.0)
        
        # Verify long-term memory
        red_perf = ltm.get_agent_performance("red_team")
        blue_perf = ltm.get_agent_performance("blue_team")
        
        assert red_perf["total_attacks"] == 1
        assert blue_perf["total_defenses"] == 1

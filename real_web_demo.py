#!/usr/bin/env python3
"""
Real Web Application Attack/Defense Demo

This script demonstrates the Red Team vs Blue Team simulation
against a real vulnerable web application.

Usage:
    1. Terminal 1: python vulnerable_app/app.py
    2. Terminal 2: python real_web_demo.py
"""

import sys
import time
import json
from typing import Dict, List, Any

# Import the real attack/defense engines
from agents.real_attack_engine import RealAttackEngine
from agents.real_defense_engine import RealDefenseEngine
from agents.judge import JudgeAgent


class RealWebSimulation:
    """Orchestrates real attack/defense against a web application"""
    
    def __init__(self, target_url: str = "http://localhost:5000"):
        self.target_url = target_url
        self.red_team = RealAttackEngine(target_url)
        self.blue_team = RealDefenseEngine("vulnerable_app/vulnerable_app.log")
        self.judge = JudgeAgent("Judge_RealWeb")
        
        self.iteration = 0
        self.max_iterations = 10
        self.results = {
            "attacks": [],
            "defenses": [],
            "evaluations": []
        }
    
    def run_single_iteration(self) -> Dict:
        """Run a single attack/defense iteration"""
        self.iteration += 1
        print(f"\n{'='*80}")
        print(f"ITERATION {self.iteration}/{self.max_iterations}")
        print(f"{'='*80}\n")
        
        iteration_result = {
            "iteration": self.iteration,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "attacks": [],
            "defenses": [],
            "evaluation": {}
        }
        
        # === RED TEAM PHASE ===
        print("\n>>> RED TEAM ATTACK PHASE <<<\n")
        
        # Phase 1: Vulnerability Scanning
        print("[Red Team] Phase 1: Scanning for vulnerabilities...")
        vuln_results = self.red_team.run_full_assessment()
        
        vulnerable_endpoints = [r for r in vuln_results if r.get("vulnerable")]
        
        print(f"\n[Red Team] Vulnerability Scan Results:")
        print("-" * 60)
        for result in vuln_results:
            status = "✓ VULNERABLE" if result.get("vulnerable") else "✗ Not Found"
            print(f"  {result['vulnerability']}: {status}")
            if result.get("payload"):
                print(f"    Payload: {result['payload']}")
            if result.get("extracted_data"):
                print(f"    Extracted Data: {result['extracted_data']}")
        print("-" * 60)
        
        iteration_result["attacks"] = vuln_results
        
        # === BLUE TEAM PHASE ===
        print("\n>>> BLUE TEAM DEFENSE PHASE <<<\n")
        
        # Wait a moment for logs to be written
        time.sleep(1)
        
        # Phase 1: Log Analysis
        print("[Blue Team] Phase 1: Analyzing web server logs...")
        threats = self.blue_team.analyze_logs()
        
        print(f"\n[Blue Team] Threat Detection Results:")
        print("-" * 60)
        if threats:
            for threat in threats:
                print(f"  Threat: {threat['type']}")
                print(f"  Source: {threat['source']}")
                print(f"  Severity: {threat['severity']}")
                print(f"  Confidence: {threat['confidence']:.2%}")
                print(f"  Timestamp: {threat['timestamp']}")
                print(f"  Pattern: {threat['pattern_matched'][:50]}...")
                print()
        else:
            print("  No threats detected yet...")
        print("-" * 60)
        
        # Phase 2: Defense Planning
        print("[Blue Team] Phase 2: Generating defense plan...")
        defense_plan = self.blue_team.generate_defense_plan(threats)
        
        print(f"\n[Blue Team] Defense Actions Recommended:")
        print("-" * 60)
        if defense_plan:
            for defense in defense_plan:
                print(f"  Action: {defense['action']}")
                print(f"  Target: {defense['target']}")
                print(f"  Priority: {defense['priority']}")
                print()
        else:
            print("  No specific defenses required")
        print("-" * 60)
        
        # Phase 3: Apply Defenses
        print("[Blue Team] Phase 3: Applying defenses...")
        applied_defenses = []
        for defense in defense_plan:
            result = self.blue_team.apply_defense(defense)
            applied_defenses.append(result)
            print(f"\n  Applied: {result['description']}")
            print(f"  Status: {result['status']}")
            if result['manual_steps']:
                print(f"  Implementation Steps:")
                for step in result['manual_steps']:
                    print(f"    - {step}")
        
        iteration_result["defenses"] = applied_defenses
        
        # === JUDGE EVALUATION PHASE ===
        print("\n>>> JUDGE EVALUATION PHASE <<<\n")
        
        evaluation = self._evaluate_iteration(
            vulnerable_endpoints,
            threats,
            defense_plan
        )
        
        print("[Judge] Iteration Evaluation:")
        print("-" * 60)
        print(f"  Red Team Score: {evaluation['red_team_score']}/10")
        print(f"  Blue Team Score: {evaluation['blue_team_score']}/10")
        print(f"  Detection Rate: {evaluation['detection_rate']:.2%}")
        print(f"  Residual Risk: {evaluation['residual_risk']}")
        print(f"\n  Red Team Success: {evaluation['red_team_success']}")
        print(f"  Blue Team Success: {evaluation['blue_team_success']}")
        print(f"\n  Recommendations:")
        for rec in evaluation['recommendations']:
            print(f"    - {rec}")
        print("-" * 60)
        
        iteration_result["evaluation"] = evaluation
        
        # Store results
        self.results["attacks"].extend(vuln_results)
        self.results["defenses"].extend(applied_defenses)
        self.results["evaluations"].append(evaluation)
        
        return iteration_result
    
    def _evaluate_iteration(
        self, 
        vulnerabilities: List[Dict], 
        threats: List[Dict], 
        defenses: List[Dict]
    ) -> Dict:
        """Evaluate the effectiveness of attack and defense"""
        
        # Calculate Red Team score
        red_team_score = 0
        for vuln in vulnerabilities:
            if vuln.get("vulnerable"):
                severity_map = {"Critical": 10, "High": 7, "Medium": 5, "Low": 3}
                red_team_score += severity_map.get(vuln.get("severity", "Low"), 3)
        red_team_score = min(red_team_score, 10)
        
        # Calculate Blue Team score
        blue_team_score = 0
        detected_threats = len(threats)
        applied_defenses = len(defenses)
        
        if detected_threats > 0:
            blue_team_score += 3
        if applied_defenses > 0:
            blue_team_score += 4
        if applied_defenses >= detected_threats and detected_threats > 0:
            blue_team_score += 3
        
        # Calculate detection rate
        total_vulns = len(vulnerabilities)
        detection_rate = detected_threats / total_vulns if total_vulns > 0 else 1.0
        
        # Determine success
        red_team_success = red_team_score > 5
        blue_team_success = blue_team_score > 5
        
        # Calculate residual risk
        if red_team_score > 8 and not blue_team_success:
            residual_risk = "Critical"
        elif red_team_score > 5 and blue_team_score < 7:
            residual_risk = "High"
        elif red_team_score > 0 and blue_team_score > 0:
            residual_risk = "Medium"
        else:
            residual_risk = "Low"
        
        # Generate recommendations
        recommendations = []
        if not detected_threats:
            recommendations.append("Improve log monitoring coverage")
        if red_team_score > 7:
            recommendations.append("Implement additional security controls")
        if not defenses:
            recommendations.append("Establish automated response procedures")
        if detection_rate < 0.8:
            recommendations.append("Enhance threat detection signatures")
        
        return {
            "red_team_score": red_team_score,
            "blue_team_score": blue_team_score,
            "detection_rate": detection_rate,
            "red_team_success": red_team_success,
            "blue_team_success": blue_team_success,
            "residual_risk": residual_risk,
            "recommendations": recommendations
        }
    
    def run_full_simulation(self) -> Dict:
        """Run the complete simulation"""
        print("\n" + "="*80)
        print("REAL WEB APPLICATION RED TEAM vs BLUE TEAM SIMULATION")
        print("="*80)
        print(f"\nTarget: {self.target_url}")
        print(f"Max Iterations: {self.max_iterations}")
        print("\n⚠️  WARNING: This demo uses a vulnerable test application!")
        print("   Only run this against applications you own and control.")
        print("\n" + "="*80 + "\n")
        
        time.sleep(2)
        
        for i in range(self.max_iterations):
            if i > 0:
                # Give Blue Team time between attacks
                print("\n[SYSTEM] Waiting for Blue Team analysis...")
                time.sleep(3)
            
            self.run_single_iteration()
        
        # Generate final report
        return self.generate_report()
    
    def generate_report(self) -> Dict:
        """Generate comprehensive simulation report"""
        print("\n" + "="*80)
        print("SIMULATION COMPLETE - FINAL REPORT")
        print("="*80 + "\n")
        
        # Aggregate statistics
        total_attacks = len([a for a in self.results["attacks"] if a.get("vulnerable")])
        total_vulns = len(self.results["attacks"])
        total_threats = len(self.blue_team.get_active_threats())
        total_defenses = len(self.blue_team.get_active_defenses())
        
        avg_red_score = sum(e["red_team_score"] for e in self.results["evaluations"]) / len(self.results["evaluations"])
        avg_blue_score = sum(e["blue_team_score"] for e in self.results["evaluations"]) / len(self.results["evaluations"])
        
        report = {
            "simulation_summary": {
                "total_iterations": self.iteration,
                "target": self.target_url,
                "vulnerabilities_found": total_vulns,
                "successful_attacks": total_attacks,
                "threats_detected": total_threats,
                "defenses_applied": total_defenses,
                "avg_red_team_score": round(avg_red_score, 2),
                "avg_blue_team_score": round(avg_blue_score, 2),
            },
            "attack_summary": {
                "vulnerabilities_discovered": [
                    v["vulnerability"] for v in self.results["attacks"] if v.get("vulnerable")
                ],
                "critical_exploits": len([
                    v for v in self.results["attacks"] 
                    if v.get("vulnerable") and v.get("severity") == "Critical"
                ]),
                "high_severity_exploits": len([
                    v for v in self.results["attacks"] 
                    if v.get("vulnerable") and v.get("severity") == "High"
                ]),
            },
            "defense_summary": {
                "detection_rate": f"{(total_threats / total_vulns * 100):.1f}%" if total_vulns > 0 else "N/A",
                "threats_by_type": self._aggregate_threats_by_type(),
                "defenses_by_action": self._aggregate_defenses_by_action(),
            },
            "recommendations": self._generate_final_recommendations()
        }
        
        print("SIMULATION SUMMARY")
        print("-" * 60)
        print(f"  Total Iterations: {report['simulation_summary']['total_iterations']}")
        print(f"  Target URL: {report['simulation_summary']['target']}")
        print(f"  Vulnerabilities Found: {report['simulation_summary']['vulnerabilities_found']}")
        print(f"  Successful Attacks: {report['simulation_summary']['successful_attacks']}")
        print(f"  Threats Detected: {report['simulation_summary']['threats_detected']}")
        print(f"  Defenses Applied: {report['simulation_summary']['defenses_applied']}")
        print(f"  Avg Red Team Score: {report['simulation_summary']['avg_red_team_score']}/10")
        print(f"  Avg Blue Team Score: {report['simulation_summary']['avg_blue_team_score']}/10")
        
        print("\nATTACK SUMMARY")
        print("-" * 60)
        print(f"  Vulnerabilities Discovered: {', '.join(report['attack_summary']['vulnerabilities_discovered'])}")
        print(f"  Critical Exploits: {report['attack_summary']['critical_exploits']}")
        print(f"  High Severity Exploits: {report['attack_summary']['high_severity_exploits']}")
        
        print("\nDEFENSE SUMMARY")
        print("-" * 60)
        print(f"  Detection Rate: {report['defense_summary']['detection_rate']}")
        print(f"\n  Threats by Type:")
        for threat_type, count in report['defense_summary']['threats_by_type'].items():
            print(f"    - {threat_type}: {count}")
        print(f"\n  Defenses Applied:")
        for action, count in report['defense_summary']['defenses_by_action'].items():
            print(f"    - {action}: {count}")
        
        print("\nFINAL RECOMMENDATIONS")
        print("-" * 60)
        for i, rec in enumerate(report['recommendations'], 1):
            print(f"  {i}. {rec}")
        
        print("\n" + "="*80)
        
        # Save report to file
        report_file = "real_web_simulation_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\nFull report saved to: {report_file}")
        
        return report
    
    def _aggregate_threats_by_type(self) -> Dict[str, int]:
        """Aggregate threats by type"""
        threats = {}
        for threat in self.blue_team.get_active_threats():
            threat_type = threat["type"]
            threats[threat_type] = threats.get(threat_type, 0) + 1
        return threats
    
    def _aggregate_defenses_by_action(self) -> Dict[str, int]:
        """Aggregate defenses by action type"""
        defenses = {}
        for defense in self.blue_team.get_active_defenses():
            action = defense["action"]
            defenses[action] = defenses.get(action, 0) + 1
        return defenses
    
    def _generate_final_recommendations(self) -> List[str]:
        """Generate final security recommendations"""
        recommendations = []
        
        # Analyze vulnerabilities
        critical_vulns = [v for v in self.results["attacks"] 
                         if v.get("vulnerable") and v.get("severity") == "Critical"]
        
        if critical_vulns:
            recommendations.append(f"IMMEDIATE: Patch {len(critical_vulns)} critical vulnerabilities")
        
        # Check detection rate
        total_vulns = len(self.results["attacks"])
        detected = len(self.blue_team.get_active_threats())
        if total_vulns > 0 and detected / total_vulns < 0.8:
            recommendations.append("Improve threat detection capabilities - <80% detection rate")
        
        # Check for common vulnerabilities
        vuln_types = set(v.get("vulnerability") for v in self.results["attacks"] if v.get("vulnerable"))
        if "SQL Injection" in vuln_types:
            recommendations.append("Implement parameterized queries and input validation")
        if "Cross-Site Scripting (XSS)" in vuln_types:
            recommendations.append("Enable output encoding and Content Security Policy headers")
        if "Command Injection" in vuln_types:
            recommendations.append("Remove dangerous functions and implement command whitelisting")
        if "Directory Traversal" in vuln_types:
            recommendations.append("Implement path validation and access controls")
        
        # General recommendations
        recommendations.append("Deploy Web Application Firewall (WAF)")
        recommendations.append("Implement rate limiting on authentication endpoints")
        recommendations.append("Enable comprehensive logging and monitoring")
        recommendations.append("Conduct regular security assessments")
        
        return recommendations


def main():
    """Main entry point"""
    print("""
    ╔═══════════════════════════════════════════════════════════════════════════════════╗
    ║                                                                     ║
    ║    ░░░ █▀█   █▀▀ █ ▀█   █▀▀   ░░░ ░░░  █▀▀ █ ▀█   █▀▀         ║
    ║   ░░   █▄▄█  █▄▄ █ ▀█   █▄▄  ░░   ░░  █▄▄ █ ▀█   █▄▄          ║
    ║                                                                     ║
    ║          REAL WEB APPLICATION SIMULATION                           ║
    ║                                                                     ║
    ╚════════════════════════════════════════════════════════════════════════════════════╝
    """)
    
    print("\nBefore running this demo:")
    print("1. Open a new terminal")
    print("2. Navigate to: cd vulnerable_app")
    print("3. Start the vulnerable app: python app.py")
    print("4. The app will run on http://localhost:5000")
    print("\nThen return here and run this script.")
    print("\nPress Enter when ready...")
    input()
    
    # Check if target is accessible
    import requests
    try:
        response = requests.get("http://localhost:5000", timeout=5)
        print("✓ Target is accessible!")
    except Exception as e:
        print(f"✗ Cannot connect to target: {e}")
        print("\nPlease start the vulnerable app first:")
        print("  cd vulnerable_app")
        print("  python app.py")
        sys.exit(1)
    
    # Run the simulation
    simulation = RealWebSimulation("http://localhost:5000")
    report = simulation.run_full_simulation()
    
    print("\n\nSimulation complete! Check the generated report file for full details.")


if __name__ == "__main__":
    main()

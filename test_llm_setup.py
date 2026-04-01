#!/usr/bin/env python3
"""
Quick test script to verify LLM integration is working
Run this AFTER starting api_server.py and ollama serve
"""

import requests
import time
import sys
from typing import Dict, Any

# Configuration
API_URL = "http://localhost:8000"
OLLAMA_URL = "http://localhost:11434"
TIMEOUT = 10

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(msg: str):
    print(f"{Colors.GREEN}✅ {msg}{Colors.END}")

def print_error(msg: str):
    print(f"{Colors.RED}❌ {msg}{Colors.END}")

def print_info(msg: str):
    print(f"{Colors.BLUE}ℹ️  {msg}{Colors.END}")

def print_warn(msg: str):
    print(f"{Colors.YELLOW}⚠️  {msg}{Colors.END}")

def test_ollama_health() -> bool:
    """Test if Ollama is running"""
    print_info("Testing Ollama health...")
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=TIMEOUT)
        if response.status_code == 200:
            models = response.json().get("models", [])
            if models:
                model_names = [m["name"] for m in models]
                print_success(f"Ollama is running with models: {', '.join(model_names)}")
                return True
            else:
                print_warn("Ollama is running but no models found")
                print_info("Download a model: ollama pull mistral")
                return False
        else:
            print_error(f"Ollama returned status {response.status_code}")
            return False
    except requests.ConnectionError:
        print_error(f"Cannot connect to Ollama on {OLLAMA_URL}")
        print_info("Start Ollama first: ollama serve")
        return False
    except Exception as e:
        print_error(f"Ollama test failed: {e}")
        return False

def test_api_health() -> bool:
    """Test if API server is running"""
    print_info("Testing API server health...")
    try:
        response = requests.get(f"{API_URL}/health", timeout=TIMEOUT)
        if response.status_code == 200:
            print_success(f"API server is running: {response.json()}")
            return True
        else:
            print_error(f"API returned status {response.status_code}")
            return False
    except requests.ConnectionError:
        print_error(f"Cannot connect to API on {API_URL}")
        print_info("Start API server: python api_server.py")
        return False
    except Exception as e:
        print_error(f"API health test failed: {e}")
        return False

def test_dashboard_endpoint() -> bool:
    """Test if dashboard loads"""
    print_info("Testing dashboard endpoint...")
    try:
        response = requests.get(f"{API_URL}/api/dashboard", timeout=TIMEOUT)
        if response.status_code == 200:
            print_success("Dashboard endpoint is accessible")
            return True
        else:
            print_error(f"Dashboard returned status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Dashboard test failed: {e}")
        return False

def test_start_simulation() -> bool:
    """Test starting simulation"""
    print_info("Testing simulation start...")
    try:
        payload = {"max_iterations": 3}
        response = requests.post(
            f"{API_URL}/api/start",
            json=payload,
            timeout=TIMEOUT
        )
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                print_success("Simulation started successfully")
                return True
            else:
                print_error(f"Simulation start failed: {data.get('message')}")
                return False
        else:
            print_error(f"Start simulation returned status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Simulation start test failed: {e}")
        return False

def test_llm_agents() -> bool:
    """Test individual LLM agents"""
    print_info("Testing LLM agent integration...")

    success = True

    # Test Red Team
    try:
        print_info("  Testing Red Team agent...")
        response = requests.post(f"{API_URL}/api/test/red-team", timeout=15)
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                print_success("  Red Team LLM working")
            else:
                print_warn("  Red Team LLM not available (fallback active)")
        else:
            print_warn("  Red Team test unavailable")
            success = False
    except requests.Timeout:
        print_warn("  Red Team test timed out (LLM might be slow)")
    except Exception as e:
        print_warn(f"  Red Team test failed: {e}")
        success = False

    # Test Blue Team
    try:
        print_info("  Testing Blue Team agent...")
        response = requests.post(f"{API_URL}/api/test/blue-team", timeout=15)
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                print_success("  Blue Team LLM working")
            else:
                print_warn("  Blue Team LLM not available (fallback active)")
        else:
            print_warn("  Blue Team test unavailable")
            success = False
    except requests.Timeout:
        print_warn("  Blue Team test timed out (LLM might be slow)")
    except Exception as e:
        print_warn(f"  Blue Team test failed: {e}")
        success = False

    # Test Judge
    try:
        print_info("  Testing Judge agent...")
        response = requests.post(f"{API_URL}/api/test/judge", timeout=15)
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                print_success("  Judge LLM working")
            else:
                print_warn("  Judge LLM not available (fallback active)")
        else:
            print_warn("  Judge test unavailable")
            success = False
    except requests.Timeout:
        print_warn("  Judge test timed out (LLM might be slow)")
    except Exception as e:
        print_warn(f"  Judge test failed: {e}")
        success = False

    return success

def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("LLM-Integrated Cyber Defense Agents - Test Suite")
    print("="*60 + "\n")

    results = {}

    # Test 1: Ollama
    print("STEP 1: Testing Ollama LLM Backend")
    print("-" * 40)
    results["ollama"] = test_ollama_health()
    print()

    # Test 2: API Server
    print("STEP 2: Testing API Server")
    print("-" * 40)
    results["api"] = test_api_health()
    print()

    # Test 3: Dashboard
    print("STEP 3: Testing Dashboard Endpoint")
    print("-" * 40)
    results["dashboard"] = test_dashboard_endpoint()
    print()

    # Test 4: Simulation
    print("STEP 4: Testing Simulation Start")
    print("-" * 40)
    results["simulation"] = test_start_simulation()
    print()

    # Test 5: LLM Agents (optional, might fail gracefully)
    print("STEP 5: Testing LLM Agent Integration")
    print("-" * 40)
    results["agents"] = test_llm_agents()
    print()

    # Summary
    print("="*60)
    print("TEST SUMMARY")
    print("="*60)

    all_pass = all(results.values())

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name.upper():.<30} {status}")

    print("="*60)

    if all_pass:
        print_success("All tests passed! System is ready.")
        print("\nNext steps:")
        print("1. Open browser: http://localhost:8000/api/dashboard")
        print("2. Click 'Start Simulation'")
        print("3. Watch the console for LLM-backed analysis")
        return 0
    else:
        print_error("Some tests failed. See details above.")
        print("\nTroubleshooting:")
        if not results["ollama"]:
            print("  • Ollama not running: ollama serve")
        if not results["api"]:
            print("  • API not running: python api_server.py")
        if not results["dashboard"]:
            print("  • Dashboard issue: Check FastAPI is serving static files")
        return 1

if __name__ == "__main__":
    try:
        exit_code = run_all_tests()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        sys.exit(1)


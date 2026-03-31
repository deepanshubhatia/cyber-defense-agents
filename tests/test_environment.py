import pytest
from datetime import datetime
from environment.state import (
    Asset, Vulnerability, LogEntry, AttackAction, DefenseAction,
    SystemState, AssetStatus, AttackSeverity
)


class TestAsset:
    def test_asset_creation(self):
        asset = Asset(
            id="test_server",
            name="Test Server",
            tech="Apache 2.4",
            open_ports=[80, 443],
            criticality=8,
            connected_to=["db_server"]
        )
        
        assert asset.id == "test_server"
        assert asset.status == AssetStatus.SECURE
        assert asset.criticality == 8
        
    def test_asset_status_change(self):
        asset = Asset(id="test", name="Test", tech="Linux")
        asset.status = AssetStatus.COMPROMISED
        assert asset.status == AssetStatus.COMPROMISED


class TestVulnerability:
    def test_vulnerability_creation(self):
        vuln = Vulnerability(
            cve="CVE-2021-1234",
            component="test_server",
            severity=9.8,
            type="Path Traversal"
        )
        
        assert vuln.cve == "CVE-2021-1234"
        assert vuln.severity == 9.8
        assert vuln.exploitable == True
        assert vuln.patched == False
        
    def test_vulnerability_patch(self):
        vuln = Vulnerability(
            cve="CVE-2021-1234",
            component="test",
            severity=9.8,
            type="Test"
        )
        vuln.patched = True
        vuln.exploitable = False
        
        assert vuln.patched == True
        assert vuln.exploitable == False


class TestLogEntry:
    def test_log_entry_creation(self):
        log = LogEntry(
            timestamp=datetime.now(),
            asset_id="test_server",
            event="Suspicious activity",
            severity=AttackSeverity.HIGH,
            raw_log="Raw log data"
        )
        
        assert log.asset_id == "test_server"
        assert log.severity == AttackSeverity.HIGH


class TestSystemState:
    def test_state_creation(self):
        state = SystemState()
        assert state.iteration == 0
        assert len(state.assets) == 0
        
    def test_add_asset(self):
        state = SystemState()
        asset = Asset(id="test", name="Test", tech="Linux")
        state.assets["test"] = asset
        
        assert state.get_asset("test") == asset
        assert state.get_asset("nonexistent") is None
        
    def test_compromise_asset(self):
        state = SystemState()
        asset = Asset(id="test", name="Test", tech="Linux")
        state.assets["test"] = asset
        
        state.compromise_asset("test")
        
        assert asset.status == AssetStatus.COMPROMISED
        assert "test" in state.compromised_assets
        assert state.is_compromised("test")
        
    def test_patch_vulnerability(self):
        state = SystemState()
        vuln = Vulnerability(
            cve="CVE-2021-1234",
            component="test",
            severity=9.8,
            type="Test"
        )
        state.vulnerabilities.append(vuln)
        
        state.patch_vulnerability("CVE-2021-1234")
        
        assert vuln.patched == True
        assert vuln.exploitable == False
        
    def test_get_vulnerabilities_for_asset(self):
        state = SystemState()
        vuln1 = Vulnerability(cve="CVE-1", component="asset1", severity=9.0, type="Test")
        vuln2 = Vulnerability(cve="CVE-2", component="asset1", severity=8.0, type="Test")
        vuln3 = Vulnerability(cve="CVE-3", component="asset2", severity=7.0, type="Test")
        
        state.vulnerabilities.extend([vuln1, vuln2, vuln3])
        
        asset_vulns = state.get_vulnerabilities_for_asset("asset1")
        assert len(asset_vulns) == 2
        
    def test_is_fully_compromised(self):
        state = SystemState()
        state.assets["asset1"] = Asset(id="asset1", name="Asset 1", tech="Linux")
        state.assets["asset2"] = Asset(id="asset2", name="Asset 2", tech="Linux")
        
        assert state.is_fully_compromised() == False
        
        state.compromise_asset("asset1")
        state.compromise_asset("asset2")
        
        assert state.is_fully_compromised() == True
        
    def test_is_fully_secured(self):
        state = SystemState()
        vuln1 = Vulnerability(cve="CVE-1", component="test", severity=9.0, type="Test")
        vuln2 = Vulnerability(cve="CVE-2", component="test", severity=8.0, type="Test")
        
        state.vulnerabilities.extend([vuln1, vuln2])
        
        assert state.is_fully_secured() == False
        
        state.patch_vulnerability("CVE-1")
        state.patch_vulnerability("CVE-2")
        
        assert state.is_fully_secured() == True

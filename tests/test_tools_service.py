"""Test tools service API responses."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "services" / "tools-service"))

from tools_service.deployments import get_recent_deployments
from tools_service.logs import query_logs
from tools_service.runbooks import get_runbook


def test_runbook_returns_steps():
    result = get_runbook("http_5xx_spike")
    assert "steps" in result
    assert len(result["steps"]) > 0
    assert "owner_team" in result


def test_deployments_returns_correct_count():
    result = get_recent_deployments("payment-api", limit=3)
    assert "deployments" in result
    assert len(result["deployments"]) == 3


def test_deployments_correct_service():
    result = get_recent_deployments("user-service", limit=1)
    assert result["deployments"][0]["service"] == "user-service"


def test_logs_returns_error_signals():
    result = query_logs("payment-api", minutes=15)
    assert "error_signals" in result
    assert len(result["error_signals"]) > 0
    assert result["service"] == "payment-api"
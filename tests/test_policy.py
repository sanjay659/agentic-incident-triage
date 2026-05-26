"""Test policy engine — the governance layer."""
import sys
from pathlib import Path

# Add workflow service to path
sys.path.insert(0, str(Path(__file__).parent.parent / "services" / "workflow-service"))

from shared.models import TriageDecision
from workflow_service.policy import classify_action, needs_approval


def _make_decision(severity="high", confidence=0.85) -> TriageDecision:
    return TriageDecision(
        severity=severity,
        probable_cause="test cause",
        recommended_actions=["test"],
        confidence=confidence,
    )


# ─── classify_action tests ───
def test_classify_rollback():
    assert classify_action("Rollback the last deployment") == "rollback_deployment"


def test_classify_restart():
    assert classify_action("Restart the payment-api service") == "restart_service"


def test_classify_ticket():
    assert classify_action("Create a Jira ticket for tracking") == "create_ticket"


def test_classify_notify():
    assert classify_action("Notify the SRE team via Slack") == "notify_team"


def test_classify_diagnostics():
    assert classify_action("Check recent deployment logs") == "gather_diagnostics"


def test_classify_unknown_defaults_to_safe():
    assert classify_action("Do something random") == "gather_diagnostics"


# ─── needs_approval tests ───
def test_risky_action_always_needs_approval():
    decision = _make_decision(confidence=0.95)
    assert needs_approval("restart_service", decision, "prod") is True
    assert needs_approval("rollback_deployment", decision, "dev") is True


def test_safe_action_no_approval():
    decision = _make_decision(confidence=0.85)
    assert needs_approval("create_ticket", decision, "prod") is False
    assert needs_approval("notify_team", decision, "prod") is False


def test_low_confidence_always_needs_approval():
    decision = _make_decision(confidence=0.5)
    assert needs_approval("create_ticket", decision, "dev") is True
    assert needs_approval("gather_diagnostics", decision, "dev") is True


def test_safe_action_in_dev_no_approval():
    decision = _make_decision(severity="high", confidence=0.85)
    assert needs_approval("gather_diagnostics", decision, "dev") is False
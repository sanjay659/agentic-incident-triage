"""Test shared models — validate data shapes."""
import pytest
from shared.models import (
    ActionResult,
    IncidentEvent,
    TriageDecision,
    WorkflowResult,
)


def test_incident_event_valid():
    event = IncidentEvent(
        event_id="test-001",
        service="payment-api",
        timestamp="2026-05-18T10:00:00Z",
        summary="Test alert",
    )
    assert event.event_id == "test-001"
    assert event.environment == "prod"  # default


def test_incident_event_invalid_environment():
    with pytest.raises(Exception):
        IncidentEvent(
            event_id="test-002",
            service="api",
            timestamp="2026-05-18T10:00:00Z",
            summary="Test",
            environment="staging",  # not in Literal
        )


def test_triage_decision_valid():
    decision = TriageDecision(
        severity="high",
        probable_cause="deployment issue",
        recommended_actions=["rollback", "check logs"],
        confidence=0.85,
        requires_approval=True,
    )
    assert decision.severity == "high"
    assert len(decision.recommended_actions) == 2


def test_triage_decision_confidence_bounds():
    with pytest.raises(Exception):
        TriageDecision(
            severity="low",
            probable_cause="test",
            recommended_actions=[],
            confidence=1.5,  # out of bounds
        )


def test_workflow_result_structure():
    result = WorkflowResult(
        correlation_id="test-001",
        workflow_status="completed",
        actions_taken=[
            ActionResult(action_type="create_ticket", status="executed", message="Done"),
        ],
    )
    assert result.workflow_status == "completed"
    assert len(result.actions_taken) == 1
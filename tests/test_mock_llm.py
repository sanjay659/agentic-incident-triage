"""Test mock LLM — ensures baseline behavior."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "services" / "agent-service"))

from agent_service.llm.mock import MockLLM
from shared.models import IncidentEvent


def _make_event(summary: str) -> IncidentEvent:
    return IncidentEvent(
        event_id="test-001",
        service="test-service",
        timestamp="2026-05-18T10:00:00Z",
        summary=summary,
    )


def test_5xx_returns_high_severity():
    llm = MockLLM()
    event = _make_event("HTTP 500/5xx spike detected")
    decision = asyncio.run(llm.triage(event, {}))
    assert decision.severity == "high"
    assert decision.confidence > 0.6


def test_unknown_returns_medium_severity():
    llm = MockLLM()
    event = _make_event("Something vague happened")
    decision = asyncio.run(llm.triage(event, {}))
    assert decision.severity == "medium"
    assert decision.confidence <= 0.6


def test_decision_has_required_fields():
    llm = MockLLM()
    event = _make_event("Test alert")
    decision = asyncio.run(llm.triage(event, {}))
    assert decision.severity is not None
    assert decision.probable_cause is not None
    assert isinstance(decision.recommended_actions, list)
    assert 0 <= decision.confidence <= 1
from shared.models import IncidentEvent, TriageDecision

from .base import LLM


class MockLLM(LLM):
    async def triage(self, event: IncidentEvent, context: dict) -> TriageDecision:
        # Simple heuristics to keep V0 working end-to-end without real LLM dependency.
        summary = (event.summary or "").lower()
        severity = "medium"
        probable = "unknown"
        actions = ["Collect more diagnostics"]

        if "5xx" in summary or "500" in summary:
            severity = "high"
            probable = "recent deployment regression or downstream dependency failure"
            actions = ["Check recent deployments", "Inspect logs for top failing endpoint", "Consider rollback if regression confirmed"]

        requires_approval = severity in ["high", "critical"]
        return TriageDecision(
            severity=severity,
            probable_cause=probable,
            recommended_actions=actions,
            confidence=0.72 if severity != "medium" else 0.55,
            requires_approval=requires_approval,
            notes="Mock decision (replace with real LLM provider)."
        )

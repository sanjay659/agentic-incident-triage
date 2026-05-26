"""Mock ticket creation (Jira/ServiceNow)."""
import uuid
from datetime import datetime, timezone


def create_ticket(correlation_id: str, severity: str, summary: str, cause: str, actions: list) -> dict:
    ticket_id = f"INC-{uuid.uuid4().hex[:8].upper()}"
    return {
        "ticket_id": ticket_id,
        "system": "ServiceNow",
        "status": "created",
        "priority": {"critical": "P1", "high": "P2", "medium": "P3", "low": "P4"}.get(severity, "P3"),
        "title": f"[Auto] {summary[:80]}",
        "description": f"Probable cause: {cause}\n\nRecommended actions:\n" + "\n".join(f"- {a}" for a in actions),
        "correlation_id": correlation_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    } 
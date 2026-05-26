"""Mock team notification (Slack/Teams)."""
from datetime import datetime, timezone


def notify_team(correlation_id: str, severity: str, service: str, summary: str, channel: str = "#sre-alerts") -> dict:
    emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(severity, "⚪")
    message = f"{emoji} [{severity.upper()}] {service}: {summary}"

    return {
        "channel": channel,
        "system": "Slack",
        "message": message,
        "status": "sent",
        "correlation_id": correlation_id,
        "sent_at": datetime.now(timezone.utc).isoformat(),
    }
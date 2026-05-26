from datetime import datetime, timedelta, timezone


def get_recent_deployments(service: str, limit: int = 5):
    now = datetime.now(timezone.utc)
    items = []
    for i in range(limit):
        items.append({
            "service": service,
            "deployment_id": f"dep-{i}",
            "version": f"v1.2.{10-i}",
            "deployed_at": (now - timedelta(minutes=10*(i+1))).isoformat() + "Z",
            "author": "ci-bot",
        })
    return {"deployments": items}
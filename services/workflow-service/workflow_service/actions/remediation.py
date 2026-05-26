"""Mock remediation actions (restart, rollback, etc.)."""
from datetime import datetime, timezone


def restart_service(service: str, environment: str) -> dict:
    return {
        "action": "restart_service",
        "service": service,
        "environment": environment,
        "status": "executed",
        "result": f"Service {service} restarted in {environment}",
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }


def rollback_deployment(service: str, environment: str, target_version: str = "previous") -> dict:
    return {
        "action": "rollback_deployment",
        "service": service,
        "environment": environment,
        "target_version": target_version,
        "status": "executed",
        "result": f"Deployment rolled back to {target_version} for {service} in {environment}",
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }
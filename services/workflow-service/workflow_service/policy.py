"""
Policy engine: decides what actions are safe to auto-execute.
This is where enterprise governance lives.
"""

from shared.models import TriageDecision

# Actions that can be auto-executed (no human needed)
SAFE_ACTIONS = {
    "create_ticket",
    "notify_team",
    "gather_diagnostics",
}

# Actions that ALWAYS require approval
RISKY_ACTIONS = {
    "restart_service",
    "rollback_deployment",
    "scale_down",
    "modify_config",
}

# Minimum confidence to auto-execute anything
MIN_CONFIDENCE_AUTO = 0.7

# Environments where auto-execution is blocked
PROTECTED_ENVIRONMENTS = {"prod"}


def classify_action(action_text: str) -> str:
    """Map agent's recommended action text to an action_type."""
    action_lower = action_text.lower()

    if any(word in action_lower for word in ["ticket", "jira", "servicenow", "incident"]):
        return "create_ticket"
    elif any(word in action_lower for word in ["notify", "alert", "slack", "teams", "email", "sre"]):
        return "notify_team"
    elif any(word in action_lower for word in ["rollback", "revert"]):
        return "rollback_deployment"
    elif any(word in action_lower for word in ["restart", "reboot"]):
        return "restart_service"
    elif any(word in action_lower for word in ["scale"]):
        return "scale_down"
    elif any(word in action_lower for word in ["diagnostic", "inspect", "check", "monitor", "investigate", "review"]):
        return "gather_diagnostics"
    else:
        return "gather_diagnostics"  # default safe action


def needs_approval(action_type: str, decision: TriageDecision, environment: str) -> bool:
    """Determine if an action needs human approval."""

    # Always approve risky actions
    if action_type in RISKY_ACTIONS:
        return True

    # Low confidence = always approve
    if decision.confidence < MIN_CONFIDENCE_AUTO:
        return True

    # Production + high severity = approve non-safe actions
    if environment in PROTECTED_ENVIRONMENTS and decision.severity in ["high", "critical"]:
        if action_type not in SAFE_ACTIONS:
            return True

    return False
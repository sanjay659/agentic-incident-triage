from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# ─── Incident Event ───
class IncidentEvent(BaseModel):
    event_id: str = Field(..., description="Unique ID for idempotency/correlation")
    source: str = Field("monitoring", description="Where the alert came from")
    service: str
    environment: Literal["dev", "test", "prod"] = "prod"
    timestamp: str
    summary: str
    details: Dict[str, Any] = Field(default_factory=dict)


# ─── Tool Result ───
class ToolResult(BaseModel):
    name: str
    data: Dict[str, Any]


# ─── Agent Triage Decision ───
class TriageDecision(BaseModel):
    severity: Literal["low", "medium", "high", "critical"]
    probable_cause: str
    recommended_actions: List[str]
    confidence: float = Field(..., ge=0.0, le=1.0)
    requires_approval: bool = False
    notes: Optional[str] = None
    correlation_id: Optional[str] = None
    policy_violations: List[str] = Field(default_factory=list)


# ─── Workflow Models (NEW) ───
class ActionRequest(BaseModel):
    """A single action the workflow should execute."""
    action_type: str          # e.g., "create_ticket", "restart_service"
    parameters: Dict[str, Any] = Field(default_factory=dict)
    requires_approval: bool = False


class ActionResult(BaseModel):
    """Result of executing a single action."""
    action_type: str
    status: Literal["executed", "pending_approval", "failed", "skipped"]
    message: str
    executed_at: Optional[str] = None


class WorkflowRequest(BaseModel):
    """Request to the workflow service."""
    correlation_id: str
    event: IncidentEvent
    decision: TriageDecision


class WorkflowResult(BaseModel):
    """Full result from workflow execution."""
    correlation_id: str
    workflow_status: Literal["completed", "partial", "pending_approval", "failed"]
    actions_taken: List[ActionResult] = Field(default_factory=list)
    pending_approvals: List[ActionRequest] = Field(default_factory=list)
    audit_summary: str = ""
    completed_at: Optional[str] = None
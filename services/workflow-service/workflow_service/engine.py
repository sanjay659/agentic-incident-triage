import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from opentelemetry import trace
from shared.metrics import MetricsCollector
from shared.models import (
    ActionRequest,
    ActionResult,
    WorkflowRequest,
    WorkflowResult,
)
from shared.tracing import traced_operation

from workflow_service.actions.notification import notify_team
from workflow_service.actions.ticket import create_ticket
from workflow_service.policy import classify_action, needs_approval

logger = logging.getLogger("workflow-engine")

APPROVAL_QUEUE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "results" / "approvals"
APPROVAL_QUEUE_DIR.mkdir(parents=True, exist_ok=True)


class WorkflowEngine:
    def __init__(self, tracer: trace.Tracer = None, metrics: MetricsCollector = None):
        self.tracer = tracer or trace.get_tracer("workflow-service")
        self.metrics = metrics

    async def execute(self, request: WorkflowRequest) -> WorkflowResult:
        decision = request.decision
        event = request.event
        correlation_id = request.correlation_id

        with traced_operation(self.tracer, "workflow.execute", {
            "correlation_id": correlation_id,
            "severity": decision.severity,
            "confidence": str(decision.confidence),
            "num_recommended_actions": str(len(decision.recommended_actions)),
        }) as span:

            actions_taken: list[ActionResult] = []
            pending_approvals: list[ActionRequest] = []

            logger.info(f"🔧 Workflow starting for {correlation_id}")

            # ─── Create ticket ───
            with traced_operation(self.tracer, "workflow.action.create_ticket"):
                ticket_result = create_ticket(
                    correlation_id=correlation_id,
                    severity=decision.severity,
                    summary=event.summary,
                    cause=decision.probable_cause,
                    actions=decision.recommended_actions,
                )
                actions_taken.append(ActionResult(
                    action_type="create_ticket",
                    status="executed",
                    message=f"Ticket {ticket_result['ticket_id']} created ({ticket_result['priority']})",
                    executed_at=ticket_result["created_at"],
                ))
                if self.metrics:
                    self.metrics.increment("actions_executed")
                logger.info(f"   🎫 Ticket: {ticket_result['ticket_id']}")

            # ─── Notify team ───
            with traced_operation(self.tracer, "workflow.action.notify_team"):
                notif_result = notify_team(
                    correlation_id=correlation_id,
                    severity=decision.severity,
                    service=event.service,
                    summary=event.summary,
                )
                actions_taken.append(ActionResult(
                    action_type="notify_team",
                    status="executed",
                    message=f"Notification sent to {notif_result['channel']}",
                    executed_at=notif_result["sent_at"],
                ))
                if self.metrics:
                    self.metrics.increment("actions_executed")
                logger.info(f"   📢 Notified: {notif_result['channel']}")

            # ─── Process recommended actions ───
            for action_text in decision.recommended_actions:
                action_type = classify_action(action_text)

                if action_type in ("create_ticket", "notify_team"):
                    continue

                with traced_operation(self.tracer, f"workflow.action.{action_type}", {
                    "action_text": action_text[:100],
                }) as action_span:

                    if needs_approval(action_type, decision, event.environment):
                        action_req = ActionRequest(
                            action_type=action_type,
                            parameters={
                                "service": event.service,
                                "environment": event.environment,
                                "description": action_text,
                            },
                            requires_approval=True,
                        )
                        pending_approvals.append(action_req)
                        actions_taken.append(ActionResult(
                            action_type=action_type,
                            status="pending_approval",
                            message=f"Requires approval: {action_text}",
                        ))
                        action_span.set_attribute("action.status", "pending_approval")
                        if self.metrics:
                            self.metrics.increment("actions_pending_approval")
                        logger.info(f"   ⏳ Pending: {action_type}")
                    else:
                        actions_taken.append(ActionResult(
                            action_type=action_type,
                            status="executed",
                            message=f"Auto-executed: {action_text}",
                            executed_at=datetime.now(timezone.utc).isoformat(),
                        ))
                        action_span.set_attribute("action.status", "executed")
                        if self.metrics:
                            self.metrics.increment("actions_executed")
                        logger.info(f"   ✅ Executed: {action_type}")

            # ─── Save approvals ───
            if pending_approvals:
                approval_file = APPROVAL_QUEUE_DIR / f"{correlation_id}.json"
                with open(approval_file, "w") as f:
                    json.dump({
                        "correlation_id": correlation_id,
                        "event": event.model_dump(),
                        "decision": decision.model_dump(),
                        "pending_actions": [a.model_dump() for a in pending_approvals],
                        "queued_at": datetime.now(timezone.utc).isoformat(),
                    }, f, indent=2, default=str)

            # ─── Status ───
            if pending_approvals and not any(
                a.status == "executed" for a in actions_taken
                if a.action_type not in ("create_ticket", "notify_team")
            ):
                workflow_status = "pending_approval"
            elif pending_approvals:
                workflow_status = "partial"
            else:
                workflow_status = "completed"

            audit = (
                f"Incident: {event.summary}\n"
                f"Severity: {decision.severity} | Confidence: {decision.confidence}\n"
                f"Actions executed: {sum(1 for a in actions_taken if a.status == 'executed')}\n"
                f"Pending approval: {len(pending_approvals)}\n"
                f"Workflow status: {workflow_status}"
            )

            span.set_attribute("workflow.status", workflow_status)
            span.set_attribute("workflow.actions_executed", sum(1 for a in actions_taken if a.status == "executed"))
            span.set_attribute("workflow.actions_pending", len(pending_approvals))

            return WorkflowResult(
                correlation_id=correlation_id,
                workflow_status=workflow_status,
                actions_taken=actions_taken,
                pending_approvals=pending_approvals,
                audit_summary=audit,
                completed_at=datetime.now(timezone.utc).isoformat(),
            )
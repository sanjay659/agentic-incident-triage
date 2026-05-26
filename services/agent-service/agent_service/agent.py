from opentelemetry import trace
from shared.config import settings
from shared.metrics import MetricsCollector
from shared.models import IncidentEvent, TriageDecision
from shared.tracing import traced_operation

from agent_service.llm.azure_openai import AzureOpenAILLM
from agent_service.llm.mock import MockLLM
from agent_service.tools_client import ToolsClient


def get_llm():
    if settings.LLM_PROVIDER == "azure_openai":
        return AzureOpenAILLM()
    return MockLLM()


class IncidentTriageAgent:
    def __init__(self, tracer: trace.Tracer = None, metrics: MetricsCollector = None):
        self.tools = ToolsClient()
        self.llm = get_llm()
        self.tracer = tracer or trace.get_tracer("agent-service")
        self.metrics = metrics

    async def run(self, event: IncidentEvent) -> TriageDecision:
        with traced_operation(self.tracer, "agent.triage", {
            "event_id": event.event_id,
            "service": event.service,
            "environment": event.environment,
        }) as span:

            # 1) Gather context via tools
            with traced_operation(self.tracer, "agent.gather_context"):
                if self.metrics:
                    with self.metrics.track_latency("tools_calls"):
                        logs = await self.tools.query_logs(event.service, minutes=15)
                        deployments = await self.tools.get_recent_deployments(event.service, limit=5)
                        runbook = await self.tools.get_runbook(issue_type="http_5xx_spike")
                else:
                    logs = await self.tools.query_logs(event.service, minutes=15)
                    deployments = await self.tools.get_recent_deployments(event.service, limit=5)
                    runbook = await self.tools.get_runbook(issue_type="http_5xx_spike")

            context = {
                "logs": logs,
                "deployments": deployments,
                "runbook": runbook,
            }

            span.add_event("context_gathered", {
                "tools_called": "logs,deployments,runbook",
            })

            # 2) Ask LLM to triage
            with traced_operation(self.tracer, "agent.llm_call", {
                "llm_provider": settings.LLM_PROVIDER,
            }) as llm_span:
                if self.metrics:
                    with self.metrics.track_latency("llm_call"):
                        decision = await self.llm.triage(event, context)
                else:
                    decision = await self.llm.triage(event, context)

                llm_span.set_attribute("severity", decision.severity)
                llm_span.set_attribute("confidence", str(decision.confidence))

            # 3) Attach correlation id
            decision.correlation_id = event.event_id

            # 4) Policy gate
            if decision.confidence < 0.6:
                decision.requires_approval = True
                decision.notes = (decision.notes or "") + " Low confidence => requires approval."
                span.add_event("policy_override", {
                    "reason": "low_confidence",
                    "confidence": str(decision.confidence),
                })

            span.set_attribute("result.severity", decision.severity)
            span.set_attribute("result.confidence", str(decision.confidence))
            span.set_attribute("result.requires_approval", str(decision.requires_approval))

            return decision
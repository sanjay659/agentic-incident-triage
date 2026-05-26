import logging

from fastapi import FastAPI, Request
from shared.logging import setup_logging
from shared.metrics import MetricsCollector
from shared.models import IncidentEvent, TriageDecision
from shared.tracing import setup_tracing

from agent_service.agent import IncidentTriageAgent

setup_logging()
logger = logging.getLogger("agent-service")
tracer = setup_tracing("agent-service")
metrics = MetricsCollector("agent-service")

app = FastAPI(title="Agent Service", version="0.1.0")
agent = IncidentTriageAgent(tracer=tracer, metrics=metrics)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def get_metrics():
    return metrics.get_summary()


@app.post("/triage", response_model=TriageDecision)
async def triage(event: IncidentEvent, request: Request):
    correlation_id = event.event_id
    metrics.increment("triage_requests")

    with metrics.track_latency("triage_total"):
        logger.info("triage_request_received", extra={"correlation_id": correlation_id})
        decision = await agent.run(event)
        logger.info("triage_request_completed", extra={"correlation_id": correlation_id})

    metrics.increment(f"severity_{decision.severity}")
    if decision.requires_approval:
        metrics.increment("requires_approval")

    return decision
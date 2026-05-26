import logging

from fastapi import FastAPI
from shared.metrics import MetricsCollector
from shared.models import WorkflowRequest, WorkflowResult
from shared.tracing import setup_tracing

from workflow_service.engine import WorkflowEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("workflow-service")
tracer = setup_tracing("workflow-service")
metrics = MetricsCollector("workflow-service")

app = FastAPI(title="Workflow Service", version="0.1.0")
engine = WorkflowEngine(tracer=tracer, metrics=metrics)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def get_metrics():
    return metrics.get_summary()


@app.post("/execute", response_model=WorkflowResult)
async def execute_workflow(request: WorkflowRequest):
    logger.info(f"📥 Workflow request: {request.correlation_id}")
    metrics.increment("workflow_requests")

    with metrics.track_latency("workflow_total"):
        result = await engine.execute(request)

    metrics.increment(f"workflow_status_{result.workflow_status}")
    return result


@app.get("/approvals")
def list_approvals():
    import json
    from pathlib import Path

    approval_dir = Path(__file__).resolve().parent.parent.parent.parent / "results" / "approvals"
    if not approval_dir.exists():
        return {"pending": []}

    pending = []
    for f in approval_dir.glob("*.json"):
        with open(f) as fh:
            pending.append(json.load(fh))

    return {"pending": pending, "count": len(pending)}
from fastapi import FastAPI

from tools_service.dashboard import router as dashboard_router
from tools_service.deployments import get_recent_deployments
from tools_service.logs import query_logs
from tools_service.runbooks import get_runbook

app = FastAPI(title="Tools Service", version="0.1.0")

# Mount dashboard
app.include_router(dashboard_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/runbooks/{issue_type}")
def runbook(issue_type: str):
    return get_runbook(issue_type)


@app.get("/deployments/recent")
def deployments(service: str, limit: int = 5):
    return get_recent_deployments(service, limit)


@app.get("/logs/query")
def logs(service: str, minutes: int = 15):
    return query_logs(service, minutes)
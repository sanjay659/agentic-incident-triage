import httpx
from shared.config import settings


class ToolsClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or settings.TOOLS_BASE_URL

    async def get_runbook(self, issue_type: str) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(f"{self.base_url}/runbooks/{issue_type}")
            r.raise_for_status()
            return r.json()

    async def get_recent_deployments(self, service: str, limit: int = 5) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(f"{self.base_url}/deployments/recent", params={"service": service, "limit": limit})
            r.raise_for_status()
            return r.json()

    async def query_logs(self, service: str, minutes: int = 15) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(f"{self.base_url}/logs/query", params={"service": service, "minutes": minutes})
            r.raise_for_status()
            return r.json()
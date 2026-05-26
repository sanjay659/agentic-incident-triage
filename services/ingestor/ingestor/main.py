import asyncio
import json
import uuid
from datetime import datetime, timezone

import httpx

AGENT_URL = "http://localhost:8000/triage"


async def main():
    event = {
        "event_id": str(uuid.uuid4()),
        "source": "mock-monitor",
        "service": "payment-api",
        "environment": "prod",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "summary": "HTTP 500/5xx spike detected for payment-api",
        "details": {"region": "eastus", "error_rate": 12.5}
    }

    print("📨 Sending incident to Agent Service...")
    print("⏳ Waiting for GPT-4.1 to analyze (may take 10-30 seconds)...\n")

    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(AGENT_URL, json=event)
        r.raise_for_status()
        print("✅ Triage Decision:\n")
        print(json.dumps(r.json(), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
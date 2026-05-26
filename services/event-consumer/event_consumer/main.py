import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import httpx
from azure.eventhub import EventHubConsumerClient, TransportType
from shared.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("event-consumer")

AGENT_URL = f"{settings.AGENT_BASE_URL}/triage"
WORKFLOW_URL = "http://localhost:8002/execute"
RESULTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)

processed_ids: set[str] = set()


def save_result(event_id: str, full_result: dict):
    output_file = RESULTS_DIR / f"{event_id}.json"
    with open(output_file, "w") as f:
        json.dump(full_result, f, indent=2, default=str)
    logger.info(f"💾 Full result saved: {output_file.name}")


async def call_agent(event_data: dict) -> dict:
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(AGENT_URL, json=event_data)
        r.raise_for_status()
        return r.json()


async def call_workflow(correlation_id: str, event_data: dict, decision: dict) -> dict:
    payload = {
        "correlation_id": correlation_id,
        "event": event_data,
        "decision": decision,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.post(WORKFLOW_URL, json=payload)
        r.raise_for_status()
        return r.json()


def on_event(partition_context, event):
    if event is None:
        return

    try:
        body = event.body_as_str()
        event_data = json.loads(body)
        event_id = event_data.get("event_id", "unknown")

        if event_id in processed_ids:
            logger.info(f"⏭️ Skipping duplicate: {event_id}")
            partition_context.update_checkpoint(event)
            return

        logger.info(f"\n{'='*60}")
        logger.info(f"📨 Event received: {event_id}")
        logger.info(f"   Service: {event_data.get('service')}")
        logger.info(f"   Summary: {event_data.get('summary')}")

        # ─── Phase 1: AI DECIDES ───
        logger.info("🤖 Phase 1: Agent analyzing (GPT-4.1)...")
        decision = asyncio.run(call_agent(event_data))
        logger.info(f"   Severity:   {decision.get('severity')}")
        logger.info(f"   Confidence: {decision.get('confidence')}")

        # ─── Phase 2: WORKFLOW EXECUTES ───
        logger.info("⚙️ Phase 2: Workflow executing...")
        workflow_result = asyncio.run(call_workflow(event_id, event_data, decision))
        logger.info(f"   Status: {workflow_result.get('workflow_status')}")

        for action in workflow_result.get("actions_taken", []):
            icon = "✅" if action["status"] == "executed" else "⏳"
            logger.info(f"   {icon} {action['action_type']}: {action['message'][:60]}")

        # ─── Save complete result ───
        full_result = {
            "event": event_data,
            "ai_decision": decision,
            "workflow_result": workflow_result,
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }
        save_result(event_id, full_result)

        processed_ids.add(event_id)
        logger.info(f"{'='*60}\n")
        partition_context.update_checkpoint(event)

    except Exception as e:
        logger.error(f"❌ Error: {e}")


def main():
    if not settings.EVENT_HUB_CONNECTION_STRING:
        raise RuntimeError("EVENT_HUB_CONNECTION_STRING not set in .env")

    logger.info("🚀 Event Consumer starting...")
    logger.info(f"   Event Hub:  {settings.EVENT_HUB_NAME}")
    logger.info(f"   Agent:      {AGENT_URL}")
    logger.info(f"   Workflow:   {WORKFLOW_URL}")
    logger.info(f"   Results:    {RESULTS_DIR}")
    logger.info("   Waiting for events...\n")

    consumer = EventHubConsumerClient.from_connection_string(
        conn_str=settings.EVENT_HUB_CONNECTION_STRING,
        consumer_group="$Default",
        eventhub_name=settings.EVENT_HUB_NAME,
        transport_type=TransportType.AmqpOverWebsocket,
    )

    with consumer:
        consumer.receive(
            on_event=on_event,
            starting_position=datetime.now(timezone.utc),
        )


if __name__ == "__main__":
    main()
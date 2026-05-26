import json
import uuid
from datetime import datetime, timezone

from azure.eventhub import EventData, EventHubProducerClient, TransportType
from shared.config import settings


def send_incidents(events: list[dict] | None = None):
    """Send incident events to Event Hub."""

    if not settings.EVENT_HUB_CONNECTION_STRING:
        raise RuntimeError("EVENT_HUB_CONNECTION_STRING not set in .env")

    # Default sample events if none provided
    if events is None:
        events = [
            {
                "event_id": str(uuid.uuid4()),
                "source": "prometheus",
                "service": "payment-api",
                "environment": "prod",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "summary": "HTTP 500/5xx spike detected for payment-api",
                "details": {"region": "eastus", "error_rate": 12.5}
            },
            {
                "event_id": str(uuid.uuid4()),
                "source": "datadog",
                "service": "user-service",
                "environment": "prod",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "summary": "Database connection pool exhausted on user-service",
                "details": {"region": "eastus", "active_connections": 500, "max_pool": 500}
            },
            {
                "event_id": str(uuid.uuid4()),
                "source": "azure-monitor",
                "service": "search-api",
                "environment": "dev",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "summary": "Slight increase in response latency on search-api",
                "details": {"region": "westus", "p99_latency_ms": 450}
            },
        ]

    producer = EventHubProducerClient.from_connection_string(
        conn_str=settings.EVENT_HUB_CONNECTION_STRING,
        eventhub_name=settings.EVENT_HUB_NAME,
        transport_type=TransportType.AmqpOverWebsocket,  # ← Uses port 443!
    )

    with producer:
        batch = producer.create_batch()
        for event in events:
            event_data = EventData(json.dumps(event))
            event_data.properties = {
                "event_id": event["event_id"],
                "source": event.get("source", "unknown"),
            }
            batch.add(event_data)
            print(f"📤 Queued: [{event['service']}] {event['summary'][:60]}...")

        producer.send_batch(batch)
        print(f"\n✅ Sent {len(events)} events to Event Hub '{settings.EVENT_HUB_NAME}'")


if __name__ == "__main__":
    send_incidents()
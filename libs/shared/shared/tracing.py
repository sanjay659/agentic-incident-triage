"""
Centralized OpenTelemetry tracing setup.
Reusable across ALL services.
"""

import json
import logging
from contextlib import contextmanager
from pathlib import Path

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    ConsoleSpanExporter,
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)
from opentelemetry.trace import StatusCode

logger = logging.getLogger("tracing")

# ─── File-based trace exporter (saves traces as JSON) ───
TRACES_DIR = Path(__file__).resolve().parent.parent.parent.parent / "results" / "traces"
TRACES_DIR.mkdir(parents=True, exist_ok=True)


class FileSpanExporter(SpanExporter):
    """Exports spans to local JSON files for easy viewing."""

    def export(self, spans):
        for span in spans:
            span_data = {
                "trace_id": format(span.context.trace_id, "032x"),
                "span_id": format(span.context.span_id, "016x"),
                "parent_span_id": format(span.parent.span_id, "016x") if span.parent else None,
                "name": span.name,
                "service": span.resource.attributes.get("service.name", "unknown"),
                "status": span.status.status_code.name,
                "start_time": span.start_time,
                "end_time": span.end_time,
                "duration_ms": round((span.end_time - span.start_time) / 1_000_000, 2),
                "attributes": dict(span.attributes) if span.attributes else {},
                "events": [
                    {
                        "name": e.name,
                        "timestamp": e.timestamp,
                        "attributes": dict(e.attributes) if e.attributes else {},
                    }
                    for e in span.events
                ] if span.events else [],
            }

            # Save to file
            filename = f"{span_data['trace_id']}_{span_data['span_id']}.json"
            filepath = TRACES_DIR / filename
            with open(filepath, "w") as f:
                json.dump(span_data, f, indent=2, default=str)

        return SpanExportResult.SUCCESS

    def shutdown(self):
        pass


def setup_tracing(service_name: str) -> trace.Tracer:
    """Initialize OpenTelemetry tracing for a service."""

    resource = Resource.create({
        "service.name": service_name,
        "service.version": "0.1.0",
        "deployment.environment": "dev",
    })

    provider = TracerProvider(resource=resource)

    # Export to console (visible in terminal)
    provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))

    # Export to local JSON files (for dashboard)
    provider.add_span_processor(SimpleSpanProcessor(FileSpanExporter()))

    trace.set_tracer_provider(provider)

    logger.info(f"📊 Tracing initialized for: {service_name}")
    logger.info(f"   Traces saved to: {TRACES_DIR}")

    return trace.get_tracer(service_name)


@contextmanager
def traced_operation(tracer: trace.Tracer, name: str, attributes: dict = None):
    """Context manager for easy span creation."""
    with tracer.start_as_current_span(name) as span:
        if attributes:
            for k, v in attributes.items():
                span.set_attribute(k, str(v))
        try:
            yield span
            span.set_status(StatusCode.OK)
        except Exception as e:
            span.set_status(StatusCode.ERROR, str(e))
            span.record_exception(e)
            raise
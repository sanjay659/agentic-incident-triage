"""
Simple in-memory metrics collector.
Tracks counts, latencies, and token usage.
"""

import time
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone


class MetricsCollector:
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.counters: dict[str, int] = defaultdict(int)
        self.latencies: dict[str, list[float]] = defaultdict(list)
        self.token_usage: dict[str, int] = defaultdict(int)
        self.last_reset = datetime.now(timezone.utc).isoformat()

    def increment(self, name: str, value: int = 1):
        self.counters[name] += value

    def record_latency(self, name: str, duration_ms: float):
        self.latencies[name].append(duration_ms)
        # Keep only last 100 measurements
        if len(self.latencies[name]) > 100:
            self.latencies[name] = self.latencies[name][-100:]

    def record_tokens(self, prompt_tokens: int = 0, completion_tokens: int = 0):
        self.token_usage["prompt_tokens"] += prompt_tokens
        self.token_usage["completion_tokens"] += completion_tokens
        self.token_usage["total_tokens"] += prompt_tokens + completion_tokens
        self.increment("llm_calls")

    @contextmanager
    def track_latency(self, name: str):
        start = time.perf_counter()
        try:
            yield
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            self.record_latency(name, duration_ms)

    def get_summary(self) -> dict:
        latency_summary = {}
        for name, values in self.latencies.items():
            if values:
                sorted_v = sorted(values)
                latency_summary[name] = {
                    "count": len(sorted_v),
                    "avg_ms": round(sum(sorted_v) / len(sorted_v), 2),
                    "p50_ms": round(sorted_v[len(sorted_v) // 2], 2),
                    "p95_ms": round(sorted_v[int(len(sorted_v) * 0.95)], 2),
                    "max_ms": round(sorted_v[-1], 2),
                }

        return {
            "service": self.service_name,
            "since": self.last_reset,
            "counters": dict(self.counters),
            "latencies": latency_summary,
            "token_usage": dict(self.token_usage),
        }
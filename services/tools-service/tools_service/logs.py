def query_logs(service: str, minutes: int = 15):
    # Mock log summary. Replace with KQL/Azure Monitor/ELK queries later.
    return {
        "service": service,
        "window_minutes": minutes,
        "error_signals": [
            {"type": "http_5xx_spike", "count": 120, "top_endpoint": "/api/pay"},
            {"type": "db_timeout", "count": 18, "hint": "connection pool saturation"},
        ],
    }
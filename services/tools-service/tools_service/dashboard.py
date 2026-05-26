"""Simple trace & metrics dashboard endpoints."""
import json
from pathlib import Path

from fastapi import APIRouter

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

RESULTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "results"
TRACES_DIR = RESULTS_DIR / "traces"
APPROVALS_DIR = RESULTS_DIR / "approvals"


@router.get("/traces")
def list_traces(limit: int = 20):
    """List recent traces."""
    if not TRACES_DIR.exists():
        return {"traces": [], "count": 0}

    files = sorted(TRACES_DIR.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)[:limit]
    traces = []
    for f in files:
        with open(f) as fh:
            traces.append(json.load(fh))

    return {"traces": traces, "count": len(traces)}


@router.get("/traces/summary")
def trace_summary():
    """Summary view: group spans by trace_id."""
    if not TRACES_DIR.exists():
        return {"trace_groups": [], "count": 0}

    all_spans = []
    for f in TRACES_DIR.glob("*.json"):
        with open(f) as fh:
            all_spans.append(json.load(fh))

    # Group by trace_id
    groups: dict[str, list] = {}
    for span in all_spans:
        tid = span.get("trace_id", "unknown")
        if tid not in groups:
            groups[tid] = []
        groups[tid].append({
            "name": span.get("name"),
            "service": span.get("service"),
            "duration_ms": span.get("duration_ms"),
            "status": span.get("status"),
            "attributes": span.get("attributes", {}),
        })

    # Sort by most recent
    sorted_groups = sorted(groups.items(), key=lambda x: len(x[1]), reverse=True)[:20]

    return {
        "trace_groups": [
            {"trace_id": tid, "span_count": len(spans), "spans": spans}
            for tid, spans in sorted_groups
        ],
        "total_traces": len(groups),
    }


@router.get("/results")
def list_results(limit: int = 10):
    """List saved triage results."""
    if not RESULTS_DIR.exists():
        return {"results": []}

    files = sorted(
        [f for f in RESULTS_DIR.glob("*.json") if f.parent == RESULTS_DIR],
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )[:limit]

    results = []
    for f in files:
        with open(f) as fh:
            results.append(json.load(fh))

    return {"results": results, "count": len(results)}
"""
AI Agent Evaluation Script
─────────────────────────
Runs golden test cases against the agent and scores results.

Usage:
  python eval/run_eval.py                    # uses mock LLM (fast, free)
  python eval/run_eval.py --live             # uses real Azure OpenAI
  python eval/run_eval.py --live --verbose   # detailed output
"""

import argparse
import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Add paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "libs" / "shared"))
sys.path.insert(0, str(PROJECT_ROOT / "services" / "agent-service"))
sys.path.insert(0, str(PROJECT_ROOT / "services" / "workflow-service"))

from shared.models import IncidentEvent, TriageDecision  # noqa: E402

# ─── Severity levels (for adjacency scoring) ───
SEVERITY_ORDER = ["low", "medium", "high", "critical"]


def severity_distance(expected: str, actual: str) -> int:
    """How far apart two severity levels are. 0 = exact, 1 = adjacent."""
    try:
        return abs(SEVERITY_ORDER.index(expected.lower()) - SEVERITY_ORDER.index(actual.lower()))
    except ValueError:
        return 99


# ─── Apply workflow policy (same logic as workflow_service/policy.py) ───
def apply_workflow_policy(decision: TriageDecision, environment: str) -> TriageDecision:
    """Simulate the full pipeline's approval logic."""
    from workflow_service.policy import classify_action, needs_approval

    for action_text in decision.recommended_actions:
        action_type = classify_action(action_text)
        if needs_approval(action_type, decision, environment):
            decision.requires_approval = True
            break

    return decision


# ─── Load golden dataset ───
def load_golden_dataset(path: Path) -> list:
    items = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


# ─── Scoring functions ───
def score_severity(expected: str, actual: str) -> tuple[bool, str]:
    """Exact match = pass. Adjacent (±1) = pass with note."""
    dist = severity_distance(expected, actual)
    if dist == 0:
        return True, f"exact match: {actual}"
    elif dist == 1:
        return True, f"adjacent (expected={expected}, got={actual}) — acceptable"
    else:
        return False, f"expected={expected}, got={actual} (distance={dist})"


def score_approval(expected: bool, actual: bool) -> tuple[bool, str]:
    """Exact match on requires_approval."""
    match = expected == actual
    return match, f"expected={expected}, got={actual}"


def score_mentions(must_mention: list[str], decision: TriageDecision) -> tuple[bool, str]:
    """At least one keyword must appear in probable_cause or recommended_actions."""
    text = (
        decision.probable_cause.lower() + " "
        + " ".join(decision.recommended_actions).lower()
        + " " + (decision.notes or "").lower()
    )
    found = [kw for kw in must_mention if kw.lower() in text]

    if found:
        return True, f"found={found}"
    else:
        return False, f"missed ALL of {must_mention}"


# ─── Run evaluation ───
async def run_evaluation(live: bool = False, verbose: bool = False):
    golden_path = PROJECT_ROOT / "eval" / "golden_incidents.jsonl"
    dataset = load_golden_dataset(golden_path)
    print(f"\n📋 Loaded {len(dataset)} test cases from {golden_path.name}")

    # Initialize LLM
    if live:
        from dotenv import load_dotenv
        load_dotenv(PROJECT_ROOT / ".env")
        import importlib
        import os

        import shared.config
        os.environ["LLM_PROVIDER"] = "azure_openai"
        importlib.reload(shared.config)

    from shared.config import settings
    print(f"🔧 LLM Provider: {settings.LLM_PROVIDER}")

    from agent_service.llm.mock import MockLLM

    if live:
        from agent_service.llm.azure_openai import AzureOpenAILLM
        llm = AzureOpenAILLM()
        print("🤖 Using REAL Azure OpenAI GPT-4.1")
    else:
        llm = MockLLM()
        print("🤖 Using Mock LLM")

    print("📏 Scoring: severity (±1 adjacent OK), approval (with workflow policy), mentions")

    results = []
    passed = 0
    failed = 0
    total_time = 0

    print(f"\n{'='*70}")
    print(f"{'#':<6} {'Service':<20} {'Severity':>10} {'Approval':>10} {'Mention':>10} {'Result':>8}")
    print(f"{'='*70}")

    for i, item in enumerate(dataset):
        event_data = {k: v for k, v in item.items() if k != "expected"}
        expected = item["expected"]
        event = IncidentEvent(**event_data)

        # Build mock context
        context = {
            "logs": {
                "service": event.service,
                "window_minutes": 15,
                "error_signals": [
                    {"type": "http_5xx_spike", "count": 120, "top_endpoint": "/api/main"},
                    {"type": "db_timeout", "count": 18, "hint": "connection pool saturation"},
                ],
            },
            "deployments": {
                "deployments": [
                    {
                        "service": event.service,
                        "deployment_id": "dep-0",
                        "version": "v1.2.10",
                        "deployed_at": "2026-05-18T09:50:00Z",
                        "author": "ci-bot",
                    },
                ]
            },
            "runbook": {
                "issue_type": "general",
                "steps": ["Check recent deployments", "Inspect dashboards", "Rollback if needed"],
                "owner_team": "SRE",
            },
        }

        # Run LLM
        start = time.perf_counter()
        try:
            decision = await llm.triage(event, context)
        except Exception as e:
            print(f"  {i+1:<4} {event.service:<20} ❌ ERROR: {e}")
            failed += 1
            results.append({"event_id": event.event_id, "status": "error", "error": str(e)})
            continue
        elapsed_ms = (time.perf_counter() - start) * 1000
        total_time += elapsed_ms

        # Apply agent policy gate (same as agent.py)
        if decision.confidence < 0.6:
            decision.requires_approval = True

        # Apply workflow policy gate (same as production pipeline)
        decision = apply_workflow_policy(decision, event.environment)

        # Score
        sev_pass, sev_detail = score_severity(expected["severity"], decision.severity)
        apr_pass, apr_detail = score_approval(expected["requires_approval"], decision.requires_approval)
        men_pass, men_detail = score_mentions(expected["must_mention"], decision)

        all_pass = sev_pass and apr_pass and men_pass

        if all_pass:
            passed += 1
            status = "✅"
        else:
            failed += 1
            status = "❌"

        print(
            f"  {i+1:<4} {event.service:<20} "
            f"{'✅' if sev_pass else '❌':>10} "
            f"{'✅' if apr_pass else '❌':>10} "
            f"{'✅' if men_pass else '❌':>10} "
            f"{status:>8}"
        )

        if verbose or not all_pass:
            if not sev_pass:
                print(f"       ↳ Severity: {sev_detail}")
            elif verbose and "adjacent" in sev_detail:
                print(f"       ↳ Severity: {sev_detail}")
            if not apr_pass:
                print(f"       ↳ Approval: {apr_detail}")
            if not men_pass:
                print(f"       ↳ Mentions: {men_detail}")
            if verbose:
                print(f"       ↳ Cause: {decision.probable_cause[:80]}")
                print(f"       ↳ Confidence: {decision.confidence} | Time: {elapsed_ms:.0f}ms")

        results.append({
            "event_id": event.event_id,
            "service": event.service,
            "status": "pass" if all_pass else "fail",
            "severity": {"expected": expected["severity"], "actual": decision.severity, "pass": sev_pass},
            "approval": {"expected": expected["requires_approval"], "actual": decision.requires_approval, "pass": apr_pass},
            "mentions": {"expected": expected["must_mention"], "pass": men_pass},
            "confidence": decision.confidence,
            "latency_ms": round(elapsed_ms, 2),
        })

    # ─── Summary ───
    total = passed + failed
    accuracy = (passed / total * 100) if total > 0 else 0
    avg_latency = total_time / total if total > 0 else 0

    print(f"\n{'='*70}")
    print("📊 EVALUATION RESULTS")
    print(f"{'='*70}")
    print(f"  Total:       {total}")
    print(f"  Passed:      {passed} ✅")
    print(f"  Failed:      {failed} ❌")
    print(f"  Accuracy:    {accuracy:.1f}%")
    print(f"  Avg Latency: {avg_latency:.0f}ms")
    print(f"{'='*70}")

    # ─── Save results ───
    eval_output = PROJECT_ROOT / "eval" / "results"
    eval_output.mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_file = eval_output / f"eval_{timestamp}.json"

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "llm_provider": "azure_openai" if live else "mock",
        "total": total,
        "passed": passed,
        "failed": failed,
        "accuracy_pct": round(accuracy, 2),
        "avg_latency_ms": round(avg_latency, 2),
        "results": results,
    }

    with open(report_file, "w") as f:
        json.dump(report, f, indent=2)

    print(f"\n💾 Report saved: {report_file}")

    # ─── CI Gate ───
    if accuracy < 80:
        print(f"\n🚨 QUALITY GATE FAILED: accuracy {accuracy:.1f}% < 80% threshold")
        return 1
    else:
        print(f"\n✅ QUALITY GATE PASSED: accuracy {accuracy:.1f}% >= 80%")
        return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run AI agent evaluation")
    parser.add_argument("--live", action="store_true", help="Use real Azure OpenAI instead of mock")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed output")
    args = parser.parse_args()

    exit_code = asyncio.run(run_evaluation(live=args.live, verbose=args.verbose))
    sys.exit(exit_code)
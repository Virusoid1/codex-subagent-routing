"""Keep quality, pricing and observed activity denominators independent."""

from collections import Counter
from decimal import Decimal
from statistics import median
from .records import ACTIVITIES, DECISIONS, Record


def total(values: list, *, complete: bool = True) -> float | None:
    priced = [Decimal(str(v)) for v in values if v is not None]
    if not priced or (complete and len(priced) != len(values)):
        return None
    return float(sum(priced))


def summarize(rows: list[Record]) -> Record:
    status = Counter(r["final"] for r in rows)
    accepted = status["accepted"]
    decided = sum(status[s] for s in DECISIONS)
    first = [r["first"] for r in rows if r["first"] is not None]
    elapsed = [
        r["elapsed_ms"]
        for r in rows
        if r["final"] == "accepted" and r["elapsed_ms"] is not None
    ]
    failed = [
        r["elapsed_ms"]
        for r in rows
        if r["final"] == "rejected" and r["elapsed_ms"] is not None
    ]
    reviewed = [
        r for r in rows if r["parent_first"] is True and r["first_grade"] is not None
    ]
    comparable = [r for r in rows if r["capability_eligible"]]
    successes = sum(r["final"] == "accepted" for r in comparable)
    cost = total([r["cost"] for r in rows])
    activities = {
        key: total([r["activity"][key] for r in rows]) for key in sorted(ACTIVITIES)
    }
    rework = (
        activities["correction"] if all(r["breakdown_complete"] for r in rows) else None
    )
    started = sum(r["started"] for r in rows)
    failed_after_start = sum(r["operational_failure"] and r["started"] for r in rows)
    handled = [r for r in rows if r["parent_rewrite"] is not None and r["delivered"]]
    return {
        "planned": len(rows),
        "started": started,
        "blocked_before_start": len(rows) - started,
        "delivered": sum(r["delivered"] for r in rows),
        "accepted_per_planned": accepted / len(rows) if rows else None,
        "operational_after_start": failed_after_start,
        "operational_started_rate": failed_after_start / started if started else None,
        "status": dict(status),
        "accepted": accepted,
        "decided": decided,
        "final_rate": accepted / decided if decided else None,
        "first_pass": sum(first),
        "first_decided": len(first),
        "first_rate": sum(first) / len(first) if first else None,
        "operational": sum(r["operational_failure"] for r in rows),
        "operational_rate": sum(r["operational_failure"] for r in rows) / len(rows)
        if rows
        else None,
        "worker_repairs": sum(r["worker_repair"] for r in rows),
        "takeovers": sum(r["parent_rewrite"] is True for r in rows),
        "handling_observed": len(handled),
        "repair_rate": sum(r["worker_repair"] for r in handled) / len(handled)
        if handled
        else None,
        "takeover_rate": sum(r["parent_rewrite"] is True for r in handled)
        / len(handled)
        if handled
        else None,
        "escape_rate": sum(r["first_grade"] is False for r in reviewed) / len(reviewed)
        if reviewed
        else None,
        "identity_gaps": sum(bool(r["identity_gaps"]) for r in rows),
        "escaped": sum(r["first_grade"] is False for r in reviewed),
        "parent_accepted_graded": len(reviewed),
        "false_rejections": sum(
            r["parent_first"] is False and r["first_grade"] is True for r in rows
        ),
        "capability_decided": len(comparable),
        "capability_accepted": successes,
        "capability_rate": successes / len(comparable) if comparable else None,
        "incurred_cost": total([r["incurred_cost"] for r in rows]),
        "cost": cost,
        "known": total([r["known"] for r in rows], complete=False),
        "complete_costs": sum(r["cost"] is not None for r in rows),
        "cost_per_success": cost / accepted if accepted and cost is not None else None,
        "activity": activities if cost is not None else {k: None for k in activities},
        "unsplit_executions": sum(
            any(c["activity"] == "unsplit" for c in r["charges"]) for r in rows
        ),
        "parent_rework": rework,
        "median_accepted_ms": median(elapsed) if elapsed else None,
        "timed_successes": len(elapsed),
        "failed_ms": failed,
    }

"""Exploratory I5 statistics for one pre-gated synthetic E1 matrix.

The caller verifies provenance, contract, route identities and price basis and
reports practical completion separately. These paired estimates condition on
comparable deliveries. Allocations reuse the same twelve problems.
"""

from __future__ import annotations

from math import isfinite
from statistics import median

from benchmarks.protocol import PROTOCOL
from outcomes.metrics import summarize, total
from outcomes.records import DECISIONS, Record, digest, require

from .contract import KIND, frozen
from .replay import TASKS, _delta, _shuffle


def _matrix(rows: list[Record]) -> dict[str, dict[str, Record]]:
    tasks = frozen()["tasks"]
    routes = PROTOCOL["routes"]
    require(len(rows) == len(TASKS) * len(routes), "Expected 12 problems x 3 routes")
    grid: dict[str, dict[str, Record]] = {problem: {} for problem in TASKS}
    seen = set()
    for row in rows:
        problem, route, key = row.get("problem"), row.get("route"), row.get("id")
        if not isinstance(problem, str) or not isinstance(route, str):
            raise ValueError("Missing problem or route")
        require(problem in grid and route in routes, "Unknown problem or route")
        require(route not in grid[problem], "Duplicate problem and route")
        require(
            isinstance(key, str) and bool(key) and key not in seen,
            "Invalid execution ID",
        )
        seen.add(key)
        require(
            row.get("record_kind") == KIND
            and row.get("contract") == digest(tasks[problem])
            and key == f"{problem}-{route}"
            and not row.get("identity_gaps")
            and row.get("capability_eligible") is True
            and row.get("operational_failure") is False
            and type(row.get("first_grade")) is bool
            and type(row.get("first")) is bool
            and row.get("final") in DECISIONS,
            f"Ineligible execution: {key}",
        )
        closure, accepted = row.get("elapsed_ms"), row.get("accepted_ms")
        require(
            "elapsed_ms" in row
            and (closure is None or (type(closure) is int and closure >= 0)),
            f"Invalid closure time: {key}",
        )
        if row["final"] == "accepted":
            require(
                type(accepted) is int
                and accepted >= 0
                and (closure is None or accepted <= closure),
                f"Invalid acceptance time: {key}",
            )
        else:
            require(
                "accepted_ms" in row and accepted is None,
                f"Unexpected acceptance time: {key}",
            )
        cost = row.get("cost")
        require("cost" in row, f"Missing cost field: {key}")
        if cost is not None:
            require(
                type(cost) in (int, float)
                and isfinite(cost)
                and cost >= 0
                and row.get("pricing") == row.get("attribution") == "complete",
                f"Invalid completion cost: {key}",
            )
        grid[problem][route] = row
    return grid


def _policy(rows: list[Record], pattern: str) -> Record:
    # The demo summarizes successful closure times. I5 has a distinct clock
    # for acceptance and retains all closures, including failed executions.
    accepted = {
        r["problem"]: r["accepted_ms"] for r in rows if r["final"] == "accepted"
    }
    closure = {r["problem"]: r["elapsed_ms"] for r in rows}
    timed = sum(t is not None for t in closure.values())
    return {
        **summarize(rows),
        "pattern": pattern,
        "cells": [r["id"] for r in rows],
        "accepted_ms": accepted,
        "closure_ms": closure,
        "timed_successes": len(accepted),
        "timed_closures": timed,
        "median_accepted_ms": median(accepted.values()) if accepted else None,
        "median_closure_ms": median(closure.values()) if timed == len(rows) else None,
    }


def _passed(row: Record, stage: str) -> bool:
    return row["first"] if stage == "first" else row["final"] == "accepted"


def _comparison(before: list[Record], after: list[Record]) -> Record:
    result = _delta(before, after)
    for stage in ("first", "final"):
        gained: list[str] = []
        lost: list[str] = []
        for a, b in zip(before, after):
            if _passed(a, stage) != _passed(b, stage):
                (gained if _passed(b, stage) else lost).append(a["problem"])
        result[stage].update(
            n=len(before),
            discordant=len(gained) + len(lost),
            gained_tasks=gained,
            lost_tasks=lost,
        )
    accepted = []
    for a, b, point in zip(before, after, result["points"]):
        point["accepted_delta_ms"] = None
        if a["accepted_ms"] is not None and b["accepted_ms"] is not None:
            point["accepted_delta_ms"] = b["accepted_ms"] - a["accepted_ms"]
            accepted.append(point["accepted_delta_ms"])
    result.update(
        accepted_pairs=len(accepted),
        median_accepted_delta_ms=median(accepted) if accepted else None,
        priced_pairs=sum(p["cost_delta"] is not None for p in result["points"]),
        timed_pairs=sum(p["closure_delta_ms"] is not None for p in result["points"]),
    )
    return result


def _reversal(before: list[Record], after: list[Record], stage: str) -> Record:
    """Flip one binary verdict at a time, holding the other endpoint out of scope.

    A shared cell cancels. Each other flip can move the difference by at most
    one. First-pass credit cannot be added to a recovered execution.
    A tie has no strict ranking to reverse.
    """
    margin = sum(_passed(b, stage) - _passed(a, stage) for a, b in zip(before, after))
    if not margin:
        return {"margin": 0, "minimum_flips": None, "flip_cells": []}
    leader, trailer = (after, before) if margin > 0 else (before, after)
    flips = []
    for a, b in zip(leader, trailer):
        if a["id"] == b["id"]:
            continue
        if _passed(a, stage):
            flips.append(a["id"])
        recovered = (
            b["worker_repair"]
            or b["parent_rewrite"]
            or b["replacement"]
            or b["attempt_count"] > 1
        )
        if not _passed(b, stage) and (stage != "first" or not recovered):
            flips.append(b["id"])
    minimum = abs(margin) + 1
    if len(flips) < minimum:
        return {
            "margin": margin,
            "minimum_flips": None,
            "flip_cells": [],
            "reason": "insufficient_mutable_cells",
        }
    return {"margin": margin, "minimum_flips": minimum, "flip_cells": flips[:minimum]}


def _subset(rows: list[Record]) -> Record:
    successes = sum(r["final"] == "accepted" for r in rows)
    cost = total([r["cost"] for r in rows])
    return {
        "first_pass": sum(r["first"] for r in rows),
        "accepted": successes,
        "complete_costs": sum(r["cost"] is not None for r in rows),
        "cost": cost,
        "cost_per_success": cost / successes
        if successes and cost is not None
        else None,
    }


def _sensitivity(before: list[Record], after: list[Record]) -> Record:
    omitted = {}
    for i, problem in enumerate(TASKS):
        left, right = before[:i] + before[i + 1 :], after[:i] + after[i + 1 :]
        a, b = _subset(left), _subset(right)
        x, y = a["cost_per_success"], b["cost_per_success"]
        pair = _comparison(left, right)
        omitted[problem] = {
            "n": len(left),
            "before": a,
            "after": b,
            "first_delta": pair["first"]["delta"],
            "final_delta": pair["final"]["delta"],
            "timed_pairs": pair["timed_pairs"],
            "median_closure_delta_ms": pair["median_closure_delta_ms"],
            "accepted_pairs": pair["accepted_pairs"],
            "median_accepted_delta_ms": pair["median_accepted_delta_ms"],
            "priced_pairs": pair["priced_pairs"],
            "median_cost_delta": pair["median_cost_delta"],
            "cost_per_success_delta": y - x
            if x is not None and y is not None
            else None,
        }
    return {
        "shared_cells": sum(a["id"] == b["id"] for a, b in zip(before, after)),
        "first": _reversal(before, after, "first"),
        "final": _reversal(before, after, "final"),
        "leave_one_out": omitted,
    }


def analyze(rows: list[Record]) -> Record:
    """Compare synthetic policy selections. All changes are after minus before.

    Matched controls condition spend and median closure on equal final pass
    counts. Reversal sensitivity concerns first and final pass rankings separately.
    The cost scope is the caller's common synthetic model-usage estimate.
    """
    grid = _matrix(rows)
    choices, policies, controls = {}, {}, {}
    for name, pattern in PROTOCOL["policies"].items():
        selected = [
            arms[pattern[int(problem.startswith("B"))]]
            for problem, arms in grid.items()
        ]
        choices[name] = selected
        policies[name] = _policy(selected, pattern)
        if pattern[0] != pattern[1]:
            target = policies[name]["accepted"]
            control = _shuffle(list(grid.values()), pattern, target)
            controls[name] = {
                **control,
                "target_accepted": target,
                "problems": len(grid),
                "assignments": sum(control["passes"].values()),
                "complete_costs": sum(
                    arms[r]["cost"] is not None
                    for arms in grid.values()
                    for r in pattern
                ),
                "timed_closures": sum(
                    arms[r]["elapsed_ms"] is not None
                    for arms in grid.values()
                    for r in pattern
                ),
                "pool_cells": len(grid) * 2,
            }

    comparisons, sensitivity = {}, {}
    pairs = [
        (f"Fixed {r}", objective) for objective in controls for r in PROTOCOL["routes"]
    ]
    pairs.extend([("Efficiency", "Balanced"), ("Fixed M", "Fixed H")])
    for left, right in pairs:
        before, after = choices[left], choices[right]
        name = f"{left} to {right}"
        comparisons[name] = {
            "all": _comparison(before, after),
            "A": _comparison(before[:6], after[:6]),
            "B": _comparison(before[6:], after[6:]),
        }
        sensitivity[name] = _sensitivity(before, after)
    effort = comparisons["Fixed M to Fixed H"]
    oracle = None
    if all(r["cost"] is not None for r in rows):
        oracle = {}
        for problem, arms in grid.items():
            solved = [
                arms[r] for r in PROTOCOL["routes"] if arms[r]["final"] == "accepted"
            ]
            oracle[problem] = (
                min(solved, key=lambda r: r["cost"])["id"] if solved else None
            )
    return {
        "record_kind": KIND,
        "exploratory": True,
        "problems": len(grid),
        "cells": len(rows),
        "aliases": dict(PROTOCOL["aliases"]),
        "policies": policies,
        "comparisons": comparisons,
        "effort_interaction": {
            stage: effort["B"][stage]["delta"] - effort["A"][stage]["delta"]
            for stage in ("first", "final")
        },
        "controls": controls,
        "sensitivity": sensitivity,
        "oracle": oracle,
    }

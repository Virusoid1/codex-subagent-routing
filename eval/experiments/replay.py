"""Compare precomputed route outcomes. Never initiate or simulate a host call."""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from math import comb
from statistics import median

from benchmarks.protocol import PROTOCOL, route_pair
from outcomes.metrics import summarize, total
from outcomes.records import Record, DECISIONS, require

TASKS = [f"{group}{i:02d}" for group in "AB" for i in range(1, 7)]


def paired(before: list[bool], after: list[bool]) -> Record:
    require(len(before) == len(after) and len(before) > 0, "Need paired observations")
    lost = sum(a and not b for a, b in zip(before, after))
    gained = sum(b and not a for a, b in zip(before, after))
    n = lost + gained
    tail = sum(comb(n, i) for i in range(min(lost, gained) + 1))
    return dict(
        lost=lost,
        gained=gained,
        both=sum(before) - lost,
        neither=len(before) - sum(before) - gained,
        delta=(gained - lost) / len(before),
        exact_p=min(1, 2 * tail / 2**n),
    )


def _delta(left: list[Record], right: list[Record]) -> Record:
    def difference(key):
        if any(r[key] is None for r in left + right):
            return None
        return median([b[key] - a[key] for a, b in zip(left, right)])

    first = None
    if all(r["first"] is not None for r in left + right):
        first = paired([r["first"] for r in left], [r["first"] for r in right])
    final = paired(
        [r["final"] == "accepted" for r in left],
        [r["final"] == "accepted" for r in right],
    )
    changes = {
        a["problem"]: b["final"]
        for a, b in zip(left, right)
        if a["final"] != b["final"]
    }
    return dict(
        first=first,
        final=final,
        changes=changes,
        points=[
            dict(
                problem=a["problem"],
                before=a["id"],
                after=b["id"],
                cost_delta=b["cost"] - a["cost"]
                if a["cost"] is not None and b["cost"] is not None
                else None,
                closure_delta_ms=b["elapsed_ms"] - a["elapsed_ms"]
                if a["elapsed_ms"] is not None and b["elapsed_ms"] is not None
                else None,
            )
            for a, b in zip(left, right)
        ],
        median_cost_delta=difference("cost"),
        median_closure_delta_ms=difference("elapsed_ms"),
    )


def _shuffle(pool: list[dict[str, Record]], pair: str, target: int) -> Record:
    counts: Counter[int] = Counter()
    appearances = [0] * 12
    comparable = []
    times = []
    timed = all(
        rows[route]["elapsed_ms"] is not None for rows in pool for route in pair
    )
    complete = all(rows[route]["cost"] is not None for rows in pool for route in pair)
    for selected in combinations(range(12), 6):
        for i in selected:
            appearances[i] += 1
        rows = [task[pair[0 if i in selected else 1]] for i, task in enumerate(pool)]
        successes = sum(r["final"] == "accepted" for r in rows)
        counts[successes] += 1
        if successes == target and timed:
            times.append(median(r["elapsed_ms"] for r in rows))
        if successes == target and complete:
            comparable.append(total([r["cost"] for r in rows]))
    return {
        "better": sum(n for x, n in counts.items() if x > target),
        "tied": counts[target],
        "worse": sum(n for x, n in counts.items() if x < target),
        "passes": dict(sorted(counts.items())),
        "appearances": appearances,
        "median_closure_ms_range": [min(times), max(times)] if times else None,
        "cost_distribution": dict(sorted(Counter(comparable).items()))
        if comparable
        else None,
        "median_closure_ms_distribution": dict(sorted(Counter(times).items()))
        if times
        else None,
        "cost_range": [min(comparable), max(comparable)] if comparable else None,
    }


def replay(audited: Record) -> Record:
    require(
        audited["record_kind"] == "synthetic-template",
        "Replay accepts synthetic data only",
    )
    grid: dict[str, dict[str, Record]] = {key: {} for key in TASKS}
    blocked = []
    for row in audited["rows"]:
        problem, route = row["problem"], row["route"]
        require(
            problem in grid and route in PROTOCOL["routes"], "Unexpected task or route"
        )
        require(route not in grid[problem], "Repeated cell")
        grid[problem][route] = row
        expected = route_pair(route, audited["record_kind"])
        if (
            row["final"] not in DECISIONS
            or row["identity_gaps"]
            or not row["attempts"]
            or row["operational_failure"]
            or not row["capability_eligible"]
            or any(
                (attempt["requested_model"], attempt["requested_effort"]) != expected
                for attempt in row["attempts"]
            )
            or any(
                (c["context_model"], c.get("effort")) != expected
                for c in row["charges"]
                if c["activity"] in ("initial", "repair")
            )
        ):
            blocked.append(row["id"])
    for key, task in grid.items():
        blocked.extend(f"{key}-{r}" for r in "TMH" if r not in task)
        if len({row["contract"] for row in task.values()}) > 1:
            blocked.append(f"{key}-contract")
    result: Record = {
        **audited,
        "blocked": blocked,
        "policies": {},
        "controls": {},
        "aliases": PROTOCOL["aliases"],
        "oracle": None,
        "comparisons": {},
    }
    if blocked:
        return result
    choices = {}
    for label, pair in PROTOCOL["policies"].items():
        rows = [task[pair[int(k.startswith("B"))]] for k, task in grid.items()]
        choices[label] = rows
        summary = summarize(rows)
        result["policies"][label] = {
            **summary,
            "pattern": pair,
            "cells": [r["id"] for r in rows],
        }
        if pair[0] != pair[1]:
            result["controls"][label] = _shuffle(
                list(grid.values()), pair, summary["accepted"]
            )
    for left, right in (
        ("Fixed T", "Fixed M"),
        ("Fixed M", "Fixed H"),
        ("Efficiency", "Balanced"),
    ):
        groups = {
            key: _delta(choices[left][sl], choices[right][sl])
            for key, sl in (
                ("all", slice(None)),
                ("A", slice(6)),
                ("B", slice(6, None)),
            )
        }
        result["comparisons"][f"{left} to {right}"] = groups
    efforts = result["comparisons"]["Fixed M to Fixed H"]
    result["effort_interaction"] = (
        efforts["B"]["final"]["delta"] - efforts["A"]["final"]["delta"]
    )
    if audited["summary"]["cost"] is not None:
        best = {}
        for problem, options in grid.items():
            solved = [r for r in options.values() if r["final"] == "accepted"]
            best[problem] = (
                min(solved, key=lambda r: r["cost"])["id"] if solved else None
            )
        result["oracle"] = best
    return result

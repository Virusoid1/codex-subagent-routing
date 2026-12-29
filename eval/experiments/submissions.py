"""Private scripted snapshots. Only regrade after closing and validating the batch."""

from __future__ import annotations

import json

from benchmarks import suite
from outcomes.records import DECISIONS, Record, digest, name, refs, require
from .contract import KIND, LOCK


def _script(
    lock: Record,
    cell: str,
    stage: str,
    variant: str,
    captured_ms: int,
    activity_refs: list[str],
) -> tuple[Record, dict[str, str], Record]:
    """Reconstruct the inert record and local grading inputs from the pinned task."""
    require(isinstance(lock, dict) and digest(lock) == LOCK, "Expected v0.3.2 lock")
    require(isinstance(cell, str) and cell.split("-") in lock["cells"], "Invalid cell")
    require(stage in ("first", "final"), "Invalid snapshot stage")
    require(type(captured_ms) is int and captured_ms >= 0, "Invalid capture time")
    activities = refs({"activity_refs": activity_refs}, "activity_refs")
    require(
        bool(activities) and len(set(activities)) == len(activities),
        "Expected distinct activity references",
    )
    task = cell.split("-")[0]
    entry = lock["tasks"][task]
    require(
        isinstance(variant, str) and variant in entry["snapshots"],
        "Unknown scripted variant",
    )
    (target,) = entry["allowed"]
    baseline = suite.visible(task)
    code = suite.variants(task)[variant]
    grading_base = suite.grading_tree(task, baseline)
    private = suite.private_checks(task)
    require(
        digest(baseline) == entry["visible"]
        and digest(grading_base) == entry["grading_tree"]
        and digest(code) == entry["snapshots"][variant]
        and digest(private) == entry["grader"],
        "Local benchmark drift",
    )
    checks = json.loads(baseline["basic.json"])
    checks.update(private)
    # Match suite.qualify on the private reset. The delivered tree stays basic.
    if entry["enhanced"] is not None:
        enhanced = suite.visible(task, enhanced=True)
        require(digest(enhanced) == entry["enhanced"], "Enhanced check drift")
        checks["extra"] = json.loads(enhanced["basic.json"])["extra"]
    expected = {
        "kind": KIND,
        "cell": cell,
        "stage": stage,
        "task": task,
        "condition": "basic",
        "contract": digest(entry),
        "baseline": entry["visible"],
        "variant": variant,
        "captured_ms": captured_ms,
        "activity_refs": activities.copy(),
        "files": {target: code},
        "hashes": {target: entry["snapshots"][variant]},
        "check_ids": list(checks),
        "declared": "accepted"
        if variant in ("reference", "alternative")
        else "rejected",
    }
    return expected, grading_base, checks


def make_snapshot(
    lock: Record,
    cell: str,
    stage: str,
    variant: str,
    captured_ms: int,
    activity_refs: list[str],
) -> Record:
    """Build a synthetic single-file capture without running any checks."""
    expected, _, _ = _script(lock, cell, stage, variant, captured_ms, activity_refs)
    return expected


def _validated(
    lock: Record, cell: str, stage: str, snapshot: Record
) -> tuple[dict[str, str], Record]:
    require(isinstance(snapshot, dict), "Expected a snapshot object")
    expected, grading_base, checks = _script(
        lock,
        cell,
        stage,
        name(snapshot, "variant"),
        snapshot.get("captured_ms", -1),
        refs(snapshot, "activity_refs"),
    )
    declared = name(snapshot, "declared")
    require(declared in DECISIONS, "Invalid declared verdict")
    expected["declared"] = declared
    require(snapshot.keys() == expected.keys(), "Unexpected snapshot fields")
    for field, value in expected.items():
        require(snapshot[field] == value, f"Snapshot {field} mismatch")

    # Use only local objects even when the supplied strings and hashes match.
    staged = {**grading_base, **expected["files"]}
    require(suite.protected(expected["task"], grading_base, staged), "Protected edit")
    return staged, checks


def validate_snapshot(lock: Record, cell: str, stage: str, snapshot: Record) -> None:
    """Verify bindings and the exact file map without staging anything on disk."""
    _validated(lock, cell, stage, snapshot)


def regrade(lock: Record, cell: str, stage: str, snapshot: Record) -> Record:
    """Run the trusted script in a new grading tree, retaining parent disagreement."""
    staged, checks = _validated(lock, cell, stage, snapshot)
    grade = suite._grade(staged, checks)
    prefixes = {"public": "public-", "enhanced": "extra", "failed": "hidden-"}
    require(
        isinstance(grade, dict) and grade.keys() == prefixes.keys(), "Incomplete grade"
    )
    failures: set[str] = set()
    for group, prefix in prefixes.items():
        for key in refs(grade, group):
            require(
                key in checks and key.startswith(prefix) and key not in failures,
                "Unexpected failed check",
            )
            failures.add(key)
    verdict = "rejected" if failures else "accepted"
    return {
        "snapshot_digest": digest(snapshot),
        "variant": snapshot["variant"],
        "declared": snapshot["declared"],
        "verdict": verdict,
        "agrees": verdict == snapshot["declared"],
        "check_ids": list(checks),
        "failed": [key for key in checks if key in failures],
        "results": {key: "failed" if key in failures else "passed" for key in checks},
    }

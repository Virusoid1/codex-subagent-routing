"""Offline private intake. Validate the entire closed batch before private checks."""

from __future__ import annotations

from collections import Counter
from statistics import median

from outcomes.metrics import summarize
from outcomes.records import DECISIONS, Record, digest, require

from . import submissions
from .comparisons import analyze
from .contract import KIND, SCHEMA, frozen, plan
from .reconciliation import fields, instant, reconcile


def _bindings(lock: Record, row: Record, c: Record, events: Record) -> None:
    snapshots = c["snapshots"]
    recovery = (
        "correction"
        if "correction" in events
        else "repair"
        if "repair" in events
        else None
    )
    for stage in ("first", "final"):
        refs = row[stage + "_refs"]
        if stage not in snapshots:
            require(not refs, "Dangling snapshot reference")
            continue
        snap = snapshots[stage]
        submissions.validate_snapshot(lock, row["id"], stage, snap)
        require(refs == [digest(snap)], "Snapshot digest mismatch")
        action = "initial" if stage == "first" else recovery or "initial"
        event = events[action]
        require(
            snap["activity_refs"] == [event["evidence_ref"]],
            "Snapshot activity mismatch",
        )
        if stage == "first":
            review = events.get("review")
            cutoff = (
                (review["at_ms"] - review.get("human_ms", 0))
                if review
                else c["closed_ms"]
            )
            instant(snap["captured_ms"], event["at_ms"], cutoff)
        else:
            instant(
                snap["captured_ms"],
                max(event["at_ms"], c["review_ms"]),
                c["accepted_ms"] if c["accepted_ms"] is not None else c["closed_ms"],
            )
    if len(snapshots) == 2 and not recovery:
        require(
            snapshots["first"]["files"] == snapshots["final"]["files"],
            "Change without recovery",
        )


def _prepare(bundle: Record) -> tuple[Record, Record]:
    fields(bundle, "schema record_kind manifest usage index captures digests", "bundle")
    require(
        bundle["schema"] == SCHEMA and bundle["record_kind"] == KIND,
        "Expected synthetic rehearsal",
    )
    require(
        bundle["digests"]
        == {k: digest(bundle[k]) for k in ("manifest", "usage", "index", "captures")},
        "Section digest mismatch",
    )
    manifest = bundle["manifest"]
    require(isinstance(manifest, dict), "Invalid manifest")
    lock = frozen()
    expected = plan(lock, manifest.get("run_id"), manifest.get("scope"))
    require(digest(manifest) == digest(expected), "Frozen manifest mismatch")
    ledger, events = reconcile(bundle)
    for row in ledger["rows"]:
        key = row["id"]
        _bindings(lock, row, bundle["captures"][key], events[key])
    return lock, ledger


def _grades(lock: Record, row: Record, c: Record) -> None:
    grades = {
        stage: submissions.regrade(lock, row["id"], stage, snap)
        for stage, snap in c["snapshots"].items()
    }
    row.update(
        record_kind=KIND,
        grades=grades,
        graded=len(grades) == 2,
        closure_reason=c["reason"],
        capture_digest=digest(c),
    )
    excluded = []
    if not row["started"] or row["operational_failure"]:
        excluded.append(c["reason"])
    if row["identity"] == "unknown":
        excluded.append("identity_unknown")
    if row["delivered"]:
        for stage in ("first", "final"):
            grade = grades.get(stage)
            if grade is None:
                excluded.append(stage + "_missing")
            else:
                verdict = grade["verdict"]
                if stage == "first":
                    matches = (
                        row["first_grade"] is (verdict == "accepted")
                        and row["attempts"][0]["status"] == verdict
                    )
                else:
                    matches = row["final"] == verdict and (
                        row["parent_rewrite"] is True
                        or row["attempts"][-1]["status"] == verdict
                    )
                if grade["agrees"] and matches:
                    continue
                excluded.append(stage + "_disagreement")
            if stage == "first":
                row.update(first=None, first_grade=None)
            else:
                if row["recorded_final"] in DECISIONS:
                    row.update(final="unknown", accepted_ms=None)
            # The model spend is still incurred, but the outcome is not verified.
            row.update(cost=None, breakdown_complete=False)
        # A takeover follows a rejected same-worker repair. Keep both the
        # reviewer's mistake and the full incurred ledger on a protocol breach.
        if (row["attempt_count"] == 2 and row["parent_first"] is not False) or (
            row["parent_rewrite"]
            and (
                row["attempt_count"] != 2 or row["attempts"][-1]["status"] != "rejected"
            )
        ):
            excluded.append("unsupported_recovery")
            row.update(cost=None, breakdown_complete=False)
        if row["parent_rewrite"] is None or row["replacement"] is None:
            excluded.append("unknown_handling")
        if row["parent_first"] is None:
            excluded.append("missing_review_decision")
    elif row["started"] and not row["operational_failure"]:
        excluded.append("no_delivery")
    if not excluded and (row["first"] is None or row["final"] not in DECISIONS):
        excluded.append("ineligible_delivery")
    row["exclusions"] = excluded
    row["capability_eligible"] = not excluded
    if row["cost"] is None:
        row["activity"] = {k: None for k in row["activity"]}


def _summary(rows: list[Record]) -> Record:
    result = summarize(rows)
    accepted = [r["accepted_ms"] for r in rows if r["final"] == "accepted"]
    closed = [r["elapsed_ms"] for r in rows if r["elapsed_ms"] is not None]
    result.update(
        graded=sum(r["graded"] for r in rows),
        recorded_status=dict(Counter(r["recorded_final"] for r in rows)),
        missing_grades={
            stage: sum(r["delivered"] and stage not in r["grades"] for r in rows)
            for stage in ("first", "final")
        },
        exclusion_counts=dict(
            Counter(reason for r in rows for reason in r["exclusions"])
        ),
        excluded=sum(bool(r["exclusions"]) for r in rows),
        interrupted=sum(r["closure_reason"] == "service_interruption" for r in rows),
        timed_closures=len(closed),
        median_closure_ms=median(closed) if closed else None,
        median_accepted_ms=median(accepted) if accepted else None,
        documented_manual_ms=sum(e["human_ms"] for r in rows for e in r["manual"])
        or None,
    )
    return result


def evaluate(bundle: Record) -> Record:
    """Replay local scripts only. Cost eligibility is independent of quality eligibility."""
    try:
        lock, ledger = _prepare(bundle)
    except (KeyError, TypeError, IndexError, OverflowError) as exc:
        raise ValueError("Malformed rehearsal") from exc
    manifest = bundle["manifest"]
    rows = ledger["rows"]
    for row in rows:
        _grades(lock, row, bundle["captures"][row["id"]])
    summary = _summary(rows)
    scope = manifest["scope"]
    complete = summary["excluded"] == 0
    ledger.update(
        schema=SCHEMA,
        record_kind=KIND,
        scope=scope,
        authorization=manifest["authorization"],
        bundle_digest=digest(bundle),
        digests=bundle["digests"],
        summary=summary,
        by_route={
            route: _summary([r for r in rows if r["route"] == route])
            for route in sorted({r["route"] for r in rows})
        },
        status="complete" if complete and summary["cost"] is not None else "partial",
        analysis=analyze(rows) if scope == "full" and complete else None,
    )
    return ledger

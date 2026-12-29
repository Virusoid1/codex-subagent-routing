"""Validate captures against the frozen roster before trusting cost or grades."""

from __future__ import annotations

from collections import Counter
from typing import Any

from outcomes import audit
from outcomes.records import DECISIONS, WORKER, Record, name, objects, require
from usage_data import TOKEN_FIELDS
from .contract import PRICE_REF, SOURCES, TEMPLATE


def fields(obj: Any, keys: str, where: str) -> None:
    require(
        isinstance(obj, dict) and set(obj) == set(keys.split()),
        f"Unexpected fields in {where}",
    )


def instant(value: Any, start: int, end: int) -> None:
    require(
        type(value) is int and start <= value <= end, "Timestamp outside capture window"
    )


def _settings(pair: list, expected: Record, actor: str, gaps: set) -> None:
    for key, value in zip(("model", "effort"), pair):
        if value in (None, "unknown"):
            gaps.add(f"{actor}_{key}_unknown")
        else:
            require(value == expected[key], f"{actor} {key} mismatch")


def _resources(capture: Record, x: Record, slot: Record, gaps: set) -> None:
    key = x["execution_id"]
    fields(
        capture,
        "events manual snapshots scripted_identity reason received_ms review_ms accepted_ms closed_ms resources",
        key,
    )
    fields(capture["resources"], " ".join(SOURCES), "non-model series")
    require(
        all(v is None for v in capture["resources"].values()),
        "Unverified non-model resources",
    )
    fields(capture["scripted_identity"], "parent worker", "identity")
    for actor, pair in capture["scripted_identity"].items():
        if pair is None:
            if x["started"]:
                gaps.add(f"{actor}_identity_unknown")
        else:
            require(
                x["started"] and isinstance(pair, list) and len(pair) == 2,
                "Invalid scripted identity",
            )
            _settings(pair, slot[actor], actor, gaps)
    manual = {}
    for event in objects(capture, "manual"):
        fields(
            event,
            "execution_id activity evidence_ref at_ms reason human_ms",
            "manual evidence",
        )
        activity = name(event, "activity")
        require(
            event["execution_id"] == key and activity not in manual,
            "Wrong or repeated manual owner",
        )
        name(event, "reason")
        manual[activity] = name(event, "evidence_ref")
        instant(event["human_ms"], 1, slot["window"][1] - slot["window"][0])
    require(x["parent"]["manual"] == manual, "Manual exclusion lacks proof")


def _window(x: Record, c: Record, slot: Record) -> None:
    start, end = slot["window"]
    out = x["outcome"]
    if not x["started"]:
        require(
            c["reason"] == "budget_stop"
            and not x["links"]
            and not c["events"]
            and not c["manual"]
            and not x["parent"]["events"]
            and not c["snapshots"]
            and not x["operational_failure"]
            and out["final_status"] == "cancelled"
            and all(
                c[k] is None
                for k in ("received_ms", "review_ms", "closed_ms", "accepted_ms")
            )
            and out["elapsed_ms"] is None
            and out["first_delivery_accepted"] is None
            and out["parent_first_accepted"] is None
            and out["parent_rewrite"] is not True,
            "Invalid pre-start stop",
        )
        return
    instant(c["received_ms"], start, end - 1)
    instant(c["closed_ms"], c["received_ms"], end - 1)
    require(
        c["closed_ms"] - c["received_ms"] == out["elapsed_ms"],
        "Closure elapsed mismatch",
    )
    interrupted = any(a["status"] == "interrupted" for a in x["attempts"])
    require(not interrupted or x["operational_failure"], "Unreported interruption")
    if x["operational_failure"]:
        require(c["reason"] == "service_interruption", "Missing interruption reason")
    else:
        require(c["reason"] == "closed", "Invalid closure reason")
    if out["final_status"] == "accepted":
        instant(c["accepted_ms"], c["received_ms"], c["closed_ms"])
    else:
        require(c["accepted_ms"] is None, "Unaccepted work has acceptance time")
    delivered = any(a["status"] in DECISIONS for a in x["attempts"])
    if delivered and c["review_ms"] is None:
        require(
            x["operational_failure"]
            and out["parent_first_accepted"] is None
            and out["final_status"] not in DECISIONS
            and len(x["attempts"]) == 1
            and "final" not in c["snapshots"],
            "Missing review",
        )
    elif delivered:
        instant(c["review_ms"], c["received_ms"], c["closed_ms"])
    else:
        require(
            not c["snapshots"]
            and c["review_ms"] is None
            and out["first_delivery_accepted"] is None
            and out["parent_first_accepted"] is None
            and out["final_status"] not in DECISIONS,
            "No delivered work to grade",
        )


def _participants(x: Record, slot: Record, gaps: set) -> None:
    key = x["execution_id"]
    fields(
        x,
        "task_id execution_id benchmark_task_id acceptance_contract_ref record_kind started route parent attempts links complete_links operational_failure outcome",
        key,
    )
    require(
        x["benchmark_task_id"] == slot["problem"]
        and x["route"] == slot["route"]
        and x["acceptance_contract_ref"] == slot["contract"],
        "Cell or contract mismatch",
    )
    fields(
        x["outcome"],
        "first_delivery_accepted first_delivery_evidence_refs parent_first_accepted final_status acceptance_evidence_refs judge parent_rewrite model_replacement elapsed_ms",
        "outcome",
    )
    require(x["outcome"]["judge"] == "trusted-variant-replay", "Unrecognized judge")
    parent = x["parent"]
    fields(parent, "execution_id thread_id events manual", "parent")
    require(
        parent["thread_id"] == slot["parent"]["thread_id"]
        and parent["execution_id"] == key,
        "Parent roster mismatch",
    )
    for event in parent["events"]:
        fields(event, "response_id turn_id activity", "parent capture")
    require(
        len(x["attempts"]) <= 2 and x["outcome"]["model_replacement"] is not True,
        "Recovery limit exceeded",
    )
    require(
        bool(x["attempts"]) == x["started"] or x["operational_failure"],
        "Missing attempt record",
    )
    for a in x["attempts"]:
        fields(
            a,
            "attempt_id thread_id turn_ids requested_model requested_effort status",
            "attempt",
        )
        require(a["thread_id"] == slot["worker"]["thread_id"], "Worker roster mismatch")
        _settings(
            [a["requested_model"], a["requested_effort"]],
            slot["worker"],
            "request",
            gaps,
        )
    if len(x["attempts"]) == 2:
        require(
            x["attempts"][0]["status"] == "rejected",
            "Repair without rejected first attempt",
        )


def _captured_events(
    x: Record, c: Record, slot: Record, source: Record, claims: Counter, gaps: set
) -> Record:
    _resources(c, x, slot, gaps)
    require(
        isinstance(c["snapshots"], dict) and set(c["snapshots"]) <= {"first", "final"},
        "Invalid snapshot slots",
    )
    _window(x, c, slot)
    start, end = c["received_ms"], c["closed_ms"]
    events = {}
    for event in objects(c, "events"):
        activity = name(event, "activity")
        worker = activity in WORKER
        fields(
            event,
            "thread_id turn_id response_id activity evidence_ref at_ms"
            + (" attempt_id" if worker else ""),
            "capture event",
        )
        require(
            activity in {"assignment", "initial", "review", "repair", "correction"},
            "Unexpected activity",
        )
        actor = "worker" if worker else "parent"
        rid = name(event, "response_id")
        name(event, "evidence_ref")
        name(event, "turn_id")
        require(
            event["thread_id"] == slot[actor]["thread_id"], "Capture actor mismatch"
        )
        if worker:
            n = int(activity == "repair")
            require(n < len(x["attempts"]), "Unexpected repair")
            attempt = x["attempts"][n]
            require(
                attempt["attempt_id"] == event["attempt_id"]
                and event["turn_id"] in attempt["turn_ids"],
                "Wrong attempt",
            )
        instant(event["at_ms"], start, end)
        require(activity not in events, "Duplicate activity receipt")
        events[activity] = event
        if rid in source:
            r = source[rid]
            require(
                r["role"] == ("child" if worker else "root")
                and r["root_thread_id"] == slot["parent"]["thread_id"]
                and all(event[k] == r[k] for k in ("thread_id", "turn_id"))
                and r["timestamp"] == event["at_ms"],
                "Source participant or timestamp mismatch",
            )
            _settings([r["context_model"], r["effort"]], slot[actor], actor, gaps)
        else:
            gaps.add(actor + "_capture_missing")
    for event in c["manual"]:
        instant(event["at_ms"], start, end)
        require(event["activity"] not in events, "Double-counted manual event")
        events[event["activity"]] = event
    for link in x["links"]:
        rid = link["response_id"]
        fields(
            link,
            "thread_id turn_id response_id activity evidence_ref"
            + (" attempt_id" if link["activity"] in WORKER else ""),
            "claim",
        )
        if claims[rid] > 1:  # all such claims are quarantined by audit
            continue
        claimed = events.get(link["activity"])
        require(
            claimed is not None
            and "response_id" in claimed
            and link == {k: v for k, v in claimed.items() if k != "at_ms"},
            "Uncorroborated activity claim",
        )
    if not x["started"]:
        return events
    expected = ["assignment"]
    if x["attempts"]:
        expected.append("initial")
    if c["review_ms"] is not None:
        expected.append("review")
    if len(x["attempts"]) == 2:
        expected.append("repair")
    if x["outcome"]["parent_rewrite"]:
        expected.append("correction")
    # Only a documented outage may end the trace before a response arrives.
    if x["operational_failure"] and (
        not x["attempts"] or x["attempts"][-1]["status"] not in DECISIONS
    ):
        while (
            expected
            and expected[-1] not in events
            and expected[-1] in {"assignment", "initial", "repair"}
        ):
            expected.pop()
        if "initial" not in events or (
            len(x["attempts"]) == 2 and "repair" not in events
        ):
            gaps.add("worker_capture_missing")
    require(set(events) == set(expected), "Missing or unexpected activity evidence")
    times = [events[k]["at_ms"] for k in expected]
    require(times == sorted(times), "Activity order mismatch")
    for activity, previous in zip(expected, [start, *times]):
        event = events[activity]
        if "human_ms" in event:
            instant(event["at_ms"] - event["human_ms"], previous, event["at_ms"])
    if "review" in events:
        require(
            events["review"]["at_ms"] == c["review_ms"], "Review timestamp mismatch"
        )
    return events


def _basis(usage: Record, index: Record, manifest: Record) -> Record:
    fields(
        usage,
        "schema_version record_kind responses filters coverage totals cost_basis",
        "usage",
    )
    fields(usage["coverage"], "status gaps", "coverage")
    fields(usage["cost_basis"], "type rates_per_million", "pricing")
    fields(usage["totals"], " ".join((*TOKEN_FIELDS, "responses")), "totals")
    require(
        all(type(v) is int and v >= 0 for v in usage["totals"].values()),
        "Invalid totals",
    )
    fields(
        index,
        "schema_version record_kind run_id currency pricing_basis_ref executions unrelated usage_digest",
        "index",
    )
    for obj in (usage, index):
        require(
            type(obj["schema_version"]) is int
            and obj["schema_version"] == 1
            and obj["record_kind"] == TEMPLATE,
            "Mixed evidence or schema",
        )
    require(
        index["run_id"] == manifest["run_id"]
        and index["currency"] == "units"
        and index["pricing_basis_ref"] == PRICE_REF,
        "Price or run mismatch",
    )
    require(
        usage["filters"] == {"scope": "all", "models": []} and not index["unrelated"],
        "Unsupported exclusions",
    )
    for model, price in usage["cost_basis"]["rates_per_million"].items():
        rate = manifest["price_basis"]["models"].get(model)
        require(
            rate is not None
            and price == dict(input=rate, cached_input=rate, output=rate),
            "Incompatible rates",
        )
    source = {}
    for r in usage["responses"]:
        fields(
            r,
            " ".join(
                (
                    *TOKEN_FIELDS,
                    "thread_id",
                    "root_thread_id",
                    "turn_id",
                    "response_id",
                    "context_model",
                    "effort",
                    "role",
                    "timestamp",
                )
            ),
            "source row",
        )
        require(type(r["timestamp"]) is int, "Invalid charge time")
        require(r["response_id"] not in source, "Duplicate captured response")
        source[r["response_id"]] = r
    coverage = usage["coverage"]
    require(
        coverage["status"] in ("complete_for_indexed_candidates", "partial", "unknown")
        and isinstance(coverage["gaps"], list)
        and all(isinstance(s, str) and s for s in coverage["gaps"]),
        "Invalid coverage",
    )
    return source


def reconcile(bundle: Record) -> tuple[Record, Record]:
    usage, index, manifest = bundle["usage"], bundle["index"], bundle["manifest"]
    # Reuse the v0.3.1 exclusive-ownership ledger, including its unresolved buckets.
    require(
        all(
            isinstance(o, dict) and o.get("record_kind") == TEMPLATE
            for o in (usage, index)
        ),
        "Mixed evidence kinds",
    )
    ledger = audit(usage, index)
    source = _basis(usage, index, manifest)
    sequence = manifest["sequence"]
    captures = bundle["captures"]
    require(
        isinstance(captures, dict)
        and set(captures) == set(sequence)
        and [x["task_id"] for x in index["executions"]] == sequence,
        "Missing, repeated or reordered cell",
    )
    claims = Counter(
        link["response_id"] for x in index["executions"] for link in x["links"]
    )
    events = {}
    seen = set()
    evidence = set()
    stopped = False
    for x, row in zip(index["executions"], ledger["rows"]):
        key = x["task_id"]
        slot = manifest["roster"][key]
        c = captures[key]
        gaps: set[str] = set()
        _participants(x, slot, gaps)
        require(not (stopped and x["started"]), "Started after stop")
        stopped = not x["started"]
        events[key] = _captured_events(x, c, slot, source, claims, gaps)
        actor_ids = {r["response_id"] for r in row["charges"]}
        for event in events[key].values():
            ref = event["evidence_ref"]
            require(ref not in evidence, "Reused evidence reference")
            evidence.add(ref)
            if "response_id" in event:
                rid = event["response_id"]
                require(rid not in seen, "Repeated capture owner")
                seen.add(rid)
                if rid not in actor_ids:
                    row["issues"].append("unreconciled_" + event["activity"])
                    row.update(
                        cost=None,
                        incurred_cost=None,
                        breakdown_complete=False,
                        attribution="partial" if actor_ids else "unknown",
                    )
        # Identity and participation come from the separate capture, even when
        # two cost claims dispute a response. Never infer a grade from a bill.
        for a in x["attempts"]:
            if len(a["turn_ids"]) != 1:
                gaps.add("unverified_attempt_turns")
        row["identity_gaps"] = sorted(gaps)
        row["worker_repair"] = "repair" in events[key]
        row["recorded_final"] = x["outcome"]["final_status"]
        row["final"] = row["recorded_final"]
        row["issues"] = [
            issue
            for issue in row["issues"]
            if issue not in {"unsupported_acceptance", "not_closed_with_verdict"}
        ]
        row["identity"] = (
            "not_started"
            if stopped
            else "unknown"
            if row["identity_gaps"]
            else "scripted"
        )
        row["backend_identity"] = None
        row["resources"] = c["resources"]
        row["manual"] = c["manual"]
        row["accepted_ms"] = (
            c["accepted_ms"] - c["received_ms"]
            if c["accepted_ms"] is not None
            else None
        )
    require(set(source) <= seen, "Usage outside planned roster")
    return ledger, events

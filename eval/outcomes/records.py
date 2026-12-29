"""Validation for the offline experiment index and its collector snapshot."""

from __future__ import annotations

from hashlib import sha256
import json
from typing import Any

from usage_data import valid_usage, validate_prices

Record = dict[str, Any]
ACTIVITIES = {
    "assignment",
    "initial",
    "review",
    "repair",
    "correction",
    "other",
    "unsplit",
    "polish",
}
WORKER = {"initial", "repair"}
PARENT = ACTIVITIES - WORKER
DECISIONS = {"accepted", "rejected"}
STATUSES = DECISIONS | {"unknown", "pending", "cancelled"}


def digest(data: Any) -> str:
    return sha256(
        json.dumps(
            data, sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def name(record: Record, key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected nonempty {key}")
    return value


def objects(record: Record, key: str) -> list[Record]:
    value = record.get(key)
    if not isinstance(value, list) or not all(isinstance(x, dict) for x in value):
        raise ValueError(f"Expected object array {key}")
    return value


def refs(record: Record, key: str) -> list[str]:
    values = record.get(key)
    if not isinstance(values, list) or any(
        not isinstance(v, str) or not v.strip() for v in values
    ):
        raise ValueError(f"Invalid evidence list {key}")
    return values


def _validate_fingerprints(export: Record) -> None:
    captured = {}
    for source in objects(export, "source_fingerprints"):
        thread = name(source, "thread_id")
        size = source.get("bytes_captured")
        sha = name(source, "sha256")
        require(thread not in captured, "Duplicate source fingerprint")
        require(type(size) is int and size >= 0, "Invalid capture size")
        require(
            len(sha) == 64 and all(c in "0123456789abcdef" for c in sha),
            "Invalid fingerprint",
        )
        captured[thread] = size
    require(
        bool(captured)
        and all(captured.get(r["thread_id"], 0) > 0 for r in export["responses"]),
        "Observed inputs need fingerprints for every response thread",
    )


def _validate_parent(parent: Record) -> None:
    require(isinstance(parent, dict), "Invalid parent")
    name(parent, "execution_id")
    name(parent, "thread_id")
    seen = set()
    for event in objects(parent, "events"):
        rid = name(event, "response_id")
        name(event, "turn_id")
        require(name(event, "activity") in PARENT, "Invalid parent activity")
        require(rid not in seen, "Repeated parent response")
        seen.add(rid)
    manual = parent.get("manual", {})
    require(isinstance(manual, dict), "Invalid manual evidence")
    for activity in manual:
        require(
            activity in {"assignment", "review", "correction"},
            "Invalid manual activity",
        )
        name(manual, activity)


def validate(export: Record, index: Record) -> None:
    require(
        isinstance(export, dict) and isinstance(index, dict), "Expected JSON objects"
    )
    require(
        index.get("schema_version") == 1 and export.get("schema_version") == 1,
        "Unsupported schema",
    )
    require(index.get("usage_digest") == digest(export), "Snapshot digest mismatch")
    name(index, "run_id")
    name(index, "currency")
    name(index, "pricing_basis_ref")
    filters = export.get("filters")
    require(
        isinstance(filters, dict)
        and filters.get("scope") == "all"
        and filters.get("models") == [],
        "Need unfiltered all-role detail",
    )
    for field in ("coverage", "cost_basis", "totals"):
        require(isinstance(export.get(field), dict), f"Missing {field}")
    basis = export["cost_basis"]
    rates = validate_prices(basis.get("rates_per_million"))
    require(
        basis.get("type") == "user_supplied_estimate"
        or (basis.get("type") == "unknown" and not rates),
        "Invalid price basis",
    )
    for r in objects(export, "responses"):
        name(r, "response_id")
        name(r, "thread_id")
        name(r, "context_model")
        for k in ("effort", "turn_id", "role", "root_thread_id"):
            require(r.get(k) is None or isinstance(r[k], str), f"Invalid {k}")
        require(valid_usage(r), "Invalid token components")
    kind = name(index, "record_kind")
    require(kind in {"observed", "synthetic-template"}, "Invalid record kind")
    require(export.get("record_kind", kind) == kind, "Mixed evidence kinds")
    if kind == "observed":
        _validate_fingerprints(export)
    seen = set()
    for item in objects(index, "executions"):
        task = name(item, "task_id")
        require(
            task == item.get("execution_id") and task not in seen,
            "Duplicate or invalid execution",
        )
        seen.add(task)
        require(name(item, "record_kind") == kind, "Mixed evidence kinds")
        for key in ("benchmark_task_id", "route", "acceptance_contract_ref"):
            name(item, key)
        for flag in ("operational_failure", "started", "complete_links"):
            require(type(item.get(flag)) is bool, f"Invalid {flag}")
        if "parent" in item:
            _validate_parent(item["parent"])
        attempts = objects(item, "attempts")
        ids = set()
        for attempt in attempts:
            aid = name(attempt, "attempt_id")
            require(aid not in ids, "Duplicate attempt")
            ids.add(aid)
            name(attempt, "thread_id")
            refs(attempt, "turn_ids")
            for key in ("requested_model", "requested_effort"):
                if attempt.get(key) is not None:
                    name(attempt, key)
            require(
                name(attempt, "status") in STATUSES | {"interrupted"}, "Invalid attempt"
            )
        for link in objects(item, "links"):
            for key in ("thread_id", "turn_id", "response_id", "evidence_ref"):
                name(link, key)
            activity = name(link, "activity")
            require(activity in ACTIVITIES, "Unknown activity")
            if activity in WORKER:
                require(name(link, "attempt_id") in ids, "Unknown attempt")
            elif link.get("attempt_id") is not None:
                raise ValueError("Parent activity cannot claim a worker attempt")
        out = item.get("outcome")
        if not isinstance(out, dict):
            raise ValueError("Missing outcome")
        require(name(out, "final_status") in STATUSES, "Invalid verdict")
        for flag in (
            "parent_rewrite",
            "model_replacement",
            "first_delivery_accepted",
            "parent_first_accepted",
        ):
            require(
                flag in out and (out[flag] is None or type(out[flag]) is bool),
                f"Invalid {flag}",
            )
        if out.get("regrade_evidence_ref") is not None:
            name(out, "regrade_evidence_ref")
        elapsed = out.get("elapsed_ms")
        require(
            elapsed is None or (type(elapsed) is int and elapsed >= 0),
            "Invalid elapsed time",
        )
        refs(out, "first_delivery_evidence_refs")
        refs(out, "acceptance_evidence_refs")
        require(
            item["started"] or (not attempts and out["final_status"] not in DECISIONS),
            "Unstarted execution with delivery",
        )
    require(bool(seen), "No planned executions")
    for unrelated in objects(index, "unrelated"):
        name(unrelated, "response_id")
        name(unrelated, "evidence_ref")

"""Reconcile a single frozen all-role export against explicit, exclusive links."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Any

from usage_data import TOKEN_FIELDS
from benchmarks.protocol import PROTOCOL, route_pair
from .metrics import summarize, total
from .participation import matches, participant_gaps
from .records import ACTIVITIES, DECISIONS, Record, validate


def _price(row: Record, rates: Record) -> float | None:
    rate = rates.get(row["context_model"])
    if not rate or row["context_model"] == "unknown" or row["cache_write_input_tokens"]:
        return None
    cached = row["cached_input_tokens"]
    return float(
        (
            (row["input_tokens"] - cached) * Decimal(str(rate["input"]))
            + cached * Decimal(str(rate["cached_input"]))
            + row["output_tokens"] * Decimal(str(rate["output"]))
        )
        / 1_000_000
    )


def _bucket(rows: list[Record]) -> Record:
    tokens = {k: sum(r[k] for r in rows) for k in TOKEN_FIELDS}
    tokens["uncached_input_tokens"] = (
        tokens["input_tokens"] - tokens["cached_input_tokens"]
    )
    return {
        "count": len(rows),
        "priced": sum(r["estimate"] is not None for r in rows),
        "known": total([r["estimate"] for r in rows], complete=False),
        **tokens,
    }


def _outcome(item: Record, linked: list[Record], issues: set[str]) -> Record:
    out = item["outcome"]
    attempts = item["attempts"]
    judge = bool(isinstance(out.get("judge"), str) and out["judge"].strip())
    final = out["final_status"]
    if final in DECISIONS and not (judge and out["acceptance_evidence_refs"]):
        final = "unknown"
    delivered = any(a["status"] in DECISIONS for a in attempts)
    grade = (
        out["first_delivery_accepted"]
        if (judge and delivered and out["first_delivery_evidence_refs"])
        else None
    )
    first = grade
    activities = {c["activity"] for c in linked}
    repair = "repair" in activities
    prior_rejection = any(a["status"] == "rejected" for a in attempts[:-1])
    if first and (
        out["model_replacement"]
        or out["parent_rewrite"]
        or repair
        or prior_rejection
        or "correction" in activities
    ):
        first = False
    if first and (out["model_replacement"] is None or out["parent_rewrite"] is None):
        first = None
    issues.update(participant_gaps(item, linked, delivered))
    if (
        "interrupted" in {a["status"] for a in attempts}
        and not item["operational_failure"]
    ):
        issues.add("unreported_interruption")
    identity = []
    expected = (
        route_pair(item["route"], item["record_kind"])
        if item["route"] in PROTOCOL["routes"]
        else None
    )
    for position, a in enumerate(attempts):
        charges = [
            c
            for c in linked
            if c.get("attempt_id") == a["attempt_id"]
            and c["activity"] in {"initial", "repair"}
        ]
        if not charges or set(a["turn_ids"]) - {c["turn_id"] for c in charges}:
            issues.add("missing_attempt_usage")
        actual = {(c["context_model"], c.get("effort")) for c in charges}
        requested = (a.get("requested_model"), a.get("requested_effort"))
        if (
            not all(requested)
            or actual != {requested}
            or (position == 0 and expected is not None and expected != requested)
        ):
            identity.append(a["attempt_id"])
    bucket = _bucket(linked)
    ownership_complete = not issues
    incurred = total([c["estimate"] for c in linked]) if ownership_complete else None

    # Outcome uncertainty does not erase attributable usage already incurred.
    manual = item.get("parent", {}).get("manual", {})
    if ("correction" in activities or "correction" in manual) and out[
        "parent_rewrite"
    ] is not True:
        issues.add("contradictory_correction")
        final = "unknown"
    if final == "accepted":
        corrected = out["parent_rewrite"] is True and "missing_correction" not in issues
        accepted_delivery = bool(attempts and attempts[-1]["status"] == "accepted")
        last_repair = len(attempts) > 1 and any(
            c["activity"] == "repair" and c["attempt_id"] == attempts[-1]["attempt_id"]
            for c in linked
        )
        recovered = accepted_delivery and (
            (grade is not False and not prior_rejection)
            or last_repair
            or (len(attempts) > 1 and out["model_replacement"])
        )
        regraded = delivered and out.get("regrade_evidence_ref")
        if not (corrected or recovered or regraded):
            issues.add("unsupported_acceptance")
            final = "unknown"
    if final not in DECISIONS:
        issues.add("not_closed_with_verdict")
    interrupted = item["operational_failure"] or "unreported_interruption" in issues
    cost = incurred if not issues else None
    breakdown = cost is not None and "unsplit" not in activities
    activity = {
        k: total([c["estimate"] for c in linked if c["activity"] == k])
        if k in activities
        else 0
        for k in sorted(ACTIVITIES)
    }
    return {
        "id": item["task_id"],
        "problem": item["benchmark_task_id"],
        "route": item["route"],
        "contract": item["acceptance_contract_ref"],
        "started": item["started"],
        "delivered": delivered,
        "first_grade": grade,
        "first": first,
        "parent_first": out["parent_first_accepted"],
        "final": final,
        "judge": out.get("judge"),
        "elapsed_ms": out.get("elapsed_ms"),
        "first_refs": out["first_delivery_evidence_refs"],
        "final_refs": out["acceptance_evidence_refs"],
        "attempt_count": len(attempts),
        "attempts": [
            {
                k: a.get(k)
                for k in (
                    "attempt_id",
                    "thread_id",
                    "turn_ids",
                    "requested_model",
                    "requested_effort",
                    "status",
                )
            }
            for a in attempts
        ],
        "parent_rewrite": out["parent_rewrite"],
        "worker_repair": repair,
        "replacement": out["model_replacement"],
        "operational_failure": interrupted,
        "capability_eligible": bool(
            delivered
            and final in DECISIONS
            and not interrupted
            and not identity
            and out["model_replacement"] is False
            and out["parent_rewrite"] is not None
        ),
        "incurred_cost": incurred,
        "regrade_evidence_ref": out.get("regrade_evidence_ref"),
        "identity_gaps": identity,
        "issues": sorted(issues),
        "attribution": "unknown"
        if not linked
        else ("complete" if ownership_complete else "partial"),
        "pricing": "unknown"
        if not bucket["priced"]
        else ("complete" if bucket["priced"] == len(linked) else "partial"),
        "known": bucket["known"],
        "cost": cost,
        "usage": bucket,
        "charges": linked,
        "activity": activity,
        "breakdown_complete": breakdown,
    }


def audit(export: Record, index: Record) -> Record:
    validate(export, index)
    executions = {r["task_id"]: r for r in index["executions"]}
    links: dict[str, list[tuple[str, Record]]] = defaultdict(list)
    issues: dict[str, set[str]] = defaultdict(set)
    global_gaps: set[str] = set()
    subtree = export["filters"].get("root_thread")
    parent_owners: dict[str, set[str]] = defaultdict(set)
    for key, item in executions.items():
        parent = item.get("parent", {})
        if subtree is not None and subtree != parent.get("thread_id"):
            issues[key].add("incomplete_subtree")
        for event in parent.get("events", []):
            parent_owners[event["response_id"]].add(key)
        for link in item["links"]:
            links[link["response_id"]].append((key, link))
    excluded = {r["response_id"] for r in index["unrelated"]}
    coverage = export["coverage"]
    if (
        coverage.get("status") != "complete_for_indexed_candidates"
        or coverage.get("gaps") != []
    ):
        global_gaps.add("partial_source")
    rates = export["cost_basis"]["rates_per_million"]
    unique: dict[str, Record] = {}
    conflicts: set[str] = set()
    for r in export["responses"]:
        rid = r["response_id"]
        source = {
            k: r.get(k)
            for k in (
                *TOKEN_FIELDS,
                "thread_id",
                "turn_id",
                "response_id",
                "context_model",
                "effort",
                "role",
                "root_thread_id",
                "timestamp",
            )
        }
        source["estimate"] = _price(r, rates)
        if unique.setdefault(rid, source) != source:
            conflicts.add(rid)
    for rid in conflicts:
        del unique[rid]
        global_gaps.add("conflicting_source")
    source_total = _bucket(list(unique.values()))
    if any(export["totals"].get(k) != source_total[k] for k in TOKEN_FIELDS) or (
        export["totals"].get("responses") != len(unique)
    ):
        global_gaps.add("source_totals_mismatch")
    assigned: dict[str, list[Record]] = defaultdict(list)
    unresolved: list[Record] = []
    unrelated: list[Record] = []
    if excluded - unique.keys():
        global_gaps.add("missing_unrelated_response")
    for rid in links.keys() - unique.keys():
        for key, _ in links[rid]:
            issues[key].add("missing_response")
    for rid, r in unique.items():
        claims = links.get(rid, [])
        owners = parent_owners.get(rid, set())
        if not claims and rid in excluded and not owners:
            unrelated.append(r)
        elif (
            len(claims) == 1
            and rid not in excluded
            and (not owners or owners == {claims[0][0]})
            and matches(executions[claims[0][0]], claims[0][1], r)
        ):
            key, link = claims[0]
            assigned[key].append(
                {
                    **r,
                    "activity": link["activity"],
                    "attempt_id": link.get("attempt_id"),
                    "evidence_ref": link["evidence_ref"],
                }
            )
        else:
            unresolved.append(r)
            if not claims and not owners:
                global_gaps.add("unclaimed_response")
            for key in owners:
                issues[key].add("disputed_response")
            for key, _ in claims:
                issues[key].add("disputed_response")
    rows = [
        _outcome(item, assigned[key], issues[key] | global_gaps)
        for key, item in executions.items()
    ]
    reconciliation: dict[str, Any] = {
        "source": source_total,
        "assigned": _bucket([r for group in assigned.values() for r in group]),
        "unrelated": _bucket(unrelated),
        "unresolved": _bucket(unresolved),
        "conflicting_ids": sorted(conflicts),
        "unresolved_ids": [r["response_id"] for r in unresolved],
        "missing_ids": sorted((links.keys() | parent_owners.keys()) - unique.keys()),
        "gaps": sorted(global_gaps),
    }
    return {
        "run_id": index["run_id"],
        "record_kind": index["record_kind"],
        "currency": index["currency"],
        "pricing_basis_ref": index["pricing_basis_ref"],
        "cost_scope": "model usage estimates only",
        "account_charges": None,
        "usage_digest": index["usage_digest"],
        "reconciliation": reconciliation,
        "rows": rows,
        "summary": summarize(rows),
    }

"""Construct invented evidence only. All monetary amounts and clocks are fictional."""

from __future__ import annotations

from examples.synthetic import finish, matrix
from experiments.contract import KIND, SCHEMA, SOURCES, frozen, plan
from experiments.submissions import make_snapshot
from outcomes.records import Record, digest

CASES = (
    "complete",
    "disputed",
    "interrupted",
    "before-response",
    "before-review",
    "during-repair",
    "disputed-rework",
    "stopped",
    "unpriced",
    "unknown-identity",
    "disagreement",
    "manual",
    "missing",
)


def seal(bundle: Record) -> Record:
    """Freeze the fixture sections. Never called in the importer."""
    usage = bundle["usage"]
    index = bundle["index"]
    finish(usage, index)
    bundle["digests"] = {
        k: digest(bundle[k]) for k in ("manifest", "usage", "index", "captures")
    }
    return bundle


def _stop(x: Record) -> None:
    x.update(started=False, attempts=[], links=[])
    x["parent"]["events"] = []
    x["outcome"].update(
        first_delivery_accepted=None,
        first_delivery_evidence_refs=[],
        parent_first_accepted=None,
        final_status="cancelled",
        acceptance_evidence_refs=[],
        elapsed_ms=None,
        parent_rewrite=None,
        model_replacement=None,
    )


def _interrupt(x: Record) -> None:
    x.update(attempts=x["attempts"][:1], links=x["links"][:2], operational_failure=True)
    x["parent"]["events"] = x["parent"]["events"][:1]
    x["attempts"][0]["status"] = "interrupted"
    x["outcome"].update(
        first_delivery_accepted=None,
        first_delivery_evidence_refs=[],
        parent_first_accepted=None,
        final_status="cancelled",
        acceptance_evidence_refs=[],
        parent_rewrite=False,
        model_replacement=False,
    )


def _record(
    lock: Record, x: Record, slot: Record, rows: dict[str, Record], mode: str
) -> tuple[Record, list]:
    key = x["execution_id"]
    outcome = x["outcome"]
    x["acceptance_contract_ref"] = slot["contract"]
    x["parent"]["thread_id"] = slot["parent"]["thread_id"]
    for attempt in x["attempts"]:
        attempt["thread_id"] = slot["worker"]["thread_id"]
    start = slot["window"][0]
    active = x["started"]
    end = start + outcome["elapsed_ms"] if active else None
    delivered = active and not x["operational_failure"]
    events = []
    responses = []
    by_activity = {}
    for n, link in enumerate(x["links"], 1):
        ref = link["evidence_ref"]
        actor = "worker" if link.get("attempt_id") else "parent"
        link["thread_id"] = slot[actor]["thread_id"]
        row = rows[link["response_id"]]
        row.update(
            thread_id=link["thread_id"],
            root_thread_id=x["parent"]["thread_id"],
            timestamp=start + n * 1000,
        )
        by_activity[link["activity"]] = ref
        events.append(dict(**link, at_ms=row["timestamp"]))
        responses.append(row)
    manual = []
    if mode == "manual":
        ref = by_activity["review"]
        manual.append(
            dict(
                execution_id=key,
                activity="review",
                evidence_ref=ref,
                at_ms=start + 3000,
                reason="offline checklist",
                human_ms=500,
            )
        )
        x["parent"]["manual"] = {"review": ref}
        x["parent"]["events"] = [
            e for e in x["parent"]["events"] if e["activity"] != "review"
        ]
        x["links"] = [e for e in x["links"] if e["activity"] != "review"]
        events = [e for e in events if e["activity"] != "review"]
        responses = [r for r in responses if r["response_id"] != key + "-review"]
    snapshots = {}
    accepted = None
    if delivered:
        assert end is not None
        first = "reference" if outcome["first_delivery_accepted"] else "initial"
        last = first
        action = "initial"
        if outcome["parent_rewrite"] or len(x["attempts"]) > 1:
            action = "correction" if outcome["parent_rewrite"] else "repair"
            last = "alternative" if outcome["final_status"] == "accepted" else "wrong1"
        for stage, variant, at, activity in (
            ("first", first, start + 2500, "initial"),
            ("final", last, end - 1000, action),
        ):
            snapshots[stage] = make_snapshot(
                lock, key, stage, variant, at, [by_activity[activity]]
            )
        if outcome["final_status"] == "accepted":
            accepted = end - 500
        if mode == "disagreement":
            snapshots["final"]["declared"] = (
                "rejected"
                if snapshots["final"]["declared"] == "accepted"
                else "accepted"
            )
        if mode == "missing":
            del snapshots["final"]
        outcome["first_delivery_evidence_refs"] = [digest(snapshots["first"])]
        outcome["acceptance_evidence_refs"] = (
            [digest(snapshots["final"])] if "final" in snapshots else []
        )
    outcome["judge"] = "trusted-variant-replay"
    backend = {
        role: [slot[role]["model"], slot[role]["effort"]] if active else None
        for role in ("parent", "worker")
    }
    if mode == "unknown-identity":
        backend["worker"] = None
    return {
        "events": events,
        "manual": manual,
        "snapshots": snapshots,
        "scripted_identity": backend,
        "reason": "budget_stop"
        if not active
        else "service_interruption"
        if not delivered
        else "closed",
        "received_ms": start if active else None,
        "review_ms": start + 3000 if delivered else None,
        "accepted_ms": accepted,
        "closed_ms": end,
        "resources": {k: None for k in SOURCES},
    }, responses


def construct(run_id: str, scope: str = "full", case: str = "complete") -> Record:
    if case not in CASES:
        raise ValueError("Unknown rehearsal")
    lock = frozen()
    manifest = plan(lock, run_id, scope)
    usage, index = matrix()
    entries = {x["task_id"]: x for x in index["executions"]}
    rows = {r["response_id"]: r for r in usage["responses"]}
    usage["responses"] = []
    index.update(run_id=run_id, executions=[])
    captures = {}
    for i, key in enumerate(manifest["sequence"]):
        x = entries[key]
        if case == "stopped" and i >= 6:
            _stop(x)
        elif case == "interrupted" and i == 0:
            _interrupt(x)
        captures[key], responses = _record(
            lock, x, manifest["roster"][key], rows, case if i == 0 else "complete"
        )
        if i == 0 and case in ("before-response", "before-review", "during-repair"):
            c = captures[key]
            keep = {"before-response": 1, "before-review": 2, "during-repair": 4}[case]
            x.update(links=x["links"][:keep], operational_failure=True)
            x["outcome"].update(final_status="cancelled", acceptance_evidence_refs=[])
            c.update(
                events=c["events"][:keep],
                reason="service_interruption",
                accepted_ms=None,
            )
            c["snapshots"].pop("final")
            responses = responses[:keep]
            if case == "during-repair":
                x["attempts"][-1]["status"] = "interrupted"
            else:
                x["parent"]["events"] = x["parent"]["events"][:1]
                x["outcome"]["parent_first_accepted"] = None
                x["attempts"] = x["attempts"][:1]
                c["review_ms"] = None
                if case == "before-response":
                    x["attempts"][0].update(status="interrupted", turn_ids=[])
                    x["outcome"].update(
                        first_delivery_accepted=None, first_delivery_evidence_refs=[]
                    )
                    c["scripted_identity"]["worker"] = None
                    c["snapshots"].clear()
        index["executions"].append(x)
        usage["responses"].extend(responses)
    if case == "disputed":
        a, b = index["executions"][:2]
        b["links"].append(dict(a["links"][0]))
    if case == "disputed-rework":
        for key, activity in (("B02-T", "correction"), ("A02-T", "repair")):
            links = entries[key]["links"]
            links.append(dict(next(r for r in links if r["activity"] == activity)))
    if case == "unpriced":
        del usage["cost_basis"]["rates_per_million"]["sample-small"]
    return seal(
        dict(
            schema=SCHEMA,
            record_kind=KIND,
            manifest=manifest,
            captures=captures,
            usage=usage,
            index=index,
        )
    )

"""Deterministic E0 and E2 fixtures. Unit rates and outcomes are invented."""

from __future__ import annotations

from usage_data import TOKEN_FIELDS
from benchmarks.protocol import route_pair
from outcomes.records import Record, digest


def seal(export: Record, index: Record) -> Record:
    index["usage_digest"] = digest(export)
    return index


def build(cases: list[tuple[str, str, str, list[int]]]) -> tuple[Record, Record]:
    responses: list[Record] = []
    records = []
    for number, (problem, route, result, costs) in enumerate(cases, start=1):
        key = f"{problem}-{route}"
        repaired = result in {"repair", "takeover", "fail"}
        passed = result not in {"fail", "miss"}
        model, effort = route_pair(route, "synthetic-template")
        attempts = []
        parent_events = []
        links = []
        for activity, units in zip(
            ("assignment", "initial", "review", "repair", "correction"), costs
        ):
            if not units:
                continue
            worker = activity in {"initial", "repair"}
            actor = "reused-worker" if worker else "parent"
            rid = f"{key}-{activity}"
            turn = "turn-" + rid
            link = {
                "response_id": rid,
                "activity": activity,
                "thread_id": actor,
                "turn_id": turn,
                "evidence_ref": "event-" + rid,
            }
            if worker:
                link["attempt_id"] = "try-" + rid
                ok = (activity == "initial" and result == "pass") or (
                    activity == "repair" and result == "repair"
                )
                attempts.append(
                    {
                        "attempt_id": link["attempt_id"],
                        "thread_id": actor,
                        "turn_ids": [turn],
                        "requested_model": model,
                        "requested_effort": effort,
                        "status": "accepted" if ok else "rejected",
                    }
                )
            else:
                parent_events.append(
                    dict(response_id=rid, turn_id=turn, activity=activity)
                )
            links.append(link)
            responses.append(
                {
                    "thread_id": actor,
                    "turn_id": turn,
                    "response_id": rid,
                    "root_thread_id": "parent",
                    "context_model": model if worker else "sample-parent",
                    "effort": effort if worker else "high",
                    "role": "child" if worker else "root",
                    "input_tokens": units * 900,
                    "cached_input_tokens": units * 200,
                    "cache_write_input_tokens": 0,
                    "output_tokens": units * 100,
                    "reasoning_output_tokens": units * 50,
                    "total_tokens": units * 1000,
                }
            )
        records.append(
            {
                "execution_id": key,
                "task_id": key,
                "benchmark_task_id": problem,
                "acceptance_contract_ref": f"checks-{problem}",
                "record_kind": "synthetic-template",
                "started": True,
                "route": route,
                "parent": dict(
                    execution_id=key,
                    thread_id="parent",
                    events=parent_events,
                    manual={},
                ),
                "attempts": attempts,
                "links": links,
                "complete_links": True,
                "operational_failure": False,
                "outcome": {
                    "first_delivery_accepted": not repaired and passed,
                    "first_delivery_evidence_refs": ["first-" + key],
                    "parent_first_accepted": result in {"pass", "miss"},
                    "final_status": "accepted" if passed else "rejected",
                    "acceptance_evidence_refs": ["final-" + key],
                    "judge": "scripted fixture",
                    "parent_rewrite": result == "takeover",
                    "model_replacement": False,
                    "elapsed_ms": number * 1000,
                },
            }
        )
    index = {
        "schema_version": 1,
        "record_kind": "synthetic-template",
        "run_id": "demo-v031",
        "currency": "units",
        "pricing_basis_ref": "fictional uniform rates",
        "executions": records,
        "unrelated": [],
    }
    rates = {
        r["context_model"]: dict(input=1000, cached_input=1000, output=1000)
        for r in responses
    }
    export = {
        "schema_version": 1,
        "record_kind": "synthetic-template",
        "filters": {"scope": "all", "models": []},
        "coverage": {"status": "complete_for_indexed_candidates", "gaps": []},
        "cost_basis": {"type": "user_supplied_estimate", "rates_per_million": rates},
        "responses": responses,
    }
    return export, index


def finish(export: Record, index: Record) -> tuple[Record, Record]:
    rows = export["responses"]
    export["totals"] = {k: sum(r[k] for r in rows) for k in TOKEN_FIELDS}
    export["totals"]["responses"] = len(rows)
    return export, seal(export, index)


def worked() -> tuple[Record, Record]:
    export, index = build(
        [
            ("X", "M", "pass", [2, 10, 3]),
            ("Y", "H", "takeover", [2, 6, 4, 3, 5]),
            ("Z", "T", "fail", [2, 8, 2, 3]),
        ]
    )
    export["responses"].append(
        {
            **export["responses"][0],
            "response_id": "outside",
            "turn_id": "unrelated",
            "input_tokens": 6800,
            "total_tokens": 7000,
        }
    )
    index["unrelated"] = [
        {"response_id": "outside", "evidence_ref": "separate-project"}
    ]
    return finish(export, index)


def matrix(*, incomplete: bool = False) -> tuple[Record, Record]:
    """Construct scripted outcomes in T/M/H order, independent of model performance."""
    patterns = [
        "PPP",
        "RPF",
        "PPP",
        "MPP",
        "PRP",
        "RPP",
        "FRP",
        "TRP",
        "PFP",
        "FTP",
        "RPR",
        "MMP",
    ]
    cases = []
    durations = []
    labels = dict(P="pass", R="repair", T="takeover", M="miss", F="fail")
    for i, pattern in enumerate(patterns):
        task = ("A" if i < 6 else "B") + f"{1 + i % 6:02d}"
        for tier, (route, letter) in enumerate(zip("TMH", pattern)):
            initial = 5 + tier * 5 + i % 4 + 3 * (i // 6)
            repair = 6 + tier if letter in "RTF" else 0
            correction = 12 if letter == "T" else 0
            costs = [2, initial, 3 + int(bool(repair)), repair, correction]
            cases.append((task, route, labels[letter], costs))
            durations.append(1000 * (20 + initial * 3 + repair * 6 + correction * 4))
    export, index = build(cases)
    for item, ms in zip(index["executions"], durations):
        item["outcome"]["elapsed_ms"] = ms
    if incomplete:
        records = index["executions"]
        records[2]["links"].append(records[1]["links"][0])
    return finish(export, index)

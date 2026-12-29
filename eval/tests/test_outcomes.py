"""E0 ledger fixtures. All identities, rates and outcomes are fictional."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.synthetic import worked, seal, finish
import test_subagent_usage as fixtures
from outcomes import audit

home = fixtures.home


def test_e0_reconciliation_and_first_delivery():
    export, index = worked()
    result = audit(export, index)
    summary = result["summary"]
    assert (summary["first_pass"], summary["accepted"], summary["decided"]) == (1, 2, 3)
    assert summary["cost"] == 50 and summary["cost_per_success"] == 25
    assert summary["activity"]["review"] == 9 and summary["parent_rework"] == 5
    assert summary["takeovers"] == 1 and summary["worker_repairs"] == 2
    assert result["rows"][1]["attempt_count"] == 2
    assert result["reconciliation"]["unrelated"]["known"] == 7
    assert summary["median_accepted_ms"] == 1500


def test_e0_unresolved_and_duplicate_ownership():
    export, index = worked()
    first, second, _ = index["executions"]
    second["links"].append(first["links"][0])
    result = audit(export, index)
    assert result["summary"]["cost"] is None
    assert result["reconciliation"]["unresolved"]["known"] == 2
    assert result["summary"]["known"] == 48
    assert result["rows"][2]["cost"] == 15


def test_e0_no_estimate_without_rates_or_with_cache_write():
    export, index = worked()
    export["responses"][0]["cache_write_input_tokens"] = 2
    result = audit(*finish(export, index))
    assert result["summary"]["cost_per_success"] is None
    assert result["summary"]["known"] == 48
    assert result["rows"][0]["attribution"] == "complete"
    assert result["rows"][0]["pricing"] == "partial"
    export["cost_basis"]["rates_per_million"].clear()
    assert audit(export, seal(export, index))["summary"]["known"] is None


@pytest.mark.parametrize("field", ["task_id", "record_kind", "attempts"])
def test_invalid_evidence_rejected(field):
    export, index = worked()
    del index["executions"][0][field]
    with pytest.raises(ValueError):
        audit(export, index)


def test_repeated_export_and_conflicting_identity():
    export, index = worked()
    export["responses"].append(dict(export["responses"][0]))
    assert audit(export, seal(export, index))["summary"]["cost"] == 50
    export["responses"][-1]["thread_id"] = "another owner"
    report = audit(export, seal(export, index))
    assert report["reconciliation"]["conflicting_ids"] == ["X-M-assignment"]
    assert report["summary"]["cost"] is None


def test_undisclosed_response_and_mixed_evidence():
    export, index = worked()
    index["unrelated"] = []
    result = audit(export, index)
    assert result["reconciliation"]["unresolved"]["known"] == 7
    assert all(r["attribution"] == "partial" for r in result["rows"])
    index["executions"][0]["record_kind"] = "observed"
    with pytest.raises(ValueError, match="Mixed"):
        audit(export, index)


def test_escaped_defect_and_status_denominators():
    export, index = worked()
    a, b, c = index["executions"]
    a["outcome"].update(first_delivery_accepted=False, final_status="rejected")
    b["outcome"].update(final_status="pending", first_delivery_accepted=None)
    c["outcome"].update(final_status="cancelled", first_delivery_evidence_refs=[])
    s = audit(export, index)["summary"]
    assert s["escaped"] == 1 and s["decided"] == s["first_decided"] == 1
    assert s["cost_per_success"] is None and s["accepted"] == 0
    a["outcome"]["acceptance_evidence_refs"] = []
    assert audit(export, index)["summary"]["final_rate"] is None


def test_interruption_then_replacement_preserves_failure():
    export, index = worked()
    item = index["executions"][0]
    item["operational_failure"] = True
    item["attempts"].insert(
        0, dict(attempt_id="old", thread_id="old", turn_ids=[], status="interrupted")
    )
    item["outcome"]["model_replacement"] = True
    result = audit(export, index)
    assert result["rows"][0]["first"] is False
    assert result["rows"][0]["first_grade"] is True
    assert result["summary"]["operational"] == 1
    item["attempts"] = item["links"] = []
    item["outcome"].update(final_status="unknown", first_delivery_accepted=None)
    row = audit(export, index)["rows"][0]
    assert row["first"] is None and row["cost"] is None


def test_unsplit_and_polish_and_zero_rate():
    export, index = worked()
    item = index["executions"][0]
    item["links"][0]["activity"] = "polish"
    item["links"][2]["activity"] = "unsplit"
    item["parent"]["manual"] = {"assignment": "operator-brief"}
    item["parent"]["events"][0]["activity"] = "polish"
    item["parent"]["events"][1]["activity"] = "unsplit"
    result = audit(export, index)
    assert (
        result["summary"]["cost"] == 50 and result["summary"]["parent_rework"] is None
    )
    assert result["rows"][0]["first"] and result["rows"][0]["activity"]["polish"] == 2
    for rates in export["cost_basis"]["rates_per_million"].values():
        rates.update(input=0, cached_input=0, output=0)
    assert audit(export, seal(export, index))["summary"]["cost_per_success"] == 0


def test_partial_source_and_stale_or_missing_links():
    export, index = worked()
    export["coverage"]["status"] = "partial"
    with pytest.raises(ValueError, match="digest"):
        audit(export, index)
    result = audit(export, seal(export, index))
    assert result["summary"]["cost"] is None
    assert "partial_source" in result["reconciliation"]["gaps"]
    index["executions"][0]["links"][1]["response_id"] = "lost"
    assert audit(export, index)["reconciliation"]["missing_ids"] == ["lost"]


def test_real_collector_shape_with_synthetic_home(home):
    from usage_data import make_report

    snapshot = fixtures.run(home)
    usage = make_report(
        snapshot,
        scope="all",
        details=True,
        prices={"gpt-6-luna": dict(input=1, cached_input=0, output=2)},
    )
    _, index = worked()
    execution = index["executions"][0]
    index["executions"] = [execution]
    index["unrelated"] = []
    execution["parent"] = dict(
        thread_id="root",
        execution_id=execution["execution_id"],
        manual={"review": "human-review"},
        events=[dict(activity="assignment", turn_id="turn", response_id="root")],
    )
    execution["outcome"].update(model_replacement=True, first_delivery_accepted=False)
    execution["links"] = []
    execution["attempts"] = []
    for thread in ("root", "child", "nested"):
        row = next(r for r in usage["responses"] if r["thread_id"] == thread)
        link = dict(
            thread_id=thread,
            turn_id=row["turn_id"],
            response_id=row["response_id"],
            activity="assignment",
            evidence_ref="fixture",
        )
        if thread != "root":
            execution["attempts"].append(
                dict(
                    attempt_id=thread,
                    thread_id=thread,
                    turn_ids=[row["turn_id"]],
                    requested_model=row["context_model"],
                    requested_effort=row["effort"],
                    status="accepted" if thread == "nested" else "rejected",
                )
            )
            link.update(activity="initial", attempt_id=thread)
        execution["links"].append(link)
    result = audit(usage, seal(usage, index))
    assert result["reconciliation"]["assigned"]["count"] == 3
    assert result["summary"]["cost"] == usage["totals"]["estimated_cost"]


def test_worked_shared_charge_and_missing_price():
    export, index = worked()
    del export["cost_basis"]["rates_per_million"]["sample-small"]
    s = audit(export, seal(export, index))["summary"]
    assert s["final_rate"] == 2 / 3 and s["cost_per_success"] is None
    export, index = worked()
    # No ownership evidence for four additional units of parent review.
    extra = next(r for r in export["responses"] if r["response_id"] == "Y-H-review")
    export["responses"].append(dict(extra, response_id="shared", turn_id="ambiguous"))
    result = audit(*finish(export, index))
    rec = result["reconciliation"]
    assert [
        rec[k]["known"] for k in ("source", "assigned", "unrelated", "unresolved")
    ] == [61, 50, 7, 4]
    assert result["summary"]["known"] == 50
    assert result["summary"]["cost_per_success"] is None
    assert all(row["cost"] is None for row in result["rows"])


def test_complete_declaration_cannot_replace_evidence():
    export, index = worked()
    x, y, _ = index["executions"]
    x["attempts"][0]["turn_ids"].append("unrecorded")
    y["links"][-1]["activity"] = "other"
    result = audit(export, index)
    assert "missing_attempt_usage" in result["rows"][0]["issues"]
    assert "missing_correction" in result["rows"][1]["issues"]
    assert result["summary"]["cost"] is None
    assert result["summary"]["activity"]["correction"] is None
    index["record_kind"] = "observed"
    for e in index["executions"]:
        e["record_kind"] = "observed"
    with pytest.raises(ValueError, match="Mixed"):
        audit(export, index)


def test_development_rehearsal():
    from examples.synthetic import build

    export, index = build(
        [
            ("D01", "M", "pass", [1, 2, 3]),
            ("D02", "M", "repair", [1, 2, 3, 4]),
            ("D03", "M", "takeover", [1, 2, 3, 4, 5]),
            ("D04", "M", "pass", [1, 2, 3]),
        ]
    )
    d = index["executions"][-1]
    d["attempts"].insert(
        0,
        dict(
            attempt_id="interrupted",
            thread_id="prior",
            turn_ids=[],
            status="interrupted",
        ),
    )
    d["operational_failure"] = True
    d["outcome"]["model_replacement"] = True
    result = audit(*finish(export, index))
    a, b, c, last = result["rows"]
    assert a["first"] and not b["first"] and not c["first"]
    assert b["worker_repair"] and b["attempt_count"] == 2 and b["cost"] == 10
    assert c["parent_rewrite"] and c["cost"] == 15
    assert last["cost"] is None and not last["first"] and last["operational_failure"]
    assert result["summary"]["accepted"] == 4
    d["links"].append(index["executions"][1]["links"][1])
    with pytest.raises(ValueError, match="Unknown attempt"):
        audit(export, index)
    d["links"][-1] = dict(d["links"][-1], attempt_id=d["attempts"][-1]["attempt_id"])
    assert audit(export, index)["reconciliation"]["unresolved_ids"] == ["D02-M-initial"]


def test_missing_turn_or_mismatched_request():
    export, index = worked()
    item = index["executions"][0]
    item["attempts"][0]["requested_effort"] = "high"
    assert audit(export, index)["summary"]["identity_gaps"] == 1
    item["links"][1]["turn_id"] = "wrong"
    assert "disputed_response" in audit(export, index)["rows"][0]["issues"]
    export["responses"][0]["effort"] = []
    with pytest.raises(ValueError, match="effort"):
        audit(export, seal(export, index))


def test_blocked_before_start_and_wall_time():
    from examples.synthetic import build

    export, index = build(
        [
            ("X", "T", "pass", [1, 2, 3]),
            ("Y", "M", "pass", [1, 2, 3]),
            ("Z", "H", "pass", []),
        ]
    )
    x, y, z = index["executions"]
    for item in [x, y]:
        item["outcome"].update(elapsed_ms=900, worker_ms=700, review_ms=500)
    z.update(started=False, operational_failure=True)
    z["outcome"].update(
        final_status="cancelled",
        first_delivery_accepted=None,
        elapsed_ms=None,
        first_delivery_evidence_refs=[],
        acceptance_evidence_refs=[],
        parent_rewrite=None,
    )
    summary = audit(*finish(export, index))["summary"]
    assert summary["median_accepted_ms"] == 900
    assert summary["accepted_per_planned"] == 2 / 3 and summary["final_rate"] == 1
    assert (
        summary["operational_rate"] == 1 / 3
        and summary["operational_started_rate"] == 0
    )
    assert summary["delivered"] == 2 and summary["blocked_before_start"] == 1
    assert summary["first_decided"] == 2 and summary["cost_per_success"] is None


def test_empty_success_and_no_false_delivery():
    export, index = worked()
    for task in index["executions"]:
        task["outcome"]["final_status"] = "rejected"
    summary = audit(export, index)["summary"]
    assert (
        summary["accepted"] == 0
        and summary["cost"] == 50
        and summary["cost_per_success"] is None
    )
    task = index["executions"][0]
    task["attempts"][0]["status"] = "interrupted"
    task["outcome"]["final_status"] = "accepted"
    row = audit(export, index)["rows"][0]
    assert row["first"] is None and row["final"] == "unknown"


def test_real_rate_math_and_unpriced():
    export, index = worked()
    rates = export["cost_basis"]["rates_per_million"]
    rates["sample-large"].update(input=2, cached_input=0.5, output=4)
    report = audit(export, seal(export, index))
    assert (
        report["rows"][0]["charges"][1]["estimate"]
        == (7000 * 2 + 2000 * 0.5 + 1000 * 4) / 1_000_000
    )
    assert report["account_charges"] is None
    export["cost_basis"]["type"] = "billed"
    with pytest.raises(ValueError, match="price basis"):
        audit(export, seal(export, index))

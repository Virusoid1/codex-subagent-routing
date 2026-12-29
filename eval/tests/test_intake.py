"""Offline-only evidence controls. No collector, credentials or provider."""

from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evidence
from examples.rehearsal import construct, seal
from experiments import submissions
from experiments.intake import evaluate
from outcomes.records import digest
from routing_eval import encode, html, load

RUN = "2026-12-27-invented"
FIRST = "A02-H"


@pytest.fixture(scope="module")
def template():
    return construct(RUN, "pilot")


@pytest.fixture
def pilot(template):
    return deepcopy(template)


@pytest.fixture
def quick(monkeypatch):
    # Isolate reconciliation and admission tests from repeated interpreter starts.
    # Content validation, digests, ledger and analysis are still run in full.
    def grade(lock, cell, stage, snap):
        verdict = (
            "accepted"
            if snap["variant"] in ("reference", "alternative")
            else "rejected"
        )
        return {"verdict": verdict, "agrees": verdict == snap["declared"]}

    monkeypatch.setattr(submissions, "regrade", grade)


def test_cli_regrades_disagreement_and_refuses_duplicate(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(evidence, "ROOT", tmp_path)
    assert evidence.main(["make", "--run-id", RUN, "--case", "disagreement"]) == 0
    source, pin = capsys.readouterr().out.splitlines()
    args = ["import", "--bundle", source, "--digest", pin]
    assert evidence.main([*args[:-1], "0" * 64]) == 2
    assert "digest mismatch" in capsys.readouterr().err
    assert evidence.main(args) == 3
    dest = Path(capsys.readouterr().out.strip())
    report = load(dest / "report.json")
    assert report["bundle_digest"] == pin == digest(load(dest / "bundle.json"))
    row = report["rows"][0]
    grade = row["grades"]["final"]
    assert grade["declared"] == "accepted" and grade["verdict"] == "rejected"
    assert grade["failed"] and not grade["agrees"]
    assert row["exclusions"] == ["final_disagreement"]
    assert row["final"] == "unknown" and not row["capability_eligible"]
    summary = report["summary"]
    assert summary["graded"] == 12 and summary["decided"] == 11
    assert summary["cost_per_success"] is None and summary["incurred_cost"] == 274
    assert evidence.main(args) == 2
    assert load(dest / "report.json") == report
    assert not (dest / "rejection.json").exists()
    assert sorted(load(p)["step"] for p in tmp_path.rglob("rejection.json")) == [
        "pin",
        "reserve",
    ]
    with pytest.raises(ValueError, match="Only synthetic"):
        html(report)


def test_deny_duplicate_json_nonfinite_and_retain_invalid_digest_receipt(
    pilot, tmp_path
):
    source = tmp_path / "bad.json"
    for raw in ('{"a":1,"a":2}', '{"a":NaN}'):
        source.write_text(raw, encoding="utf8")
        with pytest.raises(ValueError):
            evidence.ingest(tmp_path, source, "0" * 64)
    pilot["captures"][FIRST]["review_ms"] += 1
    source.write_text(encode(pilot), encoding="utf8")
    pin = digest(pilot)
    with pytest.raises(ValueError, match="Section digest"):
        evidence.ingest(tmp_path, source, pin)
    receipts = [load(p) for p in tmp_path.rglob("rejection.json")]
    assert sorted(r["step"] for r in receipts) == [
        "parse",
        "parse",
        "validate_or_grade",
    ]
    receipt = next(tmp_path.glob("*/*-intake/rejection.json"))
    assert load(receipt)["bundle_digest"] == pin
    assert not list(tmp_path.rglob("report.json"))
    assert load(source) == pilot


@pytest.mark.parametrize(
    "mutation",
    [
        lambda b: b.update(record_kind="observed"),
        lambda b: b["index"]["executions"][-1].update(record_kind="observed"),
        lambda b: b["usage"].update(record_kind="observed"),
        lambda b: b["manifest"]["authorization"].update(live=True),
        lambda b: b["manifest"].update(run_id="../outside"),
        lambda b: b["manifest"]["roster"][FIRST]["worker"].update(model="wrong"),
        lambda b: b["manifest"]["limits"].update(same_worker=2),
        lambda b: b["index"].update(run_id=RUN + "-wrong"),
        lambda b: b["index"]["executions"].pop(),
        lambda b: b["index"]["executions"].reverse(),
        lambda b: b["index"]["executions"].append(b["index"]["executions"][0]),
        lambda b: b["index"]["executions"][0].update(acceptance_contract_ref="changed"),
        lambda b: b["captures"][FIRST].update(extra=True),
        lambda b: b["usage"]["cost_basis"]["rates_per_million"]["sample-parent"].update(
            input=1
        ),
        lambda b: b["usage"]["responses"][1].update(root_thread_id="another-parent"),
        lambda b: b["usage"]["responses"][1].update(context_model="sample-small"),
        lambda b: b["usage"]["responses"][3].update(role="root"),
        lambda b: b["usage"]["responses"][3].update(timestamp=700000),
        lambda b: b["index"]["executions"][0]["links"][2].update(activity="correction"),
        lambda b: b["index"]["executions"][0]["parent"].update(
            thread_id="worker-A02-H"
        ),
        lambda b: b["index"]["executions"][0]["attempts"][0].update(
            requested_effort="low"
        ),
        lambda b: b["captures"][FIRST]["events"][3].update(attempt_id="bad"),
        lambda b: b["index"]["executions"][0]["outcome"].update(model_replacement=True),
        lambda b: b["index"]["executions"][0]["outcome"].update(
            acceptance_evidence_refs=["invalid"]
        ),
        lambda b: b["captures"][FIRST]["resources"].update(billed=0),
        lambda b: b["captures"][FIRST].update(closed_ms=999999),
        lambda b: b["captures"][FIRST]["events"][3].update(thread_id="parent-A02-H"),
        lambda b: b["captures"][FIRST]["events"][0].pop("response_id"),
        lambda b: b["captures"][FIRST]["snapshots"]["first"].update(baseline="old"),
        lambda b: b["captures"][b["manifest"]["sequence"][-1]]["snapshots"][
            "final"
        ].update(files={"../other": "unknown"}),
    ],
)
def test_invalid_batch_never_grades_even_first_cell(pilot, monkeypatch, mutation):
    monkeypatch.setattr(
        submissions, "regrade", lambda *a: pytest.fail("Premature private checks")
    )
    mutation(pilot)
    with pytest.raises(ValueError):
        evaluate(seal(pilot))


@pytest.mark.parametrize(
    ("case", "graded", "eligible", "reason"),
    [
        ("interrupted", 11, 11, "service_interruption"),
        ("stopped", 6, 6, "budget_stop"),
        ("missing", 11, 11, "final_missing"),
        ("unknown-identity", 12, 11, "identity_unknown"),
        ("disagreement", 12, 11, "final_disagreement"),
    ],
)
def test_partial_runs_keep_their_denominators(case, graded, eligible, reason, quick):
    report = evaluate(construct(RUN, "pilot", case))
    assert report["analysis"] is None and report["status"] == "partial"
    s = report["summary"]
    assert s["planned"] == 12 and s["graded"] == graded
    assert s["capability_decided"] == eligible and s["excluded"] == 12 - eligible
    assert s["started"] == s["timed_closures"] == (6 if case == "stopped" else 12)
    assert s["delivered"] == s["started"] - s["interrupted"]
    assert s["interrupted"] == int(case == "interrupted")
    assert s["accepted_per_planned"] == s["accepted"] / 12
    assert [r["exclusions"] for r in report["rows"] if r["exclusions"]] == [
        [reason]
    ] * (12 - eligible)
    if case == "unknown-identity":
        assert s["cost"] == 274 and s["decided"] == 12
    else:
        assert s["cost"] is s["cost_per_success"] is None
    if case == "interrupted":
        assert s["incurred_cost"] == 262 and s["first_decided"] == 11


def test_full_model_estimate_and_parent_recovery(quick):
    report = evaluate(construct(RUN))
    analysis = report["analysis"]
    assert len(analysis["comparisons"]) == 8
    assert all(c["assignments"] == 924 for c in analysis["controls"].values())
    assert report["status"] == "complete" and report["account_charges"] is None
    s = report["summary"]
    assert s["accepted"] == 29 and s["takeovers"] == 2 and s["graded"] == 36
    assert sum(s["activity"].values()) == s["cost"] == 772
    assert sum(r["usage"]["total_tokens"] for r in report["rows"]) == 772000
    assert s["parent_rework"] == s["activity"]["correction"] > 0
    for row in report["rows"]:
        assert all(v is None for v in row["resources"].values())
        assert row["backend_identity"] is None
        if row["parent_rewrite"]:
            assert row["worker_repair"] and row["activity"]["repair"] > 0
            assert not row["first"] and row["accepted_ms"] < row["elapsed_ms"]
    with pytest.raises(ValueError):
        html(analysis)


@pytest.mark.parametrize(("case", "known"), [("disputed", 770), ("unpriced", 640)])
def test_cost_gaps_do_not_erase_valid_grades(case, known, quick):
    report = evaluate(construct(RUN, "full", case))
    s = report["summary"]
    assert s["known"] == known and s["capability_decided"] == 36
    assert s["cost"] is s["cost_per_success"] is s["incurred_cost"] is None
    assert s["parent_rework"] is None
    a = report["analysis"]
    assert a["oracle"] is None
    if case == "disputed":
        rec = report["reconciliation"]
        assert rec["unresolved"]["known"] == 2
        assert (
            rec["assigned"]["known"] + rec["unresolved"]["known"]
            == rec["source"]["known"]
        )
        assert a["policies"]["Fixed H"]["cost"] is None
        assert a["policies"]["Balanced"]["cost"] is not None
    else:
        assert a["policies"]["Fixed T"]["cost"] is None
        assert a["policies"]["Fixed H"]["cost"] is not None
    assert a["controls"]["Efficiency"]["cost_distribution"] is None


def test_manual_proof_not_inferred_from_absence(quick):
    b = construct(RUN, "pilot", "manual")
    report = evaluate(b)
    assert report["summary"]["documented_manual_ms"] == 500
    assert report["summary"]["cost"] == 270
    b["captures"][FIRST]["manual"] = []
    with pytest.raises(ValueError, match="Manual"):
        evaluate(seal(b))


@pytest.mark.parametrize("charge", [0, 1, 2, 3])
def test_missing_charge_is_unknown(pilot, quick, charge):
    pilot["usage"]["responses"].pop(charge)
    report = evaluate(seal(pilot))
    row = report["rows"][0]
    assert row["cost"] is row["incurred_cost"] is None
    assert all(v is None for v in row["activity"].values())
    assert row["identity"] == "unknown"
    assert report["summary"]["cost"] is None


@pytest.mark.parametrize(
    "case", ["unknown-identity", "disagreement", "missing", "interrupted", "stopped"]
)
def test_noncomparable_full_bundle_cannot_replay(case, quick):
    report = evaluate(construct(RUN, "full", case))
    assert report["analysis"] is None and report["summary"]["excluded"] > 0


def test_recovery_after_acceptance_excluded_and_spend_retained(pilot, quick):
    entries = {x["task_id"]: x for x in pilot["index"]["executions"]}
    entries[FIRST]["outcome"]["parent_first_accepted"] = True
    entries["B02-T"]["attempts"][-1]["status"] = "accepted"
    report = evaluate(seal(pilot))
    assert report["summary"]["excluded"] == 2
    assert report["summary"]["incurred_cost"] == 274
    assert report["summary"]["cost"] is None
    assert {
        r["id"] for r in report["rows"] if "unsupported_recovery" in r["exclusions"]
    } == {FIRST, "B02-T"}


def test_first_grade_disagreement_blocks_credit(pilot, quick):
    x = pilot["index"]["executions"][0]
    x["outcome"]["first_delivery_accepted"] = True
    row = evaluate(seal(pilot))["rows"][0]
    assert row["first"] is row["first_grade"] is None
    assert row["exclusions"] == ["first_disagreement"]
    assert row["cost"] is None and row["incurred_cost"] == 30


def test_complete_bounded_pilot(pilot, quick, tmp_path):
    source = tmp_path / "bundle.json"
    source.write_text(encode(pilot), encoding="utf8")
    dest, code = evidence.ingest(tmp_path, source, digest(pilot))
    r = load(dest / "report.json")
    assert (
        code == 0 and r["analysis"] is None and r["summary"]["capability_decided"] == 12
    )
    assert r["record_kind"] == "synthetic-rehearsal"
    assert [x["id"] for x in r["rows"]] == pilot["manifest"]["sequence"]


@pytest.mark.parametrize(
    ("case", "delivered", "first", "known"),
    [
        ("before-response", False, None, 2),
        ("before-review", True, False, 18),
        ("during-repair", True, False, 30),
    ],
)
def test_retain_interrupted_prefix(quick, case, delivered, first, known):
    b = construct(RUN, "pilot", case)
    report = evaluate(b)
    row = report["rows"][0]
    assert row["final"] == row["recorded_final"] == "cancelled"
    assert row["first"] is first and row["delivered"] is delivered
    assert (
        row["known"] == known and row["cost"] is None and not row["capability_eligible"]
    )
    assert row["worker_repair"] == (case == "during-repair")
    s = report["summary"]
    assert s["recorded_status"]["cancelled"] == s["interrupted"] == 1
    assert report["by_route"]["H"]["interrupted"] == 1
    assert s["missing_grades"]["final"] == int(delivered)
    b["index"]["executions"][0]["outcome"]["final_status"] = "pending"
    assert evaluate(seal(b))["summary"]["status"]["pending"] == 1


def test_repair_and_takeover_disputes_do_not_change_grade_counts(quick):
    control = evaluate(construct(RUN))
    actual = evaluate(construct(RUN, "full", "disputed-rework"))
    assert actual["analysis"] and actual["status"] == "partial"
    for key in (
        "worker_repairs",
        "takeovers",
        "accepted",
        "first_pass",
        "graded",
        "status",
        "capability_decided",
    ):
        assert actual["summary"][key] == control["summary"][key]
    affected = [r for r in actual["rows"] if r["cost"] is None]
    assert {r["id"] for r in affected} == {"A02-T", "B02-T"}
    assert all(
        r["grades"]["final"]["agrees"]
        and r["worker_repair"]
        and r["final"] == "accepted"
        for r in affected
    )


@pytest.mark.parametrize("duration", [501, 300000])
def test_manual_work_must_fit_after_first_submission(duration):
    b = construct(RUN, "pilot", "manual")
    b["captures"][FIRST]["manual"][0]["human_ms"] = duration
    with pytest.raises(ValueError, match="Timestamp"):
        evaluate(seal(b))


def test_runtime_failure_preserves_receipt(tmp_path, monkeypatch, pilot):
    def failed(*unused):
        raise RuntimeError("grader unavailable")

    monkeypatch.setattr(submissions, "regrade", failed)
    source = tmp_path / "bundle.json"
    source.write_text(encode(pilot), encoding="utf8")
    with pytest.raises(RuntimeError):
        evidence.ingest(tmp_path, source, digest(pilot))
    assert load(next(tmp_path.rglob("rejection.json")))["error_type"] == "RuntimeError"
    assert not list(tmp_path.rglob("report.json"))


@pytest.mark.parametrize("state", ["cancelled", "pending", "unknown", "interrupted"])
@pytest.mark.parametrize("case", ["before-response", "during-repair"])
def test_outage_without_response_preserves_unsettled_attempt(quick, case, state):
    b = construct(RUN, "pilot", case)
    x = b["index"]["executions"][0]
    x["attempts"][-1].update(status=state, turn_ids=[])
    if case == "during-repair":
        charge = x["links"].pop()
        b["captures"][FIRST]["events"].pop()
        b["usage"]["responses"] = [
            r
            for r in b["usage"]["responses"]
            if r["response_id"] != charge["response_id"]
        ]
    report = evaluate(seal(b))
    row = report["rows"][0]
    assert row["operational_failure"] and row["attempts"][-1]["status"] == state
    assert row["known"] == (2 if case == "before-response" else 22)
    assert (
        row["cost"] is None and row["final"] == "cancelled" and not row["worker_repair"]
    )
    assert report["summary"]["capability_decided"] == 11


@pytest.mark.parametrize(
    "field",
    ["requested_effort", "captured_effort", "unknown_model", "handling", "review"],
)
def test_explicit_unknowns_exclude_comparisons_without_losing_work(pilot, quick, field):
    x = pilot["index"]["executions"][0]
    worker = pilot["usage"]["responses"][1]
    if field == "requested_effort":
        x["attempts"][0]["requested_effort"] = None
    elif field == "captured_effort":
        worker["effort"] = None
    elif field == "unknown_model":
        worker["context_model"] = "unknown"
    elif field == "handling":
        x["outcome"]["model_replacement"] = None
    else:
        x["outcome"]["parent_first_accepted"] = None
    report = evaluate(seal(pilot))
    row = report["rows"][0]
    assert report["summary"]["capability_decided"] == 11 and row["exclusions"]
    assert row["usage"]["count"] == 4 and not row["capability_eligible"]
    if field == "unknown_model":
        assert row["cost"] is None and row["known"] == 14
    if field not in ("handling", "review"):
        assert row["identity"] == "unknown"


def test_complete_coverage_claim_cannot_hide_missing_link(pilot, quick):
    x = pilot["index"]["executions"][0]
    x["links"].pop()
    report = evaluate(seal(pilot))
    assert report["summary"]["cost"] is None
    assert report["reconciliation"]["unresolved"]["known"] == 8
    assert report["rows"][0]["worker_repair"]

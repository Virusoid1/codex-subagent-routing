"""Offline I5 checks on invented, pre-gated execution rows."""

import json
import sys
from copy import deepcopy
from pathlib import Path
from statistics import median

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.synthetic import matrix
from experiments.comparisons import analyze
from experiments.replay import replay
from experiments.contract import KIND, frozen
from outcomes.records import digest
from outcomes import audit


@pytest.fixture
def rows():
    tasks = frozen()["tasks"]
    data = audit(*matrix())["rows"]
    for row in data:
        row.update(record_kind=KIND, contract=digest(tasks[row["problem"]]))
        row["accepted_ms"] = (
            row["elapsed_ms"] - 300 if row["final"] == "accepted" else None
        )
    return data


def _result(row, passed, *, cost=1, closure=100):
    row.update(
        worker_repair=False,
        parent_rewrite=False,
        attempt_count=1,
        first=passed,
        first_grade=passed,
        final="accepted" if passed else "rejected",
        elapsed_ms=closure,
        accepted_ms=closure // 2 if passed else None,
        cost=cost,
        known=cost,
    )


def test_matrix_replay_cross_check_and_order_invariance(rows):
    original = deepcopy(rows)
    report = analyze(rows)
    assert rows == original
    assert report == analyze(rows[::-1])
    json.dumps(report, allow_nan=False, sort_keys=True)
    reference = replay(audit(*matrix()))
    assert report["aliases"] == {"Quality": "Fixed H"}
    assert report["oracle"] == reference["oracle"]
    assert report["problems"] == 12
    assert report["cells"] == 36
    assert report["exploratory"] is True
    for policy, expected in reference["policies"].items():
        actual = report["policies"][policy]
        for key in ("cells", "first_pass", "accepted", "cost", "cost_per_success"):
            assert actual[key] == expected[key]
        selected = [r for r in rows if r["id"] in actual["cells"]]
        times = [r["accepted_ms"] for r in selected if r["accepted_ms"] is not None]
        assert actual["median_accepted_ms"] == median(times)
        assert actual["median_closure_ms"] == median(r["elapsed_ms"] for r in selected)
    for name, control in reference["controls"].items():
        actual = report["controls"][name]
        assert all(actual[k] == v for k, v in control.items())
        assert actual["assignments"] == 924
        assert actual["appearances"] == [462] * 12
        assert sum(actual["cost_distribution"].values()) == actual["tied"]
    comparisons = report["comparisons"]
    assert set(comparisons) == set(report["sensitivity"])
    assert "Efficiency to Balanced" in comparisons
    for objective in ("Efficiency", "Balanced"):
        for route in "TMH":
            assert f"Fixed {route} to {objective}" in comparisons
    effort = comparisons["Fixed M to Fixed H"]["all"]
    assert effort["final"]["gained_tasks"] == ["B03", "B06"]
    assert effort["final"]["lost_tasks"] == ["A02"]
    assert effort["first"]["gained_tasks"] == ["A05", "B01", "B02", "B03", "B04", "B06"]
    assert effort["first"]["lost_tasks"] == ["A02", "B05"]
    assert effort["final"]["discordant"] == 3
    assert effort["accepted_pairs"] == 9
    assert report["effort_interaction"]["final"] == reference["effort_interaction"]
    assert report["effort_interaction"]["first"] == pytest.approx(4 / 6)


@pytest.mark.parametrize("passed", [True, False])
def test_ties_and_empty_success_denominator(rows, passed):
    for row in rows:
        _result(row, passed)
    report = analyze(rows)
    for policy in report["policies"].values():
        assert policy["cost"] == 12
        assert policy["cost_per_success"] == (1 if passed else None)
        assert policy["median_accepted_ms"] == (50 if passed else None)
        assert policy["timed_successes"] == (12 if passed else 0)
        assert policy["median_closure_ms"] == 100
        assert policy["timed_closures"] == 12
    for control in report["controls"].values():
        assert control["tied"] == 924
        assert control["cost_distribution"] == {12: 924}
        assert control["median_closure_ms_distribution"] == {100: 924}
    for name, groups in report["comparisons"].items():
        assert groups["all"]["final"]["exact_p"] == 1
        assert groups["all"]["median_accepted_delta_ms"] == (0 if passed else None)
        sensitivity = report["sensitivity"][name]
        assert sensitivity["final"]["minimum_flips"] is None
        assert sensitivity["final"]["margin"] == 0
        assert len(sensitivity["leave_one_out"]) == 12


@pytest.mark.parametrize("reverse", [False, True])
def test_extreme_class_effect_and_shared_cells(rows, reverse):
    for row in rows:
        preferred = "M" if row["problem"].startswith("A") else "H"
        _result(row, (row["route"] == preferred) != reverse)
    report = analyze(rows)
    control = report["controls"]["Balanced"]
    assert control["tied"] == 1
    assert control["better" if reverse else "worse"] == 923
    assert report["effort_interaction"]["final"] == (-2 if reverse else 2)
    name = "Fixed M to Balanced"
    groups = report["comparisons"][name]
    assert groups["A"]["first"]["n"] == groups["B"]["final"]["n"] == 6
    assert groups["all"]["final"]["exact_p"] == 0.03125
    sensitivity = report["sensitivity"][name]
    assert sensitivity["shared_cells"] == 6
    for stage in ("first", "final"):
        change = sensitivity[stage]
        assert change["minimum_flips"] == 7
        witness = change["flip_cells"]
        assert len(set(witness)) == 7
        assert all(key.startswith("B") for key in witness)
        scores = {}
        for policy in ("Fixed M", "Balanced"):
            cells = report["policies"][policy]["cells"]
            scores[policy] = sum(
                (r["final"] == "accepted") != (r["id"] in witness)
                for r in rows
                if r["id"] in cells
            )
        assert scores["Balanced"] - scores["Fixed M"] == (1 if reverse else -1)


def test_single_expensive_rejection_and_paired_omission(rows):
    for row in rows:
        _result(row, True)
    _result(next(r for r in rows if r["id"] == "B02-H"), False, cost=109, closure=1000)
    report = analyze(rows)
    balanced = report["policies"]["Balanced"]
    assert balanced["cost_per_success"] == 120 / 11
    assert balanced["failed_ms"] == [1000]
    name = "Fixed M to Balanced"
    pair = report["comparisons"][name]["all"]
    assert pair["accepted_pairs"] == 11
    assert pair["median_cost_delta"] == 0
    point = next(p for p in pair["points"] if p["problem"] == "B02")
    assert point["cost_delta"] == 108
    assert point["closure_delta_ms"] == 900
    assert point["accepted_delta_ms"] is None
    sensitivity = report["sensitivity"][name]
    assert sensitivity["final"]["minimum_flips"] == 2
    omitted = sensitivity["leave_one_out"]
    assert omitted["B02"]["n"] == 11
    assert omitted["B02"]["final_delta"] == omitted["B02"]["first_delta"] == 0
    assert omitted["B02"]["cost_per_success_delta"] == 0
    assert omitted["A01"]["final_delta"] == -1 / 11
    assert omitted["A01"]["cost_per_success_delta"] == 119 / 10 - 1


def test_incomplete_cost_is_local_and_never_padded_with_known_subtotal(rows):
    row = next(r for r in rows if r["id"] == "B01-H")
    row.update(cost=None, known=8, pricing="partial")
    report = analyze(rows)
    balanced = report["policies"]["Balanced"]
    assert balanced["complete_costs"] == 11 and balanced["known"] > 8
    assert balanced["cost"] is balanced["cost_per_success"] is None
    assert report["oracle"] is None
    assert report["controls"]["Balanced"]["cost_distribution"] is None
    assert report["controls"]["Balanced"]["median_closure_ms_distribution"]
    assert report["controls"]["Efficiency"]["cost_distribution"]
    name = "Fixed M to Balanced"
    pair = report["comparisons"][name]["all"]
    assert pair["priced_pairs"] == 11 and pair["median_cost_delta"] is None
    omitted = report["sensitivity"][name]["leave_one_out"]
    assert omitted["A01"]["cost_per_success_delta"] is None
    assert omitted["B01"]["cost_per_success_delta"] is not None


def test_equal_quality_different_spend_and_closure(rows):
    for row in rows:
        _result(row, True, cost=0, closure=200 if row["route"] == "M" else 100)
    _result(next(r for r in rows if r["id"] == "A02-M"), True, cost=4, closure=100)
    report = analyze(rows)
    control = report["controls"]["Balanced"]
    # Exactly half the allocations select the unusually quick, priced M cell.
    assert control["cost_distribution"] == {0: 462, 4: 462}
    assert control["median_closure_ms_distribution"] == {100: 462, 150: 462}
    assert report["policies"]["Fixed H"]["cost_per_success"] == 0
    omitted = report["sensitivity"]["Fixed M to Fixed H"]["leave_one_out"]
    assert omitted["A02"]["median_closure_delta_ms"] == -100
    assert omitted["A02"]["median_accepted_delta_ms"] == -50


def test_unknown_closure_does_not_erase_observed_acceptance(rows):
    rows[0]["elapsed_ms"] = None
    report = analyze(rows)
    policy = report["policies"]["Fixed T"]
    assert policy["timed_closures"] == 11
    assert policy["median_closure_ms"] is None
    assert policy["timed_successes"] == policy["accepted"]
    control = report["controls"]["Efficiency"]
    assert control["timed_closures"] == 23
    assert control["median_closure_ms_distribution"] is None
    assert control["cost_distribution"]
    omitted = report["sensitivity"]["Fixed T to Balanced"]["leave_one_out"]
    assert omitted["A01"]["timed_pairs"] == 11
    assert omitted["A02"]["median_closure_delta_ms"] is None


@pytest.mark.parametrize(
    "patch",
    [
        {"capability_eligible": False},
        {"operational_failure": True},
        {"first": None},
        {"first_grade": None},
        {"first": 1},
        {"final": "pending"},
        {"accepted_ms": None},
        {"accepted_ms": True},
        {"accepted_ms": 999999},
        {"final": "rejected"},
        {"elapsed_ms": -1},
        {"cost": float("nan")},
        {"attribution": "partial"},
        {"pricing": "unknown"},
        {"route": None},
        {"route": "X"},
        {"problem": "A07"},
        {"record_kind": "observed"},
        {"record_kind": "synthetic-template"},
        {"contract": "changed"},
    ],
)
def test_ineligible_cell_blocks_analysis(rows, patch):
    rows[0].update(patch)
    with pytest.raises(ValueError):
        analyze(rows)


def test_missing_or_duplicate(rows):
    with pytest.raises(ValueError):
        analyze(rows[:-1])
    with pytest.raises(ValueError):
        analyze([*rows[1:], {**rows[1], "id": "another"}])
    rows[0]["id"] = rows[1]["id"]
    with pytest.raises(ValueError):
        analyze(rows)


def test_reversal_cannot_award_first_pass_to_repaired_cells(rows):
    report = analyze(rows)
    task = "Fixed M to Balanced"
    change = report["sensitivity"][task]["first"]
    assert change["margin"] == 4
    assert change["minimum_flips"] == 5
    assert len(change["flip_cells"]) == 5
    assert all(not r["worker_repair"] for r in rows if r["id"] in change["flip_cells"])
    for row in rows:
        _result(row, row["route"] == "H")
        if row["route"] == "M":
            row.update(attempt_count=2, worker_repair=True)
    no_reversal = analyze(rows)["sensitivity"][task]["first"]
    assert no_reversal["margin"] == 6 and no_reversal["minimum_flips"] is None
    assert no_reversal["reason"] == "insufficient_mutable_cells"

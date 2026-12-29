"""Offline R3 checks with fictional additive costs and cell times."""

import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.reservations import Budget


FIRST, SECOND, THIRD, LAST = "A02-H", "A02-T", "A02-M", "B01-M"
ORDER = [FIRST, SECOND, THIRD, LAST]


def totals(budget):
    state = budget.snapshot()
    return tuple(state[k] for k in ("spent", "elapsed_ms", "reserved", "reserved_ms"))


@pytest.mark.parametrize(
    "sequence",
    [None, [], FIRST, [FIRST, FIRST], [None], [[]], [""], [" A-H"], ["A02"], ["A02-X"]],
)
def test_invalid_plan(sequence):
    with pytest.raises(ValueError):
        Budget(sequence, 10, 100)


@pytest.mark.parametrize("value", [None, True, False, -1, 1.0, "1", []])
def test_invalid_caps(value):
    with pytest.raises(ValueError):
        Budget(ORDER, value, 100)
    with pytest.raises(ValueError):
        Budget(ORDER, 10, value)


def test_frozen_order_detached_audit_and_repeatability():
    def simulate():
        order = ORDER.copy()
        budget = Budget(order, 10, 100)
        order.reverse()
        assert budget.reserve(FIRST, 10, 100)
        copy = budget.snapshot()
        copy["entries"][0]["cell"] = LAST
        copy["sequence"].clear()
        copy["active"].clear()
        assert budget.settle(FIRST, 0, 0)
        assert totals(budget) == (0, 0, 0, 0)
        assert budget.reserve(SECOND, 0, 0)
        assert budget.settle(SECOND, 0, 0)
        return budget.snapshot()

    state = simulate()
    assert state["kind"] == "synthetic-rehearsal"
    assert state["sequence"] == ORDER and state["stop"] is None
    assert [e["cell"] for e in state["entries"]] == [FIRST, FIRST, SECOND, SECOND]
    assert json.loads(json.dumps(state, allow_nan=False)) == simulate()


@pytest.mark.parametrize(
    "units,ms,reason", [(3, 20, "unit_limit"), (2, 21, "time_limit")]
)
def test_admission_includes_actuals_and_all_outstanding_maxima(units, ms, reason):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 3, 30)
    assert budget.reserve(SECOND, 4, 40)
    assert budget.reserve(THIRD, 3, 30)
    assert budget.settle(SECOND, 2, 20)
    assert totals(budget) == (2, 20, 6, 60)
    assert not budget.reserve(LAST, units, ms)
    assert totals(budget) == (2, 20, 6, 60)
    assert budget.snapshot()["stop"] == reason
    assert budget.settle(THIRD, 0, 0)
    assert budget.settle(FIRST, 2, 11)
    assert totals(budget) == (4, 31, 0, 0)
    assert not budget.reserve(LAST, 0, 0)
    assert budget.snapshot()["stop"] == reason


@pytest.mark.parametrize(
    "units,ms,reason", [(10, 99, "units_exhausted"), (9, 100, "time_exhausted")]
)
def test_exact_exhaustion_is_valid_and_terminal(units, ms, reason):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 10, 100)
    assert budget.snapshot()["stop"] is None
    assert budget.settle(FIRST, units, ms)
    assert budget.snapshot()["stop"] == reason
    assert not budget.reserve(SECOND, 0, 0)
    assert totals(budget) == (units, ms, 0, 0)


@pytest.mark.parametrize("units,ms", [(0, 100), (10, 0)])
def test_zero_cap_already_exhausted(units, ms):
    budget = Budget(ORDER, units, ms)
    assert budget.snapshot()["stop"]
    assert not budget.reserve(FIRST, 0, 0)


@pytest.mark.parametrize("cell", [FIRST, THIRD, "A02-X", "", None, []])
def test_no_duplicates_skips_or_substitutions(cell):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 2, 10)
    assert not budget.reserve(cell, 1, 10)
    assert budget.snapshot()["entries"][-1]["expected"] == SECOND
    assert budget.settle(FIRST, 1, 5)
    assert not budget.reserve(SECOND, 1, 10)
    assert budget.snapshot()["stop"] == "sequence_mismatch"


def test_cannot_extend_sequence_or_reopen_completed_cell():
    budget = Budget([FIRST], 10, 100)
    assert budget.reserve(FIRST, 1, 10)
    assert budget.settle(FIRST, 1, 10)
    assert not budget.reserve(SECOND, 1, 10)
    assert not budget.reserve(FIRST, 1, 10)
    assert totals(budget) == (1, 10, 0, 0)


@pytest.mark.parametrize(
    "flag,reason",
    [
        ("captured", "missing_capture"),
        ("stable", "drift"),
        ("contained", "containment_lost"),
    ],
)
@pytest.mark.parametrize("value", [False, None, 1, "true"])
def test_preflight_requires_positive_evidence(flag, reason, value):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 3, 30)
    assert not budget.reserve(SECOND, 1, 10, **{flag: value})
    assert budget.snapshot()["stop"] == reason
    assert not budget.reserve(SECOND, 1, 10)
    assert not budget.settle(SECOND, 1, 10)
    assert budget.settle(FIRST, 3, 30)
    assert totals(budget) == (3, 30, 0, 0)
    assert budget.snapshot()["stop"] == reason


@pytest.mark.parametrize("bad", [None, True, False, -1, 1.0, float("nan"), "1", []])
def test_unknown_or_malformed_maximum_cannot_admit(bad):
    for units, ms in [(bad, 10), (1, bad)]:
        budget = Budget(ORDER, 10, 100)
        assert not budget.reserve(FIRST, units, ms)
        assert not budget.reserve(FIRST, 1, 10)
        assert totals(budget) == (0, 0, 0, 0)
        json.dumps(budget.snapshot(), allow_nan=False)


@pytest.mark.parametrize(
    "units,ms,reason", [(4, 1, "unit_overrun"), (1, 101, "time_overrun")]
)
def test_actuals_never_clipped_even_if_total_would_fit(units, ms, reason):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 3, 30)
    assert budget.reserve(SECOND, 5, 50)
    assert not budget.settle(FIRST, units, ms)
    assert totals(budget) == (units, ms, 5, 50)
    assert not budget.settle(FIRST, 0, 0)
    assert budget.settle(SECOND, 5, 50)
    assert totals(budget) == (None, None, 0, 0)
    state = budget.snapshot()
    assert (state["known_spent"], state["known_elapsed_ms"]) == (units + 5, ms + 50)
    assert state["entries"][-2]["reason"] == "late_conflict"
    assert not budget.reserve(THIRD, 0, 0)
    assert budget.snapshot()["stop"] == reason


@pytest.mark.parametrize("cell", [FIRST, THIRD, None, []])
def test_duplicate_or_unreserved_settlement_preserves_other_holds(cell):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 3, 30)
    assert budget.reserve(SECOND, 4, 40)
    assert budget.settle(FIRST, 1, 10)
    assert not budget.settle(cell, 1, 10)
    assert totals(budget) == (1, 10, 4, 40)
    assert not budget.reserve(THIRD, 1, 10)
    assert budget.settle(SECOND, 2, 20)
    assert totals(budget) == (3, 30, 0, 0)


def test_unknown_spend_preserves_known_time_and_other_charges_until_reconciled():
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 4, 40)
    assert budget.reserve(SECOND, 6, 60)
    assert not budget.settle(FIRST, None, 25)
    assert budget.settle(SECOND, 3, 30)
    assert totals(budget) == (None, 55, 4, 0)
    state = budget.snapshot()
    assert state["unknown_units"] == state["active"] == [FIRST]
    assert state["known_spent"] == 3 and state["stop"] == "unknown_spend"
    assert not budget.settle(FIRST, 1, 24)
    assert totals(budget) == (None, 55, 4, 0)
    assert budget.settle(FIRST, 0, 25)
    assert totals(budget) == (3, 55, 0, 0)
    assert not budget.reserve(THIRD, 1, 10)
    assert budget.snapshot()["stop"] == "unknown_spend"


def test_unknown_time_and_zero_hold_are_still_unresolved():
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 3, 0)
    assert not budget.settle(FIRST, 2, None)
    assert totals(budget) == (2, None, 0, 0)
    assert budget.snapshot()["unknown_ms"] == [FIRST]
    assert not budget.settle(FIRST, 3, 0)
    assert budget.settle(FIRST, None, 0)
    assert totals(budget) == (2, 0, 0, 0)
    assert budget.snapshot()["stop"] == "unknown_time"


def test_reconcile_entry_deltas_including_partial_overrun_after_stop():
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 4, 40)
    assert budget.reserve(SECOND, 6, 60)
    assert not budget.reserve(THIRD, 1, 0)
    assert not budget.settle(FIRST, None, 45)
    assert totals(budget) == (None, 45, 10, 60)
    assert not budget.settle(SECOND, 7, None)
    assert totals(budget) == (None, None, 4, 60)
    assert not budget.settle(FIRST, 4, 45)
    assert not budget.settle(SECOND, 7, 60)
    assert not budget.settle(SECOND, 7, 60)
    state = budget.snapshot()
    assert state["stop"] == "unit_limit" and not state["active"]
    assert totals(budget) == (11, 105, 0, 0)
    assert sum(e.get("added_units", 0) for e in state["entries"]) == 11
    assert sum(e.get("added_ms", 0) for e in state["entries"]) == 105


@pytest.mark.parametrize("bad", [None, True, -1, 0.0, float("inf"), "0", []])
def test_unusable_actuals_never_release_capacity_or_count_as_zero(bad):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 2, 20)
    assert not budget.settle(FIRST, bad, bad)
    assert totals(budget) == (None, None, 2, 20)
    assert not budget.reserve(SECOND, 1, 10)
    assert budget.settle(FIRST, 2, 20)
    assert totals(budget) == (2, 20, 0, 0)
    json.dumps(budget.snapshot(), allow_nan=False)


@pytest.mark.parametrize(
    ("units", "elapsed", "reason", "expected"),
    [
        (1, 10, "duplicate_actuals", (1, 10)),
        (11, 110, "late_conflict", (None, None)),
        (11, 10, "late_conflict", (None, 10)),
        (1, 110, "late_conflict", (1, None)),
    ],
)
def test_late_report_preserves_evidence_without_double_charges(
    units, elapsed, reason, expected
):
    budget = Budget(ORDER, 10, 100)
    assert budget.reserve(FIRST, 3, 30)
    assert budget.settle(FIRST, 1, 10)
    assert not budget.settle(FIRST, units, elapsed)
    state = budget.snapshot()
    assert (state["spent"], state["elapsed_ms"]) == expected
    last = state["entries"][-1]
    assert (
        last["reason"] == reason
        and last["units"] == units
        and last["elapsed_ms"] == elapsed
    )
    assert last["added_units"] == last["added_ms"] == 0
    assert not budget.reserve(SECOND, 0, 0)


def test_unknown_tail_reserves_only_remaining_exposure():
    budget = Budget(ORDER, 40, 100)
    assert budget.reserve(FIRST, 40, 100)
    assert not budget.settle(FIRST, None, 70, subtotal=18)
    state = budget.snapshot()
    assert (
        state["spent"] is None
        and state["known_spent"] == 18
        and state["reserved"] == 22
    )
    assert not budget.settle(FIRST, 17, 70)
    assert budget.settle(FIRST, 19, 70)
    assert totals(budget) == (19, 70, 0, 0)
    assert budget.snapshot()["entries"][-1]["added_units"] == 1
    assert not budget.reserve(SECOND, 0, 0)

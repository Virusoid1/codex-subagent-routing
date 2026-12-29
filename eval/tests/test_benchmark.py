"""Offline qualification of bundled, trusted variants only."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.suite import (
    TASKS,
    manifest,
    visible,
    protected,
    qualify,
    verify_lock,
    private_checks,
)
from benchmarks.population import CHALLENGES, RETAINED


def test_freeze_covers_every_task_and_source():
    lock = verify_lock()
    assert len(TASKS) == 16 and len(lock["holdouts"]) == 6
    assert len({entry["family"] for entry in lock["tasks"].values()}) == 16
    assert lock == manifest()
    assert len(lock["order"]) == 12


@pytest.mark.parametrize("task", sorted(TASKS))
def test_qualification(task):
    result = qualify(task, repeats=1)
    assert set(result) == {
        "initial",
        "reference",
        "alternative",
        "wrong1",
        "wrong2",
        "regression",
        "boundary",
    }
    for variant in ("reference", "alternative"):
        assert not any(result[variant].values())
    added = {f"hidden-{name}" for name in CHALLENGES[task].checks}
    for variant in ("regression", "boundary"):
        assert added.intersection(result[variant]["failed"])
    assert result["initial"]["failed"] and result["initial"]["public"]
    for variant in ("wrong1", "wrong2"):
        assert result[variant]["failed"]
    bundle = visible(task)
    assert set(bundle).isdisjoint({"reference", "grader.py", ".git", "mutants"})
    assert not protected(task, bundle, {**bundle, "README.md": "unapproved"})
    assert not protected(task, bundle, {**bundle, "check.py": "pass"})
    assert protected(task, bundle, bundle)


def test_split_order_and_visible_inputs():
    from benchmarks.suite import PROTOCOL
    from itertools import permutations

    lock = verify_lock()
    for group in "AB":
        orders = {s for k, s in lock["order"].items() if k.startswith(group)}
        assert orders == {"".join(x) for x in permutations("TMH")}
    assert set(PROTOCOL["verification"]).isdisjoint(PROTOCOL["solo"])
    assert set(PROTOCOL["verification"] + PROTOCOL["solo"]) == set(lock["order"])
    assert set(lock["holdouts"].values()).isdisjoint(t.family for t in TASKS.values())
    for key, task in TASKS.items():
        files = visible(key)
        assert not any(
            "hidden-" in text or "task.origin" in text for text in files.values()
        )
        if key in PROTOCOL["verification"]:
            extra = visible(key, True)
            assert [k for k in files if extra[k] != files[k]] == ["basic.json"]
        else:
            with pytest.raises(ValueError):
                visible(key, True)
        if "probes.py" in files:
            assert all(
                other.probe == task.probe
                or "def " + other.probe + "(" not in files["probes.py"]
                for other in TASKS.values()
            )


@pytest.mark.parametrize("key", sorted(RETAINED))
def test_reference_probe_matches_checkout(key, monkeypatch):
    # Compare the isolated fixtures with direct probes on the unmodified source.
    from benchmarks import probes
    from benchmarks.suite import ROOT

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    monkeypatch.chdir(ROOT / "eval" / "assets")
    task = TASKS[key]
    if key == "B05":
        from benchmarks.instruments import receipt_probe as probe
        monkeypatch.setitem(sys.modules, "probes", probes)
    else:
        probe = getattr(probes, task.probe)
    for spec, expected in (
        task.basic
        + list(private_checks(key).values())
        + ([task.extra] if task.extra else [])
    ):
        assert probe(spec) == expected


def test_enhanced_input_cannot_duplicate_hidden_case(monkeypatch):
    from dataclasses import replace

    for key in ("B06", "A01"):
        task = TASKS[key]
        spec = task.hidden[0][0]
        if isinstance(spec, dict) and "fields" in spec:
            spec = dict(spec, fields=["responses"])
        monkeypatch.setitem(
            TASKS, key, replace(task, extra=(spec, ["changed verdict"]))
        )
        with pytest.raises(ValueError, match="exposed"):
            private_checks(key)


@pytest.mark.parametrize(
    "key,requirement",
    [
        ("A01", "partial-day"),
        ("A03", "record-status"),
        ("A05", "mixed-positive"),
        ("B02", "effort-conflict"),
    ],
)
def test_review_counterexamples_are_independent_hidden_inputs(
    key, requirement, monkeypatch
):
    from benchmarks.suite import _grade, variants

    from benchmarks.tasks import ORIGINAL
    from benchmarks.challenges import CHALLENGES as archived

    # Historical counterexamples are never selectable as current evaluation cells.
    monkeypatch.setitem(TASKS, key, ORIGINAL[key])
    monkeypatch.setitem(CHALLENGES, key, archived[key])
    cases = private_checks(key)
    label = "hidden-" + requirement
    task = TASKS[key]
    files = visible(key)
    code = variants(key)["regression"]
    failures = _grade({**files, Path(task.source).name: code}, {label: cases[label]})
    assert failures["failed"] == [label]

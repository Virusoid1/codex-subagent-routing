"""Offline checks for the private, scripted submission boundary."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks import suite
from experiments.contract import frozen
from experiments.submissions import make_snapshot, regrade, validate_snapshot
from outcomes.records import digest


@pytest.fixture(scope="module")
def lock():
    return frozen()


@pytest.fixture
def first(lock):
    return make_snapshot(lock, "A02-H", "first", "reference", 100, ["worker-1"])


def test_inert_round_trip_for_every_formal_task(lock, monkeypatch):
    def unexpected_grade(*args):
        pytest.fail("Grading before closure")

    monkeypatch.setattr(suite, "_grade", unexpected_grade)
    for task, route in lock["cells"][::3]:
        cell = f"{task}-{route}"
        entry = lock["tasks"][task]
        (target,) = entry["allowed"]
        ids = list(json.loads(suite.visible(task)["basic.json"]))
        ids.extend(suite.private_checks(task))
        if entry["checks"]["extra"]:
            ids.append("extra")
        refs = ["worker-1"]
        snap = make_snapshot(lock, cell, "final", "alternative", 0, refs)
        refs.clear()
        assert snap["activity_refs"] == ["worker-1"]
        assert snap["contract"] == digest(entry)
        assert snap["baseline"] == entry["visible"]
        assert snap["check_ids"] == ids
        assert snap["files"] == {target: suite.variants(task)["alternative"]}
        assert snap["hashes"] == {target: entry["snapshots"]["alternative"]}
        assert snap["declared"] == "accepted"
        assert (
            validate_snapshot(lock, cell, "final", json.loads(json.dumps(snap))) is None
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("cell", "A02-M"),
        ("task", "B01"),
        ("condition", "enhanced"),
        ("stage", "final"),
        ("contract", "0" * 64),
        ("baseline", "0" * 64),
        ("check_ids", ["public-0", "public-0"]),
        ("declared", "pending"),
        ("variant", "alien"),
        ("variant", "wrong1"),
        ("variant", []),
        ("hashes", {"snippets.py": "f" * 64}),
        ("captured_ms", True),
        ("captured_ms", -1),
        ("activity_refs", [" "]),
        ("activity_refs", ["x", "x"]),
        ("activity_refs", []),
        ("extra_field", True),
    ],
)
def test_invalid_snapshot(lock, first, field, value):
    with pytest.raises(ValueError):
        validate_snapshot(lock, "A02-H", "first", {**first, field: value})


@pytest.mark.parametrize(
    "cell,stage,variant",
    [
        ("D01-H", "first", "reference"),
        ("A02-H", "review", "reference"),
        ("A02-H", "first", "unlisted"),
        ("A02-X", "first", "initial"),
    ],
)
def test_only_frozen_cells_stages_and_scripts(lock, cell, stage, variant):
    with pytest.raises(ValueError):
        make_snapshot(lock, cell, stage, variant, 1, ["a"])


@pytest.mark.parametrize(
    "path", ["snippets.py", "check.py", "../snippets.py", "search_index.py", "C:/x"]
)
def test_rehashed_untrusted_code_never_reaches_grader(lock, first, path, monkeypatch):
    def unexpected_grade(*args):
        pytest.fail("Attempted to grade untrusted content")

    monkeypatch.setattr(suite, "_grade", unexpected_grade)
    first["files"][path] = "raise AssertionError('must remain inert')"
    first["hashes"][path] = digest(first["files"][path])
    with pytest.raises(ValueError):
        regrade(lock, "A02-H", "first", first)


def test_cannot_supply_new_manifest_or_drifted_local_code(lock, first, monkeypatch):
    replacement = json.loads(json.dumps(lock))
    entry = replacement["tasks"]["A02"]
    entry["visible"] = "0" * 64
    with pytest.raises(ValueError):
        validate_snapshot(
            replacement,
            "A02-H",
            "first",
            {**first, "baseline": entry["visible"], "contract": digest(entry)},
        )
    scripts = suite.variants("A02")
    scripts["reference"] += "# drift"
    monkeypatch.setattr(suite, "variants", lambda key: scripts)
    with pytest.raises(ValueError):
        make_snapshot(lock, "A02-H", "first", "reference", 10, ["x"])


def test_rebuilds_local_code_and_repeats_clean_grade(lock, monkeypatch):
    snap = make_snapshot(lock, "B01-M", "final", "alternative", 20, ["repair"])
    submitted = json.loads(json.dumps(snap))
    (target,) = submitted["files"]
    seen = []
    grade = suite._grade

    def inspect_tree(files, checks):
        assert "instrument.py" in files
        assert files[target] is not submitted["files"][target]
        assert "sentinel" not in files
        seen.append(digest(files))
        result = grade(files, checks)
        files["sentinel"] = "not part of the next reset"
        return result

    monkeypatch.setattr(suite, "_grade", inspect_tree)
    for _ in range(2):
        result = regrade(lock, "B01-M", "final", submitted)
        assert result["agrees"] and result["verdict"] == "accepted"
        assert result["failed"] == []
        assert result["results"] == dict.fromkeys(snap["check_ids"], "passed")
    assert len(seen) == 2 and seen[0] == seen[1]
    assert submitted == snap


def test_declared_verdict_does_not_drive_grading(lock):
    snap = make_snapshot(lock, "A03-M", "first", "initial", 10, ["worker"])
    assert snap["declared"] == "rejected"
    snap["declared"] = "accepted"
    validate_snapshot(lock, "A03-M", "first", snap)
    result = regrade(lock, "A03-M", "first", snap)
    assert result["snapshot_digest"] == digest(snap)
    assert result["variant"] == "initial"
    assert result["verdict"] == "rejected" and not result["agrees"]
    assert any(k.startswith("hidden-") for k in result["failed"])
    assert any(k.startswith("public-") for k in result["failed"])
    assert result["check_ids"] == snap["check_ids"]
    assert result["failed"] == [
        k for k, status in result["results"].items() if status == "failed"
    ]


def test_public_success_cannot_mask_hidden_regression(lock):
    snap = make_snapshot(lock, "A02-H", "final", "regression", 40, ["repair"])
    snap["declared"] = "accepted"
    result = regrade(lock, "A02-H", "final", snap)
    assert result["verdict"] == "rejected" and not result["agrees"]
    assert result["failed"] == ["hidden-first-hit"]
    assert result["results"]["public-0"] == "passed"


def test_dropped_or_unknown_grader_output_cannot_pass(lock, first, monkeypatch):
    for bad in ({}, {"public": [], "enhanced": [], "failed": ["hidden-unknown"]}):
        monkeypatch.setattr(suite, "_grade", lambda *args: bad)
        with pytest.raises(ValueError):
            regrade(lock, "A02-H", "first", first)

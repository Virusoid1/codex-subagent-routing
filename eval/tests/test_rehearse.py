"""Synthetic gate, failure and restart controls. No personal evidence."""

from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rehearse
from benchmarks import suite
from examples.rehearsal import construct
from experiments import scripted, submissions
from experiments.contract import frozen
from outcomes.records import digest
from routing_eval import load

RUN = "2026-12-27-rehearsal"


@pytest.fixture
def quick(monkeypatch):
    """Use the same deterministic check outcomes, without starting 147 processes."""
    base = {t: entry["snapshots"]["initial"] for t, entry in frozen()["tasks"].items()}
    calls = []

    def public(tree):
        calls.append(digest(tree))
        return (
            ["public-0"]
            if any(digest(v) in base.values() for v in tree.values())
            else []
        )

    def private(lock, cell, stage, snap):
        variant = snap["variant"]
        passed = variant in ("reference", "alternative")
        failures = (
            [] if passed else ["public-0" if variant == "initial" else "hidden-0"]
        )
        verdict = "accepted" if passed else "rejected"
        return dict(
            verdict=verdict,
            agrees=snap["declared"] == verdict,
            failed=failures,
            check_ids=snap["check_ids"],
        )

    monkeypatch.setattr(scripted, "_public", public)
    monkeypatch.setattr(submissions, "regrade", private)
    return calls


def test_real_public_home_and_protected_files(monkeypatch):
    original = scripted.subprocess.run
    paths = []

    def check(cmd, **options):
        root = options["cwd"]
        paths.append(root)
        assert (
            Path(options["env"]["USERPROFILE"]) == Path(options["env"]["HOME"]) == root
        )
        assert not any(k in options["env"] for k in ("CODEX_HOME", "PYTHONPATH"))
        assert all(
            not k.startswith("hidden")
            for k in json.loads((root / "basic.json").read_text())
        )
        return original(cmd, **options)

    tree = suite.visible("A01")
    tree["usage_data.py"] = suite.variants("A01")["reference"]
    monkeypatch.setattr(scripted.subprocess, "run", check)
    assert scripted._public(tree) == []
    assert paths and not paths[0].exists()


def test_interrupted_run_replays_no_public_work_twice(tmp_path, quick):
    root, code = rehearse.rehearse(tmp_path, RUN, "interrupt")
    assert code == 3 and len(quick) == 7
    state = load(root / "checkpoint.json")
    assert state["pending"] == "B01-M" and state["budget"]["reserved"] == 40
    with pytest.raises(FileExistsError):
        rehearse.rehearse(tmp_path, RUN, "clean")
    with pytest.raises(ValueError, match="checkpoint"):
        rehearse.rehearse(tmp_path, RUN, "resume", "0" * 64)
    assert len(quick) == 7
    dest, code = rehearse.rehearse(tmp_path, RUN, "resume", digest(state))
    assert code == 0
    resumed = load(dest / "result.json")
    assert len(quick) == 51 and resumed["restored"] == 4
    assert resumed["receipts"][:4] == state["receipts"]
    assert (
        resumed["pilot"]["response_count"] == 43
        and resumed["full"]["response_count"] == 123
    )
    assert (
        resumed["full"]["summary"]["cost"] == resumed["full"]["budget"]["spent"] == 772
    )
    assert resumed["full"]["budget"]["active"] == []
    assert resumed["live_authorized"] is False
    assert [r["cell"] for r in resumed["receipts"]] == resumed["full"]["budget"][
        "sequence"
    ]
    with pytest.raises(FileExistsError):
        rehearse.rehearse(tmp_path, RUN, "resume", digest(state))
    assert len(quick) == 51
    other, code = rehearse.rehearse(tmp_path, RUN + "-new", "clean")
    assert code == 0 and len(quick) == 102
    assert load(other / "result.json")["stable_digest"] == resumed["stable_digest"]


@pytest.mark.parametrize("change", ["patch", "spent", "ordinal", "empty"])
def test_resealed_inconsistent_checkpoint_fails_before_further_work(
    tmp_path, quick, change
):
    root, _ = rehearse.rehearse(tmp_path, RUN, "interrupt")
    path = root / "checkpoint.json"
    state = load(path)
    if change == "patch":
        state["receipts"][1]["deliveries"][0]["patch"] = "wrong"
    elif change == "spent":
        state["budget"]["spent"] = 0
    elif change == "ordinal":
        state["receipts"].reverse()
    else:
        state["receipts"].pop()
    path.write_text(json.dumps(state), encoding="utf8")
    with pytest.raises(ValueError):
        rehearse.rehearse(tmp_path, RUN, "resume", digest(state))
    assert len(quick) == 7
    assert not list(tmp_path.rglob("result.json"))


@pytest.mark.parametrize("mode", ["stop", "outage"])
def test_partial_gate_keeps_known_zero_and_unknown_separate(tmp_path, quick, mode):
    dest, code = rehearse.rehearse(tmp_path, RUN, mode)
    result = load(dest / "result.json")
    assert code == 3 and "full" not in result
    pilot = result["pilot"]
    budget = pilot["budget"]
    report = load(next(tmp_path.rglob("report.json")))
    assert report["analysis"] is None and pilot["summary"]["cost"] is None
    assert budget["known_spent"] == pilot["summary"]["known"]
    if mode == "stop":
        assert budget["stop"] == "unit_limit" and budget["spent"] == 109
        assert len(result["receipts"]) == 6
        assert report["rows"][0]["cost"] == 0 and len(report["rows"][0]["charges"]) == 4
    else:
        assert budget["stop"] == "unknown_spend" and budget["spent"] is None
        assert budget["known_spent"] == 18 and budget["reserved"] == 22
        assert len(quick) == 1 and report["rows"][0]["final"] == "cancelled"


def test_invalid_identity_is_rejected_without_work(tmp_path, quick, monkeypatch):
    monkeypatch.setattr(rehearse, "ROOT", tmp_path)
    assert rehearse.main(["invalid", "--run-id", RUN]) == 2
    assert load(next(tmp_path.rglob("rejection.json")))["status"] == "rejected"
    assert not quick


def test_spend_dispute_blocks_successor(tmp_path, monkeypatch, quick):
    monkeypatch.setattr(
        rehearse,
        "fixture",
        lambda run, scope, case: construct(run, scope, "disputed-rework"),
    )
    with pytest.raises(ValueError, match="spending"):
        rehearse.rehearse(tmp_path, RUN, "clean")
    assert len(quick) == 2
    state = load(next(tmp_path.rglob("failed-budget.json")))
    assert state["stop"] == "unknown_spend" and state["active"] == ["A02-T"]
    assert state["spent"] is None and [
        e["cell"] for e in state["entries"] if e["op"] == "reserve"
    ] == ["A02-H", "A02-T"]


def test_private_pass_cannot_erase_failed_public_repair(tmp_path, monkeypatch, quick):
    public = scripted._public

    def disagree(tree):
        result = public(tree)
        return ["public-0"] if len(quick) == 4 else result

    monkeypatch.setattr(scripted, "_public", disagree)
    with pytest.raises(ValueError, match="Public and private"):
        rehearse.rehearse(tmp_path, RUN, "clean")
    assert len(quick) == 19 and not list(tmp_path.rglob("full.json"))
    assert not list(tmp_path.rglob("result.json"))


def test_pilot_pins_all_shared_inputs():
    pilot = scripted.fixture(RUN, "pilot")
    full = scripted.fixture(RUN + "-full", "full")
    rehearse._prefix(pilot, full)
    for key in (
        "environment",
        "limits",
        "price_basis",
        "judge",
        "seed",
        "protocol_digest",
    ):
        mutated = deepcopy(full)
        mutated["manifest"][key] = None
        with pytest.raises(ValueError, match="drift"):
            rehearse._prefix(pilot, mutated)
    full["captures"]["B02-T"]["accepted_ms"] = None
    with pytest.raises(ValueError, match="capture drift"):
        rehearse._prefix(pilot, full)


def test_public_repair_cannot_contradict_the_identical_first_tree(
    tmp_path, monkeypatch, quick
):
    public = scripted._public

    def disagree(tree):
        result = public(tree)
        # B02-T retries the same failing tree before the parent takeover.
        return ["public-1"] if len(quick) == 18 else result

    monkeypatch.setattr(scripted, "_public", disagree)
    with pytest.raises(ValueError, match="intermediate repair"):
        rehearse.rehearse(tmp_path, RUN, "clean")
    assert len(quick) == 19 and not list(tmp_path.rglob("full.json"))
    assert not list(tmp_path.rglob("result.json"))

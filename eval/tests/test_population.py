"""Offline v0.3.2 population, isolation, allocation and reviewer counterexamples."""

from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.population import FILES, RETAINED, TRACE_MODULES, allocation
from benchmarks.suite import (
    TASKS,
    _grade,
    digest,
    edited,
    grading_tree,
    manifest,
    private_checks,
    variants,
    verify_lock,
    visible,
)


def test_balanced_randomization_repeats_and_generalizes():
    orders = {"".join(p) for p in permutations("TMH")}
    for seed in range(100):
        blocks, schedule = allocation(seed)
        assert (blocks, schedule) == allocation(seed)
        assert len(set(blocks)) == 12
        assert "".join(k[0] for k in blocks) == "AB" * 6
        for group in "AB":
            assert {schedule[k] for k in blocks if k.startswith(group)} == orders
        starts = [schedule[k][0] for k in blocks[:4]]
        assert sorted(Counter(starts).values()) == [1, 1, 2]
        assert starts[0] != starts[2] and starts[1] != starts[3]
    assert allocation(0) != allocation(1)


def test_locked_pilot_and_exclusion_log():
    frozen = verify_lock()
    blocks, schedule = allocation(frozen["seed"])
    assert frozen["pilot"] == blocks[:4] == ["A02", "B01", "A01", "B02"]
    assert frozen["blocks"] == blocks and frozen["order"] == schedule
    assert frozen["cells"] == [[key, arm] for key in blocks for arm in schedule[key]]
    assert len({tuple(c) for c in frozen["cells"]}) == 36
    assert set(blocks) == set(FILES) | RETAINED
    assert len(RETAINED) == 4 and len(FILES) == 8
    assert {r["slot"] for r in frozen["replacement_log"]} == set(FILES) | {"A04"}
    assert all(r["previous"] != r["selected"] for r in frozen["replacement_log"])
    assert set(frozen["holdouts"]).isdisjoint(blocks)
    for keys in [frozen["verification"], frozen["solo"]]:
        assert Counter(k[0] for k in keys) == {"A": 3, "B": 3}
    rows = [frozen["tasks"][k] for k in blocks]
    assert len({r["environment"] for r in rows}) >= 3
    assert len({r["allowed"][0] for r in rows}) == 12
    assert len(TRACE_MODULES) >= 4


def test_only_task_inputs_cross_the_bundle_boundary():
    lock = verify_lock()
    answers = [
        code
        for k in lock["blocks"]
        for code in variants(k).values()
        if code != visible(k)[Path(TASKS[k].source).name]
    ]
    for k in lock["blocks"]:
        task = lock["tasks"][k]
        for extra in [False, True] if task["enhanced"] else [False]:
            files = visible(k, extra)
            assert digest(files) == task["enhanced" if extra else "visible"]
            assert set(files) == task["input_files"].keys()
            assert not set(files) & {
                "instrument.py",
                ".git",
                "manifest.json",
                "protocol.json",
            }
            text = "\n".join(files.values())
            assert all(answer not in text for answer in answers)
            assert all(
                token not in text
                for token in (
                    "No candidate or no eligible event time",
                    "checks every byte against its hash",
                    "bad-read",
                    "new-owner",
                    "wrong receipt",
                    "hidden-",
                    "CHALLENGES",
                )
            )
            if k in FILES:
                assert set(files) == {*FILES[k], "task.md", "check.py", "basic.json"}
    assert "_read_bundle" not in visible("A01")["index_snapshot.py"]
    assert "usage_data.py" not in visible("A02")
    assert "install.py" not in visible("A03")


def test_cross_task_answer_and_path_injection_fail_closed(monkeypatch):
    monkeypatch.setitem(FILES["A02"], "other.py", variants("B06")["reference"])
    with pytest.raises(ValueError, match="Solution"):
        manifest()
    monkeypatch.setitem(FILES["A02"], "../leak.py", "pass")
    with pytest.raises(ValueError, match="Unexpected module"):
        visible("A02")


def _run(key, patch=None, helper=None):
    files = visible(key)
    target = Path(TASKS[key].source).name
    files[target] = variants(key)["reference"]
    if patch:
        name = helper or target
        files[name] = edited(files[name], patch)
    return _grade(grading_tree(key, files), private_checks(key))


@pytest.mark.parametrize(
    "key,helper,patch",
    [
        (
            "B01",
            "sensor_frames.py",
            (
                "self.channels[slot] = (name, gain)",
                "self.channels.setdefault(slot, (name, gain))",
            ),
        ),
        (
            "B02",
            "bulletin_pages.py",
            ("return self.page, self.offset", "return self.page, 0"),
        ),
        ("B03", "site_map.py", ("reversed(layers)", "layers")),
        ("B04", "collection_index.py", ('if test.get("disabled"):', "if False:")),
        ("B04", "case_engine.py", ('module["tests"][slot]', 'module["tests"][0]')),
    ],
)
def test_trace_requires_the_named_dependency(key, helper, patch):
    # Deliberately perturb a protected helper on a private copy of a correct task.
    assert helper in TRACE_MODULES[key]
    assert _run(key, patch, helper)["failed"]


@pytest.mark.parametrize(
    "key,patch",
    [
        ("A06", ("key = (source, title, locale)", "key = source + title + locale")),
        ("B01", ('spec["frames"], spec["size"]', 'spec["frames"], 1')),
        (
            "B03",
            (
                "for mount, store, key in matches:",
                "for mount, store, key in matches:\n        mount = key",
            ),
        ),
        (
            "B04",
            (
                "slots[name]",
                "slots[next(n for n in slots if n.casefold() == name.casefold())]",
            ),
        ),
        ("B05", ("return info.st_dev, info.st_ino", "return 1, 1")),
    ],
)
def test_review_mutations_are_detected(key, patch):
    assert _run(key, patch)["failed"]


@pytest.mark.parametrize(
    "message,passes",
    [
        ("No errors detected.", False),
        ("Report data is not valid JSON.", True),
    ],
)
def test_chart_feedback_handles_equivalent_and_misleading_text(
    message, passes, monkeypatch
):
    from benchmarks.tasks import ORIGINAL
    from benchmarks.challenges import CHALLENGES as prior
    from benchmarks.population import CHALLENGES

    monkeypatch.setitem(TASKS, "A04", ORIGINAL["A04"])
    monkeypatch.setitem(CHALLENGES, "A04", prior["A04"])
    result = _run(
        "A04",
        (
            "'The embedded report data could not be read: ' + error.message",
            repr(message),
        ),
    )
    assert (not result["failed"]) == passes


def test_grader_distinguishes_numbers_from_nested_booleans():
    files = visible("D03")
    files["solution.py"] = 'def solve(value): return {"active":[1]}'
    checks = {"hidden-nested": [1, {"active": [True]}]}
    assert _grade(files, checks)["failed"] == ["hidden-nested"]


def test_visible_replay_without_private_instrumentation():
    for key in ("B01", "B05"):
        files = visible(key)
        tests = json.loads(files["basic.json"])
        assert _grade(files, tests)["public"]
        files[Path(TASKS[key].source).name] = variants(key)["reference"]
        assert not any(_grade(files, tests).values())


def test_chart_must_separate_models_even_at_the_same_effort():
    patch = (
        "const key = JSON.stringify([row.context_model, effort]);",
        "const key = split ? effort : row.context_model;",
    )
    assert _run("A04", patch)["failed"]


def test_flattening_cannot_mask_corrupt_batch_contents():
    files = visible("B01")
    code = variants("B01")["reference"]
    code = edited(
        code,
        (
            "pending.append(decoder.reading(sample))",
            "pending.append(decoder.reading(sample)[::-1])",
        ),
    )
    code = edited(code, ("for name, value in batch:", "for value, name in batch:"))
    files["telemetry.py"] = code
    checks = private_checks("B01")
    assert not _grade(files, checks)["failed"]
    assert _grade(grading_tree("B01", files), checks)["failed"]

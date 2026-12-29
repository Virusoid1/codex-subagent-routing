"""Build isolated visible bundles and grade only reviewed local calibration variants."""

from __future__ import annotations

import ast
import inspect
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from outcomes.records import digest
from . import instruments
from .development import SOURCES
from .population import (
    TASKS,
    CHALLENGES,
    FILES,
    ENVIRONMENTS,
    TRACE_MODULES,
    allocation,
    selection,
)
from .protocol import PROTOCOL

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
LOCK = BASE / "manifest.json"

# The staged script receives test data through stdin only during private replay.
# It never accepts a path to executable code from the record index.
RUNNER = """import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from MODULE import PROBE as run

tests = json.load(sys.stdin) if "--grade" in sys.argv else json.loads(Path("basic.json").read_text())
def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(same(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(same(a, b) for a, b in zip(actual, expected))
    return actual == expected


failed = []
for name, (spec, expected) in tests.items():
    try:
        value = run(spec)
    except (ValueError, RecursionError, TypeError, RuntimeError, KeyError) as error:
        failed.append([name, type(error).__name__])
    else:
        if not same(value, expected):
            failed.append([name, "result"])
print(json.dumps(failed))
if failed:
    sys.exit(1)
"""


def _source(key: str) -> str:
    task = TASKS[key]
    if key in SOURCES:
        return SOURCES[key]
    if task.probe == "solve":
        return FILES[key][task.source]
    source = (ROOT / task.source).read_text(encoding="utf8")
    if key == "A01":
        # Drop the explanation of the missing branch from every variant.
        source = edited(
            source,
            (
                "        # No candidate or no eligible event time can cover the requested window.\n",
                "",
            ),
        )
    if key == "B06":
        source = edited(
            source,
            (
                "        # The bundle's second read also checks every byte against its hash.\n",
                "",
            ),
        )
    return source


def visible(key: str, enhanced: bool = False) -> dict[str, str]:
    task = TASKS[key]
    filename = Path(task.source).name
    files = {}
    source = _source(key)
    if key in SOURCES:
        module = "solution"
    elif task.probe == "solve":
        for name, content in FILES[key].items():
            if (
                not name.endswith(".py")
                or not name[:-3].isidentifier()
                or name == "check.py"
            ):
                raise ValueError(f"Unexpected module on {key}")
            files[name] = content
        module = Path(filename).stem
    else:
        module = "probes"
        helpers = (BASE / "probes.py").read_text(encoding="utf8")
        # Expose the current fixture's probe only. Preserve its source verbatim.
        nodes = ast.parse(helpers).body
        lines = helpers.splitlines(keepends=True)
        files["probes.py"] = "\n".join(
            "".join(lines[n.lineno - 1 : n.end_lineno])
            for n in nodes
            if not isinstance(n, ast.FunctionDef) or n.name == task.probe
        )
        if task.probe in ("price_probe", "collect_probe"):
            # A closed, disposable database needs no live snapshotter (B06).
            files["index_snapshot.py"] = (
                "from contextlib import nullcontext\n\n"
                "def index_snapshot(database, home):\n"
                "    return nullcontext(database)\n"
            )
        if key in ("A01", "A06"):
            files["subagent_usage.py"] = (ROOT / "eval/subagent_usage.py").read_text(
                encoding="utf8"
            )
        if task.probe == "price_probe":
            files["usage_data.py"] = (ROOT / "eval/usage_data.py").read_text(
                encoding="utf8"
            )
    files[filename] = edited(source, task.initial)
    basic = {f"public-{i}": case for i, case in enumerate(task.basic)}
    if enhanced:
        if task.extra is None:
            raise ValueError("No enhanced condition")
        basic["extra"] = task.extra
    files["basic.json"] = json.dumps(basic, sort_keys=True)
    files["check.py"] = RUNNER.replace("MODULE", module).replace("PROBE", task.probe)
    files["task.md"] = (
        task.brief
        + "\n\nChange only "
        + filename
        + ". Preserve the interface and all other behavior. Run python -I -B check.py "
        "in this directory. Deliver the patch and check results when the defect is fixed.\n"
    )
    return files


def edited(source: str, edit: tuple[str, str]) -> str:
    old, new = edit
    if source.count(old) != 1:
        raise ValueError(f"Source drift or ambiguous edit at {old!r}")
    return source.replace(old, new)


def protected(key: str, original: dict[str, str], submitted: dict[str, str]) -> bool:
    allowed = Path(TASKS[key].source).name
    return original.keys() == submitted.keys() and all(
        submitted[k] == v for k, v in original.items() if k != allowed
    )


def variants(key: str) -> dict[str, str]:
    t = TASKS[key]
    source = _source(key)
    challenge = CHALLENGES[key]
    return {
        "reference": source,
        "alternative": edited(source, challenge.alternative),
        "regression": edited(source, challenge.regression),
        "boundary": edited(source, challenge.boundary),
        "initial": edited(source, t.initial),
        "wrong1": edited(source, t.wrong1),
        "wrong2": edited(source, t.wrong2),
    }


def private_checks(key: str) -> dict[str, Any]:
    task = TASKS[key]
    checks = {f"hidden-{i}": case for i, case in enumerate(task.hidden)}
    for name, case in CHALLENGES[key].checks.items():
        label = f"hidden-{name}"
        if label in checks:
            raise ValueError(f"Duplicate check ID on {key}")
        checks[label] = case
    exposed = task.basic + ([task.extra] if task.extra else [])

    def input_id(spec: Any) -> str:
        # Asking for another output column does not create a new scenario.
        if task.probe == "collect_probe":
            spec = {k: v for k, v in spec.items() if k != "fields"}
        if task.probe == "snapshot_probe":
            spec = (
                (spec.get("changes", 0), spec.get("rows", 0))
                if isinstance(spec, dict)
                else (spec, 0)
            )
        return digest(spec)

    seen = {input_id(case[0]) for case in exposed}
    if len(seen) != len(exposed):
        raise ValueError(f"Repeated public input on {key}")
    for name, (spec, _) in checks.items():
        stamp = input_id(spec)
        if stamp in seen:
            raise ValueError(f"Repeated or exposed grading input on {key} {name}")
        seen.add(stamp)
    return checks


def grading_tree(key: str, bundle: dict[str, str]) -> dict[str, str]:
    """Add instrumentation only after checking the edit allowlist on a clean copy."""
    if key == "B01":
        probe = instruments.batch_probe
        entry = "from telemetry import solve as run"
    elif key == "B05":
        probe = instruments.receipt_probe
        entry = "from probes import install_probe as run"
    else:
        return bundle
    return {
        **bundle,
        "instrument.py": inspect.getsource(probe),
        "check.py": edited(
            bundle["check.py"],
            (entry, f"from instrument import {probe.__name__} as run"),
        ),
    }


def manifest() -> dict[str, Any]:
    blocks, schedule = allocation(PROTOCOL["seed"])
    if (
        set(schedule) != set(TASKS) - SOURCES.keys()
        or set(schedule) != ENVIRONMENTS.keys()
    ):
        raise ValueError("Population and schedule differ")
    if PROTOCOL["verification"] != sorted(
        k for k, t in TASKS.items() if t.extra is not None
    ) or (PROTOCOL["solo"] != sorted(set(schedule) - set(PROTOCOL["verification"]))):
        raise ValueError("Verification or solo population drift")
    tasks = {}
    snapshots = {k: variants(k) for k in TASKS}
    solutions = {
        digest(v[name])
        for v in snapshots.values()
        for name in ("reference", "alternative")
    }
    for key, t in TASKS.items():
        checks = private_checks(key)
        bundle = visible(key)
        if any(digest(code) in solutions for code in bundle.values()):
            raise ValueError(f"Solution in visible bundle {key}")
        tasks[key] = dict(
            environment=ENVIRONMENTS.get(key, "development"),
            language="JavaScript" if t.source.endswith(".js") else "Python",
            allowed=[Path(t.source).name],
            trace_modules=TRACE_MODULES.get(key, []),
            input_files={name: digest(value) for name, value in bundle.items()},
            family=t.family,
            source=t.source,
            origin=t.origin
            if t.origin in ("seeded", "authored")
            else f"reconstructed from {t.origin}",
            split=key[0],
            visible=digest(bundle),
            brief=digest(bundle["task.md"]),
            checks=dict(
                public=len(t.basic),
                hidden=len(checks),
                extra=int(t.extra is not None),
            ),
            grader=digest(checks),
            grading_tree=digest(grading_tree(key, bundle)),
            enhanced=digest(visible(key, True)) if t.extra else None,
            snapshots={k: digest(v) for k, v in snapshots[key].items()},
        )
    return {
        "protocol": digest(PROTOCOL),
        "seed": PROTOCOL["seed"],
        "blocks": blocks,
        "pilot": blocks[:4],
        "version": PROTOCOL["version"],
        "replacement_log": selection(),
        "verification": PROTOCOL["verification"],
        "solo": PROTOCOL["solo"],
        "license": "MIT",
        "cells": [[key, route] for key in blocks for route in schedule[key]],
        "order": schedule,
        "tasks": tasks,
        "holdouts": dict(
            zip(
                ("HA01", "HA02", "HA03", "HB01", "HB02", "HB03"),
                (
                    "delimiter-reader",
                    "path-display",
                    "duration-label",
                    "inventory-merge",
                    "reservation-state",
                    "package-resolution",
                ),
            )
        ),
        "custodian": "local maintainer",
        "holdout_status": "families reserved, no cases exposed",
        "source_revision": "be5db18c5e502201549bbe5113da87303646a3ba",
    }


def verify_lock() -> dict[str, Any]:
    frozen = json.loads(LOCK.read_bytes())
    if frozen != manifest():
        raise ValueError(
            "Benchmark drift. Review inputs and requalify before replacing the manifest."
        )
    return frozen


def _grade(files: dict[str, str], checks: dict[str, Any]) -> dict[str, list[str]]:
    with tempfile.TemporaryDirectory(prefix="routing-fixture-") as folder:
        base = Path(folder)
        for name, text in files.items():
            (base / name).write_text(text, encoding="utf8")
        completed = subprocess.run(
            [sys.executable, "-I", "-B", "check.py", "--grade"],
            cwd=base,
            input=json.dumps(checks),
            text=True,
            capture_output=True,
            timeout=45,
        )
        if completed.returncode not in (0, 1) or not completed.stdout:
            raise RuntimeError(
                completed.stderr[-1200:] or "Grader did not return results"
            )
        failures = json.loads(completed.stdout)
        if bool(failures) != bool(completed.returncode):
            raise ValueError("Invalid grader exit")
        if set(base.iterdir()) != {base / f for f in files} or any(
            (base / f).read_text(encoding="utf8") != v for f, v in files.items()
        ):
            raise ValueError("Fixture modified the staged tree")
        return {
            kind: [name for name, _ in failures if name.startswith(prefix)]
            for kind, prefix in (
                ("public", "public"),
                ("enhanced", "extra"),
                ("failed", "hidden"),
            )
        }


def qualify(key: str, repeats: int = 3) -> dict[str, dict[str, list[str]]]:
    if repeats < 1:
        raise ValueError("At least one reset required")
    t = TASKS[key]
    files = visible(key)
    checks = json.loads(files["basic.json"])
    checks.update(private_checks(key))
    if t.extra:
        checks["extra"] = t.extra
    result: dict[str, dict[str, list[str]]] = {}
    snapshots = variants(key)
    if len(set(snapshots.values())) != len(snapshots):
        raise ValueError(f"Duplicate {key} variant")
    for variant, code in snapshots.items():
        staged = {**files, Path(t.source).name: code}
        if not protected(key, files, staged):
            raise ValueError("Unapproved edit")
        for _ in range(repeats):
            grade = _grade(grading_tree(key, staged), checks)
            if result.setdefault(variant, grade) != grade:
                raise ValueError(f"Unstable {key} {variant}")
        failed = result[variant]["failed"]
        if variant in ("regression", "boundary") and not any(
            f"hidden-{name}" in failed for name in CHALLENGES[key].checks
        ):
            raise ValueError(f"Missed added challenge on {key} {variant}")
        correct = variant in ("reference", "alternative")
        if (
            (correct and any(result[variant].values()))
            or (not correct and not failed)
            or (variant == "initial" and not result[variant]["public"])
        ):
            raise ValueError(f"Invalid qualification {key} {variant} {result[variant]}")
    if t.extra and not any(
        not result[v]["public"] and result[v]["enhanced"] for v in ("wrong1", "wrong2")
    ):
        raise ValueError(f"No additional mutant detected on {key}")
    return result

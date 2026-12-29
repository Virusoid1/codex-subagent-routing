"""Private, offline-only evidence contract. No dispatch or collection interfaces."""

from __future__ import annotations

from datetime import date
import platform
import re
import subprocess

from benchmarks.protocol import PROTOCOL, route_pair
from benchmarks.suite import verify_lock
from outcomes.records import Record, digest, require

LOCK = "ae33f12e1ecbf80b84b5e783cc7b1b7aba13759ebcb47e448d81e26385eb21c0"
SCHEMA = "routing-evidence/0.3.3"
KIND = "synthetic-rehearsal"
TEMPLATE = "synthetic-template"
PRICE_REF = "fictional uniform rates"
PARENT = ("sample-parent", "high")
WINDOW_MS = 300_000
SOURCES = ("allowance", "billed", "tool_cost", "human_ms", "blocked_ms")


def frozen() -> Record:
    lock = verify_lock()
    require(digest(lock) == LOCK, "v0.3.2 acceptance lock changed")
    return lock


def validate_id(value: str) -> None:
    require(
        isinstance(value, str)
        and bool(
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9][a-z0-9-]{0,60}", value)
        ),
        "Expected dated lowercase run ID",
    )
    date.fromisoformat(value[:10])


def _actor(key: str, role: str, pair: tuple[str, str]) -> Record:
    return {
        "thread_id": f"{role}-{key}",
        "model": pair[0],
        "effort": pair[1],
        "role": role,
        "role_digest": digest([SCHEMA, "fictional", role]),
        "skill_digest": digest([SCHEMA, "no installed skills"]),
    }


def plan(lock: Record, run_id: str, scope: str) -> Record:
    validate_id(run_id)
    require(scope in ("pilot", "full"), "Unknown scope")
    cells = {}
    sequence = []
    for i, (task, route) in enumerate(lock["cells"][: 12 if scope == "pilot" else 36]):
        key = f"{task}-{route}"
        item = lock["tasks"][task]
        sequence.append(key)
        cells[key] = {
            "ordinal": i,
            "problem": task,
            "route": route,
            "condition": "basic",
            "replicate": 1,
            "contract": digest(item),
            "baseline": item["visible"],
            "grader": item["grader"],
            "grading_tree": item["grading_tree"],
            "allowed": item["allowed"],
            "parent": _actor(key, "parent", PARENT),
            "worker": _actor(key, "worker", route_pair(route, TEMPLATE)),
            "window": [i * WINDOW_MS, (i + 1) * WINDOW_MS],
        }
    return {
        "schema": SCHEMA,
        "run_id": run_id,
        "kind": KIND,
        "scope": scope,
        "experiment": "E1 basic / E2 offline",
        "authorization": {
            "live": False,
            "provider_access": False,
            "model_calls": 0,
            "spend_limit": 0,
        },
        "benchmark_digest": LOCK,
        "protocol_digest": lock["protocol"],
        "seed": lock["seed"],
        "reviewer": "scripted-parent-before-private-grade",
        "judge": "trusted-variant-replay",
        "sequence": sequence,
        "roster": cells,
        "limits": {
            **PROTOCOL["recovery"],
            "cell_ms": WINDOW_MS,
            "check_timeout_seconds": 45,
        },
        "captures": [
            "all-role-usage",
            "execution-index",
            "events",
            "first",
            "final",
            "review",
            "closure",
        ],
        "clock": "synthetic monotonic milliseconds from run start",
        "environment": {
            "platform": platform.system(),
            "python": platform.python_version(),
            "node": subprocess.check_output(
                ["node", "--version"], text=True, timeout=15
            ).strip(),
            "speed": "standard",
            "isolation": "trusted fixtures only",
        },
        "price_basis": {
            "ref": PRICE_REF,
            "currency": "units",
            "unit": "million tokens",
            "as_of": run_id[:10],
            "plan": "fictional",
            "speed": "standard",
            "models": {
                "sample-small": 1000,
                "sample-large": 1000,
                "sample-parent": 1000,
            },
        },
    }

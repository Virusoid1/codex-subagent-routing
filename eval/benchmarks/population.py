"""Selection, provenance and blocked randomization for the offline v0.3.2 set."""

from __future__ import annotations

from itertools import permutations
from random import Random

from . import local_data, local_text, trace_data, trace_tools
from .challenges import CHALLENGES as PREVIOUS
from .development import cases
from .tasks import ORIGINAL, Task
from .challenges import Challenge

RETAINED = {"A01", "A04", "B05", "B06"}
TASKS = {**cases(), **{k: v for k, v in ORIGINAL.items() if k in RETAINED}}
CHALLENGES = {k: PREVIOUS[k] for k in TASKS}
FILES: dict[str, dict[str, str]] = {}
for module in (local_text, local_data, trace_data, trace_tools):
    if TASKS.keys() & module.TASKS.keys() or not (
        module.FILES.keys() == module.TASKS.keys() == module.CHALLENGES.keys()
    ):
        raise ValueError("Duplicate or incomplete authored task")
    TASKS.update(module.TASKS)
    FILES.update(module.FILES)
    CHALLENGES.update(module.CHALLENGES)


def allocation(seed: int) -> tuple[list[str], dict[str, str]]:
    """Randomize problems and orders independently. Balance within each pilot pair."""
    rng = Random(seed)
    groups = [[f"{g}{i:02d}" for i in range(1, 7)] for g in "AB"]
    for group in groups:
        rng.shuffle(group)
    blocks = [key for pair in zip(*groups) for key in pair]
    orders = ["".join(p) for p in permutations("TMH")]
    pairs = [(a, b) for a, b in permutations(orders, 2) if a[0] != b[0]]
    first = rng.choice(pairs)
    second = rng.choice(
        [pair for pair in pairs if len({s[0] for s in (*first, *pair)}) == 3]
    )
    schedule: dict[str, str] = {}
    for group, pilot in zip(groups, (first, second)):
        rest = [s for s in orders if s not in pilot]
        rng.shuffle(rest)
        schedule.update(zip(group, [*pilot, *rest]))
    return blocks, schedule


# Preserve the old families for historical regression probes only.
EXCLUSIONS = {
    "A04": "Nearby error handler exposes a fixed contract. Retain only the chart environment.",
    "A02": "Controlled error already present. Wording and collector source leakage.",
    "A03": "Formatter and missing literal turn this into a known contract.",
    "A05": "Overlaps the retained collector and its pricing workflow.",
    "A06": "Coverage rules duplicate the retained window workflow.",
    "B01": "Same collector context and metadata dependencies.",
    "B02": "Same collector context. Keep conflict evidence in regression tests.",
    "B03": "Same collector context and ownership boundaries.",
    "B04": "An unreachable comparison and explanatory comment give a local answer.",
}
ENVIRONMENTS = {
    "A01": "reporting-cli",
    "A02": "search-index",
    "A03": "terminal",
    "A04": "node-chart",
    "A05": "sqlite-helpdesk",
    "A06": "site-builder",
    "B01": "sensor-export",
    "B02": "feed-reader",
    "B03": "theme-server",
    "B04": "test-runner",
    "B05": "installer",
    "B06": "sqlite-capture",
}
# Required production modules beyond the edit target. Exclude test harness files.
TRACE_MODULES = {
    "B01": ["sensor_frames.py"],
    "B02": ["bulletin_pages.py"],
    "B03": ["site_map.py"],
    "B04": ["collection_index.py", "case_engine.py"],
}


def selection() -> list[dict[str, str]]:
    return [
        dict(
            slot=k,
            previous=ORIGINAL[k].family,
            selected=TASKS[k].family,
            reason=reason,
            source="authored substitute for unavailable private material"
            if k in {"A02", "A03", "B01", "B02"}
            else "seeded repository defect"
            if k == "A04"
            else "independently authored",
        )
        for k, reason in EXCLUSIONS.items()
    ]


def _bars(rows, root, child=None, *, split=False, unknown=0):
    def bar(parts):
        return [sum(r[2] for r in parts), parts]

    return dict(rows=rows, split=split), [bar(root), bar(child or []), unknown]


# The old presentation repair had an adjacent implementation to copy.
# Exercise the exported grouping arithmetic instead of a simulated DOM.
_ADD = "bucket.get(key).value += value;"
TASKS["A04"] = Task(
    "chart-aggregation",
    "The chart reports different response totals when switching the effort breakdown. "
    "Preserve model labels, group totals and the separate unresolved count.",
    "eval/assets/usage-chart.js",
    "segments_probe",
    (_ADD, "bucket.get(key).value = value;"),
    (_ADD, "bucket.get(key).value += split ? 1 : value;"),
    ("const effort = split ? row.effort : null;", "const effort = null;"),
    [
        _bars([["root", "m", "high", 3], ["root", "m", "low", 2]], [["m", None, 5]]),
        _bars([["child", "a", "high", 2]], [], [["a", "high", 2]], split=True),
    ],
    [
        _bars(
            [["child", "x", "low", 2], ["child", "x", "low", 4]],
            [],
            [["x", "low", 6]],
            split=True,
        ),
        _bars(
            [["root", "a", "low", 5], ["root", "a", "high", 2]],
            [["a", "high", 2], ["a", "low", 5]],
            split=True,
        ),
        _bars(
            [
                ["child", "a", "high", 1],
                ["child", "b", "low", 3],
                ["root", "b", "high", 2],
            ],
            [["b", None, 2]],
            [["a", None, 1], ["b", None, 3]],
        ),
        _bars([["root", "s", "high", 4], ["root", "s", "medium", 3]], [["s", None, 7]]),
        _bars(
            [["child", "a", "high", 2], ["child", "b", "high", 3]],
            [],
            [["a", "high", 2], ["b", "high", 3]],
            split=True,
        ),
    ],
    origin="seeded",
)
CHALLENGES["A04"] = Challenge(
    (_ADD, "const segment = bucket.get(key); segment.value = segment.value + value;"),
    ("unknownTotal += value", "unknownTotal = value"),
    (".filter(s => s.value > 0)", ".filter(s => s.value >= 0)"),
    {
        "unclassified": _bars(
            [["unknown", "m", "low", 2], ["unknown", "x", "high", 7]], [], unknown=9
        ),
        "zero-bar": _bars([["child", "m", "high", 0]], []),
    },
)

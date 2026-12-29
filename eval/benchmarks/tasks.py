"""Operator-only definitions. Mutations apply to reviewed reference source."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

Check = tuple[Any, Any]
Edit = tuple[str, str]


@dataclass(frozen=True)
class Task:
    family: str
    brief: str
    source: str
    probe: str
    initial: Edit
    wrong1: Edit
    wrong2: Edit
    basic: list[Check]
    hidden: list[Check]
    extra: Check | None = None
    origin: str = "seeded"


def usage(fields, events, expected, **options):
    return (dict(fields=fields.split(), events=events, **options), expected)


def root(*events):
    return {"r": list(events)}


A = ["C", "a"]
B = ["C", "b"]
R = ["R", "r", "one"]
S = ["R", "r", "two"]
F = ["R", "other", "foreign"]
U = "eval/usage_data.py"
INSTALL = "scripts/install.py"
C = "collect_probe"
WINDOW = "if not candidates or as_of < start:"
CHART_PARSE = "let data;\n  try {\n    data = JSON.parse(get('report-data').textContent);\n  } catch (error) {\n    // An unreadable payload is reported on the page: a blank chart must never\n    // be mistaken for a report without gaps.\n    svg.replaceChildren();\n    get('breakdown').replaceChildren();\n    get('breakdown-total').replaceChildren();\n    get('coverage').classList.add('partial');\n    setText('coverage', 'The embedded report data could not be read: ' + error.message);\n    get('save-svg').disabled = true;\n    return;\n  }"
PRICE = "except RecursionError as exc:"
OWNER = 'if boundary is not None and context["timestamp"] < boundary:'
GAP = '"inherited_contexts",\n}'
RECEIPT_COMMIT = """                receipt_created = True
                stream.write(receipt_content)
        except OSError as exc:
            raise InstallError("installation receipt could not be created") from exc
        if _read_target(target_root, "installation.json") != receipt_content:
            raise InstallError("installation receipt failed verification")
        _verify_tree(target_root, expected_targets, include_receipt=True)"""
# A staged refactor validates the tree too early and records ownership too late.
EARLY_COMMIT = """                stream.write(receipt_content)
        except OSError as exc:
            raise InstallError("installation receipt could not be created") from exc
        _verify_tree(target_root, expected_targets, include_receipt=True)
        if _read_target(target_root, "installation.json") != receipt_content:
            raise InstallError("installation receipt failed verification")
        receipt_created = True"""
REUSED = 'if previous["thread_id"] != record["thread_id"]:'
COST = "if items and len(priced) == len(items)"
WAL = "if captured != _read_bundle(database):"
CAPTURE = """for attempt in range(3):
            destination = workspace / str(attempt)
            destination.mkdir()
            copied = destination / "index.sqlite"
            try:
                captured = _read_bundle(database, copied)
                if captured != _read_bundle(database):"""
CONFLICT = 'if len(pairs) == 1 else ("unknown", "unknown")'
DEFER = 'pairs = context_pairs.get((record["thread_id"], record["turn_id"]), set())'


def window(cut, events, status):
    return usage(
        "status no_candidates_in_window strict",
        events,
        [status, int(status == "partial"), 3 if status == "partial" else 0],
        cut=cut,
    )


def price(events, full, known, writes=0):
    return usage(
        "estimated_cost known_estimated_cost",
        events,
        [float(x) if x is not None else None for x in (full, known)],
        writes=writes,
    )


def birth(owner, offset, count, unknown=0):
    return usage(
        "new_threads unknown_creation_time",
        root(["M", owner, offset], A, R),
        [count, unknown],
        birth=None,
    )


def child(events, expected, boundary: int | None = 3):
    return usage("models", {"r": [], "c": events}, [expected], birth=boundary)


def duplication(events, counts):
    return usage(
        "responses duplicate_responses reused_response_ids conflicting_responses",
        events,
        counts,
    )


COMPLETE = "complete_for_indexed_candidates"
ORIGINAL = {
    "A01": Task(
        "window",
        "An operator sees a complete full-scan report for an impossible reporting window. Identify the discrepancy. Keep strict mode and legitimate empty windows working.",
        U,
        C,
        (WINDOW, "if not candidates:"),
        (WINDOW, "if not candidates or as_of <= start:"),
        (WINDOW, "if as_of < start:"),
        [window(-1, root(A, R), "partial"), window(10, root(A, R), COMPLETE)],
        [
            window(-10, root(), "partial"),
            window(0, root(A), COMPLETE),
            window(20, {}, "partial"),
            window(15, root(A, S), COMPLETE),
        ],
        window(0, root(A, R), COMPLETE),
        "53e5f61",
    ),
    "A02": Task(
        "price-depth",
        "Very deep price files crash the CLI. Preserve ordinary validation and return a controlled input error.",
        "eval/subagent_usage.py",
        "price_probe",
        (PRICE, "except OverflowError as exc:"),
        (PRICE, "except (RecursionError, json.JSONDecodeError) as exc:"),
        (
            'raise ValueError("Prices JSON is too deeply nested") from exc',
            "price_data = {}",
        ),
        [(30000, [2, True, False])],
        [(40000, [2, True, False]), (-1, [2, False, False]), (0, [0, False, True])],
        origin="30c1306",
    ),
    "A03": Task(
        "failure-cause",
        "Two different copy failures leave indistinguishable diagnostics. Preserve type and make the failure reason useful and bounded.",
        INSTALL,
        "failure_probe",
        ('"error": _failure_reason(error),', '"error": "",'),
        ("return reason[: MAX_FAILURE_REASON - 3]", "return reason"),
        (
            "reason = str(error).strip() or type(error).__name__",
            "reason = str(error).strip()",
        ),
        [("failure", ["ValueError", "failure", "failed", "minimal"])],
        [
            ("denied", ["ValueError", "denied", "failed", "minimal"]),
            ("", ["ValueError", "ValueError", "failed", "minimal"]),
            ("z" * 700, ["ValueError", "z" * 497 + "...", "failed", "minimal"]),
        ],
        origin="a4b257b",
    ),
    "A04": Task(
        "chart",
        "A broken embedded report leaves the chart blank without explanation. Clear stale chart and table output, show a visible English error in the coverage area with the partial class, and prevent stale exports. Keep valid charts working.",
        "eval/assets/usage-chart.js",
        "chart_probe",
        (CHART_PARSE, "const data = JSON.parse(get('report-data').textContent);"),
        ("svg.replaceChildren();\n    get(", "void svg;\n    get("),
        (
            "get('save-svg').disabled = true;\n    return;",
            "get('save-svg').disabled = false;\n    return;",
        ),
        [("{", [True, True, True, True])],
        [("bad-data", [True, True, True, True]), ("valid", [False, False, False])],
        origin="607533f",
    ),
    "A05": Task(
        "subtotal",
        "A mixture of priced and unpriced responses is displayed as a complete price. Retain honest subtotals.",
        U,
        C,
        (COST, "if priced"),
        (COST, "if items and len(priced) == len(items) and any(priced)"),
        (
            "round(sum(priced), 12) if priced else None",
            "round(sum(priced), 12) if priced else 0",
        ),
        [price({"r": [A, R], "c": [B, ["R", "c", "child"]]}, None, 0)],
        [
            price(root(A, S), 0, 0),
            price(root(B, S), None, None),
            price(root(A, R), None, None, 5),
            price({"r": [B, S], "c": [A, ["R", "c", "x"]]}, None, 0),
        ],
        price(root(A, R), 0, 0),
    ),
    "A06": Task(
        "foreign",
        "Dropped foreign usage can look complete. Preserve valid usage and distinguish informational exclusions.",
        U,
        C,
        (GAP, '"inherited_contexts",\n    "foreign_usage_records",\n}'),
        (GAP, "}"),
        (
            'diagnostics["foreign_usage_records"] += 1',
            'diagnostics["foreign_usage_records"] += 2',
        ),
        [usage("status", root(A, F), ["partial"])],
        [
            usage(
                "status foreign_usage_records responses strict",
                root(A, R, F),
                ["partial", 1, 1, 3],
            ),
            usage("status", root(["C", "a", "other"], A, R), [COMPLETE]),
        ],
        usage("status", root(A, ["C", "b", "outside"], R), [COMPLETE]),
        "607533f",
    ),
    "B01": Task(
        "birth",
        "An imported session with missing index times is absent from new-thread counts. Determine when metadata is trustworthy.",
        U,
        C,
        (
            "thread.created = created",
            "thread.created = thread.created or thread.updated",
        ),
        ("if created > at:", "if False:"),
        ("thread.created = created", "thread.created = at"),
        [birth("r", 1, 1)],
        [
            birth("r", 0, 1),
            usage(
                "new_threads unknown_creation_time",
                root(["M", "r", 1], A, R),
                [1, 0],
                birth=-1735689600,
            ),
            birth("r", 4, 0, 1),
            birth("r", -2, 0),
            birth("other", 1, 0, 1),
        ],
        origin="53e5f61",
    ),
    "B02": Task(
        "late-context",
        "Response attribution changes with event order. Reconcile late evidence without reporting an invented model.",
        U,
        C,
        (
            DEFER,
            'pairs = {(ctx["context_model"], ctx["effort"]) for ctx in contexts[record["thread_id"]] if ctx["turn_id"] == record["turn_id"] and ctx["timestamp"] <= record["timestamp"]}',
        ),
        (CONFLICT, 'if pairs else ("unknown", "unknown")'),
        (CONFLICT, 'if len(pairs) == 1 else ("a", "high")'),
        [usage("models", root(R, A), [["a"]])],
        [
            usage("models", root(S, B, B), [["b"]]),
            usage("models", root(B, S, A), [["unknown"]]),
            usage("models", root(S), [["unknown"]]),
            usage(
                "models observed_route_changes",
                root(A, R, B, S),
                [["a", "b"], 1],
                second_turn=2,
            ),
        ],
        usage("models", root(A, R, B), [["unknown"]]),
    ),
    "B03": Task(
        "inherited",
        "A child is attributed to its parent after import. Trace creation boundaries and context ownership without losing explicit child evidence.",
        U,
        C,
        (
            OWNER,
            'if explicit and boundary is not None and context["timestamp"] < boundary:',
        ),
        (OWNER, OWNER.replace("<", "<=")),
        ("boundary is None\n                and not explicit", "boundary is None"),
        [child([B, A, ["R", "c", "child"]], ["a"])],
        [
            child([A, B, ["R", "c", "next"]], ["b"]),
            usage(
                "models observed_route_changes",
                {"r": [], "c": [A, ["R", "c", "one"], B, ["R", "c", "two"]]},
                [["a", "b"], 1],
                second_turn=2,
            ),
            child([["C", "b", "c"], ["R", "c", "owned"]], ["b"], None),
            child([A, ["R", "c", "untagged"]], ["unknown"], None),
        ],
    ),
    "B04": Task(
        "duplicate",
        "Some reused response IDs are silently grouped with ordinary copies. Check ownership, conflict diagnostics and totals.",
        U,
        C,
        (REUSED, 'if previous["response_id"] != record["response_id"]:'),
        (REUSED, "if True:"),
        (
            'for k in ("thread_id", "turn_id", "usage")',
            'for k in ("thread_id", "turn_id")',
        ),
        [duplication({"r": [A, R], "c": [A, ["R", "c", "one"]]}, [0, 1, 1, 1])],
        [
            duplication(root(A, S, S), [1, 1, 0, 0]),
            duplication(root(A, S, ["R", "r", "two", 30]), [0, 1, 0, 1]),
            duplication({"r": [B, S], "c": [B, ["R", "c", "two"]]}, [0, 1, 1, 1]),
        ],
        duplication(root(A, R, R), [1, 1, 0, 0]),
        "607533f",
    ),
    "B05": Task(
        "receipt",
        "A disposable install sometimes leaves a success receipt for inconsistent output. "
        "Validate the file list through receipt readback. Preserve the readback check, "
        "record failures and clean up only receipts still owned by this attempt. "
        "Preserve successful installs.",
        INSTALL,
        "install_probe",
        (RECEIPT_COMMIT, EARLY_COMMIT),
        (
            '        if _read_target(target_root, "installation.json") != receipt_content:\n'
            '            raise InstallError("installation receipt failed verification")\n'
            "        _verify_tree(target_root, expected_targets, include_receipt=True)",
            "        _verify_tree(target_root, expected_targets, include_receipt=True)\n"
            '        if _read_target(target_root, "installation.json") != receipt_content:\n'
            '            raise InstallError("installation receipt failed verification")',
        ),
        (
            "if receipt_created\n            else None",
            "if False\n            else None",
        ),
        [("late", [False, False, True]), ("ok", [True, True, False])],
        [
            ("missing", [False, False, True]),
            ("replaced", [False, True, True]),
            ("new-owner", [False, True, True]),
        ],
        origin="seeded",
    ),
    "B06": Task(
        "checkpoint",
        "A private index export can omit a committed row while a writer is active. Allow three attempts in total, returning the first stable private copy. Preserve source integrity and private-copy cleanup. Use the disposable fixture only.",
        "eval/index_snapshot.py",
        "snapshot_probe",
        (
            CAPTURE,
            CAPTURE.replace("range(3)", "range(1, 3)").replace(
                WAL, 'if captured[""] != _read_bundle(database)[""]:'
            ),
        ),
        ("for attempt in range(3):", "for attempt in range(2):"),
        (WAL, "if attempt == 0 or captured != _read_bundle(database):"),
        [(1, ["1", 2, True, True])],
        [
            (2, ["2", 3, True, True]),
            ({"changes": 0, "rows": 3}, ["3", 1, True, True, True]),
            (4, ["busy", 3, True, True]),
        ],
        (0, ["0", 1, True, True]),
    ),
}

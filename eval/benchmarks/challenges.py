"""Private behavioral challenges, separate from the original calibration edits."""

from dataclasses import dataclass

from .tasks import A, B, R, S, F, COMPLETE, CONFLICT, OWNER, WINDOW
from .tasks import Check, Edit, birth, duplication, root, usage


@dataclass(frozen=True)
class Challenge:
    alternative: Edit
    regression: Edit
    boundary: Edit
    checks: dict[str, Check]


RATES = dict(input=2, cached_input=1, output=3)
CHALLENGES = {
    "A01": Challenge(
        (WINDOW, "if start > as_of or not candidates:"),
        (
            "if rid in conflicts or not start",
            "if rid in conflicts or as_of < end or not start",
        ),
        ("if at > as_of:", "if at >= as_of:"),
        {
            "partial-day": usage(
                "status responses total_tokens models",
                root(A, R, S),
                [COMPLETE, 2, 24, ["a", "a"]],
                cut=60,
            ),
            "at-cutoff": usage("responses total_tokens", root(A, R, S), [1, 12], cut=3),
        },
    ),
    "A02": Challenge(
        (
            "except RecursionError as exc:",
            "except (RecursionError, OverflowError) as exc:",
        ),
        ("prices = validate_prices(price_data)", "prices = {}"),
        ("stream.write(rendered)", 'stream.write("")'),
        {
            "invalid-price": ({"a": dict(RATES, output=-1)}, [2, False, False]),
            "valid-price": ({"a": RATES}, [0, False, True]),
        },
    ),
    "A03": Challenge(
        ('"error": _failure_reason(error),', '"error": _failure_reason(error=error),'),
        ('"status": "failed",', '"status": "unknown",'),
        (
            "if len(reason) > MAX_FAILURE_REASON:",
            "if len(reason) >= MAX_FAILURE_REASON:",
        ),
        {
            "record-status": (
                "  disk full ",
                ["ValueError", "disk full", "failed", "minimal"],
            ),
            "exact-limit": ("x" * 500, ["ValueError", "x" * 500, "failed", "minimal"]),
        },
    ),
    "A04": Challenge(
        (
            "data = JSON.parse(get('report-data').textContent);",
            "const payload = get('report-data');\n    data = JSON.parse(payload.textContent);",
        ),
        (
            "get('breakdown-total').replaceChildren();\n    get('coverage')",
            "get('coverage')",
        ),
        (
            "setText('coverage', 'The embedded report data could not be read: ' + error.message);",
            "setText('coverage', '');",
        ),
        {
            "stale-table": ("[", [True, True, True, True]),
            "empty-payload": ("", [True, True, True, True]),
        },
    ),
    "A05": Challenge(
        (
            "if items and len(priced) == len(items)",
            "if items and None not in estimates",
        ),
        (
            "round(sum(priced), 12) if priced else None",
            "(round(sum(priced), 12) if len(items)==len(priced) else 0.0) if priced else None",
        ),
        ('"priced_responses": len(priced)', '"priced_responses": len(items)'),
        {
            # 6 uncached input, 4 cached input and 2 output at three distinct rates.
            "mixed-positive": usage(
                "estimated_cost known_estimated_cost priced_responses responses",
                {"r": [A, R], "c": [B, ["R", "c", "other"]]},
                [None, 0.000022, 1, 2],
                rate=RATES,
            ),
            "all-positive": usage(
                "estimated_cost known_estimated_cost total_tokens",
                root(A, R, S),
                [0.000044, 0.000044, 24],
                rate=RATES,
            ),
        },
    ),
    "A06": Challenge(
        (
            "k: v for k, v in snapshot.diagnostics.items() if v and k not in INFORMATIONAL",
            "k: v for k, v in snapshot.diagnostics.items() if k not in INFORMATIONAL and v",
        ),
        (
            'diagnostics["foreign_usage_records"] += 1',
            'diagnostics["foreign_usage_records"] = 1',
        ),
        ('"duplicate_responses",\n', ""),
        {
            "foreign-count": usage(
                "status foreign_usage_records total_tokens",
                root(A, F, R, F),
                ["partial", 2, 12],
            ),
            "duplicate-info": usage(
                "status responses duplicate_responses", root(A, R, R), [COMPLETE, 1, 1]
            ),
        },
    ),
    "B01": Challenge(
        ("thread.created = created", "thread.created = created.astimezone(at.tzinfo)"),
        (
            'if thread.created is None and payload.get("timestamp"):',
            'if payload.get("timestamp"):',
        ),
        ("if created > at:", "if created >= at:"),
        {
            "preserve-index": usage(
                "new_threads responses total_tokens",
                root(["M", "r", -1], A, R),
                [1, 1, 12],
            ),
            "equal-birth": birth("r", 2, 1),
        },
    ),
    "B02": Challenge(
        (
            "next(iter(pairs)) " + CONFLICT,
            'tuple(pairs)[0] if len(pairs) == 1 else ("unknown", "unknown")',
        ),
        (
            CONFLICT,
            'if len({pair[0] for pair in pairs}) == 1 else ("unknown", "unknown")',
        ),
        (
            "effort=effort,\n            role=role,",
            'effort="high",\n            role=role,',
        ),
        {
            "effort-conflict": usage(
                "models efforts unknown_context",
                root(A, R, ["C", "a", "r", "medium"]),
                [["unknown"], ["unknown"], 1],
            ),
            "effort-switch": usage(
                "efforts observed_route_changes total_tokens",
                root(["C", "a", "r", "medium"], R, A, S),
                [["medium", "high"], 1, 24],
                second_turn=2,
            ),
        },
    ),
    "B03": Challenge(
        (OWNER, 'if boundary is not None and boundary > context["timestamp"]:'),
        ("if owner is not None and owner != thread.id:", "if False:"),
        (
            'diagnostics["unverified_context_ownership"] += 1',
            'diagnostics["unverified_context_ownership"] += 0',
        ),
        {
            "foreign-owner": usage(
                "models inherited_contexts total_tokens",
                {"r": [], "c": [["C", "b", "r"], A, ["R", "c", "valid"]]},
                [["a"], 1, 12],
            ),
            "unknown-owner": usage(
                "models unverified_context_ownership",
                {"r": [], "c": [B, ["R", "c", "unknown"]]},
                [["unknown"], 1],
                birth=None,
            ),
        },
    ),
    "B04": Challenge(
        (
            'if previous["thread_id"] != record["thread_id"]:',
            'if record["thread_id"] != previous["thread_id"]:',
        ),
        (
            'for k in ("thread_id", "turn_id", "usage")',
            'for k in ("thread_id","usage")',
        ),
        (
            'diagnostics["duplicate_responses"] += 1',
            'diagnostics["duplicate_responses"] = 1',
        ),
        {
            "different-turns": usage(
                "responses duplicate_responses conflicting_responses",
                root(A, R, A, R),
                [0, 1, 1],
                second_turn=2,
            ),
            "triplicate": duplication(root(A, R, R, R, S), [2, 2, 0, 0]),
        },
    ),
    "B05": Challenge(
        (
            "_verify_tree(target_root, expected_targets, include_receipt=True)",
            "_verify_tree(target_root, expected_targets, include_receipt=receipt_created)",
        ),
        (
            'if _read_target(target_root, "installation.json") != receipt_content:',
            'if not _read_target(target_root, "installation.json"):',
        ),
        (
            '"schema_version": 1,\n            "mode": plan.mode,',
            '"schema_version": 2,\n            "mode": plan.mode,',
        ),
        {
            "receipt-integrity": ("bad-read", [False, False, True]),
            "receipt-version": ("inspect", [True, True, False, 1]),
        },
    ),
    "B06": Challenge(
        (
            "if captured != _read_bundle(database):",
            "if _read_bundle(database) != captured:",
        ),
        ("for attempt in range(3):", "for attempt in range(4):"),
        ("yield copied", "yield database"),
        {
            "last-retry": (3, ["busy", 3, True, True]),
            "private-copy": ({"changes": 1, "rows": 2}, ["3", 2, True, True, True]),
        },
    ),
    "D01": Challenge(
        ("/ 1000", "/ 1_000.0"),
        ("ms / 1000", "abs(ms) / 1000"),
        ("ms / 1000", "round(ms / 1000, 2)"),
        {"negative": (-750, -0.75), "precision": (1, 0.001), "zero": (0, 0.0)},
    ),
    "D02": Challenge(
        ("continue", "pass"),
        ("return result", "return sorted(result)"),
        ("result.append(int(line))", "result.append(int(line) or 1)"),
        {
            "order": (["3", "1", "3"], [3, 1, 3]),
            "zero": (["", "0"], [0]),
            "empty": ([], []),
        },
    ),
    "D03": Challenge(
        ("value > 0", "0 < value"),
        ("str(value)", "str(abs(value))"),
        ("value > 0", "value > 1"),
        {
            "one": (1, dict(id="1", active=True)),
            "negative": (-10, dict(id="-10", active=False)),
        },
    ),
    "D04": Challenge(
        ("any(amount is None for amount in ledger)", "None in ledger"),
        ("return sum(ledger)", "return sum(set(ledger))"),
        ("return sum(ledger)", "return sum(ledger) if ledger else None"),
        {"empty": ([], 0), "repeat": ([3, 3], 6), "missing-first": ([None, 1], None)},
    ),
}

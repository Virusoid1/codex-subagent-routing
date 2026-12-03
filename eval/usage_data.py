"""Read Codex's local index and rollout metadata without modifying the sources.

The on-disk format is an internal host format. Unsupported records are reported,
not silently converted into measured requests, model identities, or zero usage.
"""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from index_snapshot import index_snapshot

TOKEN_FIELDS = (
    "input_tokens",
    "cached_input_tokens",
    "cache_write_input_tokens",
    "output_tokens",
    "reasoning_output_tokens",
    "total_tokens",
)
ROOT_SOURCES = {"cli", "vscode", "exec", "appServer", "app_server"}
# Informational counters describe expected shapes of the host log. Every other
# non-zero counter is a coverage gap: it means a record was dropped, could not
# be attributed, or could not be scanned at all.
INFORMATIONAL = {
    # A repeated copy of one record carries no new usage.
    "duplicate_responses",
    # Cumulative legacy notifications are never summed into request counts.
    "legacy_token_events",
    # Inherited parent history is excluded from attribution by design.
    "inherited_contexts",
}


def parse_time(value: str) -> datetime:
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Timestamps must include a UTC offset")
    return result


def epoch(value: Any, divisor: int = 1) -> datetime | None:
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(float(value) / divisor, timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError) as exc:
        raise ValueError("Invalid timestamp in the thread index") from exc


@dataclass
class Thread:
    id: str
    path: Path
    created: datetime | None
    updated: datetime | None
    parents: set[str] = field(default_factory=set)
    root_evidence: bool = False
    child_evidence: bool = False


@dataclass
class Snapshot:
    threads: dict[str, Thread]
    records: list[dict[str, Any]]
    contexts: dict[str, list[dict[str, Any]]]
    diagnostics: Counter[str]
    sources: list[dict[str, Any]]
    start: datetime
    end: datetime
    as_of: datetime
    scan_all: bool
    indexed_threads: int
    selected_threads: set[str]
    root_thread: str | None


def source_evidence(thread: Thread, source: Any) -> None:
    if isinstance(source, str):
        if source.startswith("{"):
            try:
                source = json.loads(source)
            except (json.JSONDecodeError, RecursionError):
                return
        else:
            thread.root_evidence |= source in ROOT_SOURCES
            return
    if isinstance(source, dict) and isinstance(source.get("subagent"), dict):
        thread.child_evidence = True
        spawn = source["subagent"].get("thread_spawn")
        if isinstance(spawn, dict) and isinstance(spawn.get("parent_thread_id"), str):
            thread.parents.add(spawn["parent_thread_id"])


def find_database(home: Path) -> Path:
    candidates = [p for p in home.glob("state_*.sqlite") if p.stem[6:].isdigit()]
    if not candidates:
        raise ValueError("No state_<version>.sqlite thread index found in Codex home")
    return max(candidates, key=lambda p: int(p.stem[6:]))


def read_index(home: Path) -> dict[str, Thread]:
    database = find_database(home)
    with (
        index_snapshot(database, home) as copied,
        closing(
            sqlite3.connect(copied.as_uri() + "?mode=ro", uri=True, timeout=5)
        ) as db,
    ):
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        if [row[0] for row in db.execute("PRAGMA quick_check")] != ["ok"]:
            raise ValueError("Captured thread index failed SQLite integrity checks")
        tables = {
            r[0]
            for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        if "threads" not in tables:
            raise ValueError("Unsupported index: missing threads table")
        columns = {r[1] for r in db.execute("PRAGMA table_info(threads)")}
        if not {"id", "rollout_path"} <= columns:
            raise ValueError(
                "Unsupported threads schema: id and rollout_path are required"
            )
        selected = [
            c
            for c in (
                "id",
                "rollout_path",
                "source",
                "created_at",
                "updated_at",
                "created_at_ms",
                "updated_at_ms",
            )
            if c in columns
        ]
        threads = {}
        for row in db.execute("SELECT " + ",".join(selected) + " FROM threads"):
            data = dict(row)
            if not isinstance(data["id"], str) or not isinstance(
                data["rollout_path"], str
            ):
                raise ValueError("Invalid thread ID or rollout path in index")

            def timestamp(name: str) -> datetime | None:
                # A zero hint is an absent timestamp, not the Unix epoch:
                # reading it as 1970 would misfile the thread as ancient
                # instead of leaving its age unknown.
                milliseconds = data.get(name + "_ms")
                if milliseconds:
                    return epoch(milliseconds, 1000)
                seconds = data.get(name)
                return epoch(seconds) if seconds else None

            path = Path(data["rollout_path"])
            if not path.is_absolute():
                path = home / path
            thread = Thread(
                data["id"], path, timestamp("created_at"), timestamp("updated_at")
            )
            source_evidence(thread, data.get("source"))
            threads[thread.id] = thread
        if "thread_spawn_edges" in tables:
            edge_columns = {
                r[1] for r in db.execute("PRAGMA table_info(thread_spawn_edges)")
            }
            if not {"parent_thread_id", "child_thread_id"} <= edge_columns:
                raise ValueError("Unsupported thread_spawn_edges schema")
            for parent, child in db.execute(
                "SELECT parent_thread_id,child_thread_id FROM thread_spawn_edges"
            ):
                if child in threads and isinstance(parent, str) and parent:
                    threads[child].parents.add(parent)
                    threads[child].child_evidence = True
    return threads


def lineage(
    thread_id: str, threads: dict[str, Thread]
) -> tuple[str, str | None, int | None]:
    """Unknown ancestry never becomes an invented root or a guessed depth."""
    first = threads.get(thread_id)
    if first is None:
        return "unknown", None, None
    role = (
        "child"
        if first.parents or first.child_evidence
        else ("root" if first.root_evidence else "unknown")
    )
    current, depth, visited = thread_id, 0, set()
    while current in threads:
        if current in visited:
            return "unknown", None, None
        visited.add(current)
        node = threads[current]
        if len(node.parents) > 1:
            return "unknown", None, None
        if not node.parents:
            if node.root_evidence and not node.child_evidence:
                return role, current, depth
            return role, None, None
        current = next(iter(node.parents))
        depth += 1
    return role, None, None


def descendants(root: str, threads: dict[str, Thread]) -> set[str]:
    selected = {root}
    while True:
        expanded = selected | {t.id for t in threads.values() if t.parents & selected}
        if expanded == selected:
            return selected
        selected = expanded


def valid_usage(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    if any(type(value.get(k)) is not int or value[k] < 0 for k in TOKEN_FIELDS):
        return False
    return (
        value["input_tokens"] + value["output_tokens"] == value["total_tokens"]
        and value["cached_input_tokens"] <= value["input_tokens"]
        and value["reasoning_output_tokens"] <= value["output_tokens"]
    )


def collect(
    home: Path,
    start: datetime,
    end: datetime,
    *,
    as_of: datetime | None = None,
    scan_all: bool = False,
    root_thread: str | None = None,
) -> Snapshot:
    home = home.resolve()
    as_of = as_of or datetime.now(timezone.utc)
    if any(t.tzinfo is None for t in (start, end, as_of)) or end <= start:
        raise ValueError("Use timezone-aware timestamps and an end after the start")
    threads = read_index(home)
    if root_thread is not None and root_thread not in threads:
        raise ValueError("Root thread is not present in the local index")
    # Parse candidates before applying a subtree filter, since session metadata can
    # restore an edge omitted from the database's graph projection.
    candidates = [
        t
        for t in threads.values()
        if scan_all
        or (
            (t.created is None or (t.created < end and t.created <= as_of))
            and (t.updated is None or t.updated >= start)
        )
    ]
    diagnostics: Counter[str] = Counter()
    if not candidates or as_of < start:
        # No candidate or no eligible event time can cover the requested window.
        diagnostics["no_candidates_in_window"] += 1
    raw: dict[str, dict[str, Any]] = {}
    conflicts: set[str] = set()
    raw_contexts: dict[str, list[dict[str, Any]]] = defaultdict(list)
    contexts: dict[str, list[dict[str, Any]]] = defaultdict(list)
    context_pairs: dict[tuple[str, str], set[tuple[str, str]]] = defaultdict(set)
    compactions: set[str] = set()
    legacy_threads: set[str] = set()
    usage_threads: set[str] = set()
    sources = []
    for thread in candidates:
        try:
            stream = thread.path.open("rb")
        except FileNotFoundError:
            diagnostics["missing_logs"] += 1
            continue
        except OSError:
            diagnostics["unreadable_logs"] += 1
            continue
        digest = hashlib.sha256()
        with stream:
            limit = stream.seek(0, 2)
            stream.seek(0)
            remaining = limit
            while remaining:
                line = stream.readline(remaining)
                if not line:
                    diagnostics["truncated_logs"] += 1
                    break
                remaining -= len(line)
                digest.update(line)
                if not line.endswith(b"\n"):
                    diagnostics["partial_lines"] += 1
                    continue
                try:
                    event = json.loads(line)
                except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
                    diagnostics["malformed_lines"] += 1
                    continue
                if not isinstance(event, dict) or not isinstance(
                    event.get("payload"), dict
                ):
                    diagnostics["invalid_events"] += 1
                    continue
                kind, payload = event.get("type"), event["payload"]
                # Ignore message and tool bodies; only metadata types enter reports.
                if kind not in {
                    "session_meta",
                    "turn_context",
                    "token_usage_record",
                    "compacted",
                    "event_msg",
                }:
                    continue
                if kind == "event_msg" and payload.get("type") != "token_count":
                    continue
                try:
                    at = parse_time(event["timestamp"])
                except (KeyError, TypeError, ValueError, AttributeError):
                    diagnostics["invalid_timestamps"] += 1
                    continue
                if at > as_of:
                    continue
                if kind == "session_meta":
                    if payload.get("id") != thread.id:
                        diagnostics["session_id_mismatch"] += 1
                        continue
                    source_evidence(thread, payload.get("source"))
                    parent = payload.get("parent_thread_id")
                    if isinstance(parent, str) and parent:
                        thread.parents.add(parent)
                        thread.child_evidence = True
                    if thread.created is None and payload.get("timestamp"):
                        try:
                            created = parse_time(payload["timestamp"])
                            if created > at:
                                raise ValueError(
                                    "Creation time follows session metadata"
                                )
                            thread.created = created
                        except (TypeError, ValueError, AttributeError):
                            diagnostics["invalid_timestamps"] += 1
                elif kind == "turn_context":
                    turn, model, effort = (
                        payload.get(k) for k in ("turn_id", "model", "effort")
                    )
                    if not all(isinstance(v, str) and v for v in (turn, model, effort)):
                        diagnostics["invalid_contexts"] += 1
                        continue
                    owner = payload.get("thread_id")
                    if owner is not None and (not isinstance(owner, str) or not owner):
                        diagnostics["invalid_contexts"] += 1
                        continue
                    if owner is not None and owner != thread.id:
                        diagnostics["inherited_contexts"] += 1
                        continue
                    raw_contexts[thread.id].append(
                        {
                            "timestamp": at,
                            "context_model": model,
                            "effort": effort,
                            "turn_id": turn,
                            "explicit_owner": owner == thread.id,
                        }
                    )
                elif kind == "compacted":
                    rid = payload.get("compaction_response_id")
                    if isinstance(rid, str) and rid:
                        compactions.add(rid)
                elif kind == "event_msg":
                    if start <= at < end:
                        diagnostics["legacy_token_events"] += 1
                        if isinstance(payload.get("info"), dict):
                            legacy_threads.add(thread.id)
                elif kind == "token_usage_record":
                    if payload.get("thread_id") != thread.id:
                        diagnostics["foreign_usage_records"] += 1
                        continue
                    if start <= at < end:
                        usage_threads.add(thread.id)
                    rid, turn = payload.get("response_id"), payload.get("turn_id")
                    if not isinstance(rid, str) or not rid:
                        diagnostics["missing_response_ids"] += 1
                        continue
                    if not valid_usage(payload.get("usage")):
                        diagnostics["invalid_usage"] += 1
                        conflicts.add(rid)
                        continue
                    usage = {k: payload["usage"][k] for k in TOKEN_FIELDS}
                    record = {
                        "thread_id": thread.id,
                        "turn_id": turn if isinstance(turn, str) else None,
                        "response_id": rid,
                        "timestamp": at,
                        "usage": usage,
                    }
                    previous = raw.get(rid)
                    if previous is not None:
                        diagnostics["duplicate_responses"] += 1
                        if previous["thread_id"] != record["thread_id"]:
                            # One response id claimed by two threads is a reused
                            # identifier, not a repeated copy of one record.
                            diagnostics["reused_response_ids"] += 1
                        if any(
                            previous[k] != record[k]
                            for k in ("thread_id", "turn_id", "usage")
                        ):
                            conflicts.add(rid)
                        elif at < previous["timestamp"]:
                            raw[rid] = record
                    else:
                        raw[rid] = record
        sources.append(
            {
                "thread_id": thread.id,
                "bytes_captured": limit - remaining,
                "sha256": digest.hexdigest(),
            }
        )
    # Unknown creation times make birth counts incomplete even if a context
    # explicitly identifies its owner. Keep diagnostics global to candidates.
    if as_of >= start:
        diagnostics["unknown_creation_time"] = sum(
            thread.created is None for thread in candidates
        )
    # Resolve ownership after session metadata, including metadata arriving late.
    # Parent context records can share turn IDs with a fork's own records.
    for thread_id, observed in raw_contexts.items():
        thread = threads[thread_id]
        boundary = thread.created
        for context in observed:
            explicit = context.pop("explicit_owner")
            if boundary is not None and context["timestamp"] < boundary:
                diagnostics["inherited_contexts"] += 1
                continue
            if (
                boundary is None
                and not explicit
                and not (
                    thread.root_evidence
                    and not thread.parents
                    and not thread.child_evidence
                )
            ):
                diagnostics["unverified_context_ownership"] += 1
                continue
            contexts[thread_id].append(context)
            context_pairs[(thread_id, context["turn_id"])].add(
                (context["context_model"], context["effort"])
            )
    diagnostics["conflicting_responses"] = len(conflicts)
    selected = descendants(root_thread, threads) if root_thread else set(threads)
    records = []
    for rid, record in raw.items():
        if rid in conflicts or not start <= record["timestamp"] < end:
            continue
        pairs = context_pairs.get((record["thread_id"], record["turn_id"]), set())
        model, effort = next(iter(pairs)) if len(pairs) == 1 else ("unknown", "unknown")
        if model == "unknown":
            diagnostics["unknown_context"] += 1
        role, root, depth = lineage(record["thread_id"], threads)
        if role == "unknown" or root is None:
            diagnostics["unresolved_ancestry"] += 1
        if record["thread_id"] not in selected:
            continue
        record.update(
            context_model=model,
            effort=effort,
            role=role,
            root_thread_id=root,
            depth=depth,
            compaction=rid in compactions,
        )
        records.append(record)
    diagnostics["usage_records_unavailable"] = len(legacy_threads - usage_threads)
    return Snapshot(
        threads,
        records,
        dict(contexts),
        diagnostics,
        sources,
        start,
        end,
        as_of,
        scan_all,
        len(threads),
        selected,
        root_thread,
    )


def validate_prices(prices: Any) -> dict[str, dict[str, float]]:
    if not isinstance(prices, dict):
        raise ValueError("Prices must be an object keyed by model ID")
    for model, rates in prices.items():
        if (
            not isinstance(model, str)
            or not isinstance(rates, dict)
            or set(rates) != {"input", "cached_input", "output"}
        ):
            raise ValueError(
                "Each price requires input, cached_input, output rates per million tokens"
            )
        if any(
            type(v) not in (int, float) or not math.isfinite(v) or v < 0
            for v in rates.values()
        ):
            raise ValueError("Prices must be finite, nonnegative numbers")
    return prices


def cost(record: dict[str, Any], prices: dict[str, dict[str, float]]) -> float | None:
    rates, usage = prices.get(record["context_model"]), record["usage"]
    if rates is None or usage["cache_write_input_tokens"]:
        return None
    return (
        (usage["input_tokens"] - usage["cached_input_tokens"]) * rates["input"]
        + usage["cached_input_tokens"] * rates["cached_input"]
        + usage["output_tokens"] * rates["output"]
    ) / 1_000_000


def make_report(
    snapshot: Snapshot,
    *,
    scope: str = "child",
    models: list[str] | None = None,
    prices: dict[str, dict[str, float]] | None = None,
    details: bool = False,
) -> dict[str, Any]:
    if scope not in {"child", "root", "all"}:
        raise ValueError("Scope must be child, root, or all")
    prices = validate_prices({} if prices is None else prices)

    def matches(role: str, model: str) -> bool:
        return (scope == "all" or scope == role) and (not models or model in models)

    records = [r for r in snapshot.records if matches(r["role"], r["context_model"])]
    births, changes = [], []
    for thread_id in snapshot.selected_threads:
        thread = snapshot.threads[thread_id]
        role, _, _ = lineage(thread_id, snapshot.threads)
        observed = snapshot.contexts.get(thread_id, [])
        pairs_by_turn: dict[str, set[tuple[str, str]]] = defaultdict(set)
        for context in observed:
            pairs_by_turn[context["turn_id"]].add(
                (context["context_model"], context["effort"])
            )
        timeline = sorted(
            [
                {**context, "context_model": "unknown", "effort": "unknown"}
                if len(pairs_by_turn[context["turn_id"]]) != 1
                else context
                for context in observed
            ],
            key=lambda c: c["timestamp"],
        )
        first_model = timeline[0]["context_model"] if timeline else "unknown"
        first_effort = timeline[0]["effort"] if timeline else "unknown"
        if (
            thread.created
            and snapshot.start <= thread.created < snapshot.end
            and thread.created <= snapshot.as_of
            and matches(role, first_model)
        ):
            births.append(
                {
                    "timestamp": thread.created,
                    "thread_id": thread_id,
                    "context_model": first_model,
                    "effort": first_effort,
                    "role": role,
                }
            )
        previous = None
        for context in timeline:
            pair = (context["context_model"], context["effort"])
            if (
                previous is not None
                and "unknown" not in previous
                and "unknown" not in pair
                and pair != previous
                and snapshot.start <= context["timestamp"] < snapshot.end
                and matches(role, pair[0])
            ):
                changes.append({**context, "thread_id": thread_id, "role": role})
            previous = pair

    def summarize(
        items: list[dict[str, Any]],
        new: list[dict[str, Any]],
        switched: list[dict[str, Any]],
    ) -> dict[str, Any]:
        usage = {k: sum(r["usage"][k] for r in items) for k in TOKEN_FIELDS}
        estimates = [cost(r, prices) for r in items]
        priced = [v for v in estimates if v is not None]
        return {
            "responses": len(items),
            "active_threads": len({r["thread_id"] for r in items}),
            "new_threads": len(new),
            "observed_route_changes": len(switched),
            "compaction_responses": sum(r["compaction"] for r in items),
            **usage,
            "tokens_excluding_cached_input": usage["total_tokens"]
            - usage["cached_input_tokens"],
            "priced_responses": len(priced),
            "known_estimated_cost": round(sum(priced), 12) if priced else None,
            "estimated_cost": round(sum(priced), 12)
            if items and len(priced) == len(items)
            else None,
        }

    def groups(dimensions: tuple[str, ...]) -> list[dict[str, Any]]:
        buckets: dict[tuple[str, ...], list[list[dict[str, Any]]]] = {}
        for index, collection in enumerate((records, births, changes)):
            for item in collection:
                values = {
                    **item,
                    "day": item["timestamp"]
                    .astimezone(snapshot.start.tzinfo)
                    .date()
                    .isoformat(),
                }
                key = tuple(values[k] for k in dimensions)
                buckets.setdefault(key, [[], [], []])[index].append(item)
        return [
            {**dict(zip(dimensions, key)), **summarize(*buckets[key])}
            for key in sorted(buckets)
        ]

    problems = {
        k: v for k, v in snapshot.diagnostics.items() if v and k not in INFORMATIONAL
    }
    diagnostics = dict(sorted((k, v) for k, v in snapshot.diagnostics.items() if v))
    report: dict[str, Any] = {
        "schema_version": 1,
        "window": {
            "start_inclusive": snapshot.start.isoformat(),
            "end_exclusive": snapshot.end.isoformat(),
            "as_of": snapshot.as_of.isoformat(),
        },
        "filters": {
            "scope": scope,
            "models": models or [],
            "root_thread": snapshot.root_thread,
        },
        "coverage": {
            "status": "partial" if problems else "complete_for_indexed_candidates",
            # The named gaps behind a partial status, so a reader can tell an
            # excluded record from a record that was never counted.
            "gaps": sorted(problems),
            "indexed_threads": snapshot.indexed_threads,
            "logs_read": len(snapshot.sources),
            "scan_all": snapshot.scan_all,
            "source": "local_index_and_rollout_usage_records",
            "model_evidence": "turn_context; served backend identity is unverified",
            "http_attempts_and_unrecorded_retries": "unknown",
            "acceptance_quality": "unknown",
            "warnings_scope": "all scanned candidates, before output filters",
        },
        "totals": summarize(records, births, changes),
        "by_role": groups(("role",)),
        "by_model": groups(("role", "context_model", "effort")),
        "by_day": groups(("day", "role", "context_model", "effort")),
        "diagnostics": diagnostics,
        "cost_basis": {
            "type": "user_supplied_estimate" if prices else "unknown",
            "rates_per_million": prices,
            "cache_write_pricing": "unsupported; affected responses remain unpriced",
        },
    }
    if details:
        report["responses"] = [
            {
                **{k: v for k, v in r.items() if k not in {"timestamp", "usage"}},
                "timestamp": r["timestamp"].isoformat(),
                **r["usage"],
                "tokens_excluding_cached_input": r["usage"]["total_tokens"]
                - r["usage"]["cached_input_tokens"],
                "estimated_cost": cost(r, prices),
            }
            for r in sorted(records, key=lambda r: (r["timestamp"], r["response_id"]))
        ]
        report["by_thread"] = groups(("thread_id", "role", "context_model", "effort"))
        report["source_fingerprints"] = [
            s for s in snapshot.sources if s["thread_id"] in snapshot.selected_threads
        ]
    return report

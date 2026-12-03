"""Synthetic local records only; never read the developer's Codex home."""

import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import subagent_usage
import usage_data
from usage_data import collect, make_report, parse_time, read_index, validate_prices
from subagent_usage import main, parse_zone, render


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def deeply_nested_json():
    depth = sys.getrecursionlimit() * 20
    return '{"ignored":' * depth + "0" + "}" * depth


JSON_RECURSION_INPUT = '{"__json_recursion_test__": true}'


def inject_json_recursion_error(monkeypatch, module):
    real_json = module.json
    target_bytes = JSON_RECURSION_INPUT.encode("utf-8")
    injected_inputs = []

    def loads(value, *args, **kwargs):
        if value == JSON_RECURSION_INPUT or (
            isinstance(value, bytes) and value.rstrip(b"\r\n") == target_bytes
        ):
            injected_inputs.append(value)
            raise RecursionError("injected JSON recursion failure")
        return real_json.loads(value, *args, **kwargs)

    monkeypatch.setattr(
        module,
        "json",
        SimpleNamespace(
            loads=loads,
            dumps=real_json.dumps,
            JSONDecodeError=real_json.JSONDecodeError,
        ),
    )
    return injected_inputs


START = instant("2026-09-29T00:00:00+08:00")
END = instant("2026-09-30T00:00:00+08:00")


def event(kind, payload, at="2026-09-29T02:00:00Z"):
    return {"timestamp": at, "type": kind, "payload": payload}


def context(thread="child", turn="turn", model="gpt-6-luna", effort="max", **kw):
    return event(
        "turn_context", {"turn_id": turn, "model": model, "effort": effort}, **kw
    )


def response(thread="child", turn="turn", rid="response", tokens=100, **kw):
    return event(
        "token_usage_record",
        {
            "thread_id": thread,
            "turn_id": turn,
            "response_id": rid,
            "usage": {
                "input_tokens": tokens,
                "cached_input_tokens": 60,
                "cache_write_input_tokens": 0,
                "output_tokens": 10,
                "reasoning_output_tokens": 4,
                "total_tokens": tokens + 10,
            },
        },
        **kw,
    )


@pytest.fixture
def home(tmp_path):
    folder = tmp_path / "codex"
    folder.mkdir()
    db = sqlite3.connect(folder / "state_5.sqlite")
    db.executescript("""
        CREATE TABLE threads (id TEXT PRIMARY KEY, rollout_path TEXT, source TEXT,
          created_at INTEGER, updated_at INTEGER, created_at_ms INTEGER,
          updated_at_ms INTEGER, model TEXT);
        CREATE TABLE thread_spawn_edges (parent_thread_id TEXT, child_thread_id TEXT, status TEXT);
    """)
    for name, parent in [("root", None), ("child", "root"), ("nested", "child")]:
        path = folder / (name + ".jsonl")
        source = (
            "vscode"
            if parent is None
            else json.dumps(
                {"subagent": {"thread_spawn": {"parent_thread_id": parent}}}
            )
        )
        created = int(START.timestamp()) + 1
        db.execute(
            "INSERT INTO threads VALUES (?,?,?,?,?,?,?,?)",
            (
                name,
                str(path),
                source,
                created,
                int(END.timestamp()) - 1,
                created * 1000,
                int(END.timestamp() * 1000) - 1,
                "wrong-current-model",
            ),
        )
        if parent:
            db.execute(
                "INSERT INTO thread_spawn_edges VALUES (?,?,?)",
                (parent, name, "completed"),
            )
        events = [context(thread=name), response(thread=name, rid=name)]
        path.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    db.commit()
    db.close()
    return folder


def write(home, name, events):
    (home / (name + ".jsonl")).write_text(
        "".join(json.dumps(e) + "\n" for e in events), encoding="utf-8"
    )


def run(home, **kwargs):
    return collect(home, START, END, as_of=END, **kwargs)


def test_nested_agents_and_readonly(home):
    before = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in home.iterdir()
    }
    result = make_report(run(home), details=True)
    assert result["totals"]["responses"] == 2
    assert result["totals"]["active_threads"] == 2
    assert result["totals"]["new_threads"] == 2
    assert result["totals"]["tokens_excluding_cached_input"] == 100
    assert {r["depth"] for r in result["responses"]} == {1, 2}
    assert {r["root_thread_id"] for r in result["responses"]} == {"root"}
    assert before == {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in home.iterdir()
    }


def test_late_context_and_model_changes(home):
    write(
        home,
        "child",
        [
            response(rid="a"),
            context(),
            context(
                turn="next", model="gpt-6-sol", effort="high", at="2026-09-29T03:00:00Z"
            ),
            response(turn="next", rid="b", at="2026-09-29T03:00:01Z"),
        ],
    )
    report = make_report(run(home), details=True)
    assert {r["context_model"] for r in report["responses"]} == {
        "gpt-6-luna",
        "gpt-6-sol",
    }
    assert report["totals"]["observed_route_changes"] == 1
    assert "wrong-current-model" not in json.dumps(report)


@pytest.mark.parametrize("inherited_turn", ["parent-turn", "own-turn"])
def test_inherited_context_does_not_set_birth_or_route(home, inherited_turn):
    created = instant("2026-09-29T02:00:00Z")
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=?,created_at_ms=? WHERE id='child'",
            (int(created.timestamp()), int(created.timestamp() * 1000)),
        )
    write(
        home,
        "child",
        [
            context(
                turn=inherited_turn,
                model="gpt-6-sol",
                effort="high",
                at="2026-09-29T01:00:00Z",
            ),
            response(turn="own-turn", at="2026-09-29T03:00:00Z"),
            context(turn="own-turn", at="2026-09-29T03:00:01Z"),
        ],
    )
    report = make_report(run(home), details=True)
    rows = [r for r in report["by_thread"] if r["thread_id"] == "child"]
    assert len(rows) == 1
    assert rows[0]["context_model"] == "gpt-6-luna"
    assert rows[0]["new_threads"] == 1
    assert rows[0]["observed_route_changes"] == 0
    assert rows[0]["responses"] == 1
    assert report["coverage"]["status"] == "complete_for_indexed_candidates"


@pytest.mark.parametrize("has_metadata", [False, True])
def test_child_context_needs_a_creation_boundary(home, has_metadata):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=NULL,created_at_ms=NULL WHERE id='child'"
        )
    events = [
        context(at="2026-09-29T03:00:00Z"),
        response(at="2026-09-29T03:00:00Z"),
    ]
    if has_metadata:
        events.insert(
            0, context(model="gpt-6-sol", effort="high", at="2026-09-29T01:00:00Z")
        )
        events.append(
            event(
                "session_meta",
                {
                    "id": "child",
                    "timestamp": "2026-09-29T02:00:00Z",
                    "parent_thread_id": "root",
                },
                at="2026-09-29T04:00:00Z",
            )
        )
    write(home, "child", events)
    report = make_report(run(home), details=True)
    own = next(r for r in report["responses"] if r["thread_id"] == "child")
    assert own["context_model"] == ("gpt-6-luna" if has_metadata else "unknown")
    assert report["coverage"]["status"] == (
        "complete_for_indexed_candidates" if has_metadata else "partial"
    )


@pytest.mark.parametrize("missing", [None, 0])
def test_matching_metadata_recovers_creation_for_births(home, missing):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=?,created_at_ms=? WHERE id='child'",
            (missing, missing),
        )
    write(
        home,
        "child",
        [
            event("session_meta", {"id": "child", "timestamp": "2026-09-29T01:00:00Z"}),
            context(),
            response(),
        ],
    )
    report = make_report(run(home), details=True)
    assert report["totals"]["new_threads"] == 2
    assert (
        next(row for row in report["by_thread"] if row["thread_id"] == "child")[
            "new_threads"
        ]
        == 1
    )
    assert report["coverage"]["status"] == "complete_for_indexed_candidates"


@pytest.mark.parametrize(
    "metadata",
    [
        None,
        {"id": "other", "timestamp": "2026-09-29T01:00:00Z"},
        {"id": "child", "timestamp": "2026-09-30T01:00:00Z"},
    ],
)
def test_unknown_creation_never_claims_complete_births(home, metadata):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=NULL,created_at_ms=NULL WHERE id='child'"
        )
    owned = context()
    owned["payload"]["thread_id"] = "child"
    events = [owned, response()]
    if metadata is not None:
        events.insert(0, event("session_meta", metadata))
    write(home, "child", events)
    report = make_report(run(home))
    assert report["totals"]["new_threads"] == 1
    assert report["coverage"]["status"] == "partial"
    assert "unknown_creation_time" in report["coverage"]["gaps"]


def test_subtree_preserves_global_attribution_diagnostics(home):
    write(home, "root", [response(thread="root", rid="root")])
    full = make_report(run(home), scope="all")
    selected = make_report(run(home, root_thread="child"), scope="all")
    assert full["coverage"]["logs_read"] == selected["coverage"]["logs_read"] == 3
    assert selected["diagnostics"] == full["diagnostics"]
    assert selected["coverage"]["status"] == "partial"
    assert selected["totals"]["responses"] == 2
    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--timezone",
                "+08:00",
                "--as-of",
                END.isoformat(),
                "--root-thread",
                "child",
                "--strict",
            ]
        )
        == 3
    )


def test_subtree_preserves_unrelated_ancestry_diagnostics(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute("DELETE FROM thread_spawn_edges WHERE child_thread_id='nested'")
        db.execute("UPDATE threads SET source=NULL WHERE id='nested'")
    full = make_report(run(home), scope="all")
    selected = make_report(run(home, root_thread="child"), scope="all")
    assert selected["totals"]["responses"] == 1
    assert selected["diagnostics"] == full["diagnostics"]
    assert selected["diagnostics"]["unresolved_ancestry"] == 1
    assert selected["coverage"]["status"] == "partial"


@pytest.mark.parametrize("owner", ["child", "root", 123])
def test_explicit_context_owner_without_creation_time(home, owner):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=NULL,created_at_ms=NULL WHERE id='child'"
        )
    own_context = context()
    own_context["payload"]["thread_id"] = owner
    write(home, "child", [own_context, response()])
    report = make_report(run(home), details=True)
    own = next(r for r in report["responses"] if r["thread_id"] == "child")
    assert own["context_model"] == ("gpt-6-luna" if owner == "child" else "unknown")
    if owner == 123:
        assert report["diagnostics"]["invalid_contexts"] == 1


def source_hashes(home):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in home.iterdir()}


def test_closed_wal_index_does_not_create_source_sidecars(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db:
        db.execute("PRAGMA journal_mode=WAL")
    before = source_hashes(home)
    assert not (home / "state_5.sqlite-wal").exists()
    assert set(read_index(home)) == {"root", "child", "nested"}
    assert source_hashes(home) == before


def test_live_wal_commits_are_read_without_source_writes(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA wal_autocheckpoint=0")
        updated = int(END.timestamp()) + 3600
        db.execute(
            "UPDATE threads SET updated_at=?,updated_at_ms=? WHERE id='child'",
            (updated, updated * 1000),
        )
        db.commit()
        assert (home / "state_5.sqlite-wal").stat().st_size > 32
        before = source_hashes(home)
        child_updated = read_index(home)["child"].updated
        assert child_updated is not None
        assert child_updated.timestamp() == updated
        assert source_hashes(home) == before


def test_deduplicate_and_compaction(home):
    r = response()
    write(
        home,
        "child",
        [context(), r, r, event("compacted", {"compaction_response_id": "response"})],
    )
    report = make_report(run(home))
    assert report["totals"]["responses"] == 2
    assert report["totals"]["compaction_responses"] == 1
    assert report["diagnostics"]["duplicate_responses"] == 1


def test_conflicting_duplicate_is_excluded(home):
    write(home, "child", [context(), response(), response(tokens=200)])
    report = make_report(run(home))
    assert report["totals"]["responses"] == 1
    assert report["diagnostics"]["conflicting_responses"] == 1
    assert report["coverage"]["status"] == "partial"


def test_date_window_uses_event_time(home):
    write(
        home,
        "child",
        [
            context(),
            response(rid="old", at="2026-09-28T15:59:59Z"),
            response(rid="start", at="2026-09-28T16:00:00Z"),
            response(rid="end", at="2026-09-29T16:00:00Z"),
        ],
    )
    report = make_report(run(home), details=True)
    assert {r["response_id"] for r in report["responses"]} == {"start", "nested"}


def test_unknown_context_does_not_use_latest_settings(home):
    write(home, "child", [response()])
    report = make_report(run(home), details=True)
    assert (
        next(r for r in report["responses"] if r["thread_id"] == "child")[
            "context_model"
        ]
        == "unknown"
    )
    assert report["diagnostics"]["unknown_context"] == 1


def test_missing_log_and_partial_tail_are_visible(home):
    (home / "nested.jsonl").unlink()
    with (home / "child.jsonl").open("ab") as stream:
        stream.write(b'{"timestamp":')
    report = make_report(run(home))
    assert report["diagnostics"]["missing_logs"] == 1
    assert report["diagnostics"]["partial_lines"] == 1
    assert report["coverage"]["status"] == "partial"


def test_json_recursion_error_in_rollout_keeps_records_and_strict_exit(
    home, monkeypatch
):
    injected_inputs = inject_json_recursion_error(monkeypatch, usage_data)
    write(home, "child", [context(), response(rid="before")])
    with (home / "child.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(JSON_RECURSION_INPUT + "\n")
        stream.write(json.dumps(response(rid="after")) + "\n")

    report = make_report(run(home), details=True)
    assert report["totals"]["responses"] == 3
    child_response_ids = {
        row["response_id"]
        for row in report["responses"]
        if row["thread_id"] == "child"
    }
    assert child_response_ids == {
        "before",
        "after",
    }
    assert injected_inputs
    assert report["diagnostics"]["malformed_lines"] == 1
    assert report["coverage"]["status"] == "partial"
    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--timezone",
                "+08:00",
                "--as-of",
                END.isoformat(),
                "--strict",
            ]
        )
        == 3
    )


def test_real_deep_rollout_json_preserves_adjacent_valid_records(home, capsys):
    write(home, "child", [context(), response(rid="before")])
    with (home / "child.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(deeply_nested_json() + "\n")
        stream.write(json.dumps(response(rid="after")) + "\n")

    report = make_report(run(home), details=True)
    child_responses = {
        row["response_id"] for row in report["responses"] if row["thread_id"] == "child"
    }
    assert child_responses == {"before", "after"}
    assert (
        report["diagnostics"].get("malformed_lines", 0)
        + report["diagnostics"].get("invalid_events", 0)
        == 1
    )
    assert report["coverage"]["status"] == "partial"
    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--timezone",
                "+08:00",
                "--as-of",
                END.isoformat(),
                "--strict",
            ]
        )
        == 3
    )
    assert "Traceback" not in capsys.readouterr().err


def test_json_recursion_error_in_index_source_preserves_unknown_ancestry(
    home, monkeypatch
):
    injected_inputs = inject_json_recursion_error(monkeypatch, usage_data)
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET source=? WHERE id='root'",
            (JSON_RECURSION_INPUT,),
        )

    report = make_report(run(home), scope="all", details=True)
    root = next(row for row in report["responses"] if row["thread_id"] == "root")
    assert root["role"] == "unknown"
    assert root["root_thread_id"] is None
    assert report["diagnostics"]["unresolved_ancestry"] >= 1
    assert injected_inputs


def test_json_recursion_error_in_session_source_preserves_unknown_ancestry(
    home, monkeypatch
):
    injected_inputs = inject_json_recursion_error(monkeypatch, usage_data)
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute("DELETE FROM thread_spawn_edges WHERE child_thread_id='child'")
        db.execute("UPDATE threads SET source=NULL WHERE id='child'")
    write(
        home,
        "child",
        [
            event("session_meta", {"id": "child", "source": JSON_RECURSION_INPUT}),
            context(),
            response(),
        ],
    )

    report = make_report(run(home), scope="all", details=True)
    child = next(row for row in report["responses"] if row["thread_id"] == "child")
    assert child["role"] == "unknown"
    assert child["root_thread_id"] is None
    assert report["diagnostics"]["unresolved_ancestry"] >= 1
    assert injected_inputs


def test_root_and_model_filters(home):
    assert make_report(run(home), scope="root")["totals"]["responses"] == 1
    assert make_report(run(home, root_thread="child"))["totals"]["responses"] == 2
    assert make_report(run(home), models=["gpt-6-sol"])["totals"]["responses"] == 0
    filtered = make_report(run(home, root_thread="child"), details=True)
    assert {s["thread_id"] for s in filtered["source_fingerprints"]} == {
        "child",
        "nested",
    }


def test_optional_prices_never_turn_missing_prices_into_zero(home):
    assert make_report(run(home))["totals"]["estimated_cost"] is None
    report = make_report(
        run(home), prices={"gpt-6-luna": {"input": 1, "cached_input": 0.1, "output": 2}}
    )
    assert report["totals"]["estimated_cost"] == pytest.approx(0.000132)
    assert report["totals"]["priced_responses"] == 2


def test_cli_exports_and_does_not_overwrite(home, tmp_path, capsys):
    target = tmp_path / "report.json"
    args = [
        "--codex-home",
        str(home),
        "--date",
        "2026-09-29",
        "--timezone",
        "+08:00",
        "--as-of",
        END.isoformat(),
        "--format",
        "json",
        "--output",
        str(target),
    ]
    assert main(args) == 0
    assert json.loads(target.read_text())["totals"]["responses"] == 2
    assert main(args) == 2
    assert "already exists" in capsys.readouterr().err
    args[-1] = str(home / "export.json")
    assert main(args) == 2
    assert not (home / "export.json").exists()


def test_cli_creates_nested_report_output_parent(home, tmp_path):
    target = tmp_path / "reports" / "usage" / "2026-10" / "run-id" / "usage.json"
    assert not target.parent.exists()

    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--timezone",
                "+08:00",
                "--as-of",
                END.isoformat(),
                "--format",
                "json",
                "--output",
                str(target),
            ]
        )
        == 0
    )

    assert json.loads(target.read_text())["totals"]["responses"] == 2


def test_strict_mode_and_invalid_cli(home, capsys):
    (home / "child.jsonl").unlink()
    assert main(["--codex-home", str(home), "--date", "2026-09-29", "--strict"]) == 3
    assert (
        main(["--codex-home", str(home), "--start", "bad", "--end", "2026-09-30"]) == 2
    )


def test_unsupported_schema_fails_explicitly(tmp_path):
    sqlite3.connect(tmp_path / "state_5.sqlite").close()
    with pytest.raises(ValueError, match="threads"):
        run(tmp_path)


def test_context_conflict_remains_unknown_without_fake_switch(home):
    write(
        home,
        "child",
        [context(), context(model="gpt-6-sol", effort="high"), response()],
    )
    report = make_report(run(home), details=True)
    assert (
        next(r for r in report["responses"] if r["thread_id"] == "child")[
            "context_model"
        ]
        == "unknown"
    )
    assert report["totals"]["observed_route_changes"] == 0


@pytest.mark.parametrize("parents", [[("nested", "root")], [("other", "child")]])
def test_cycles_and_conflicting_ancestors_are_not_roots(home, parents):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.executemany(
            "INSERT INTO thread_spawn_edges VALUES (?,?, 'completed')", parents
        )
    report = make_report(run(home), scope="all", details=True)
    assert report["diagnostics"]["unresolved_ancestry"] >= 1
    assert any(r["role"] == "unknown" for r in report["responses"])


def test_missing_parent_and_metadata_fallback(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute("DROP TABLE thread_spawn_edges")
        db.execute("DELETE FROM threads WHERE id='root'")
    report = make_report(run(home), details=True)
    assert report["totals"]["responses"] == 2
    assert all(
        r["role"] == "child" and r["root_thread_id"] is None
        for r in report["responses"]
    )
    assert report["coverage"]["status"] == "partial"


def test_session_metadata_restores_missing_index_edges(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute("DELETE FROM thread_spawn_edges")
        db.execute("UPDATE threads SET source=NULL WHERE id!='root'")
    write(
        home,
        "child",
        [
            event("session_meta", {"id": "child", "parent_thread_id": "root"}),
            context(),
            response(),
        ],
    )
    report = make_report(run(home, root_thread="child"))
    assert report["totals"]["responses"] == 1


def test_reused_thread_is_not_new_and_daily_groups_are_local(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at_ms=?,created_at=? WHERE id='child'",
            (int(START.timestamp() - 86400) * 1000, int(START.timestamp() - 86400)),
        )
    report = make_report(run(home))
    assert report["totals"]["active_threads"] == 2
    assert report["totals"]["new_threads"] == 1
    assert {r["day"] for r in report["by_day"]} == {"2026-09-29"}


def test_scan_all_can_recover_stale_time_index(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute("UPDATE threads SET updated_at_ms=1,updated_at=1 WHERE id='child'")
    assert make_report(run(home))["totals"]["responses"] == 1
    assert make_report(run(home, scan_all=True))["totals"]["responses"] == 2


def test_invalid_usage_and_foreign_inherited_history_are_excluded(home):
    invalid = response(rid="invalid")
    invalid["payload"]["usage"]["input_tokens"] = -1
    missing = response(rid="")
    write(
        home,
        "child",
        [context(), invalid, missing, response(thread="root", rid="root"), response()],
    )
    report = make_report(run(home))
    assert report["totals"]["responses"] == 2
    assert report["diagnostics"]["invalid_usage"] == 1
    assert report["diagnostics"]["missing_response_ids"] == 1
    assert report["diagnostics"]["foreign_usage_records"] == 1


def test_legacy_only_log_is_not_reported_as_measured_zero(home):
    for name in ("root", "child", "nested"):
        write(
            home,
            name,
            [
                event(
                    "event_msg",
                    {
                        "type": "token_count",
                        "info": {"total_token_usage": {"total_tokens": 1234}},
                    },
                )
            ],
        )
    report = make_report(run(home))
    assert report["diagnostics"]["usage_records_unavailable"] == 3
    assert report["coverage"]["status"] == "partial"


def test_malformed_records_and_no_prompt_leakage(home):
    write(
        home,
        "child",
        [
            context(),
            response(),
            event(
                "response_item",
                {"type": "message", "content": "PRIVATE_PROMPT_SENTINEL"},
            ),
            event("token_usage_record", {}, at="invalid"),
            event("session_meta", {"id": "wrong"}),
        ],
    )
    with (home / "child.jsonl").open("ab") as stream:
        stream.write(b"not-json\n[]\n")
    report = make_report(run(home), details=True)
    assert "PRIVATE_PROMPT_SENTINEL" not in json.dumps(report)
    assert "codex" not in json.dumps(report["source_fingerprints"])
    assert report["diagnostics"]["malformed_lines"] == 1
    assert report["diagnostics"]["invalid_events"] == 1
    assert report["diagnostics"]["invalid_timestamps"] == 1
    assert report["diagnostics"]["session_id_mismatch"] == 1


@pytest.mark.parametrize(
    "prices",
    [
        [],
        {"model": {}},
        {"model": {"input": -1, "cached_input": 0, "output": 1}},
        {"model": {"input": float("nan"), "cached_input": 0, "output": 1}},
    ],
)
def test_invalid_prices_are_rejected(prices):
    with pytest.raises(ValueError):
        validate_prices(prices)


def test_cache_write_and_missing_model_prices_remain_unpriced(home):
    value = response()
    value["payload"]["usage"]["cache_write_input_tokens"] = 10
    write(home, "child", [context(), value])
    report = make_report(
        run(home), prices={"gpt-6-luna": {"input": 1, "cached_input": 0, "output": 1}}
    )
    assert report["totals"]["estimated_cost"] is None
    assert report["totals"]["priced_responses"] == 1


def test_csv_is_parseable_and_formula_safe(home):
    import csv
    import io

    write(home, "child", [context(model="=MALICIOUS()"), response()])
    text = render(make_report(run(home)), "csv")
    assert any(
        r["context_model"] == "'=MALICIOUS()" for r in csv.DictReader(io.StringIO(text))
    )


@pytest.mark.parametrize(
    "arguments",
    [
        ["--date", "2026-09-29", "--start", "2026-09-29"],
        ["--start", "2026-09-29"],
        ["--start", "2026-09-30", "--end", "2026-09-29"],
        ["--details"],
        ["--timezone", "+99:00"],
        ["--as-of", "2026-09-29T10:00:00"],
        ["--timezone", "Invalid/Zone"],
        ["--root-thread", "nonexistent"],
    ],
)
def test_cli_rejects_ambiguous_arguments(home, arguments):
    assert main(["--codex-home", str(home), *arguments]) == 2


def test_cli_range_csv_and_price_file(home, tmp_path, capsys):
    price_file = tmp_path / "prices.json"
    price_file.write_text(
        json.dumps({"gpt-6-luna": {"input": 1, "cached_input": 0, "output": 1}})
    )
    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--start",
                "2026-09-29",
                "--end",
                "2026-09-30",
                "--format",
                "csv",
                "--prices",
                str(price_file),
            ]
        )
        == 0
    )
    out = capsys.readouterr()
    assert "Coverage:" in out.err
    assert "gpt-6-luna" in out.out


def test_cli_reports_price_json_recursion_error_as_input_error(
    home, tmp_path, capsys, monkeypatch
):
    injected_inputs = inject_json_recursion_error(monkeypatch, subagent_usage)
    price_file = tmp_path / "prices.json"
    price_file.write_text(JSON_RECURSION_INPUT, encoding="utf-8")

    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--as-of",
                END.isoformat(),
                "--prices",
                str(price_file),
            ]
        )
        == 2
    )
    assert "Prices JSON is too deeply nested" in capsys.readouterr().err
    assert injected_inputs


def test_fixed_timezone_is_dependency_free():
    assert parse_zone("-05:30").utcoffset(None) == timedelta(seconds=-19800)
    assert parse_zone("+08:00").utcoffset(None) == timedelta(seconds=28800)
    with pytest.raises(ValueError):
        parse_time("2026-09-29")


def test_mixed_legacy_and_current_threads_report_gap(home):
    write(
        home,
        "child",
        [
            event(
                "event_msg",
                {
                    "type": "token_count",
                    "info": {"total_token_usage": {"total_tokens": 999}},
                },
            )
        ],
    )
    report = make_report(run(home))
    assert report["totals"]["responses"] == 1
    assert report["diagnostics"]["usage_records_unavailable"] == 1


def test_missing_external_source_is_never_created_as_report(home, tmp_path):
    external_log = tmp_path / "missing.jsonl"
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET rollout_path=? WHERE id='child'", (str(external_log),)
        )
    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--output",
                str(external_log),
            ]
        )
        == 2
    )
    assert not external_log.exists()


def html_payload(text):
    import re

    match = re.search(
        r'<script id="report-data" type="application/json">(.*?)</script>', text, re.S
    )
    assert match
    return json.loads(match.group(1))


def test_role_summary_counts_switched_main_thread_once(home):
    write(
        home,
        "root",
        [
            context(model="gpt-6-astra", effort="ultra"),
            response(thread="root", rid="root-a"),
            context(turn="two", model="gpt-6-sol", effort="high"),
            response(thread="root", turn="two", rid="root-b"),
        ],
    )
    report = make_report(run(home), scope="all")
    root = next(r for r in report["by_role"] if r["role"] == "root")
    assert root["responses"] == 2
    assert root["active_threads"] == 1
    assert root["observed_route_changes"] == 1


def test_html_defaults_to_all_roles_and_supports_display_options(home, tmp_path):
    target = tmp_path / "usage.html"
    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--format",
                "html",
                "--metric",
                "tokens",
                "--show-effort",
                "--output",
                str(target),
            ]
        )
        == 0
    )
    data = html_payload(target.read_text(encoding="utf-8"))
    assert data["filters"]["scope"] == "all"
    assert {r["role"] for r in data["rows"]} == {"root", "child"}
    assert data["settings"] == {"metric": "tokens", "showEffort": True}


def test_html_respects_explicit_scope(home, capsys):
    assert (
        main(
            [
                "--codex-home",
                str(home),
                "--date",
                "2026-09-29",
                "--format",
                "html",
                "--scope",
                "root",
            ]
        )
        == 0
    )
    data = html_payload(capsys.readouterr().out)
    assert data["filters"]["scope"] == "root"
    assert {r["role"] for r in data["rows"]} == {"root"}


def test_html_escapes_embedded_data_and_omits_ids(home):
    attack = '</script><script>alert("test")</script>'
    write(home, "child", [context(model=attack), response()])
    report = make_report(run(home), scope="all", details=True)
    report["responses"].append(
        {"prompt": "PRIVATE_SENTINEL", "thread_id": "PRIVATE_ID"}
    )
    text = render(report, "html")
    assert attack not in text
    assert "PRIVATE_SENTINEL" not in text and "PRIVATE_ID" not in text
    assert attack in {r["context_model"] for r in html_payload(text)["rows"]}
    assert "<script src=" not in text


def test_html_rejects_unsafe_integer_precision(home):
    report = make_report(run(home), scope="all")
    report["by_model"][0]["responses"] = 2**53
    with pytest.raises(ValueError, match="safe integer"):
        render(report, "html")


def cli_args(home, *extra):
    return [
        "--codex-home",
        str(home),
        "--date",
        "2026-09-29",
        "--timezone",
        "+08:00",
        "--as-of",
        END.isoformat(),
        *extra,
    ]


def test_strict_returns_zero_when_coverage_is_complete(home, capsys):
    report = make_report(run(home))
    assert report["coverage"]["status"] == "complete_for_indexed_candidates"
    assert report["coverage"]["gaps"] == []
    assert main(cli_args(home, "--strict")) == 0
    assert "error" not in capsys.readouterr().err


def test_table_and_csv_default_to_child_roles(home, capsys):
    assert main(cli_args(home, "--format", "csv")) == 0
    import csv
    import io

    rows = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert {row["role"] for row in rows} == {"child"}
    assert main(cli_args(home, "--format", "json")) == 0
    assert json.loads(capsys.readouterr().out)["filters"]["scope"] == "child"
    assert main(cli_args(home, "--format", "table")) == 0
    lines = capsys.readouterr().out.splitlines()
    roles = [
        line.split()[0]
        for line in lines
        if line.split() and line.split()[0] in {"root", "child", "unknown"}
    ]
    assert roles == ["child"]
    assert any(line.startswith("Role ") for line in lines)


def test_foreign_usage_records_are_a_coverage_gap(home, capsys):
    write(
        home,
        "child",
        [context(), response(thread="root", rid="foreign"), response()],
    )
    report = make_report(run(home), scope="all")
    assert report["diagnostics"]["foreign_usage_records"] == 1
    assert report["coverage"]["status"] == "partial"
    assert "foreign_usage_records" in report["coverage"]["gaps"]
    # The dropped record is not counted: root, child and nested remain.
    assert report["totals"]["responses"] == 3
    assert main(cli_args(home, "--strict")) == 3


def test_reused_response_id_across_threads_is_distinguished(home):
    write(home, "child", [context(), response(rid="shared")])
    write(home, "root", [context(), response(thread="root", rid="shared")])
    report = make_report(run(home), scope="all")
    assert report["diagnostics"]["duplicate_responses"] == 1
    assert report["diagnostics"]["reused_response_ids"] == 1
    assert report["coverage"]["status"] == "partial"
    assert "reused_response_ids" in report["coverage"]["gaps"]


def test_no_candidates_in_window_is_a_coverage_gap(home, capsys):
    assert (
        main(
            cli_args(
                home,
                "--as-of",
                "2026-09-28T00:00:00+00:00",
                "--strict",
                "--format",
                "json",
            )
        )
        == 3
    )
    report = json.loads(capsys.readouterr().out)
    assert report["totals"]["responses"] == 0
    assert report["coverage"]["status"] == "partial"
    assert report["coverage"]["logs_read"] == 0
    assert report["diagnostics"]["no_candidates_in_window"] == 1
    assert "no_candidates_in_window" in report["coverage"]["gaps"]


def test_cutoff_before_window_is_gap_with_scan_all(home, capsys):
    assert (
        main(
            cli_args(
                home,
                "--as-of",
                "2026-09-28T00:00:00Z",
                "--scan-all",
                "--strict",
                "--format",
                "json",
            )
        )
        == 3
    )
    report = json.loads(capsys.readouterr().out)
    assert report["coverage"]["logs_read"] == 3
    assert report["coverage"]["status"] == "partial"
    assert "no_candidates_in_window" in report["coverage"]["gaps"]


def test_cutoff_at_window_start_allows_complete_zero_usage(home):
    report = make_report(collect(home, START, END, as_of=START, scan_all=True))
    assert report["totals"]["responses"] == 0
    assert report["coverage"]["status"] == "complete_for_indexed_candidates"


def test_unknown_creation_gap_is_global_before_subtree_filter(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=NULL,created_at_ms=NULL WHERE id='root'"
        )
    report = make_report(run(home, root_thread="child"))
    assert "unknown_creation_time" in report["coverage"]["gaps"]


def test_unreadable_log_is_reported_as_a_gap(home):
    (home / "child.jsonl").unlink()
    (home / "child.jsonl").mkdir()
    report = make_report(run(home))
    assert report["diagnostics"]["unreadable_logs"] == 1
    assert report["coverage"]["status"] == "partial"
    assert "unreadable_logs" in report["coverage"]["gaps"]


def test_truncated_log_is_reported_as_a_gap(home, monkeypatch):
    real_open = Path.open

    class Truncated:
        def __init__(self, stream):
            self._stream = stream

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return self._stream.__exit__(*args)

        def seek(self, *args):
            return self._stream.seek(*args)

        def readline(self, size=-1):
            return b""

    def patched(self, *args, **kwargs):
        stream = real_open(self, *args, **kwargs)
        if self.name == "child.jsonl":
            return Truncated(stream)
        return stream

    monkeypatch.setattr(Path, "open", patched)
    report = make_report(run(home))
    assert report["diagnostics"]["truncated_logs"] == 1
    assert report["coverage"]["status"] == "partial"
    assert "truncated_logs" in report["coverage"]["gaps"]


def test_unverified_context_ownership_is_reported_as_a_gap(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=NULL,created_at_ms=NULL WHERE id='child'"
        )
    write(home, "child", [context(), response()])
    report = make_report(run(home))
    assert report["diagnostics"]["unverified_context_ownership"] == 1
    assert report["coverage"]["status"] == "partial"
    assert "unverified_context_ownership" in report["coverage"]["gaps"]


def test_zero_index_hints_are_unknown_not_the_epoch(home):
    with closing(sqlite3.connect(home / "state_5.sqlite")) as db, db:
        db.execute(
            "UPDATE threads SET created_at=0,created_at_ms=0,"
            "updated_at=0,updated_at_ms=0 WHERE id='child'"
        )
    report = make_report(run(home))
    # A zero hint is no timestamp at all: the thread is scanned instead of
    # being filed in 1970 and skipped, and its age stays unknown.
    assert report["totals"]["responses"] == 2
    assert report["diagnostics"]["unverified_context_ownership"] == 1
    assert report["coverage"]["status"] == "partial"


def test_non_utf8_rollout_bytes_are_reported_not_counted(home):
    write(home, "child", [context(), response()])
    with (home / "child.jsonl").open("ab") as stream:
        stream.write(b'{"type":"token_usage_record","payload":{"x":"\xff\xfe"}}\n')
    report = make_report(run(home))
    assert report["diagnostics"]["malformed_lines"] == 1
    assert report["totals"]["responses"] == 2
    assert report["coverage"]["status"] == "partial"


def test_by_day_groups_each_local_day(home):
    write(
        home,
        "child",
        [
            context(at="2026-09-29T02:00:00Z"),
            response(rid="day-one", at="2026-09-29T02:00:00Z"),
            context(turn="two", at="2026-09-30T02:00:00Z"),
            response(turn="two", rid="day-two", at="2026-09-30T02:00:00Z"),
            context(turn="three", at="2026-09-28T16:30:00Z"),
            response(turn="three", rid="local-edge", at="2026-09-28T16:30:00Z"),
        ],
    )
    start = instant("2026-09-29T00:00:00+08:00")
    end = instant("2026-10-01T00:00:00+08:00")
    report = make_report(collect(home, start, end, as_of=end))
    assert {row["day"] for row in report["by_day"]} == {"2026-09-29", "2026-09-30"}
    # Three child records plus the untouched nested thread record.
    assert report["totals"]["responses"] == 4


def test_iana_timezone_selects_the_requested_local_day(home, capsys):
    zone = None
    try:
        zone = parse_zone("Asia/Shanghai")
    except ValueError:
        pytest.skip("IANA timezone data is not installed on this host")
    assert zone is not None
    assert main(
        [
            "--codex-home",
            str(home),
            "--date",
            "2026-09-29",
            "--timezone",
            "Asia/Shanghai",
            "--as-of",
            END.isoformat(),
            "--format",
            "json",
        ]
    ) == 0
    window = json.loads(capsys.readouterr().out)["window"]
    assert window["start_inclusive"] == "2026-09-29T00:00:00+08:00"
    assert window["end_exclusive"] == "2026-09-30T00:00:00+08:00"


def test_unexpected_failure_uses_the_documented_exit_code(home, monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(subagent_usage, "make_report", boom)
    assert main(cli_args(home)) == 2
    assert "unexpected RuntimeError" in capsys.readouterr().err

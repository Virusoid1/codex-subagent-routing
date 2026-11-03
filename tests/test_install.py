"""Installer tests use only temporary destinations and synthetic local data."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urlparse

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "install.py"
MANIFEST = ROOT / "scripts" / "install-manifest.json"

install_spec = importlib.util.spec_from_file_location("routing_install", SCRIPT)
assert install_spec is not None and install_spec.loader is not None
install = importlib.util.module_from_spec(install_spec)
sys.modules[install_spec.name] = install
install_spec.loader.exec_module(install)


MINIMAL_FILES = {
    "SKILL.md",
    "LICENSE",
    "profiles/codex-personal.toml",
    "references/host-contracts.md",
    "references/profiles.md",
    "references/extensions.md",
}

FULL_EXTRA_FILES = {
    "references/codex-capabilities.md",
    "references/benchmark-evidence.md",
    "references/evaluation.md",
    "references/customization.md",
    "references/configuration-guide.md",
    "references/host-support.md",
    "profiles/codex-custom.example.toml",
    "assets/task-outcome.example.json",
    "assets/agents/codex/routing-contract-worker.toml",
    "assets/agents/claude-code/routing-contract-worker.md",
    "scripts/evaluation/subagent_usage.py",
    "scripts/evaluation/index_snapshot.py",
    "scripts/evaluation/usage_data.py",
    "scripts/evaluation/usage_html.py",
    "scripts/evaluation/assets/usage-report.html",
    "scripts/evaluation/assets/usage-chart.js",
}


def run_installer(destination: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--destination", str(destination), *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def plan_token(result: subprocess.CompletedProcess[str]) -> str:
    match = re.search(r"^Plan SHA256: ([0-9a-f]{64})$", result.stdout, re.MULTILINE)
    assert match is not None, result.stdout
    return match.group(1)


def make_junction(link: Path, target: Path) -> bool:
    """Create a Windows directory junction, which needs no symlink privilege."""
    if os.name != "nt":
        return False
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def tracked_file_hashes() -> dict[str, str]:
    """Hash every tracked file in this checkout to detect source mutations."""
    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.skip("git is unavailable")
    hashes: dict[str, str] = {}
    for relative in result.stdout.split("\0"):
        if not relative:
            continue
        path = ROOT / relative
        try:
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as exc:
            pytest.skip(f"tracked file unreadable: {relative} ({exc})")
    return hashes


def make_synthetic_checkout(root: Path) -> Path:
    scripts = root / "scripts"
    scripts.mkdir(parents=True)
    shutil.copyfile(SCRIPT, scripts / "install.py")
    (root / "payload.txt").write_text("minimal payload", encoding="utf-8")
    (root / "optional.txt").write_text("full payload", encoding="utf-8")
    (scripts / "install-manifest.json").write_text(
        json.dumps(
            {
                "version": 1,
                "files": [
                    {"source": "payload.txt", "target": "payload.txt", "mode": "minimal"},
                    {"source": "optional.txt", "target": "optional.txt", "mode": "full"},
                ],
            }
        ),
        encoding="utf-8",
    )
    return scripts / "install.py"


def run_synthetic_installer(
    script: Path, destination: Path, *arguments: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), "--destination", str(destination), *arguments],
        cwd=script.parents[1],
        capture_output=True,
        text=True,
        check=False,
    )


def configure_main_checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    script = make_synthetic_checkout(tmp_path / "main-checkout")
    monkeypatch.setattr(install, "SOURCE_ROOT", script.parents[1])
    monkeypatch.setattr(install, "MANIFEST_PATH", script.with_name("install-manifest.json"))
    return script.parents[1]


def expected_sources(mode: str) -> dict[str, str]:
    entries = install.read_manifest(MANIFEST)
    return {
        entry.target: entry.source
        for entry in entries
        if mode == "full" or entry.mode == "minimal"
    }


def assert_minimal_markdown_closure(package_root: Path) -> None:
    skill_path = package_root / "SKILL.md"
    text = skill_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert lines[0] == "---"
    assert "---" in lines[1:]

    visible_lines: list[str] = []
    fence: str | None = None
    for line in lines:
        match = re.match(r"^\s*(`{3,}|~{3,})", line)
        if match:
            marker = match.group(1)[0]
            if fence is None:
                fence = marker
            elif marker == fence:
                fence = None
            continue
        if fence is None:
            visible_lines.append(line)
    assert fence is None, "unclosed Markdown code fence"

    visible = "\n".join(visible_lines)
    for match in re.finditer(r"!?\[[^\]\n]*\]\(([^)\n]+)\)", visible):
        target = match.group(1).strip().split(maxsplit=1)[0].strip("<>")
        parsed = urlparse(target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        relative = Path(unquote(parsed.path))
        resolved = (package_root / relative).resolve()
        assert resolved.is_relative_to(package_root.resolve()), target
        assert resolved.exists(), f"broken local Markdown link: {target}"


def make_synthetic_codex_home(home: Path) -> None:
    home.mkdir()
    database = home / "state_5.sqlite"
    db = sqlite3.connect(database)
    db.executescript(
        """
        CREATE TABLE threads (
            id TEXT PRIMARY KEY, rollout_path TEXT, source TEXT,
            created_at INTEGER, updated_at INTEGER,
            created_at_ms INTEGER, updated_at_ms INTEGER, model TEXT
        );
        CREATE TABLE thread_spawn_edges (
            parent_thread_id TEXT, child_thread_id TEXT, status TEXT
        );
        """
    )
    start = int(datetime(2026, 9, 29, tzinfo=timezone.utc).timestamp())
    end = int(datetime(2026, 9, 30, tzinfo=timezone.utc).timestamp()) - 1
    root_log = home / "root.jsonl"
    child_log = home / "child.jsonl"
    db.executemany(
        "INSERT INTO threads VALUES (?,?,?,?,?,?,?,?)",
        [
            ("root", str(root_log), "vscode", start, end, start * 1000, end * 1000, None),
            (
                "child",
                str(child_log),
                json.dumps({"subagent": {"thread_spawn": {"parent_thread_id": "root"}}}),
                start,
                end,
                start * 1000,
                end * 1000,
                None,
            ),
        ],
    )
    db.execute(
        "INSERT INTO thread_spawn_edges VALUES (?,?,?)", ("root", "child", "completed")
    )
    db.commit()
    db.close()
    root_log.write_text("", encoding="utf-8")
    events = [
        {
            "timestamp": "2026-09-29T02:00:00Z",
            "type": "turn_context",
            "payload": {"turn_id": "turn-1", "model": "gpt-6-luna", "effort": "max"},
        },
        {
            "timestamp": "2026-09-29T02:00:01Z",
            "type": "token_usage_record",
            "payload": {
                "thread_id": "child",
                "turn_id": "turn-1",
                "response_id": "response-1",
                "usage": {
                    "input_tokens": 100,
                    "cached_input_tokens": 60,
                    "cache_write_input_tokens": 0,
                    "output_tokens": 10,
                    "reasoning_output_tokens": 4,
                    "total_tokens": 110,
                },
            },
        },
    ]
    child_log.write_text(
        "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8"
    )


def write_test_manifest(root: Path, files: list[dict[str, str]]) -> Path:
    scripts = root / "scripts"
    scripts.mkdir(parents=True)
    path = scripts / "install-manifest.json"
    path.write_text(json.dumps({"version": 1, "files": files}), encoding="utf-8")
    return path


def test_default_dry_run_previews_minimal_without_writing(tmp_path: Path) -> None:
    destination = tmp_path / "skill"

    result = run_installer(destination)

    assert result.returncode == 0, result.stderr
    assert "dry run" in result.stdout.lower()
    assert f"Destination: {destination.resolve()}" in result.stdout
    assert plan_token(result)
    assert "--expect-plan" in result.stdout
    assert destination.exists() is False
    assert list(destination.parent.iterdir()) == []


def test_default_apply_installs_exact_minimal_files_and_receipt(tmp_path: Path) -> None:
    destination = tmp_path / "skill"
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr

    result = run_installer(
        destination, "--apply", "--expect-plan", plan_token(preview)
    )

    assert result.returncode == 0, result.stderr
    expected = expected_sources("minimal")
    assert set(expected) == MINIMAL_FILES
    assert {path.relative_to(destination).as_posix() for path in destination.rglob("*") if path.is_file()} == (
        MINIMAL_FILES | {"installation.json"}
    )
    for target, source in expected.items():
        assert (destination / target).read_bytes() == (ROOT / source).read_bytes()

    receipt = json.loads((destination / "installation.json").read_text(encoding="utf-8"))
    assert receipt["mode"] == "minimal"
    assert receipt["manifest_sha256"] == hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
    assert receipt["files"] == {
        target: hashlib.sha256((destination / target).read_bytes()).hexdigest()
        for target in expected
    }
    assert str(ROOT.resolve()) not in json.dumps(receipt)
    assert_minimal_markdown_closure(destination)


@pytest.mark.parametrize("target_state", ["empty", "with-file"])
def test_apply_refuses_existing_destination_and_preserves_it(
    tmp_path: Path, target_state: str
) -> None:
    destination = tmp_path / "skill"
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr
    destination.mkdir()
    marker = destination / "user-file.txt"
    if target_state == "with-file":
        marker.write_text("user data", encoding="utf-8")

    result = run_installer(
        destination, "--apply", "--expect-plan", plan_token(preview)
    )

    assert result.returncode != 0
    assert destination.is_dir()
    assert sorted(p.name for p in destination.iterdir()) == (
        ["user-file.txt"] if target_state == "with-file" else []
    )
    if marker.exists():
        assert marker.read_text(encoding="utf-8") == "user data"


def test_refuses_destination_inside_source_checkout(tmp_path: Path) -> None:
    destination = ROOT / "installer-test-output"

    result = run_installer(
        destination, "--apply", "--expect-plan", "0" * 64
    )

    assert result.returncode != 0
    assert "outside the source checkout" in result.stderr
    assert not destination.exists()


def test_apply_requires_preview_plan_token(tmp_path: Path) -> None:
    destination = tmp_path / "skill"

    result = run_installer(destination, "--apply")

    assert result.returncode != 0
    assert "requires the --expect-plan" in result.stderr
    assert not destination.exists()


@pytest.mark.parametrize("change", ["source", "manifest", "mode", "destination"])
def test_apply_rejects_plan_changed_since_preview(tmp_path: Path, change: str) -> None:
    source_root = tmp_path / "checkout"
    script = make_synthetic_checkout(source_root)
    destination = tmp_path / "installed"
    preview = run_synthetic_installer(script, destination)
    assert preview.returncode == 0, preview.stderr
    token = plan_token(preview)

    apply_destination = destination
    apply_mode = "minimal"
    if change == "source":
        (source_root / "payload.txt").write_text("changed payload", encoding="utf-8")
    elif change == "manifest":
        manifest = script.with_name("install-manifest.json")
        content = json.loads(manifest.read_text(encoding="utf-8"))
        content["files"][0]["target"] = "renamed.txt"
        manifest.write_text(json.dumps(content), encoding="utf-8")
    elif change == "mode":
        apply_mode = "full"
    else:
        apply_destination = tmp_path / "different-install"

    result = run_synthetic_installer(
        script,
        apply_destination,
        "--mode",
        apply_mode,
        "--apply",
        "--expect-plan",
        token,
    )

    assert result.returncode != 0
    assert "plan fingerprint does not match" in result.stderr
    assert not apply_destination.exists()


def test_main_preview_and_apply_round_trip_in_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    configure_main_checkout(tmp_path, monkeypatch)
    destination = tmp_path / "installed"

    assert install.main(["--destination", str(destination)]) == 0
    preview = capsys.readouterr().out
    match = re.search(r"^Plan SHA256: ([0-9a-f]{64})$", preview, re.MULTILINE)
    assert match is not None
    assert "Dry run: minimal mode would install 1 files." in preview
    assert not destination.exists()

    assert install.main(
        [
            "--destination",
            str(destination),
            "--apply",
            "--expect-plan",
            match.group(1),
        ]
    ) == 0
    applied = capsys.readouterr().out
    assert "Applied plan SHA256:" in applied
    assert json.loads((destination / "installation.json").read_text(encoding="utf-8"))[
        "mode"
    ] == "minimal"


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (("--apply",), "requires the --expect-plan"),
        (("--expect-plan", "bad", "--apply"), "64-character SHA256"),
        (("--expect-plan", "0" * 64), "only valid with --apply"),
    ],
)
def test_main_rejects_invalid_plan_confirmation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    arguments: tuple[str, ...],
    message: str,
) -> None:
    configure_main_checkout(tmp_path, monkeypatch)
    destination = tmp_path / "installed"

    assert install.main(["--destination", str(destination), *arguments]) == 2

    assert message in capsys.readouterr().err
    assert not destination.exists()


def test_main_rejects_preview_token_for_a_different_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    configure_main_checkout(tmp_path, monkeypatch)
    destination = tmp_path / "installed"

    assert install.main(
        ["--destination", str(destination), "--apply", "--expect-plan", "0" * 64]
    ) == 2

    assert "plan fingerprint does not match" in capsys.readouterr().err
    assert not destination.exists()


def test_main_rejects_missing_parent_without_creating_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    configure_main_checkout(tmp_path, monkeypatch)
    parent = tmp_path / "not-created"

    assert install.main(["--destination", str(parent / "skill")]) == 2

    assert "parent directory must already exist" in capsys.readouterr().err
    assert not parent.exists()


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"not JSON", "not valid UTF-8 JSON"),
        (b"[]", "unsupported structure"),
        (b'{"version":2,"files":[]}', "version is unsupported"),
        (b'{"version":1,"files":{}}', "files must be a list"),
        (
            b'{"version":1,"files":[{"source":"payload.txt","target":"x.txt"}]}',
            "entry has an unsupported structure",
        ),
    ],
)
def test_main_reports_invalid_manifest_without_destination(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    content: bytes,
    message: str,
) -> None:
    root = configure_main_checkout(tmp_path, monkeypatch)
    (root / "scripts" / "install-manifest.json").write_bytes(content)
    destination = tmp_path / "installed"

    assert install.main(["--destination", str(destination)]) == 2

    assert message in capsys.readouterr().err
    assert not destination.exists()


def test_main_rejects_unsupported_mode_before_creating_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    configure_main_checkout(tmp_path, monkeypatch)
    destination = tmp_path / "installed"

    with pytest.raises(SystemExit) as error:
        install.main(["--destination", str(destination), "--mode", "other"])

    assert error.value.code == 2
    assert "invalid choice" in capsys.readouterr().err
    assert not destination.exists()


@pytest.mark.parametrize(
    "path",
    ["../outside.txt", "/absolute.txt", "C:/drive.txt", "folder\\..\\outside.txt"],
)
def test_manifest_rejects_unsafe_relative_paths(tmp_path: Path, path: str) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    manifest = write_test_manifest(
        source_root,
        [{"source": path, "target": "safe.txt", "mode": "minimal"}],
    )

    with pytest.raises(install.InstallError, match="relative|traversal"):
        install.plan_files(source_root, "minimal", manifest)


@pytest.mark.parametrize(
    "files",
    [
        [
            {"source": "a.txt", "target": "one.txt", "mode": "minimal"},
            {"source": "a.txt", "target": "two.txt", "mode": "minimal"},
        ],
        [
            {"source": "a.txt", "target": "one.txt", "mode": "minimal"},
            {"source": "b.txt", "target": "ONE.TXT", "mode": "minimal"},
        ],
        [
            {"source": "docs/A.txt", "target": "one.txt", "mode": "minimal"},
            {"source": "docs/a.txt", "target": "two.txt", "mode": "minimal"},
        ],
        [
            {"source": "a.txt", "target": "one.txt", "mode": "minimal"},
            {"source": "b.txt", "target": "one.txt/child.txt", "mode": "minimal"},
        ],
    ],
)
def test_manifest_rejects_duplicate_or_case_colliding_paths(
    tmp_path: Path, files: list[dict[str, str]]
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    manifest = write_test_manifest(source_root, files)

    with pytest.raises(install.InstallError, match="duplicate|collision|conflict"):
        install.plan_files(source_root, "minimal", manifest)


def test_manifest_rejects_duplicate_json_keys(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    scripts = source_root / "scripts"
    scripts.mkdir(parents=True)
    manifest = scripts / "manifest.json"
    manifest.write_text(
        '{"version":1,"files":[],"files":[]}', encoding="utf-8"
    )

    with pytest.raises(install.InstallError, match="duplicate JSON key"):
        install.read_manifest(manifest)


@pytest.mark.parametrize("mode", [[], {}, None, 1])
def test_manifest_rejects_non_string_modes(tmp_path: Path, mode: object) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    manifest = write_test_manifest(
        source_root,
        [{"source": "source.txt", "target": "copy.txt", "mode": mode}],  # type: ignore[list-item]
    )

    with pytest.raises(install.InstallError, match="unsupported mode"):
        install.read_manifest(manifest)


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "nonempty"),
        ("folder/./file", "traversal"),
        ("folder//file", "traversal"),
        ("name.", "unsafe component"),
        ("name ", "unsafe component"),
        ("NUL.txt", "reserved component"),
        ("bad|name", "unsafe component"),
        ("bad\x01name", "unsafe component"),
        (None, "nonempty"),
    ],
)
def test_relative_paths_reject_unsafe_components(value: object, message: str) -> None:
    with pytest.raises(install.InstallError, match=message):
        install.validate_relative_path(value)


def test_reparse_attribute_is_rejected_without_creating_a_link() -> None:
    info = SimpleNamespace(st_mode=stat.S_IFREG, st_file_attributes=install.REPARSE_POINT)

    with pytest.raises(install.InstallError, match="reparse point"):
        install._reject_reparse(info, "synthetic")


def test_directory_validation_and_checkout_containment(tmp_path: Path) -> None:
    root = tmp_path / "source"
    root.mkdir()
    regular_file = tmp_path / "not-a-directory"
    regular_file.write_text("x", encoding="utf-8")

    with pytest.raises(install.InstallError, match="parent directory must already exist"):
        install._check_absolute_directory(tmp_path / "missing", "destination")
    with pytest.raises(install.InstallError, match="parent component is not a directory"):
        install._check_absolute_directory(regular_file / "child", "destination")
    with pytest.raises(install.InstallError, match="outside the source checkout"):
        install.validate_destination(root / "new-skill", root)


def test_absolute_manifest_must_be_inside_source_checkout(tmp_path: Path) -> None:
    root = tmp_path / "source"
    root.mkdir()
    outside_manifest = tmp_path / "manifest.json"
    outside_manifest.write_text('{"version":1,"files":[]}', encoding="utf-8")

    with pytest.raises(install.InstallError, match="inside the source checkout"):
        install._manifest_source_path(root, outside_manifest)


def test_plan_files_rejects_unsupported_mode_before_reading_sources(tmp_path: Path) -> None:
    with pytest.raises(install.InstallError, match="mode must be minimal or full"):
        install.plan_files(tmp_path / "missing-source", "other")


def test_manifest_cannot_claim_installer_receipt_or_failure_marker(tmp_path: Path) -> None:
    for index, target in enumerate(("installation.json", "installation-failure.json")):
        source_root = tmp_path / f"source-{index}"
        source_root.mkdir()
        manifest = write_test_manifest(
            source_root,
            [{"source": "payload.txt", "target": target, "mode": "minimal"}],
        )

        with pytest.raises(install.InstallError, match="duplicate target"):
            install.read_manifest(manifest)


def test_manifest_rejects_symlinked_source(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    try:
        (source_root / "source.txt").symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    manifest = write_test_manifest(
        source_root,
        [{"source": "source.txt", "target": "copy.txt", "mode": "minimal"}],
    )

    with pytest.raises(install.InstallError, match="symlink|reparse|regular file"):
        install.plan_files(source_root, "minimal", manifest)


def test_manifest_rejects_symlinked_source_parent(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "source.txt").write_text("outside", encoding="utf-8")
    try:
        (source_root / "linked-dir").symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    manifest = write_test_manifest(
        source_root,
        [{"source": "linked-dir/source.txt", "target": "copy.txt", "mode": "minimal"}],
    )

    with pytest.raises(install.InstallError, match="symlink|reparse"):
        install.plan_files(source_root, "minimal", manifest)


def test_apply_rejects_symlink_destination(tmp_path: Path) -> None:
    destination = tmp_path / "skill-link"
    outside = tmp_path / "outside"
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr
    outside.mkdir()
    try:
        destination.symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")

    result = run_installer(
        destination, "--apply", "--expect-plan", plan_token(preview)
    )

    assert result.returncode != 0
    assert list(outside.iterdir()) == []


def test_apply_rejects_symlink_destination_parent(tmp_path: Path) -> None:
    parent = tmp_path / "real-parent"
    parent.mkdir()
    linked_parent = tmp_path / "linked-parent"
    try:
        linked_parent.symlink_to(parent, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")

    result = run_installer(
        linked_parent / "skill", "--apply", "--expect-plan", "0" * 64
    )

    assert result.returncode != 0
    assert list(parent.iterdir()) == []


def test_failed_copy_leaves_failure_evidence_and_preserves_other_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)

    def fail_after_copy(root: Path, relative: str) -> bytes:
        (root / "concurrent-file.txt").write_text("preserve", encoding="utf-8")
        raise install.InstallError("synthetic verification failure")

    monkeypatch.setattr(install, "_read_target", fail_after_copy)
    with pytest.raises(install.InstallError, match="synthetic verification failure"):
        install.apply_plan(plan, destination, fingerprint)

    failure = json.loads(
        (destination / "installation-failure.json").read_text(encoding="utf-8")
    )
    assert failure["status"] == "failed"
    assert (destination / "concurrent-file.txt").read_text(encoding="utf-8") == "preserve"
    assert not (destination / "installation.json").exists()


def test_failure_marker_conflict_is_explicit_and_preserved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    marker_content = b"concurrent failure evidence\n"

    def fail_and_claim_marker(root: Path, relative: str) -> bytes:
        (root / "installation-failure.json").write_bytes(marker_content)
        raise install.InstallError("synthetic copy verification failure")

    monkeypatch.setattr(install, "_read_target", fail_and_claim_marker)
    with pytest.raises(
        install.InstallError, match="failure evidence could not be written"
    ) as error:
        install.apply_plan(plan, destination, fingerprint)

    assert "synthetic copy verification failure" in str(error.value)
    assert (destination / "installation-failure.json").read_bytes() == marker_content
    assert not (destination / "installation.json").exists()


def test_failed_pre_receipt_exact_set_check_leaves_no_success_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    verify_tree = install._verify_tree

    def add_unexpected_file(
        root: Path, expected_targets: set[str], *, include_receipt: bool = True
    ) -> None:
        assert not include_receipt
        assert not (root / "installation.json").exists()
        (root / "concurrent-file.txt").write_text("preserve", encoding="utf-8")
        verify_tree(root, expected_targets, include_receipt=include_receipt)

    monkeypatch.setattr(install, "_verify_tree", add_unexpected_file)
    with pytest.raises(install.InstallError, match="file set differs"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()
    failure = json.loads(
        (destination / "installation-failure.json").read_text(encoding="utf-8")
    )
    assert failure["status"] == "failed"
    assert "invalidates any installation.json receipt" in failure["message"]
    assert (destination / "concurrent-file.txt").read_text(encoding="utf-8") == "preserve"


def test_receipt_verification_failure_removes_only_its_owned_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    read_target = install._read_target

    def fail_receipt_read(root: Path, relative: str) -> bytes:
        if relative == "installation.json":
            (root / "concurrent-file.txt").write_text("preserve", encoding="utf-8")
            raise install.InstallError("synthetic receipt verification failure")
        return read_target(root, relative)

    monkeypatch.setattr(install, "_read_target", fail_receipt_read)
    with pytest.raises(install.InstallError, match="failure record invalidates"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()
    failure = json.loads(
        (destination / "installation-failure.json").read_text(encoding="utf-8")
    )
    assert failure["receipt_removed"] is True
    assert (destination / "concurrent-file.txt").read_text(encoding="utf-8") == "preserve"


def test_full_install_contains_only_allowlist_and_runs_offline(tmp_path: Path) -> None:
    destination = tmp_path / "relocated" / "skill"
    destination.parent.mkdir()
    preview = run_installer(destination, "--mode", "full")
    assert preview.returncode == 0, preview.stderr

    install_result = run_installer(
        destination,
        "--mode",
        "full",
        "--apply",
        "--expect-plan",
        plan_token(preview),
    )

    assert install_result.returncode == 0, install_result.stderr
    expected = expected_sources("full")
    assert set(expected) == MINIMAL_FILES | FULL_EXTRA_FILES
    installed_files = {
        path.relative_to(destination).as_posix()
        for path in destination.rglob("*")
        if path.is_file()
    }
    assert installed_files == set(expected) | {"installation.json"}
    for target, source in expected.items():
        assert (destination / target).read_bytes() == (ROOT / source).read_bytes()

    receipt = json.loads((destination / "installation.json").read_text(encoding="utf-8"))
    assert receipt["mode"] == "full"
    assert set(receipt["files"]) == set(expected)
    assert not any(path.startswith("eval/reports/") for path in installed_files)
    assert not any(path.startswith("tests/") for path in installed_files)
    assert not any(path.endswith(("requirements-dev.txt", "requirements-browser.txt")) for path in installed_files)

    evaluator = destination / "scripts" / "evaluation" / "subagent_usage.py"
    help_result = subprocess.run(
        [sys.executable, str(evaluator), "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_result.returncode == 0, help_result.stderr
    assert "--codex-home" in help_result.stdout

    home = tmp_path / "synthetic-codex-home"
    make_synthetic_codex_home(home)
    json_output = tmp_path / "reports" / "usage.json"
    json_result = subprocess.run(
        [
            sys.executable,
            str(evaluator),
            "--codex-home",
            str(home),
            "--start",
            "2026-09-29",
            "--end",
            "2026-09-30",
            "--as-of",
            "2026-09-30T00:00:00Z",
            "--format",
            "json",
            "--output",
            str(json_output),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert json_result.returncode == 0, json_result.stderr
    report = json.loads(json_output.read_text(encoding="utf-8"))
    assert report["totals"]["responses"] == 1
    assert json_output.resolve().is_relative_to(tmp_path.resolve())
    assert not json_output.resolve().is_relative_to(home.resolve())

    html_output = tmp_path / "reports" / "usage.html"
    html_result = subprocess.run(
        [
            sys.executable,
            str(evaluator),
            "--codex-home",
            str(home),
            "--start",
            "2026-09-29",
            "--end",
            "2026-09-30",
            "--as-of",
            "2026-09-30T00:00:00Z",
            "--format",
            "html",
            "--output",
            str(html_output),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert html_result.returncode == 0, html_result.stderr
    html = html_output.read_text(encoding="utf-8")
    assert "gpt-6-luna" in html
    assert "Save chart as SVG" in html
    assert html_output.resolve().is_relative_to(tmp_path.resolve())
    assert not html_output.resolve().is_relative_to(home.resolve())


def test_apply_refuses_junction_destination_parent(tmp_path: Path) -> None:
    real_parent = tmp_path / "real-parent"
    real_parent.mkdir()
    linked_parent = tmp_path / "linked-parent"
    if not make_junction(linked_parent, real_parent):
        pytest.skip("Windows junctions unavailable")

    result = run_installer(linked_parent / "skill", "--apply", "--expect-plan", "0" * 64)

    assert result.returncode != 0
    assert "symlink or reparse point" in result.stderr
    assert list(real_parent.iterdir()) == []


def test_apply_refuses_junction_destination(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    destination = tmp_path / "skill-link"
    if not make_junction(destination, outside):
        pytest.skip("Windows junctions unavailable")

    result = run_installer(destination, "--apply", "--expect-plan", "0" * 64)

    assert result.returncode != 0
    assert "already exists" in result.stderr
    assert list(outside.iterdir()) == []


def test_manifest_rejects_junction_source(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "source.txt").write_text("outside", encoding="utf-8")
    if not make_junction(source_root / "linked-dir", outside):
        pytest.skip("Windows junctions unavailable")
    manifest = write_test_manifest(
        source_root,
        [{"source": "linked-dir/source.txt", "target": "copy.txt", "mode": "minimal"}],
    )

    with pytest.raises(install.InstallError, match="symlink|reparse"):
        install.plan_files(source_root, "minimal", manifest)


def test_apply_rejects_source_changed_after_planning(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    (source_root / "payload.txt").write_text("changed payload", encoding="utf-8")

    with pytest.raises(install.InstallError, match="changed after planning"):
        install.apply_plan(plan, destination, fingerprint)

    assert not destination.exists()


def test_apply_rejects_manifest_changed_after_planning(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    manifest.write_text(
        json.dumps(
            {
                "version": 1,
                "files": [
                    {"source": "payload.txt", "target": "renamed.txt", "mode": "minimal"}
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(install.InstallError, match="manifest changed after planning"):
        install.apply_plan(plan, destination, fingerprint)

    assert not destination.exists()


def test_apply_plan_requires_the_matching_fingerprint(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"

    with pytest.raises(install.InstallError, match="fingerprint does not match"):
        install.apply_plan(plan, destination, "0" * 64)
    with pytest.raises(install.InstallError, match="64-character SHA256"):
        install.apply_plan(plan, destination, "not-a-token")

    assert not destination.exists()


def test_apply_verifies_the_tree_again_after_the_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    verify_tree = install._verify_tree
    receipt_flags: list[bool] = []

    def record(root: Path, expected_targets: set[str], *, include_receipt: bool = True) -> None:
        receipt_flags.append(include_receipt)
        verify_tree(root, expected_targets, include_receipt=include_receipt)

    monkeypatch.setattr(install, "_verify_tree", record)
    install.apply_plan(plan, destination, fingerprint)

    assert receipt_flags == [False, True]
    assert (destination / "installation.json").is_file()


def test_failure_record_names_the_failure_reason(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)

    def fail_copy(root: Path, relative: str) -> bytes:
        raise install.InstallError("installed file could not be created: payload.txt")

    monkeypatch.setattr(install, "_read_target", fail_copy)
    with pytest.raises(install.InstallError, match="installed file could not be created"):
        install.apply_plan(plan, destination, fingerprint)

    failure = json.loads(
        (destination / "installation-failure.json").read_text(encoding="utf-8")
    )
    assert failure["status"] == "failed"
    assert failure["error_type"] == "InstallError"
    assert failure["error"] == "installed file could not be created: payload.txt"


def test_failure_record_reason_is_bounded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)

    def fail_copy(root: Path, relative: str) -> bytes:
        raise install.InstallError("x" * 900)

    monkeypatch.setattr(install, "_read_target", fail_copy)
    with pytest.raises(install.InstallError):
        install.apply_plan(plan, destination, fingerprint)

    failure = json.loads(
        (destination / "installation-failure.json").read_text(encoding="utf-8")
    )
    assert len(failure["error"]) <= install.MAX_FAILURE_REASON
    assert failure["error"].endswith("...")


def test_main_reports_unexpected_os_errors_as_install_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_main_checkout(tmp_path, monkeypatch)

    def fail_plan(*args: object, **kwargs: object) -> object:
        raise OSError("simulated device failure")

    monkeypatch.setattr(install, "plan_files", fail_plan)

    assert install.main(["--destination", str(tmp_path / "installed")]) == 2

    assert "Install error:" in capsys.readouterr().err


def test_manifest_rejects_missing_source_file(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    manifest = write_test_manifest(
        source_root,
        [{"source": "missing.txt", "target": "copy.txt", "mode": "minimal"}],
    )

    with pytest.raises(install.InstallError, match="source file is unavailable"):
        install.plan_files(source_root, "minimal", manifest)


def test_manifest_rejects_directory_source(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "adir").mkdir()
    manifest = write_test_manifest(
        source_root,
        [{"source": "adir", "target": "copy.txt", "mode": "minimal"}],
    )

    with pytest.raises(install.InstallError, match="not a regular file"):
        install.plan_files(source_root, "minimal", manifest)


def test_apply_refuses_replay_of_a_used_fingerprint(tmp_path: Path) -> None:
    destination = tmp_path / "skill"
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr
    token = plan_token(preview)

    first = run_installer(destination, "--apply", "--expect-plan", token)
    assert first.returncode == 0, first.stderr

    replay = run_installer(destination, "--apply", "--expect-plan", token)

    assert replay.returncode != 0
    assert "already exists" in replay.stderr
    assert (destination / "installation.json").is_file()


def test_apply_refuses_destination_created_after_the_preview(tmp_path: Path) -> None:
    destination = tmp_path / "skill"
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr
    destination.mkdir()
    (destination / "user-file.txt").write_text("user data", encoding="utf-8")

    result = run_installer(destination, "--apply", "--expect-plan", plan_token(preview))

    assert result.returncode != 0
    assert "already exists" in result.stderr
    assert sorted(path.name for path in destination.iterdir()) == ["user-file.txt"]


@pytest.mark.parametrize("name", ["技能-测试", "my skill folder", "a·b—c"])
def test_apply_supports_non_ascii_and_spaced_destinations(
    tmp_path: Path, name: str
) -> None:
    destination = tmp_path / name
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr

    result = run_installer(destination, "--apply", "--expect-plan", plan_token(preview))

    assert result.returncode == 0, result.stderr
    receipt = json.loads((destination / "installation.json").read_text(encoding="utf-8"))
    assert receipt["mode"] == "minimal"
    assert (destination / "SKILL.md").is_file()


def test_apply_accepts_an_uppercase_fingerprint(tmp_path: Path) -> None:
    destination = tmp_path / "skill"
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr

    result = run_installer(destination, "--apply", "--expect-plan", plan_token(preview).upper())

    assert result.returncode == 0, result.stderr
    assert (destination / "installation.json").is_file()


@pytest.mark.skipif(os.name != "nt", reason="Windows filesystems ignore case")
def test_apply_accepts_a_destination_that_differs_only_in_case(tmp_path: Path) -> None:
    destination = tmp_path / "skill"
    preview = run_installer(destination)
    assert preview.returncode == 0, preview.stderr

    result = run_installer(tmp_path / "SKILL", "--apply", "--expect-plan", plan_token(preview))

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "SKILL" / "installation.json").is_file()


@pytest.mark.parametrize("name", ["NUL", "nul.txt", "COM1", "LPT9.log", "aux"])
def test_apply_rejects_reserved_windows_device_names(tmp_path: Path, name: str) -> None:
    result = run_installer(tmp_path / name, "--apply", "--expect-plan", "0" * 64)

    assert result.returncode != 0
    assert "reserved Windows device name" in result.stderr
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("name", ["trailing ", "trailing."])
def test_apply_rejects_destination_names_ending_with_space_or_dot(
    tmp_path: Path, name: str
) -> None:
    result = run_installer(tmp_path / name, "--apply", "--expect-plan", "0" * 64)

    assert result.returncode != 0
    assert "must not end with a space or a dot" in result.stderr
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "name",
    [
        "codex-subagent-routing",
        "技能-测试",
        "my skill folder",
        "a·b—c",
        "COM10",
        "auxiliary.md",
        "NULLED.md",
        ".hidden",
    ],
)
def test_destination_leaf_rules_accept_ordinary_names(name: str) -> None:
    install._validate_destination_leaf(name)


def test_apply_leaves_the_source_checkout_byte_identical(tmp_path: Path) -> None:
    destination = tmp_path / "skill"
    before = tracked_file_hashes()
    preview = run_installer(destination, "--mode", "full")
    assert preview.returncode == 0, preview.stderr

    result = run_installer(
        destination, "--mode", "full", "--apply", "--expect-plan", plan_token(preview)
    )

    assert result.returncode == 0, result.stderr
    assert tracked_file_hashes() == before
    assert (destination / "installation.json").is_file()


def test_apply_creates_nested_target_directories(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [
            {
                "source": "payload.txt",
                "target": "nested/dir/payload.txt",
                "mode": "minimal",
            }
        ],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)

    install.apply_plan(plan, destination, fingerprint)

    assert (destination / "nested" / "dir" / "payload.txt").read_bytes() == b"payload"
    receipt = json.loads((destination / "installation.json").read_text(encoding="utf-8"))
    assert receipt["files"] == {
        "nested/dir/payload.txt": hashlib.sha256(b"payload").hexdigest()
    }


def test_apply_refuses_a_destination_that_appears_before_the_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    existing = tmp_path / "existing"
    existing.mkdir()
    fingerprint = install.plan_fingerprint(plan, existing)
    monkeypatch.setattr(install, "validate_destination", lambda destination, root: existing)

    with pytest.raises(install.InstallError, match="appeared before installation"):
        install.apply_plan(plan, existing, fingerprint)

    assert list(existing.iterdir()) == []


def test_apply_refuses_a_source_changed_before_the_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    original_read = install._read_source
    calls = {"count": 0}

    def flaky_read(root: Path, relative: str) -> bytes:
        calls["count"] += 1
        content = original_read(root, relative)
        if calls["count"] >= 3 and relative.endswith("payload.txt"):
            return content + b" changed"
        return content

    monkeypatch.setattr(install, "_read_source", flaky_read)
    with pytest.raises(install.InstallError, match="changed before copy"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()


def test_apply_refuses_a_source_changed_after_the_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    original_read = install._read_source
    calls = {"count": 0}

    def flaky_read(root: Path, relative: str) -> bytes:
        calls["count"] += 1
        content = original_read(root, relative)
        if calls["count"] >= 4 and relative.endswith("payload.txt"):
            return content + b" changed"
        return content

    monkeypatch.setattr(install, "_read_source", flaky_read)
    with pytest.raises(install.InstallError, match="source and installed file differ"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()


@pytest.mark.parametrize(
    ("threshold", "message"),
    [
        (5, "manifest changed during installation"),
        (6, "manifest changed before receipt creation"),
    ],
)
def test_apply_refuses_a_manifest_changed_during_installation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, threshold: int, message: str
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    original_read = install._read_source
    calls = {"count": 0}

    def flaky_read(root: Path, relative: str) -> bytes:
        calls["count"] += 1
        content = original_read(root, relative)
        if calls["count"] >= threshold and relative.endswith("install-manifest.json"):
            return content + b" "
        return content

    monkeypatch.setattr(install, "_read_source", flaky_read)
    with pytest.raises(install.InstallError, match=message):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()


def test_apply_reports_a_receipt_that_cannot_be_created(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    original_read = install._read_source
    manifest_reads = {"count": 0}

    def block_receipt(root: Path, relative: str) -> bytes:
        content = original_read(root, relative)
        if relative.endswith("install-manifest.json"):
            manifest_reads["count"] += 1
            if manifest_reads["count"] >= 3:
                (destination / "installation.json").mkdir(exist_ok=True)
        return content

    monkeypatch.setattr(install, "_read_source", block_receipt)
    with pytest.raises(install.InstallError, match="receipt could not be created"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").is_file()


def test_apply_reports_a_receipt_that_fails_verification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    original_read = install._read_target

    def corrupt_receipt(root: Path, relative: str) -> bytes:
        if relative == "installation.json":
            return b"corrupted receipt"
        return original_read(root, relative)

    monkeypatch.setattr(install, "_read_target", corrupt_receipt)
    with pytest.raises(install.InstallError, match="receipt failed verification"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()


def test_read_target_reports_missing_and_irregular_installed_files(
    tmp_path: Path,
) -> None:
    root = tmp_path / "installed"
    root.mkdir()
    (root / "payload.txt").write_text("payload", encoding="utf-8")
    (root / "adir").mkdir()

    with pytest.raises(install.InstallError, match="installed file is unavailable"):
        install._read_target(root, "missing.txt")
    with pytest.raises(install.InstallError, match="not regular"):
        install._read_target(root, "adir")
    with pytest.raises(install.InstallError, match="non-directory parent"):
        install._read_target(root, "payload.txt/child.txt")


def test_remove_owned_receipt_only_deletes_its_own_file(tmp_path: Path) -> None:
    path = tmp_path / "installation.json"
    path.write_bytes(b"owned")
    identity = install._file_identity(path.lstat())

    assert install._remove_owned_receipt(path, identity, b"owned") is True
    assert not path.exists()

    path.write_bytes(b"owned")
    identity = install._file_identity(path.lstat())
    assert install._remove_owned_receipt(path, identity, b"different") is False
    assert install._remove_owned_receipt(path, (identity[0], identity[1] + 1), b"owned") is False
    assert install._remove_owned_receipt(path, (identity[0], 0), b"owned") is False
    assert install._remove_owned_receipt(path, None, b"owned") is False
    assert install._remove_owned_receipt(tmp_path / "missing.json", identity, b"owned") is False
    assert path.exists()


def test_verify_installer_file_rejects_a_missing_or_irregular_installer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(install, "INSTALLER_PATH", tmp_path / "install.py")
    with pytest.raises(install.InstallError, match="installer file is unavailable"):
        install._verify_installer_file()

    directory = tmp_path / "scripts"
    directory.mkdir()
    monkeypatch.setattr(install, "INSTALLER_PATH", directory)
    with pytest.raises(install.InstallError, match="installer is not a regular file"):
        install._verify_installer_file()


@pytest.mark.skipif(os.name != "nt", reason="Windows raises for mixed drives")
def test_is_within_rejects_paths_on_another_drive() -> None:
    assert install._is_within(Path("D:/other"), Path("C:/root")) is False


def test_manifest_rejects_case_colliding_path_components(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    manifest = write_test_manifest(
        source_root,
        [
            {"source": "Docs/a.txt", "target": "one.txt", "mode": "minimal"},
            {"source": "docs/b.txt", "target": "two.txt", "mode": "minimal"},
        ],
    )

    with pytest.raises(install.InstallError, match="case collision"):
        install.plan_files(source_root, "minimal", manifest)


def test_read_manifest_reports_a_missing_or_irregular_manifest(tmp_path: Path) -> None:
    with pytest.raises(install.InstallError, match="installation manifest is unavailable"):
        install.read_manifest(tmp_path / "missing.json")

    directory = tmp_path / "manifest.json"
    directory.mkdir()
    with pytest.raises(install.InstallError, match="not a regular file"):
        install.read_manifest(directory)


def test_manifest_rejects_a_source_whose_parent_is_a_file(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt/child.txt", "target": "copy.txt", "mode": "minimal"}],
    )

    with pytest.raises(install.InstallError, match="non-directory parent"):
        install.plan_files(source_root, "minimal", manifest)


def test_plan_files_accepts_the_default_and_relative_manifest_paths(
    tmp_path: Path,
) -> None:
    root = make_synthetic_checkout(tmp_path / "checkout").parents[1]

    default_plan = install.plan_files(root, "minimal")
    relative_plan = install.plan_files(root, "minimal", "scripts/install-manifest.json")

    assert default_plan.manifest_source == "scripts/install-manifest.json"
    assert relative_plan.manifest_source == "scripts/install-manifest.json"
    assert default_plan.manifest_sha256 == relative_plan.manifest_sha256


def test_manifest_source_changed_while_read_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    payload = source_root / "payload.txt"
    payload.write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    original_read_bytes = Path.read_bytes

    def flaky_read_bytes(self: Path) -> bytes:
        content = original_read_bytes(self)
        if self == payload:
            payload.write_text("payload changed", encoding="utf-8")
        return content

    monkeypatch.setattr(Path, "read_bytes", flaky_read_bytes)
    with pytest.raises(install.InstallError, match="changed while being read"):
        install.plan_files(source_root, "minimal", manifest)


def test_validate_destination_refuses_existing_and_unusable_targets(
    tmp_path: Path,
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    existing = tmp_path / "existing"
    existing.mkdir()

    with pytest.raises(install.InstallError, match="already exists"):
        install.validate_destination(existing, source_root)
    with pytest.raises(install.InstallError, match="complete skill folder"):
        install.validate_destination(Path(tmp_path.anchor), source_root)
    with pytest.raises(install.InstallError, match="cannot be resolved"):
        install.validate_destination(tmp_path / "absent", tmp_path / "absent-source")


def test_destination_leaf_rules_reject_device_names_and_trailing_characters() -> None:
    with pytest.raises(install.InstallError, match="reserved Windows device name"):
        install._validate_destination_leaf("NUL")
    with pytest.raises(install.InstallError, match="must not end with a space or a dot"):
        install._validate_destination_leaf("trailing ")
    with pytest.raises(install.InstallError, match="must not end with a space or a dot"):
        install._validate_destination_leaf("trailing.")
    assert install._destination_leaf("") == ""
    install._validate_destination_leaf("")
    install._validate_destination_leaf(".")


def test_plan_files_rejects_a_manifest_that_selects_no_files(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    manifest = write_test_manifest(source_root, [])

    with pytest.raises(install.InstallError, match="selects no files"):
        install.plan_files(source_root, "minimal", manifest)


def test_apply_reuses_a_created_target_directory(tmp_path: Path) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "one.txt").write_text("one", encoding="utf-8")
    (source_root / "two.txt").write_text("two", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [
            {"source": "one.txt", "target": "shared/one.txt", "mode": "minimal"},
            {"source": "two.txt", "target": "shared/two.txt", "mode": "minimal"},
        ],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)

    install.apply_plan(plan, destination, fingerprint)

    assert (destination / "shared" / "one.txt").read_bytes() == b"one"
    assert (destination / "shared" / "two.txt").read_bytes() == b"two"


def test_apply_reports_an_installed_file_that_cannot_be_created(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)

    def missing_parent(root: Path, relative: str, created: set[Path]) -> Path:
        return root / "missing-dir" / "payload.txt"

    monkeypatch.setattr(install, "_target_file", missing_parent)
    with pytest.raises(install.InstallError, match="installed file could not be created"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()


def test_apply_reports_an_installed_file_that_fails_verification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)

    def tamper_copy(root: Path, relative: str) -> bytes:
        return b"tampered"

    monkeypatch.setattr(install, "_read_target", tamper_copy)
    with pytest.raises(install.InstallError, match="installed file failed verification"):
        install.apply_plan(plan, destination, fingerprint)

    assert not (destination / "installation.json").exists()


def test_apply_reports_a_receipt_that_cannot_be_removed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "payload.txt").write_text("payload", encoding="utf-8")
    manifest = write_test_manifest(
        source_root,
        [{"source": "payload.txt", "target": "payload.txt", "mode": "minimal"}],
    )
    plan = install.plan_files(source_root, "minimal", manifest)
    destination = tmp_path / "installed"
    fingerprint = install.plan_fingerprint(plan, destination)
    original_read = install._read_target

    def tamper_receipt(root: Path, relative: str) -> bytes:
        if relative == "installation.json":
            (root / "installation.json").write_bytes(b"tampered receipt")
            return b"tampered receipt"
        return original_read(root, relative)

    monkeypatch.setattr(install, "_read_target", tamper_receipt)
    with pytest.raises(install.InstallError, match="receipt may remain"):
        install.apply_plan(plan, destination, fingerprint)

    failure = json.loads(
        (destination / "installation-failure.json").read_text(encoding="utf-8")
    )
    assert failure["receipt_removed"] is False

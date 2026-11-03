#!/usr/bin/env python3
"""Install the routing skill from this checkout without activating it."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


INSTALLER_PATH = Path(os.path.abspath(__file__))
SOURCE_ROOT = INSTALLER_PATH.parent.parent
MANIFEST_PATH = INSTALLER_PATH.with_name("install-manifest.json")
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
RESERVED_TARGETS = ("installation.json", "installation-failure.json")
MAX_FAILURE_REASON = 500
RESERVED_DEVICE_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{index}" for index in range(1, 10)),
        *(f"LPT{index}" for index in range(1, 10)),
    }
)


class InstallError(Exception):
    """A refusal or verification failure that must stop installation."""


@dataclass(frozen=True)
class ManifestEntry:
    source: str
    target: str
    mode: str


@dataclass(frozen=True)
class PlannedFile:
    source: str
    target: str
    content: bytes
    sha256: str


@dataclass(frozen=True)
class InstallPlan:
    source_root: Path
    mode: str
    manifest_source: str
    manifest_sha256: str
    files: tuple[PlannedFile, ...]


def _reject_reparse(info: os.stat_result, label: str) -> None:
    attributes = getattr(info, "st_file_attributes", 0)
    if stat.S_ISLNK(info.st_mode) or attributes & REPARSE_POINT:
        raise InstallError(f"{label} contains a symlink or reparse point")


def _absolute_path(path: str | os.PathLike[str]) -> Path:
    return Path(os.path.abspath(os.path.expanduser(os.fspath(path))))


def _check_absolute_directory(path: Path, label: str) -> None:
    """Check every existing component without following symlinks or junctions."""
    current = Path(path.anchor)
    try:
        info = current.lstat()
    except OSError as exc:
        raise InstallError(f"{label} path is unavailable") from exc
    _reject_reparse(info, label)
    if not stat.S_ISDIR(info.st_mode):
        raise InstallError(f"{label} path is not a directory")

    for component in path.parts[1:]:
        current = current / component
        try:
            info = current.lstat()
        except FileNotFoundError as exc:
            raise InstallError(f"{label} parent directory must already exist") from exc
        except OSError as exc:
            raise InstallError(f"{label} path cannot be inspected") from exc
        _reject_reparse(info, label)
        if not stat.S_ISDIR(info.st_mode):
            raise InstallError(f"{label} parent component is not a directory")


def _prepare_source_root(source_root: str | os.PathLike[str]) -> Path:
    root = _absolute_path(source_root)
    _check_absolute_directory(root, "source")
    try:
        resolved = root.resolve(strict=True)
    except OSError as exc:
        raise InstallError("source root cannot be resolved") from exc
    if not resolved.is_dir():
        raise InstallError("source root is not a directory")
    return resolved


def _verify_installer_file() -> None:
    _check_absolute_directory(INSTALLER_PATH.parent, "installer")
    try:
        info = INSTALLER_PATH.lstat()
    except OSError as exc:
        raise InstallError("installer file is unavailable") from exc
    _reject_reparse(info, "installer")
    if not stat.S_ISREG(info.st_mode):
        raise InstallError("installer is not a regular file")


def _is_within(path: Path, directory: Path) -> bool:
    try:
        common = os.path.commonpath((str(path), str(directory)))
    except ValueError:
        return False
    return os.path.normcase(common) == os.path.normcase(str(directory))


def _paths_overlap(first: Path, second: Path) -> bool:
    return _is_within(first, second) or _is_within(second, first)


def validate_relative_path(value: Any) -> tuple[str, ...]:
    if not isinstance(value, str) or not value:
        raise InstallError("manifest paths must be nonempty relative paths")
    if (
        value.startswith("/")
        or "\\" in value
        or ":" in value
        or "\x00" in value
    ):
        raise InstallError("manifest paths must be safe relative paths")

    parts = value.split("/")
    reserved = {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{index}" for index in range(1, 10)),
        *(f"LPT{index}" for index in range(1, 10)),
    }
    for part in parts:
        if not part or part in {".", ".."}:
            raise InstallError("manifest paths must not contain traversal components")
        if (
            part[-1] in {".", " "}
            or any(ord(char) < 32 or char in '<>:"|?*' for char in part)
        ):
            raise InstallError("manifest paths contain an unsafe component")
        if part.split(".", 1)[0].upper() in reserved:
            raise InstallError("manifest paths contain a reserved component")
    return tuple(parts)


def _validate_path_set(paths: list[str], label: str) -> None:
    full_paths: dict[str, str] = {}
    component_spellings: dict[str, str] = {}
    folded_files: set[str] = set()

    for path in paths:
        parts = validate_relative_path(path)
        folded = "/".join(parts).casefold()
        previous = full_paths.get(folded)
        if previous is not None:
            if previous == path:
                raise InstallError(f"duplicate {label} path in manifest")
            raise InstallError(f"case collision among {label} paths in manifest")
        full_paths[folded] = path
        folded_files.add(folded)

        for index in range(1, len(parts) + 1):
            prefix = "/".join(parts[:index])
            folded_prefix = prefix.casefold()
            previous_prefix = component_spellings.get(folded_prefix)
            if previous_prefix is not None and previous_prefix != prefix:
                raise InstallError(f"case collision among {label} path components")
            component_spellings[folded_prefix] = prefix

    for path in full_paths:
        parts = path.split("/")
        for index in range(1, len(parts)):
            if "/".join(parts[:index]) in folded_files:
                raise InstallError(f"conflicting file and directory {label} paths")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise InstallError("duplicate JSON key in installation manifest")
        value[key] = item
    return value


def _parse_manifest(content: bytes) -> list[ManifestEntry]:
    try:
        raw = json.loads(content.decode("utf-8"), object_pairs_hook=_unique_object)
    except InstallError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InstallError("installation manifest is not valid UTF-8 JSON") from exc

    if not isinstance(raw, dict) or set(raw) != {"version", "files"}:
        raise InstallError("installation manifest has an unsupported structure")
    if type(raw["version"]) is not int or raw["version"] != 1:
        raise InstallError("installation manifest version is unsupported")
    if not isinstance(raw["files"], list):
        raise InstallError("installation manifest files must be a list")

    entries: list[ManifestEntry] = []
    for item in raw["files"]:
        if not isinstance(item, dict) or set(item) != {"source", "target", "mode"}:
            raise InstallError("installation manifest entry has an unsupported structure")
        source_parts = validate_relative_path(item["source"])
        target_parts = validate_relative_path(item["target"])
        mode = item["mode"]
        if not isinstance(mode, str) or mode not in {"minimal", "full"}:
            raise InstallError("installation manifest entry has an unsupported mode")
        entries.append(
            ManifestEntry(
                source="/".join(source_parts),
                target="/".join(target_parts),
                mode=mode,
            )
        )

    _validate_path_set([entry.source for entry in entries], "source")
    _validate_path_set(
        [entry.target for entry in entries] + list(RESERVED_TARGETS), "target"
    )
    return entries


def read_manifest(path: str | os.PathLike[str]) -> list[ManifestEntry]:
    manifest_path = _absolute_path(path)
    _check_absolute_directory(manifest_path.parent, "manifest")
    try:
        info = manifest_path.lstat()
    except OSError as exc:
        raise InstallError("installation manifest is unavailable") from exc
    _reject_reparse(info, "manifest")
    if not stat.S_ISREG(info.st_mode):
        raise InstallError("installation manifest is not a regular file")
    try:
        return _parse_manifest(manifest_path.read_bytes())
    except OSError as exc:
        raise InstallError("installation manifest cannot be read") from exc


def _source_file(root: Path, relative: str) -> Path:
    parts = validate_relative_path(relative)
    path = root
    for index, component in enumerate(parts):
        path = path / component
        try:
            info = path.lstat()
        except OSError as exc:
            raise InstallError(f"manifest source file is unavailable: {relative}") from exc
        _reject_reparse(info, "source")
        if index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
            raise InstallError(f"manifest source path has a non-directory parent: {relative}")
        if index == len(parts) - 1 and not stat.S_ISREG(info.st_mode):
            raise InstallError(f"manifest source is not a regular file: {relative}")

    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise InstallError(f"manifest source cannot be resolved: {relative}") from exc
    if not _is_within(resolved, root):
        raise InstallError(f"manifest source escapes the checkout: {relative}")
    return path


def _read_source(root: Path, relative: str) -> bytes:
    path = _source_file(root, relative)
    try:
        before = path.lstat()
        content = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        raise InstallError(f"manifest source cannot be read: {relative}") from exc
    _reject_reparse(after, "source")
    before_key = (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    after_key = (after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if before_key != after_key or len(content) != after.st_size:
        raise InstallError(f"manifest source changed while being read: {relative}")
    return content


def _manifest_source_path(root: Path, manifest_path: str | os.PathLike[str] | None) -> str:
    if manifest_path is None:
        return "scripts/install-manifest.json"
    requested = Path(manifest_path)
    if not requested.is_absolute():
        return "/".join(validate_relative_path(requested.as_posix()))
    absolute = _absolute_path(requested)
    if not _is_within(absolute, root):
        raise InstallError("installation manifest must be inside the source checkout")
    try:
        return absolute.relative_to(root).as_posix()
    except ValueError as exc:
        raise InstallError("installation manifest must be inside the source checkout") from exc


def plan_files(
    source_root: str | os.PathLike[str],
    mode: str,
    manifest_path: str | os.PathLike[str] | None = None,
) -> InstallPlan:
    if mode not in {"minimal", "full"}:
        raise InstallError("mode must be minimal or full")
    root = _prepare_source_root(source_root)
    manifest_relative = _manifest_source_path(root, manifest_path)
    manifest_content = _read_source(root, manifest_relative)
    entries = _parse_manifest(manifest_content)

    planned: list[PlannedFile] = []
    for entry in entries:
        if mode == "minimal" and entry.mode != "minimal":
            continue
        content = _read_source(root, entry.source)
        planned.append(
            PlannedFile(
                source=entry.source,
                target=entry.target,
                content=content,
                sha256=hashlib.sha256(content).hexdigest(),
            )
        )
    if not planned:
        raise InstallError("installation manifest selects no files")
    planned.sort(key=lambda item: item.target.casefold())
    return InstallPlan(
        source_root=root,
        mode=mode,
        manifest_source=manifest_relative,
        manifest_sha256=hashlib.sha256(manifest_content).hexdigest(),
        files=tuple(planned),
    )


def _destination_leaf(value: str) -> str:
    """Return the final component of a user-supplied destination string."""
    trimmed = value.rstrip("/\\")
    if not trimmed:
        return ""
    return trimmed.replace("\\", "/").rsplit("/", 1)[-1]


def _validate_destination_leaf(value: str) -> None:
    """Reject Windows device names and names ending with a space or a dot."""
    leaf = _destination_leaf(value)
    if not leaf or leaf in {".", ".."}:
        return
    if leaf.endswith((" ", ".")):
        raise InstallError(
            f"destination name must not end with a space or a dot: '{leaf}'"
        )
    if leaf.split(".", 1)[0].upper() in RESERVED_DEVICE_NAMES:
        raise InstallError(
            f"destination must not use the reserved Windows device name: '{leaf}'"
        )


def validate_destination(
    destination: str | os.PathLike[str], source_root: str | os.PathLike[str]
) -> Path:
    _validate_destination_leaf(os.fspath(destination))
    target = _absolute_path(destination)
    if not target.name:
        raise InstallError("destination must name a complete skill folder")
    _check_absolute_directory(target.parent, "destination")
    if os.path.lexists(target):
        raise InstallError("destination already exists; choose a new folder")

    try:
        root = Path(source_root).resolve(strict=True)
        real_target = target.parent.resolve(strict=True) / target.name
    except OSError as exc:
        raise InstallError("source or destination cannot be resolved") from exc
    if _paths_overlap(real_target, root):
        raise InstallError("destination must be outside the source checkout")
    return target


def plan_fingerprint(plan: InstallPlan, destination: str | os.PathLike[str]) -> str:
    target = _absolute_path(destination)
    resolved_destination = target.parent.resolve(strict=True) / target.name
    payload = {
        "schema_version": 1,
        "source": os.path.normcase(str(plan.source_root.resolve(strict=True))),
        "destination": os.path.normcase(str(resolved_destination)),
        "mode": plan.mode,
        "manifest_sha256": plan.manifest_sha256,
        "files": [
            {"source": item.source, "target": item.target, "sha256": item.sha256}
            for item in plan.files
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _target_file(root: Path, relative: str, created_directories: set[Path]) -> Path:
    _check_absolute_directory(root.parent, "destination")
    _verify_destination_root(root)
    parts = validate_relative_path(relative)
    current = root
    for component in parts[:-1]:
        current = current / component
        if current in created_directories:
            try:
                info = current.lstat()
            except OSError as exc:
                raise InstallError("destination directory disappeared during installation") from exc
            _reject_reparse(info, "destination")
            if not stat.S_ISDIR(info.st_mode):
                raise InstallError("destination component is not a directory")
            continue
        try:
            current.mkdir()
        except FileExistsError as exc:
            raise InstallError("destination path changed during installation") from exc
        except OSError as exc:
            raise InstallError("destination directory could not be created") from exc
        created_directories.add(current)
    return current / parts[-1]


def _read_target(root: Path, relative: str) -> bytes:
    _check_absolute_directory(root.parent, "destination")
    _verify_destination_root(root)
    parts = validate_relative_path(relative)
    path = root
    for index, component in enumerate(parts):
        path = path / component
        try:
            info = path.lstat()
        except OSError as exc:
            raise InstallError(f"installed file is unavailable: {relative}") from exc
        _reject_reparse(info, "destination")
        if index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
            raise InstallError(f"installed file has a non-directory parent: {relative}")
        if index == len(parts) - 1 and not stat.S_ISREG(info.st_mode):
            raise InstallError(f"installed file is not regular: {relative}")
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise InstallError(f"installed file cannot be resolved: {relative}") from exc
    if not _is_within(resolved, root):
        raise InstallError(f"installed file escapes the destination: {relative}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise InstallError(f"installed file cannot be read: {relative}") from exc


def _verify_destination_root(root: Path) -> None:
    try:
        info = root.lstat()
    except OSError as exc:
        raise InstallError("destination folder disappeared during installation") from exc
    _reject_reparse(info, "destination")
    if not stat.S_ISDIR(info.st_mode):
        raise InstallError("destination is no longer a directory")


def _failure_reason(error: Exception) -> str:
    """Describe a failure in a bounded, storable form."""
    reason = str(error).strip() or type(error).__name__
    if len(reason) > MAX_FAILURE_REASON:
        return reason[: MAX_FAILURE_REASON - 3] + "..."
    return reason


def _record_failure(
    destination: Path, mode: str, error: Exception, receipt_removed: bool | None
) -> None:
    _check_absolute_directory(destination.parent, "destination")
    _verify_destination_root(destination)
    payload: dict[str, str | bool] = {
        "mode": mode,
        "status": "failed",
        "error_type": type(error).__name__,
        "error": _failure_reason(error),
        "message": "This failure record invalidates any installation.json receipt. "
        "Do not use partial files as a completed install.",
    }
    if receipt_removed is not None:
        payload["receipt_removed"] = receipt_removed
    encoded = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    failure_path = destination / "installation-failure.json"
    with failure_path.open("xb") as stream:
        stream.write(encoded)


def _file_identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


def _remove_owned_receipt(
    path: Path, identity: tuple[int, int] | None, content: bytes | None
) -> bool:
    if identity is None or content is None or identity[1] == 0:
        return False
    try:
        info = path.lstat()
        _reject_reparse(info, "destination")
        if not stat.S_ISREG(info.st_mode) or _file_identity(info) != identity:
            return False
        if path.read_bytes() != content:
            return False
        if _file_identity(path.lstat()) != identity:
            return False
        path.unlink()
        return True
    except (InstallError, OSError):
        return False


def _verify_tree(
    root: Path, expected_targets: set[str], *, include_receipt: bool = True
) -> None:
    _check_absolute_directory(root.parent, "destination")
    _verify_destination_root(root)
    expected_files = expected_targets | ({"installation.json"} if include_receipt else set())
    expected_directories: set[str] = set()
    for relative in expected_files:
        parts = relative.split("/")
        for index in range(1, len(parts)):
            expected_directories.add("/".join(parts[:index]))

    actual_files: set[str] = set()
    actual_directories: set[str] = set()
    pending = [(root, "")]
    while pending:
        directory, prefix = pending.pop()
        try:
            entries = list(os.scandir(directory))
        except OSError as exc:
            raise InstallError("destination contents cannot be verified") from exc
        for entry in entries:
            relative = f"{prefix}/{entry.name}" if prefix else entry.name
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError as exc:
                raise InstallError("destination entry cannot be verified") from exc
            _reject_reparse(info, "destination")
            if stat.S_ISDIR(info.st_mode):
                actual_directories.add(relative)
                pending.append((Path(entry.path), relative))
            elif stat.S_ISREG(info.st_mode):
                actual_files.add(relative)
            else:
                raise InstallError("destination contains a non-regular filesystem entry")

    if actual_files != expected_files or actual_directories != expected_directories:
        raise InstallError("destination file set differs from the manifest allowlist")


def apply_plan(
    plan: InstallPlan,
    destination: str | os.PathLike[str],
    expected_fingerprint: str,
) -> Path:
    if not isinstance(expected_fingerprint, str) or not re.fullmatch(
        r"[0-9a-fA-F]{64}", expected_fingerprint
    ):
        raise InstallError(
            "expected plan fingerprint must be a 64-character SHA256 value"
        )
    target_root = validate_destination(destination, plan.source_root)
    if expected_fingerprint.casefold() != plan_fingerprint(plan, target_root):
        raise InstallError(
            "plan fingerprint does not match this preview; rerun the dry-run and use "
            "its --expect-plan value"
        )
    if hashlib.sha256(_read_source(plan.source_root, plan.manifest_source)).hexdigest() != (
        plan.manifest_sha256
    ):
        raise InstallError("installation manifest changed after planning")
    for item in plan.files:
        if hashlib.sha256(_read_source(plan.source_root, item.source)).hexdigest() != (
            item.sha256
        ):
            raise InstallError(f"manifest source changed after planning: {item.source}")
    target_root = validate_destination(target_root, plan.source_root)
    try:
        target_root.mkdir()
    except FileExistsError as exc:
        raise InstallError("destination appeared before installation; no files were written") from exc
    except OSError as exc:
        raise InstallError("destination folder could not be created") from exc

    created_directories = {target_root}
    receipt_path = target_root / "installation.json"
    receipt_content: bytes | None = None
    receipt_identity: tuple[int, int] | None = None
    receipt_created = False
    try:
        _verify_destination_root(target_root)
        for item in plan.files:
            current_source = _read_source(plan.source_root, item.source)
            if hashlib.sha256(current_source).hexdigest() != item.sha256:
                raise InstallError(f"manifest source changed before copy: {item.source}")

            target_path = _target_file(target_root, item.target, created_directories)
            try:
                with target_path.open("xb") as stream:
                    stream.write(item.content)
            except OSError as exc:
                raise InstallError(f"installed file could not be created: {item.target}") from exc

            copied = _read_target(target_root, item.target)
            if copied != item.content or hashlib.sha256(copied).hexdigest() != item.sha256:
                raise InstallError(f"installed file failed verification: {item.target}")

        for item in plan.files:
            source_content = _read_source(plan.source_root, item.source)
            target_content = _read_target(target_root, item.target)
            if (
                hashlib.sha256(source_content).hexdigest() != item.sha256
                or target_content != source_content
            ):
                raise InstallError(f"source and installed file differ: {item.target}")
        if hashlib.sha256(
            _read_source(plan.source_root, plan.manifest_source)
        ).hexdigest() != plan.manifest_sha256:
            raise InstallError("installation manifest changed during installation")
        expected_targets = {item.target for item in plan.files}
        _verify_tree(target_root, expected_targets, include_receipt=False)
        if hashlib.sha256(
            _read_source(plan.source_root, plan.manifest_source)
        ).hexdigest() != plan.manifest_sha256:
            raise InstallError("installation manifest changed before receipt creation")

        receipt = {
            "schema_version": 1,
            "mode": plan.mode,
            "manifest_sha256": plan.manifest_sha256,
            "files": {item.target: item.sha256 for item in plan.files},
        }
        receipt_content = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode(
            "utf-8"
        )
        try:
            with receipt_path.open("xb") as stream:
                receipt_identity = _file_identity(os.fstat(stream.fileno()))
                receipt_created = True
                stream.write(receipt_content)
        except OSError as exc:
            raise InstallError("installation receipt could not be created") from exc
        if _read_target(target_root, "installation.json") != receipt_content:
            raise InstallError("installation receipt failed verification")
        _verify_tree(target_root, expected_targets, include_receipt=True)
    except Exception as exc:
        receipt_removed = (
            _remove_owned_receipt(receipt_path, receipt_identity, receipt_content)
            if receipt_created
            else None
        )
        try:
            _record_failure(target_root, plan.mode, exc, receipt_removed)
        except (InstallError, OSError) as evidence_error:
            raise InstallError(
                f"installation failed after creating its destination: {exc}; partial files "
                "may remain and failure evidence could not be written"
            ) from evidence_error
        message = (
            f"installation failed after creating its destination: {exc}; inspect "
            "installation-failure.json before using it; a failure record invalidates "
            "any installation.json receipt"
        )
        if receipt_created and not receipt_removed:
            message += "; an installation receipt may remain"
        raise InstallError(message) from exc
    return target_root


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destination",
        type=Path,
        required=True,
        help="new, complete skill folder outside this source checkout",
    )
    parser.add_argument(
        "--mode", choices=("minimal", "full"), default="minimal", help="file set"
    )
    parser.add_argument(
        "--apply", action="store_true", help="create the absent destination"
    )
    parser.add_argument(
        "--expect-plan",
        metavar="SHA256",
        help="plan fingerprint shown by preview; required with --apply",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.apply and args.expect_plan is None:
            raise InstallError(
                "--apply requires the --expect-plan SHA256 from a prior dry-run preview"
            )
        if args.expect_plan is not None and not args.apply:
            raise InstallError("--expect-plan is only valid with --apply")
        if args.expect_plan is not None and not re.fullmatch(
            r"[0-9a-fA-F]{64}", args.expect_plan
        ):
            raise InstallError("--expect-plan must be a 64-character SHA256 value")
        _verify_installer_file()
        plan = plan_files(SOURCE_ROOT, args.mode, MANIFEST_PATH)
        destination = validate_destination(args.destination, plan.source_root)
        display_destination = destination.parent.resolve(strict=True) / destination.name
        fingerprint = plan_fingerprint(plan, destination)
        if args.expect_plan is not None and args.expect_plan.casefold() != fingerprint:
            raise InstallError(
                "plan fingerprint does not match this preview; rerun the dry-run and use "
                "its --expect-plan value"
            )
        if not args.apply:
            print(f"Source: {plan.source_root}")
            print(f"Destination: {display_destination}")
            print(f"Plan SHA256: {fingerprint}")
            print(
                f"Dry run: {plan.mode} mode would install {len(plan.files)} files."
            )
            for item in plan.files:
                print(f"  {item.target}")
            print(
                "No files were written. To apply this exact plan, rerun with --apply "
                f"--expect-plan {fingerprint}."
            )
            return 0
        installed = apply_plan(plan, destination, fingerprint)
    except (InstallError, OSError, ValueError) as exc:
        print(f"Install error: {exc}", file=sys.stderr)
        return 2

    resolved_installed = installed.parent.resolve(strict=True) / installed.name
    print(
        f"Installed {len(plan.files)} files in {plan.mode} mode at {resolved_installed}."
    )
    print(f"Applied plan SHA256: {fingerprint}")
    print("File hashes and manifest hash verified in installation.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

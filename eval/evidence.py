"""Generate and import a private, strictly synthetic evidence rehearsal."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import subprocess
import sys

from examples.rehearsal import CASES, construct
from experiments.contract import KIND, SCHEMA, validate_id
from experiments.intake import evaluate
from outcomes.records import Record, digest, require
from routing_eval import encode, load

ROOT = Path(__file__).resolve().parent / "reports" / "usage"


def _directory(root: Path, run_id: str, suffix: str) -> Path:
    validate_id(run_id)
    path = root / run_id[:7] / (run_id[8:] + "-" + suffix)
    if path.resolve() != path.absolute():
        raise ValueError("Unexpected report destination")
    path.mkdir(parents=True, exist_ok=False)
    return path


def _save(path: Path, name: str, data: Record) -> None:
    with (path / name).open("x", encoding="utf-8", newline="\n") as f:
        f.write(encode(data))


def generate(root: Path, run_id: str, scope: str, case: str) -> tuple[Path, str]:
    bundle = construct(run_id, scope, case)
    path = _directory(root, run_id, "inputs")
    _save(path, "bundle.json", bundle)
    return path / "bundle.json", digest(bundle)


def ingest(root: Path, source: Path, expected: str) -> tuple[Path, int]:
    dest = None
    computed = None
    step = "parse"
    try:
        bundle = load(source)
        computed = digest(bundle)
        step = "pin"
        require(computed == expected, "Bundle digest mismatch")
        step = "envelope"
        require(
            bundle.get("schema") == SCHEMA
            and bundle.get("record_kind") == KIND
            and isinstance(bundle.get("manifest"), dict),
            "Expected synthetic rehearsal",
        )
        run_id = bundle["manifest"].get("run_id", "")
        validate_id(run_id)
        step = "reserve"
        dest = _directory(root, run_id, "intake")
        step = "validate_or_grade"
        report = evaluate(bundle)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        if dest is None:
            attempt = datetime.now().strftime("%Y-%m-%d-%H%M%S-%f")
            dest = _directory(root, attempt, "denied")
        # Keep the source in place. No unvalidated payloads or paths in the receipt.
        _save(
            dest,
            "rejection.json",
            dict(
                record_kind=KIND,
                schema=SCHEMA,
                step=step,
                bundle_digest=computed,
                status="rejected",
                error_type=type(exc).__name__,
            ),
        )
        raise
    _save(dest, "bundle.json", bundle)
    _save(dest, "report.json", report)
    return dest, 0 if report["status"] == "complete" else 3


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    make = commands.add_parser("make")
    make.add_argument("--scope", choices=("pilot", "full"), default="pilot")
    make.add_argument("--case", choices=CASES, default="complete")
    make.add_argument(
        "--run-id", default=datetime.now().strftime("%Y-%m-%d-%H%M%S-%f-rehearsal")
    )
    check = commands.add_parser("import")
    check.add_argument("--bundle", required=True, type=Path)
    check.add_argument("--digest", required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "make":
            source, pin = generate(ROOT, args.run_id, args.scope, args.case)
            print(source)
            print(pin)
            return 0
        path, code = ingest(ROOT, args.bundle, args.digest)
        print(path)
        return code
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Evidence intake failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

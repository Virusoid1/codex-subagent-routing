"""Source-only offline evaluation. No home discovery, network or model client."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import locale
import time
from pathlib import Path
import platform
import subprocess
import sys
from typing import Any

from benchmarks.suite import TASKS, qualify, verify_lock, visible
from examples.synthetic import matrix
from experiments.replay import replay
from outcomes import audit
from outcomes.records import Record, digest

HERE = Path(__file__).resolve().parent


def encode(data: Record) -> str:
    return json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"


def load(path: Path) -> Record:
    def unique(pairs: list[tuple[str, Any]]) -> Record:
        if len(dict(pairs)) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return dict(pairs)

    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object")
    return data


def html(summary: Record) -> str:
    if summary.get("record_kind") != "synthetic-template":
        raise ValueError("Only synthetic replay may be rendered")
    payload = (
        encode(summary)
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    return (
        (HERE / "experiments" / "report.html")
        .read_text(encoding="utf8")
        .replace("<!--EMBED-->", payload)
    )


def demo(incomplete: bool = False) -> dict[str, str]:
    frozen = verify_lock()
    export, index = matrix(incomplete=incomplete)
    summary = replay(audit(export, index))
    summary["manifest_digest"] = digest(frozen)
    summary["families"] = {
        k: v["family"] for k, v in frozen["tasks"].items() if k[0] in "AB"
    }
    return {
        "summary.json": encode(summary),
        "report.html": html(summary),
        "usage-details.json": encode(export),
        "index.json": encode(index),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("demo", help="Replay the synthetic matrix").add_argument(
        "--incomplete", action="store_true"
    )
    modes.add_parser("qualify", help="Check the locked fixtures in three clean passes")
    bundle = modes.add_parser("bundle", help="Export only the visible initial files")
    bundle.add_argument("task", choices=sorted(TASKS))
    bundle.add_argument("--enhanced", action="store_true")
    evidence = modes.add_parser(
        "audit", help="Audit an explicit local evidence pair as private JSON"
    )
    evidence.add_argument("--usage", type=Path, required=True)
    evidence.add_argument("--index", type=Path, required=True)
    for mode in modes.choices.values():
        mode.add_argument("--output", type=Path, help="New directory only")
    args = parser.parse_args(argv)
    now = datetime.now()
    out = args.output or (
        HERE
        / "reports"
        / ("maintenance" if args.mode == "qualify" else "usage")
        / now.strftime("%Y-%m")
        / now.strftime(f"%d-%H%M%S-%f-{args.mode}")
    )
    if args.mode == "bundle" and args.output is None:
        out = HERE / "reports" / "scratch" / f"{out.name}-{args.task}"
    try:
        if out.exists():
            raise ValueError("Output already exists. Choose a new directory.")
        if args.mode == "demo":
            files = demo(args.incomplete)
        elif args.mode == "audit":
            data = audit(load(args.usage), load(args.index))
            files = {"audit.json": encode(data)}
        elif args.mode == "bundle":
            verify_lock()
            files = visible(args.task, args.enhanced)
        else:
            lock = verify_lock()
            result = {
                "lock": digest(lock),
                "repeats": 3,
                "python": platform.python_version(),
                "platform": sys.platform,
                "timezone": list(time.tzname),
                "locale": locale.setlocale(locale.LC_ALL),
                "task_ms": {},
                "timeout_seconds_per_variant": 45,
                "node": subprocess.check_output(
                    ["node", "--version"], text=True, timeout=15
                ).strip(),
                "grades": {},
            }
            for key in sorted(TASKS, key=lambda k: (not k.startswith("D"), k)):
                start = time.monotonic_ns()
                result["grades"][key] = qualify(key)
                result["task_ms"][key] = (time.monotonic_ns() - start) // 1000000
                print(f"{key} passed", flush=True)
            files = {"qualification.json": encode(result)}
        out.mkdir(parents=True, exist_ok=False)
        for filename, text in files.items():
            with (out / filename).open("x", encoding="utf8", newline="\n") as stream:
                stream.write(text)
        print(out.resolve())
        return 0
    except (
        ValueError,
        OSError,
        RecursionError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"Evaluation error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

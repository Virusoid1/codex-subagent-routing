#!/usr/bin/env python3
"""Summarize local Codex subagent usage. No network or model calls."""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone, tzinfo
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from usage_data import collect, make_report, parse_time, validate_prices


def parse_zone(value: str) -> tzinfo:
    if value == "UTC":
        return timezone.utc
    if re.fullmatch(r"[+-]\d{2}:\d{2}", value):
        hours, minutes = map(int, value[1:].split(":"))
        if hours > 23 or minutes > 59:
            raise ValueError("Invalid timezone offset")
        return timezone(
            timedelta(minutes=(hours * 60 + minutes) * (-1 if value[0] == "-" else 1))
        )
    try:
        return ZoneInfo(value)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(
            "Timezone unavailable; use UTC or a fixed offset such as +08:00, or install tzdata"
        ) from exc


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument(
        "--codex-home",
        type=Path,
        default=Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))),
    )
    result.add_argument("--date", help="Calendar date YYYY-MM-DD; defaults to today")
    result.add_argument("--start", help="First included calendar date; requires --end")
    result.add_argument(
        "--end", help="Exclusive ending calendar date; requires --start"
    )
    result.add_argument(
        "--timezone",
        default="UTC",
        help="UTC (default), +08:00, or an installed IANA zone",
    )
    result.add_argument(
        "--as-of", help="Ignore later events; ISO timestamp with an explicit UTC offset"
    )
    result.add_argument(
        "--scope",
        choices=("child", "root", "all"),
        help="Defaults to all for HTML, child for other formats",
    )
    result.add_argument(
        "--root-thread", help="Restrict output to this thread and its descendants"
    )
    result.add_argument(
        "--model", action="append", help="Keep a model ID; repeat for multiple models"
    )
    result.add_argument(
        "--scan-all",
        action="store_true",
        help="Read all indexed logs instead of using index time hints",
    )
    result.add_argument(
        "--prices",
        type=Path,
        help="Optional model price JSON; rates per million tokens",
    )
    result.add_argument(
        "--details",
        action="store_true",
        help="Include thread/response IDs and source fingerprints in JSON",
    )
    result.add_argument(
        "--format", choices=("table", "json", "csv", "html"), default="table"
    )
    result.add_argument(
        "--metric",
        choices=("responses", "tokens", "total-tokens"),
        help="Initial HTML chart metric; tokens excludes cached input",
    )
    result.add_argument(
        "--show-effort",
        action="store_true",
        help="Initially split HTML model segments by reasoning effort",
    )
    result.add_argument(
        "--output",
        type=Path,
        help="Create a new report file outside Codex home; never overwrite",
    )
    result.add_argument(
        "--strict",
        action="store_true",
        help="Return exit code 3 when coverage has recorded gaps",
    )
    return result


def render(
    report: dict,
    output_format: str,
    *,
    metric: str = "responses",
    show_effort: bool = False,
) -> str:
    if output_format == "html":
        from usage_html import render_html

        return render_html(report, metric=metric, show_effort=show_effort)
    if output_format == "json":
        return json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False) + "\n"
    if output_format == "csv":
        stream = io.StringIO(newline="")
        fields = ["role", "context_model", "effort", *report["totals"]]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        # Spreadsheet applications interpret formula prefixes even in quoted CSV.
        for row in report["by_model"]:
            safe = {
                k: (
                    "'" + v
                    if isinstance(v, str)
                    and v.startswith(("=", "+", "-", "@", "\t", "\r", "\n"))
                    else v
                )
                for k, v in row.items()
            }
            writer.writerow(safe)
        return stream.getvalue()
    lines = [
        "Codex local usage (responses with recorded usage; not HTTP attempts)",
        f"Window: {report['window']['start_inclusive']} to {report['window']['end_exclusive']} (exclusive)",
        f"As of: {report['window']['as_of']}",
        f"Coverage: {report['coverage']['status']}",
        "",
        "Role    Model                 Effort   Threads  New  Responses  Compaction  Noncached tokens",
    ]
    for row in report["by_model"]:
        lines.append(
            f"{row['role']:<7} {row['context_model']:<21} {row['effort']:<8} "
            f"{row['active_threads']:>7} {row['new_threads']:>4} {row['responses']:>10} "
            f"{row['compaction_responses']:>11} {row['tokens_excluding_cached_input']:>17,}"
        )
    total = report["totals"]
    lines.extend(
        [
            "",
            f"Total: {total['responses']} responses, {total['active_threads']} distinct active threads, "
            f"{total['new_threads']} new threads, {total['observed_route_changes']} observed route changes.",
            "Estimated cost: "
            + (
                str(total["estimated_cost"])
                if total["estimated_cost"] is not None
                else "unknown"
            ),
            "Diagnostics: " + json.dumps(report["diagnostics"], sort_keys=True),
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        zone = parse_zone(args.timezone)
        as_of = parse_time(args.as_of) if args.as_of else datetime.now(timezone.utc)
        if args.date and (args.start or args.end):
            raise ValueError("Use --date or --start/--end, not both")
        if bool(args.start) != bool(args.end):
            raise ValueError("--start and --end must be used together")
        if args.start:
            first, last = date.fromisoformat(args.start), date.fromisoformat(args.end)
        else:
            first = (
                date.fromisoformat(args.date)
                if args.date
                else as_of.astimezone(zone).date()
            )
            last = first + timedelta(days=1)
        start = datetime.combine(first, datetime.min.time(), zone)
        end = datetime.combine(last, datetime.min.time(), zone)
        if args.details and args.format != "json":
            raise ValueError("--details requires --format json")
        if args.format != "html" and (args.metric or args.show_effort):
            raise ValueError("--metric and --show-effort require --format html")
        home = args.codex_home.resolve()
        target: Path | None = args.output.resolve() if args.output else None
        if target is not None:
            if target.is_relative_to(home):
                raise ValueError("Report output must be outside Codex home")
            if target.exists():
                raise ValueError("Report output already exists; choose a new filename")
        prices = None
        if args.prices:
            try:
                price_data = json.loads(args.prices.read_text(encoding="utf-8"))
            except RecursionError as exc:
                raise ValueError("Prices JSON is too deeply nested") from exc
            prices = validate_prices(price_data)
        snapshot = collect(
            home,
            start,
            end,
            as_of=as_of,
            scan_all=args.scan_all,
            root_thread=args.root_thread,
        )
        if target is not None and any(
            target == t.path.resolve() for t in snapshot.threads.values()
        ):
            raise ValueError(
                "Report output cannot be an indexed source log, even if that log is missing"
            )
        report = make_report(
            snapshot,
            scope=args.scope or ("all" if args.format == "html" else "child"),
            models=args.model,
            prices=prices,
            details=args.details,
        )
        rendered = render(
            report,
            args.format,
            metric=args.metric or "responses",
            show_effort=args.show_effort,
        )
        if target is not None:
            # Exclusive creation also protects indexed logs outside CODEX_HOME.
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8", newline="") as stream:
                stream.write(rendered)
        else:
            sys.stdout.write(rendered)
        if args.format == "csv":
            print(
                "Coverage: "
                + report["coverage"]["status"]
                + "; diagnostics: "
                + json.dumps(report["diagnostics"], sort_keys=True),
                file=sys.stderr,
            )
        return 3 if args.strict and report["coverage"]["status"] == "partial" else 0
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # KeyboardInterrupt and SystemExit stay uncaught.
        # The documented contract is exit 2 for unusable input or output, so an
        # unexpected failure is reported instead of escaping as a traceback.
        print(f"error: unexpected {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

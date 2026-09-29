"""Build a portable offline chart from aggregate usage only."""

from __future__ import annotations

import json
from pathlib import Path
from string import Template


METRICS = ("responses", "tokens_excluding_cached_input", "total_tokens")
SAFE_INTEGER = 2**53 - 1


def render_html(
    report: dict, *, metric: str = "responses", show_effort: bool = False
) -> str:
    if metric not in {"responses", "tokens", "total-tokens"}:
        raise ValueError("Unknown HTML chart metric")
    rows = [
        {key: row[key] for key in ("role", "context_model", "effort", *METRICS)}
        for row in report["by_model"]
    ]
    for field in METRICS:
        values = [row[field] for row in rows]
        if (
            any(type(v) is not int or not 0 <= v <= SAFE_INTEGER for v in values)
            or sum(values) > SAFE_INTEGER
        ):
            raise ValueError(
                "HTML chart counts must fit JavaScript's safe integer range"
            )
    # An allowlist keeps detailed response IDs, source fingerprints, and prices out
    # of this shareable aggregate report, even when the caller passes full JSON.
    payload = {
        "window": report["window"],
        "filters": {
            "scope": report["filters"]["scope"],
            "models": report["filters"]["models"],
            "subtree": bool(report["filters"]["root_thread"]),
        },
        "coverage": {
            "status": report["coverage"]["status"],
            "scan_all": report["coverage"]["scan_all"],
        },
        "diagnostics": report["diagnostics"],
        "rows": rows,
        "roles": [
            {
                key: row[key]
                for key in ("role", "active_threads", "compaction_responses")
            }
            for row in report["by_role"]
        ],
        "settings": {"metric": metric, "showEffort": show_effort},
    }
    serialized = json.dumps(payload, ensure_ascii=True, allow_nan=False)
    for char, escaped in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026")):
        serialized = serialized.replace(char, escaped)
    assets = Path(__file__).parent / "assets"
    return Template(
        (assets / "usage-report.html").read_text(encoding="utf-8")
    ).substitute(
        report_data=serialized,
        chart_script=(assets / "usage-chart.js").read_text(encoding="utf-8"),
    )

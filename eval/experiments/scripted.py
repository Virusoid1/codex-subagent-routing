"""Frozen v0.3.4 playbook. Only operator-owned, invented fixtures enter this module."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from benchmarks import suite
from examples.rehearsal import _record, _stop, construct, seal
from outcomes.records import Record, digest, require
from usage_data import TOKEN_FIELDS

from .contract import frozen
from .submissions import make_snapshot, validate_snapshot


def fixture(run_id: str, scope: str, case: str = "complete") -> Record:
    require(case in ("complete", "stop", "outage", "invalid"), "Unknown rehearsal case")
    lock = frozen()
    example = {"stop": "stopped", "outage": "before-review"}.get(case, "complete")
    b = construct(run_id, scope, example)
    if case == "outage":
        # Loss of the review capture closes the admission gate after one cell.
        for x in b["index"]["executions"][1:]:
            key = x["task_id"]
            _stop(x)
            b["captures"][key], _ = _record(
                lock, x, b["manifest"]["roster"][key], {}, "complete"
            )
        kept = {e["response_id"] for e in b["index"]["executions"][0]["links"]}
        b["usage"]["responses"] = [
            r for r in b["usage"]["responses"] if r["response_id"] in kept
        ]
    if case == "invalid":
        b["captures"]["A02-H"]["scripted_identity"]["worker"] = ["sample-small", "high"]
    if case == "stop":
        # Four explicitly metered responses at zero, not a missing subtree.
        first = b["index"]["executions"][0]
        ids = {r["response_id"] for r in first["links"]}
        for r in b["usage"]["responses"]:
            if r["response_id"] in ids:
                r.update(dict.fromkeys(TOKEN_FIELDS, 0))
    for x in b["index"]["executions"]:
        outcome = x["outcome"]
        if (
            outcome["parent_first_accepted"]
            and outcome["first_delivery_accepted"] is False
        ):
            # A scripted miss passes the public checks and fails private regression.
            key = x["task_id"]
            snaps = b["captures"][key]["snapshots"]
            for stage, ref in (
                ("first", "first_delivery_evidence_refs"),
                ("final", "acceptance_evidence_refs"),
            ):
                s = snaps[stage]
                snaps[stage] = make_snapshot(
                    lock, key, stage, "regression", s["captured_ms"], s["activity_refs"]
                )
                outcome[ref] = [digest(snaps[stage])]
    return seal(b)


def _public(files: dict[str, str]) -> list[str]:
    public = json.loads(files["basic.json"])
    with TemporaryDirectory(prefix="routing-public-") as tmp:
        folder = Path(tmp)
        for name, contents in files.items():
            require(
                Path(name).name == name and name not in (".", ".."), "Nonlocal fixture"
            )
            (folder / name).write_text(contents, encoding="utf8")
        env = {
            k: os.environ[k]
            for k in ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC")
            if k in os.environ
        }
        env.update(TMP=tmp, TEMP=tmp, TMPDIR=tmp, HOME=tmp, USERPROFILE=tmp)
        result = subprocess.run(
            [sys.executable, "-I", "-B", "check.py"],
            cwd=folder,
            env=env,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=45,
        )
        require(
            result.returncode in (0, 1) and bool(result.stdout),
            "Public check process failed",
        )
        failed = json.loads(result.stdout)
        require(
            isinstance(failed, list)
            and bool(failed) == bool(result.returncode)
            and all(
                isinstance(x, list) and len(x) == 2 and x[0] in public for x in failed
            ),
            "Public check result mismatch",
        )
        require(
            {p.name for p in folder.iterdir()} == set(files)
            and all(
                (folder / k).read_text(encoding="utf8") == v for k, v in files.items()
            ),
            "Public fixture modified",
        )
    require(not folder.exists(), "Temporary tree retained")
    return [x[0] for x in failed]


def play(
    lock: Record, key: str, c: Record, x: Record, prior: list[Record] | None = None
) -> list[Record]:
    """Execute only the supplied *local* scripted variants on fresh public copies."""
    task = x["benchmark_task_id"]
    entry = lock["tasks"][task]
    base = suite.visible(task)
    require(digest(base) == entry["visible"], "Public baseline changed")
    snapshots = c["snapshots"]
    for stage, snap in snapshots.items():
        validate_snapshot(lock, key, stage, snap)
    outcome = x["outcome"]
    variants = [("initial", snapshots["first"]["variant"])]
    if len(x["attempts"]) == 2:
        # A takeover follows a still-failing worker delivery, kept in the trace.
        repair = (
            "initial" if outcome["parent_rewrite"] else snapshots["final"]["variant"]
        )
        variants.append(("repair", repair))
    if outcome["parent_rewrite"]:
        variants.append(("correction", snapshots["final"]["variant"]))
    if prior is not None:
        require(
            isinstance(prior, list)
            and len(prior) == len(variants)
            and all(isinstance(p, dict) for p in prior),
            "Incomplete public receipts",
        )
    receipts: list[Record] = []
    (target,) = entry["allowed"]
    for activity, variant in variants:
        code = suite.variants(task)[variant]
        require(digest(code) == entry["snapshots"][variant], "Scripted patch drift")
        tree = {**base, target: code}
        require(suite.protected(task, base, tree), "Unexpected protected edit")
        if receipts:
            require(bool(receipts[-1]["failed"]), "Recovery after public success")
        if prior is None:
            failures = _public(tree)
        else:
            # Restore only hash-bound acknowledgements. Do not repeat public work.
            recovered = prior[len(receipts)].get("failed")
            if not isinstance(recovered, list):
                raise ValueError("Invalid recovered failures")
            failures = recovered
            checks = json.loads(base["basic.json"])
            require(
                all(isinstance(v, str) and v in checks for v in failures)
                and len(set(failures)) == len(failures),
                "Invalid recovered verdict",
            )
        if activity == "initial" and c["review_ms"] is not None:
            require(
                outcome["parent_first_accepted"] is (not failures),
                "Scripted review mismatch",
            )
        link = next(r for r in c["events"] if r["activity"] == activity)
        receipts.append(
            dict(
                activity=activity,
                evidence_ref=link["evidence_ref"],
                baseline=entry["visible"],
                patch=digest(code),
                tree=digest(tree),
                check_ids=list(json.loads(base["basic.json"])),
                failed=failures,
            )
        )
    if "final" in snapshots:
        require(
            receipts[-1]["patch"] == snapshots["final"]["hashes"][target],
            "Final patch drift",
        )
    if prior is not None:
        require(digest(prior) == digest(receipts), "Changed public evidence")
    return receipts

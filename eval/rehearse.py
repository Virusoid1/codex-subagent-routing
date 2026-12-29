"""Offline fixture rehearsal. There is no live mode, provider or worker dispatch."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import subprocess
import sys

from evidence import ROOT, _directory, _save, ingest
from experiments.contract import KIND, LOCK, WINDOW_MS, validate_id
from experiments.intake import _prepare
from experiments.reservations import Budget
from experiments.scripted import fixture, play
from outcomes.records import Record, digest, require
from routing_eval import load

MODES = ("clean", "interrupt", "resume", "stop", "outage", "invalid")
PAUSE = 4
MAX_UNITS = 40


def _audit(root: Path, dest: Path, bundle: Record) -> tuple[Record, int]:
    scope = bundle["manifest"]["scope"]
    source = dest / (scope + ".json")
    _save(dest, source.name, bundle)
    path, code = ingest(root, source, digest(bundle))
    report = load(path / "report.json")
    require(
        report["bundle_digest"] == digest(bundle) and report["record_kind"] == KIND,
        "Wrong intake receipt",
    )
    return report, code


def _prefix(pilot: Record, full: Record) -> None:
    def common(data: Record) -> Record:
        return {
            k: v
            for k, v in data["manifest"].items()
            if k not in ("run_id", "scope", "sequence", "roster")
        }

    require(
        digest(common(pilot)) == digest(common(full)), "Environment or protocol drift"
    )
    ids = pilot["manifest"]["sequence"]
    require(
        len(ids) == 12 and full["manifest"]["sequence"][:12] == ids,
        "Pilot sequence drift",
    )
    for k in ids:
        require(
            pilot["manifest"]["roster"][k] == full["manifest"]["roster"][k]
            and digest(pilot["captures"][k]) == digest(full["captures"][k]),
            "Pilot capture drift",
        )
    require(
        digest(pilot["index"]["executions"])
        == digest(full["index"]["executions"][:12]),
        "Pilot execution drift",
    )
    responses = pilot["usage"]["responses"]
    require(
        digest(responses) == digest(full["usage"]["responses"][: len(responses)]),
        "Pilot charge drift",
    )


def _receipt(
    lock: Record, b: Record, row: Record, i: int, prior: Record | None
) -> Record:
    key = row["id"]
    charges = row["charges"]
    amount = row["known"]
    if amount is None:
        raise ValueError("Unpriced receipt")
    require(
        amount == int(amount)
        and 0 <= amount <= MAX_UNITS
        and all(c["estimate"] is not None for c in charges),
        "Unbounded scripted expense",
    )
    c = b["captures"][key]
    if prior is not None:
        require(
            isinstance(prior, dict) and isinstance(prior.get("deliveries"), list),
            "Missing checkpoint evidence",
        )
    deliveries = play(
        lock,
        key,
        c,
        b["index"]["executions"][i],
        prior["deliveries"] if prior is not None else None,
    )
    return dict(
        cell=key,
        capture=digest(c),
        response_ids=[r["response_id"] for r in charges],
        charges=digest(charges),
        known=int(amount),
        elapsed_ms=row["elapsed_ms"],
        deliveries=deliveries,
    )


def _checkpoint(
    run_id: str, b: Record, budget: Budget, receipts: list[Record]
) -> Record:
    return dict(
        run_id=run_id,
        record_kind=KIND,
        lock=LOCK,
        live_authorized=False,
        case="crash_after_receipt",
        pilot_pin=digest(b),
        pending=receipts[-1]["cell"],
        budget=budget.snapshot(),
        receipts=receipts,
    )


def _restore(root: Path, run_id: str, pin: str | None) -> Record:
    require(pin is not None, "Supply the independently retained checkpoint digest")
    path = root / run_id[:7] / (run_id[8:] + "-drill") / "checkpoint.json"
    require(path.resolve() == path.absolute(), "Unexpected checkpoint path")
    data = load(path)
    require(
        digest(data) == pin
        and data.get("run_id") == run_id
        and isinstance(data.get("receipts"), list)
        and len(data["receipts"]) == PAUSE
        and all(isinstance(item, dict) for item in data["receipts"]),
        "Unverified checkpoint",
    )
    return data


def stable(report: Record) -> Record:
    """Exclude only run-specific labels and the hashes that include those labels."""
    return {
        k: v
        for k, v in report.items()
        if k not in ("run_id", "bundle_digest", "digests")
    }


def _summary(report: Record, budget: Budget, receipts: list[Record]) -> Record:
    state = budget.snapshot()
    ids = [k for r in receipts for k in r["response_ids"]]
    charges = [r for row in report["rows"] for r in row["charges"]]
    require(
        ids == [r["response_id"] for r in charges] and len(set(ids)) == len(ids),
        "Repeated or missing charge",
    )
    for receipt, row in zip(receipts, report["rows"], strict=False):
        require(
            receipt["cell"] == row["id"]
            and receipt["capture"] == row["capture_digest"],
            "Changed capture",
        )
        deliveries = receipt["deliveries"]
        if len(deliveries) == 3:
            # The scripted pre-takeover retry repeats the first tree. Both
            # public receipts must match its independently graded snapshot.
            initial, retry, _ = deliveries
            require(
                initial["tree"] == retry["tree"]
                and initial["check_ids"] == retry["check_ids"]
                and sorted(initial["failed"]) == sorted(retry["failed"]),
                "Inconsistent intermediate repair",
            )
        for stage, grade in row["grades"].items():
            observed = receipt["deliveries"][0 if stage == "first" else -1]
            expected = [k for k in grade["failed"] if k.startswith("public-")]
            require(
                set(observed["check_ids"])
                == {k for k in grade["check_ids"] if k.startswith("public-")}
                and sorted(observed["failed"]) == sorted(expected),
                "Public and private check results disagree",
            )
    summary = report["summary"]
    require(
        sum(r["known"] for r in receipts) == summary["known"]
        and len(receipts) == summary["started"],
        "Unreconciled work",
    )
    require(
        state["elapsed_ms"] == sum(r["elapsed_ms"] for r in receipts),
        "Unreconciled time",
    )
    require(state["known_spent"] == summary["known"], "Known subtotal mismatch")
    if state["spent"] is not None:
        require(summary["known"] == state["spent"], "Unreconciled spend")
    return dict(
        run_id=report["run_id"],
        report_digest=digest(report),
        stable_digest=digest(stable(report)),
        input_digest=report["bundle_digest"],
        summary=summary,
        budget=state,
        response_count=len(ids),
    )


def rehearse(
    root: Path, run_id: str, mode: str, pin: str | None = None
) -> tuple[Path, int]:
    require(mode in MODES, "Unknown synthetic rehearsal")
    validate_id(run_id)
    require(
        len(run_id) <= 65 and (mode == "resume" or pin is None),
        "Invalid rehearsal arguments",
    )
    checkpoint = _restore(root, run_id, pin) if mode == "resume" else None
    # One exclusive ID for every start mode. Only a verified restart has its
    # own destination. An interrupted ID cannot be reissued as a clean run.
    dest = _directory(root, run_id, "recovered" if checkpoint else "drill")
    case = mode if mode in ("stop", "outage", "invalid") else "complete"
    pilot = fixture(run_id + "-pilot", "pilot", case)
    if mode == "invalid":
        # Persist the rejection even though no public or private check may run.
        _audit(root, dest, pilot)
        raise ValueError("Invalid identity unexpectedly admitted")
    lock, ledger = _prepare(pilot)
    sequence = ["-".join(pair) for pair in lock["cells"]]
    budget = Budget(sequence, 125 if mode == "stop" else 36 * MAX_UNITS, 36 * WINDOW_MS)
    receipts: list[Record] = []
    result: Record = dict(
        record_kind=KIND,
        mode=mode,
        lock=LOCK,
        live_authorized=False,
        model_calls=0,
        simulated_containment=True,
        host_containment="unverified",
        checkpoint_pin=pin,
        restored=PAUSE if checkpoint else 0,
        receipts=receipts,
    )

    pilot_rows = None
    for scope in ("pilot", "full"):
        if scope == "pilot":
            bundle = pilot
            start = 0
        else:
            bundle = fixture(run_id + "-full", "full")
            _prefix(pilot, bundle)
            lock, ledger = _prepare(bundle)
            start = 12
        for i, row in enumerate(ledger["rows"][start:], start):
            key = row["id"]
            # True here is a fixture variable. The host decision is always closed.
            admitted = budget.reserve(key, MAX_UNITS, WINDOW_MS, contained=True)
            require(admitted == row["started"], "Admission differs from fixture")
            if not admitted:
                require(
                    budget.snapshot()["stop"]
                    and not any(r["started"] for r in ledger["rows"][i:]),
                    "Stopped ledger admitted work",
                )
                break
            if mode != "outage" and (
                row["incurred_cost"] is None or row["identity_gaps"]
            ):
                budget.settle(
                    key,
                    None,
                    row["elapsed_ms"],
                    subtotal=int(row["known"]) if row["known"] is not None else None,
                )
                _save(dest, "failed-budget.json", budget.snapshot())
                raise ValueError("Missing participant or spending evidence")
            prior = checkpoint["receipts"][i] if checkpoint and i < PAUSE else None
            receipt = _receipt(lock, bundle, row, i, prior)
            _save(dest, f"cell-{i + 1:02}.json", receipt)
            receipts.append(receipt)
            if i + 1 == PAUSE and (checkpoint or mode == "interrupt"):
                state = _checkpoint(run_id, bundle, budget, receipts)
                if mode == "interrupt":
                    _save(dest, "checkpoint.json", state)
                    return dest, 3
                require(
                    digest(state) == pin,
                    "Inconsistent receipt or outstanding reservation",
                )
            if mode == "outage":
                require(
                    not budget.settle(
                        key, None, receipt["elapsed_ms"], subtotal=receipt["known"]
                    ),
                    "Incomplete spend accepted",
                )
            else:
                require(
                    budget.settle(key, receipt["known"], receipt["elapsed_ms"]),
                    "Budget overrun",
                )

        report, code = _audit(root, dest, bundle)
        result[scope] = _summary(report, budget, receipts)
        _save(dest, scope + "-gate.json", result[scope])
        if mode in ("stop", "outage"):
            require(
                code == 3 and budget.snapshot()["stop"] and report["analysis"] is None,
                "Partial rehearsal passed the pilot",
            )
            break
        require(
            code == 0
            and not budget.snapshot()["active"]
            and not budget.snapshot()["stop"]
            and report["summary"]["capability_decided"] == len(ledger["rows"]),
            "Incomplete rehearsal cannot continue",
        )
        if scope == "pilot":
            require(report["analysis"] is None, "Pilot comparison leak")
            pilot_rows = digest(report["rows"])
        else:
            require(
                digest(report["rows"][:12]) == pilot_rows
                and report["analysis"] is not None,
                "Pilot replay mismatch",
            )
    result["stable_digest"] = digest(
        dict(
            receipts=receipts,
            stages={
                s: result[s]["stable_digest"] for s in ("pilot", "full") if s in result
            },
            budget=budget.snapshot(),
        )
    )
    _save(dest, "result.json", result)
    return dest, 3 if mode in ("stop", "outage") else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("--run-id")
    parser.add_argument("--digest")
    args = parser.parse_args(argv)
    if args.mode == "resume" and not args.run_id:
        parser.error("resume requires the original --run-id")
    run_id = args.run_id or datetime.now().strftime("%Y-%m-%d-%H%M%S-%f-v034")
    try:
        path, exit_code = rehearse(ROOT, run_id, args.mode, args.digest)
        print(path)
        if args.mode == "interrupt":
            print(run_id)
            print(digest(load(path / "checkpoint.json")))
        return exit_code
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Rehearsal failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

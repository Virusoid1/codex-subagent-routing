"""Deterministic R3 rehearsal ledger. All units and milliseconds are fictional."""

from __future__ import annotations

from dataclasses import dataclass
import re


def _amount(value: object) -> bool:
    return type(value) is int and value >= 0


@dataclass
class _Cell:
    max_units: int
    max_ms: int
    reported: bool = False
    minimum: int = 0
    units: int | None = None
    elapsed_ms: int | None = None

    @property
    def complete(self) -> bool:
        return self.units is not None and self.elapsed_ms is not None


class Budget:
    """Apply serialized events in frozen admission order, with overlapping cells.

    IDs include the frozen route suffix (-T, -M or -H). Caps and amounts
    are nonnegative integers. Time is additive cell time. Only actual
    exhaustion or a failed check latches a stop, even if all capacity is held.
    """

    def __init__(self, sequence: list[str], unit_cap: int, time_cap_ms: int):
        if (
            type(sequence) is not list
            or not sequence
            or any(
                type(key) is not str or not re.fullmatch(r"\S+-[TMH]", key)
                for key in sequence
            )
            or len(set(sequence)) != len(sequence)
        ):
            raise ValueError("Expected unique, ordered task-route IDs")
        if not _amount(unit_cap) or not _amount(time_cap_ms):
            raise ValueError("Expected nonnegative integer caps")
        self._sequence = tuple(sequence)
        self._unit_cap = unit_cap
        self._time_cap_ms = time_cap_ms
        self._cells: dict[str, _Cell] = {}
        self._entries: list[dict] = []
        self._spent = self._elapsed = 0
        self._stop = self._exhausted()

    def _exhausted(self) -> str | None:
        if self._spent >= self._unit_cap:
            return "units_exhausted"
        if self._elapsed >= self._time_cap_ms:
            return "time_exhausted"
        return None

    def _held(self) -> tuple[int, int]:
        return (
            sum(
                max(0, c.max_units - c.minimum)
                for c in self._cells.values()
                if c.units is None
            ),
            sum(c.max_ms for c in self._cells.values() if c.elapsed_ms is None),
        )

    def _record(self, op: str, cell: str, reason: str | None, **data: object) -> bool:
        self._stop = self._stop or reason or self._exhausted()
        self._entries.append(
            {
                "op": op,
                "cell": cell if type(cell) is str else None,
                "ok": reason is None,
                "reason": reason,
                "stop": self._stop,
                **data,
            }
        )
        return reason is None

    def reserve(
        self,
        cell: str,
        max_units: int | None,
        max_ms: int | None,
        *,
        captured: bool = True,
        stable: bool = True,
        contained: bool = True,
    ) -> bool:
        """Admit exactly the next cell only if both maximum exposures fit."""
        index = len(self._cells)
        expected = self._sequence[index] if index < len(self._sequence) else None
        held, held_ms = self._held()
        reason = None
        if self._stop:
            reason = "stopped"
        elif type(cell) is not str or cell != expected:
            reason = "sequence_mismatch"
        elif captured is not True:
            reason = "missing_capture"
        elif stable is not True:
            reason = "drift"
        elif contained is not True:
            reason = "containment_lost"
        elif max_units is None or max_ms is None:
            reason = "unknown_maximum"
        elif not _amount(max_units) or not _amount(max_ms):
            reason = "invalid_maximum"
        elif self._spent + held + max_units > self._unit_cap:
            reason = "unit_limit"
        elif self._elapsed + held_ms + max_ms > self._time_cap_ms:
            reason = "time_limit"
        else:
            self._cells[cell] = _Cell(max_units, max_ms)
        return self._record(
            "reserve",
            cell,
            reason,
            expected=expected,
            max_units=max_units if _amount(max_units) else None,
            max_ms=max_ms if _amount(max_ms) else None,
            captured=captured is True,
            stable=stable is True,
            contained=contained is True,
        )

    def settle(
        self,
        cell: str,
        units: int | None,
        elapsed_ms: int | None,
        *,
        subtotal: int | None = None,
    ) -> bool:
        """Book actuals once per dimension, including overruns, even after stop.

        Missing dimensions retain their holds. A later report may supply them
        while omitting or repeating the previously recorded value. False signals
        incomplete, invalid or over-limit evidence, not a rollback of actuals.
        """
        item = self._cells.get(cell) if type(cell) is str else None
        invalid = any(v is not None and not _amount(v) for v in (units, elapsed_ms))
        if not _amount(units):
            units = None
        if not _amount(elapsed_ms):
            elapsed_ms = None
        if item is None:
            return self._record(
                "settle", cell, "not_active", units=units, elapsed_ms=elapsed_ms
            )
        if subtotal is not None:
            if not _amount(subtotal) or units is not None or item.reported:
                return self._record(
                    "settle",
                    cell,
                    "invalid_subtotal",
                    subtotal=subtotal if _amount(subtotal) else None,
                )
            item.minimum = subtotal
        if item.complete:
            changed_units = units is not None and units != item.units
            changed_ms = elapsed_ms is not None and elapsed_ms != item.elapsed_ms
            reason: str | None = (
                "late_conflict"
                if changed_units or changed_ms
                else (
                    "duplicate_actuals"
                    if not invalid and units is not None and elapsed_ms is not None
                    else "incomplete_duplicate"
                )
            )
            return self._record(
                "settle",
                cell,
                reason,
                units=units,
                elapsed_ms=elapsed_ms,
                disputed_units=changed_units,
                disputed_ms=changed_ms,
                added_units=0,
                added_ms=0,
            )
        if (
            (units is not None and units < item.minimum)
            or (item.units is not None and units is not None and item.units != units)
            or (
                item.elapsed_ms is not None
                and elapsed_ms is not None
                and item.elapsed_ms != elapsed_ms
            )
        ):
            return self._record(
                "settle",
                cell,
                "conflicting_actuals",
                units=units,
                elapsed_ms=elapsed_ms,
            )

        item.reported = True
        added_ms = 0
        added_units = subtotal if subtotal is not None else 0
        if item.units is None and units is not None:
            item.units = units
            added_units = units - item.minimum
        if item.elapsed_ms is None and elapsed_ms is not None:
            item.elapsed_ms = elapsed_ms
            added_ms = elapsed_ms
        self._spent += added_units
        self._elapsed += added_ms

        reason = None
        if invalid:
            reason = "invalid_actuals"
        elif item.minimum > item.max_units or (
            item.units is not None and item.units > item.max_units
        ):
            reason = "unit_overrun"
        elif item.elapsed_ms is not None and item.elapsed_ms > item.max_ms:
            reason = "time_overrun"
        elif item.units is None:
            reason = "unknown_spend"
        elif item.elapsed_ms is None:
            reason = "unknown_time"
        return self._record(
            "settle",
            cell,
            reason,
            units=units,
            elapsed_ms=elapsed_ms,
            subtotal=subtotal,
            added_units=added_units,
            added_ms=added_ms,
        )

    def snapshot(self) -> dict:
        """Return detached evidence, separating known subtotals from unknown totals."""
        held, held_ms = self._held()
        active = {k: c for k, c in self._cells.items() if not c.complete}
        unknown_units = [k for k, c in active.items() if c.reported and c.units is None]
        unknown_ms = [
            k for k, c in active.items() if c.reported and c.elapsed_ms is None
        ]
        for entry in self._entries:
            if entry.get("disputed_units") and entry["cell"] not in unknown_units:
                unknown_units.append(entry["cell"])
            if entry.get("disputed_ms") and entry["cell"] not in unknown_ms:
                unknown_ms.append(entry["cell"])
        return {
            "kind": "synthetic-rehearsal",
            "sequence": list(self._sequence),
            "unit_cap": self._unit_cap,
            "time_cap_ms": self._time_cap_ms,
            "spent": None if unknown_units else self._spent,
            "elapsed_ms": None if unknown_ms else self._elapsed,
            "known_spent": self._spent,
            "known_elapsed_ms": self._elapsed,
            "unknown_units": unknown_units,
            "unknown_ms": unknown_ms,
            "reserved": held,
            "reserved_ms": held_ms,
            "active": list(active),
            "stop": self._stop,
            "entries": [entry.copy() for entry in self._entries],
        }

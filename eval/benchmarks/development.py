"""Small synthetic problems for development only."""

from .tasks import Task


SOURCES = {
    "D01": "def solve(ms):\n    return ms / 1000\n",
    "D02": """def solve(lines):
    result = []
    for line in lines:
        try:
            result.append(int(line))
        except ValueError:
            continue
    return result
""",
    "D03": """def solve(value):
    return {"id": str(value), "active": value > 0}
""",
    "D04": """def solve(ledger):
    if any(amount is None for amount in ledger):
        return None
    return sum(ledger)
""",
}


def cases():
    results = {}
    definitions = [
        (
            "D01",
            "units",
            "Convert milliseconds to seconds without losing fractions.",
            "/ 1000",
            "/ 100",
            "// 1000",
            "/ 1024",
            [(1000, 1.0)],
            [(2000, 2.0), (250, 0.25)],
        ),
        (
            "D02",
            "batch",
            "Retain valid integers on both sides of invalid lines, in order.",
            "continue",
            "break",
            "return []",
            "result.append(0)",
            [(["?", "2"], [2])],
            [(["1", "?", "3"], [1, 3]), (["-4"], [-4])],
        ),
        (
            "D03",
            "adapter",
            "Supply a string id and an active flag for positive values only.",
            '"id": str(value), "active": value > 0',
            '"key": str(value)',
            '"id": value, "active": True',
            '"id": str(value), "active": value >= 0',
            [(3, dict(id="3", active=True))],
            [(0, dict(id="0", active=False)), (-2, dict(id="-2", active=False))],
        ),
        (
            "D04",
            "interruption",
            "Keep incomplete attempt totals unknown. Count zero as a real amount.",
            "amount is None",
            "False",
            "not amount",
            "amount == 0",
            [([1, None], None)],
            [([0, 4], 4), ([3, None], None), ([9, 2], 11)],
        ),
    ]
    for key, family, brief, original, base, one, two, basic, hidden in definitions:
        results[key] = Task(
            family,
            brief,
            "solution.py",
            "solve",
            (original, base),
            (original, one),
            (original, two),
            basic,
            hidden,
            origin="authored",
        )
    return results

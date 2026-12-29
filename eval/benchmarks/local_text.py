"""Independent search and terminal diagnostics for offline qualification."""

from .challenges import Challenge
from .tasks import Task


FILES = {
    "A02": {
        "snippets.py": """from search_index import index_line


def solve(spec):
    query = spec["query"].strip().casefold()
    if not query:
        return None
    for row, line in enumerate(spec["lines"]):
        text, positions = index_line(line)
        start = text.find(query)
        if start < 0:
            continue
        stop = start + len(query)
        left, right = positions[start], positions[stop - 1] + 1
        radius = spec.get("context", 8)
        base = max(0, left - radius)
        return {
            "row": row,
            "snippet": line[base:right + radius],
            "span": [left - base, right - base],
        }
    return None
""",
        "search_index.py": """def index_line(line):
    parts = []
    positions = []
    for i, char in enumerate(line):
        part = char.casefold()
        parts.append(part)
        positions.extend([i] * len(part))
    return "".join(parts), positions
""",
    },
    "A03": {
        "status_row.py": r"""from screen_cells import take_prefix


COLORS = {"warn": "\x1b[33m", "fail": "\x1b[31m"}
RESET = "\x1b[0m"


def solve(spec):
    remaining = spec["columns"]
    output = []
    for level, label in spec["segments"]:
        prefix, used = take_prefix(label, remaining)
        color = COLORS.get(level, "") if spec.get("color", True) else ""
        if color and prefix:
            output.append(color)
        output.append(prefix)
        remaining -= used
        clipped = len(prefix) < len(label)
        if color and used:
            output.append(RESET)
        if clipped:
            break
    return "".join(output)
""",
        "screen_cells.py": """from unicodedata import east_asian_width


def take_prefix(label, limit):
    used = 0
    for i, char in enumerate(label):
        width = 2 if east_asian_width(char) in ("W", "F") else 1
        if used + width > limit:
            return label[:i], used
        used += width
    return label, used
""",
    },
}


def _hit(line, query, context, snippet, left, right):
    return (
        dict(lines=[line], query=query, context=context),
        dict(row=0, snippet=snippet, span=[left, right]),
    )


def _row(columns, segments, expected, **options):
    return dict(columns=columns, segments=segments, **options), expected


_SPAN = "left, right = positions[start], positions[stop - 1] + 1"
_CLOSE = "if color and used:"
TASKS = {
    "A02": Task(
        family="search-highlight",
        brief=(
            "The first search result sometimes highlights the wrong characters "
            "in the preview. Restore the highlight and surrounding context while "
            "preserving case-insensitive search and snippet-relative spans. Highlight whole original characters even when a match covers part of an expansion."
        ),
        source="snippets.py",
        probe="solve",
        origin="authored",
        initial=(_SPAN, "left, right = start, stop"),
        wrong1=(_SPAN, "left, right = positions[start], positions[start] + len(query)"),
        wrong2=(
            _SPAN,
            "left, right = positions[start], positions[start] + len(spec['query'].strip())",
        ),
        basic=[
            _hit("Straße Nord", "nord", 2, "e Nord", 2, 6),
            _hit("red FOX!", "fox", 1, " FOX!", 1, 4),
        ],
        hidden=[
            _hit("a Maß!", "MASS", 1, " Maß!", 1, 4),
            _hit("ß-", "s", 0, "ß", 0, 1),
            _hit("gross sale", " groß ", 0, "gross", 0, 5),
            _hit("ﬃle data", "le", 1, "ﬃle ", 1, 3),
            (dict(lines=["archive", "open"], query="closed"), None),
            (
                dict(lines=["one", "Two"], query="two"),
                dict(row=1, snippet="Two", span=[0, 3]),
            ),
        ],
    ),
    "A03": Task(
        family="terminal-style",
        brief=(
            "A status line sometimes wraps on a narrow terminal despite clipping. "
            "Keep as much text as fits. Preserve segment styling, existing reset "
            "sequences and plain output mode."
        ),
        source="status_row.py",
        probe="solve",
        origin="authored",
        initial=("remaining -= used", "remaining -= len(prefix)"),
        wrong1=(_CLOSE, "if (color and used) or clipped:"),
        wrong2=(_CLOSE, "if color and used and (not clipped or not remaining):"),
        basic=[
            _row(4, [["info", "界"], ["warn", "end"]], "界\x1b[33men\x1b[0m"),
            _row(6, [["fail", "ERR"], ["info", " 42"]], "\x1b[31mERR\x1b[0m 42"),
        ],
        hidden=[
            _row(3, [["info", ">"], ["fail", "A界"]], ">\x1b[31mA\x1b[0m"),
            _row(2, [["info", "loading"]], "lo"),
            _row(5, [["info", "A界"], ["info", "xyz"]], "A界xy"),
            _row(3, [["warn", "界x"], ["info", "!"]], "\x1b[33m界x\x1b[0m"),
        ],
        extra=_row(2, [["warn", "queued"]], "qu", color=False),
    ),
}

CHALLENGES = {
    "A02": Challenge(
        alternative=(
            _SPAN,
            "left, right = min(positions[start:stop]), max(positions[start:stop]) + 1",
        ),
        regression=("text.find(query)", "text.rfind(query)"),
        boundary=("if start < 0:", "if start <= 0:"),
        checks={
            "first-hit": _hit("aB baB", "b", 1, "aB ", 1, 2),
            "line-start": _hit("ßeta", "SS", 0, "ß", 0, 1),
        },
    ),
    "A03": Challenge(
        alternative=(_CLOSE, "if prefix and color:"),
        regression=(' if spec.get("color", True) else ""', ""),
        boundary=(_CLOSE, "if color and (used or remaining == 0):"),
        checks={
            "plain-mode": _row(8, [["fail", "lost"]], "lost", color=False),
            "exact-fit": _row(2, [["info", "忙"], ["warn", "late"]], "忙"),
        },
    ),
}

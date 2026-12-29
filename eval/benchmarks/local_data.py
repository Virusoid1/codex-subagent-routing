"""Operator definitions for the support dashboard and static site fixtures."""

from .challenges import Challenge
from .tasks import Task


FILES = {
    "A05": {
        "support_board.py": '''from contextlib import closing

from helpdesk_store import load_snapshot


def solve(spec):
    with closing(load_snapshot(spec)) as db:
        row = db.execute("""
            SELECT COUNT(DISTINCT t.id), COUNT(n.id)
            FROM tickets t LEFT JOIN notes n ON n.ticket = t.id
            WHERE t.queue = ? AND t.status = 'open' AND t.created <= ?
        """, (spec["queue"], spec["as_of"])).fetchone()
    return {"tickets": row[0], "notes": row[1]}
''',
        "helpdesk_store.py": '''import sqlite3


def load_snapshot(spec):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE tickets(id INTEGER PRIMARY KEY, requester TEXT NOT NULL,
                             queue TEXT, status TEXT, created INTEGER);
        CREATE TABLE notes(id INTEGER PRIMARY KEY, ticket INTEGER REFERENCES tickets);
    """)
    with db:
        db.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?)", spec["tickets"])
        db.executemany("INSERT INTO notes(ticket) VALUES (?)", [(i,) for i in spec["notes"]])
    return db
''',
    },
    "A06": {
        "site_build.py": """from page_layout import render


def solve(spec):
    cache = {}
    pages = []
    builds = 0
    for job in spec:
        source = job["template"]
        title = job["title"]
        locale = job.get("locale", "en")
        key = (source, title, locale)
        if key not in cache:
            cache[key] = render(source, title, locale)
            builds += 1
        pages.append(cache[key])
    return {"pages": pages, "builds": builds}
""",
        "page_layout.py": """from html import escape
from string import Template


def render(source, title, locale):
    return Template(source).substitute(title=escape(title), lang=escape(locale))
""",
    },
}


def _board(tickets, notes, count, total):
    return (
        dict(queue="web", as_of=10, tickets=tickets, notes=notes),
        dict(tickets=count, notes=total),
    )


def _site(template, jobs, pages, builds):
    return (
        [dict(template=template, title=title, locale=lang) for title, lang in jobs],
        dict(pages=pages, builds=builds),
    )


_COUNT = "COUNT(DISTINCT t.id)"
_KEY = "key = (source, title, locale)"
TASKS = {
    "A05": Task(
        "support-dashboard",
        "The support board sometimes shows more open tickets than the queue contains. "
        "Report open tickets created by the inclusive cutoff in the selected queue "
        "and the total number of notes attached to those tickets.",
        "support_board.py",
        "solve",
        (_COUNT, "COUNT(t.id)"),
        (_COUNT, "COUNT(DISTINCT t.requester)"),
        ("LEFT JOIN", "INNER JOIN"),
        [
            _board([[7, "Jo", "web", "open", 4]], [7, 7], 1, 2),
            _board([[2, "Li", "web", "open", 8]], [2], 1, 1),
        ],
        [
            _board(
                [[3, "Bo", "web", "open", 1], [6, "Bo", "web", "open", 7]],
                [3, 3, 3, 6],
                2,
                4,
            ),
            _board(
                [[4, "Jo", "web", "open", 2], [8, "Mo", "app", "open", 5]], [8], 1, 0
            ),
            _board([[9, "Li", "web", "open", 11]], [9], 0, 0),
        ],
        _board(
            [[1, "Ana", "web", "open", 2], [2, "Ana", "web", "open", 3]], [1, 2], 2, 2
        ),
        origin="authored",
    ),
    "A06": Task(
        "incremental-site",
        "An incremental site build sometimes publishes a previous page. Return the "
        "rendered pages in request order. Keep accurate build counts, reuse results "
        "for equivalent requests and preserve HTML escaping. Count distinct render requests even when their output matches. Implicit and explicit defaults are equivalent.",
        "site_build.py",
        "solve",
        (_KEY, 'key = "/".join((source, title, locale))'),
        (_KEY, "key = (source, title)"),
        (_KEY, "key = (source, len(title), locale)"),
        [
            (
                [
                    dict(template="/$title", title="news/x", locale="en"),
                    dict(template="/$title/news", title="x", locale="en"),
                ],
                dict(pages=["/news/x", "/x/news"], builds=2),
            ),
            _site("$title", [("Map", "fr"), ("Map", "fr")], ["Map", "Map"], 1),
        ],
        [
            _site(
                "$lang/$title",
                [("FAQ", "en"), ("FAQ", "de"), ("FAQ", "en")],
                ["en/FAQ", "de/FAQ", "en/FAQ"],
                2,
            ),
            _site("$title", [("A&B", "en"), ("Top", "en")], ["A&amp;B", "Top"], 2),
            _site("fixed", [("x", "en"), ("x", "fr")], ["fixed", "fixed"], 2),
            (
                [
                    dict(template="$title/a", title="b"),
                    dict(template="$title", title="a/b"),
                ],
                dict(pages=["b/a", "a/b"], builds=2),
            ),
            (
                [dict(template="a", title="bc"), dict(template="ab", title="c")],
                dict(pages=["a", "ab"], builds=2),
            ),
            (
                [
                    dict(template="$title", title="Hi"),
                    dict(template="[$title]", title="Hi"),
                    dict(template="$title", title="Hi", locale="en"),
                ],
                dict(pages=["Hi", "[Hi]", "Hi"], builds=2),
            ),
        ],
        origin="authored",
    ),
}

CHALLENGES = {
    "A05": Challenge(
        (_COUNT, "COUNT(DISTINCT t.rowid)"),
        (" AND t.status = 'open'", ""),
        ("t.created <= ?", "t.created < ?"),
        {
            "closed-ticket": _board([[5, "Ali", "web", "closed", 3]], [5], 0, 0),
            "at-cutoff": _board([[8, "May", "web", "open", 10]], [8], 1, 1),
        },
    ),
    "A06": Challenge(
        (_KEY, "key = (locale, source, title)"),
        ('source = job["template"]', 'source = job["template"].strip()'),
        ("if key not in cache:", "if not cache.get(key):"),
        {
            "whitespace": _site("  $title\n", [("Docs", "en")], ["  Docs\n"], 1),
            "empty-page": _site("$title", [("", "es"), ("", "es")], ["", ""], 1),
        },
    ),
}

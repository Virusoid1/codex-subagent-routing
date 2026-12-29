"""Authored application and test runner diagnostics for offline evaluation."""

from .challenges import Challenge
from .tasks import Task


_DISPATCH = """    selected = None
    for mount, store, key in matches:
        if selected is None:
            selected = mount
        if mount != selected:
            break
        response = lookup(stores[store], key)
        if response["status"] != 404:
            return response"""

_SELECT = """    slots = {test["name"]: i for i, test in enumerate(module["tests"])}
    return [slots[name] for name, marks in discover(module)
            if marker is None or marker in marks]"""

FILES = {
    "B03": {
        "page_server.py": f"""from site_map import routes, lookup


def solve(spec):
    stores = spec["stores"]
    path = spec["url"].partition("?")[0]
    matches = routes(spec["layers"], path)
{_DISPATCH}
    return {{"status": 404, "body": ""}}
""",
        "site_map.py": """def routes(layers, path):
    parts = tuple(filter(None, path.split("/")))
    for size in range(len(parts), -1, -1):
        mount = "/" + "/".join(parts[:size])
        key = "/".join(parts[size:]) or "index"
        for layer in reversed(layers):
            if mount in layer:
                yield mount, layer[mount], key


def lookup(store, key):
    if key not in store:
        return {"status": 404, "body": ""}
    if store[key] is None:
        return {"status": 410, "body": ""}
    return {"status": 200, "body": store[key]}
""",
    },
    "B04": {
        "suite_runner.py": f"""from collection_index import discover
from case_engine import execute


def select(module, marker):
{_SELECT}


def solve(spec):
    results = []
    for path, module in sorted(spec["modules"].items()):
        slots = select(module, spec.get("marker"))
        if slots:
            results.extend(execute(path, module, slots))
    return results
""",
        "collection_index.py": """def discover(module):
    shared = set(module.get("marks", []))
    for test in sorted(module["tests"], key=lambda t: t["name"].casefold()):
        if test.get("disabled"):
            continue
        yield test["name"], shared.union(test.get("marks", []))
""",
        "case_engine.py": """def execute(path, module, slots):
    for slot in slots:
        test = module["tests"][slot]
        if test.get("disabled"):
            status = "skipped"
        elif test["actual"] == test["expected"]:
            status = "passed"
        else:
            status = "failed"
        yield [path + "::" + test["name"], status]
""",
    },
}


def _page(url, layers, stores, status, body=""):
    return dict(url=url, layers=layers, stores=stores), dict(status=status, body=body)


def _case(name, *marks, actual=1, disabled=False):
    return dict(
        name=name, marks=list(marks), actual=actual, expected=1, disabled=disabled
    )


def _module(*tests, marks=()):
    return dict(tests=list(tests), marks=list(marks))


def _run(marker, modules, *results):
    return dict(marker=marker, modules=modules), list(results)


TASKS = {
    "B03": Task(
        "mounted-pages",
        "After deploying a theme, some existing pages return 404. Restore access "
        "without exposing pages from another application or reviving removed content.",
        "page_server.py",
        "solve",
        (
            _DISPATCH,
            """    match = next(matches, None)
    if match is not None:
        mount, store, key = match
        return lookup(stores[store], key)""",
        ),
        (
            _DISPATCH,
            """    for mount, store, key in matches:
        response = lookup(stores[store], key)
        if response["status"] != 404:
            return response""",
        ),
        ('response["status"] != 404', 'response["status"] == 200'),
        [
            _page(
                "/help/setup",
                [{"/help": "docs"}, {"/help": "theme"}],
                {"docs": {"setup": "install"}, "theme": {"index": "welcome"}},
                200,
                "install",
            ),
            _page(
                "/news?lang=en",
                [{"/": "web"}],
                {"web": {"news": "today"}},
                200,
                "today",
            ),
        ],
        [
            _page(
                "/app/a/b",
                [{"/app": "base"}, {"/app": "brand"}, {"/app": "site"}],
                {"base": {"a/b": "detail"}, "brand": {}, "site": {}},
                200,
                "detail",
            ),
            _page(
                "/shop/cart",
                [{"/": "web", "/shop": "shop"}],
                {"web": {"shop/cart": "legacy"}, "shop": {}},
                404,
            ),
            _page(
                "/docs/api?view=small",
                [{"/docs": "manual"}, {"/": "front"}],
                {"manual": {"api": "reference"}, "front": {"docs/api": "preview"}},
                200,
                "reference",
            ),
            _page(
                "/old",
                [{"/": "base"}, {"/": "site"}, {"/": "theme"}],
                {"base": {"old": "archive"}, "site": {"old": None}, "theme": {}},
                410,
            ),
            _page("/other", [{"/catalog": "app"}], {"app": {}}, 404),
            _page(
                "/index",
                [{"/index": "app", "/": "root"}],
                {"app": {}, "root": {"index": "private"}},
                404,
            ),
        ],
        origin="authored",
    ),
    "B04": Task(
        "test-dispatch",
        "A marked test run sometimes reports a different test than the one listed "
        "during discovery. Preserve discovery order and outcomes for both filtered "
        "and full runs. Test names are unique within each module.",
        "suite_runner.py",
        "solve",
        (
            _SELECT,
            """    return [i for i, (name, marks) in enumerate(discover(module))
            if marker is None or marker in marks]""",
        ),
        (
            'enumerate(module["tests"])',
            'enumerate(t for t in module["tests"] if not t.get("disabled"))',
        ),
        (
            "marker in marks",
            'marker in module["tests"][slots[name]].get("marks", [])',
        ),
        [
            _run(
                "fast",
                {
                    "math": _module(_case("sum"), _case("abs", "fast", actual=0)),
                    "text": _module(_case("trim", "fast")),
                },
                ["math::abs", "failed"],
                ["text::trim", "passed"],
            ),
            _run(
                "api",
                {"auth": _module(_case("login", "api"), _case("logout"))},
                ["auth::login", "passed"],
            ),
        ],
        [
            _run(
                "ui",
                {
                    "forms": _module(
                        _case("edit", disabled=True), _case("submit", "ui")
                    ),
                    "nav": _module(_case("submit", actual=2), marks=["ui"]),
                },
                ["forms::submit", "passed"],
                ["nav::submit", "failed"],
            ),
            _run(
                "db",
                {
                    "data": _module(
                        _case("erase", disabled=True),
                        _case("write", "db"),
                        _case("read", "db"),
                    )
                },
                ["data::read", "passed"],
                ["data::write", "passed"],
            ),
            _run("slow", {"cache": _module(_case("read", "fast"))}),
            _run(
                None,
                {"names": _module(_case("Foo"), _case("foo", actual=2))},
                ["names::Foo", "passed"],
                ["names::foo", "failed"],
            ),
            _run(
                None,
                {
                    "store": _module(_case("save", "db", actual=0), _case("load")),
                    "sync": _module(_case("save")),
                },
                ["store::load", "passed"],
                ["store::save", "failed"],
                ["sync::save", "passed"],
            ),
        ],
        extra=_run(
            "smoke",
            {
                "billing": _module(
                    _case("charge", "smoke", disabled=True), _case("refund", "smoke")
                )
            },
            ["billing::refund", "passed"],
        ),
        origin="authored",
    ),
}

CHALLENGES = {
    "B03": Challenge(
        (
            _DISPATCH,
            """    from itertools import groupby
    for _, group in groupby(matches, key=lambda row: row[0]):
        for _, store, key in group:
            result = lookup(stores[store], key)
            if result["status"] != 404:
                return result
        break""",
        ),
        ('routes(spec["layers"], path)', 'routes(spec["layers"][::-1], path)'),
        (
            'response["status"] != 404',
            'response["status"] != 404 and response["body"] != ""',
        ),
        {
            "theme-priority": _page(
                "/blog/",
                [{"/blog": "default"}, {"/blog": "new"}],
                {"default": {"index": "past"}, "new": {"index": "current"}},
                200,
                "current",
            ),
            "empty-page": _page(
                "/blank", [{"/": "main"}], {"main": {"blank": ""}}, 200
            ),
        },
    ),
    "B04": Challenge(
        (
            _SELECT,
            """    selected = []
    for name, marks in discover(module):
        if marker is not None and marker not in marks:
            continue
        selected.append(next(i for i, t in enumerate(module["tests"]) if t["name"] == name))
    return selected""",
        ),
        ("execute(path, module, slots)", "execute(path, module, sorted(slots))"),
        ("marker is None or marker in marks", "marker in marks"),
        {
            "discovery-order": _run(
                "net",
                {
                    "io": _module(
                        _case("send", "net"), _case("connect", "net", actual=0)
                    )
                },
                ["io::connect", "failed"],
                ["io::send", "passed"],
            ),
            "unfiltered": _run(
                None,
                {"util": _module(_case("encode"), _case("parse", disabled=True))},
                ["util::encode", "passed"],
            ),
        },
    ),
}

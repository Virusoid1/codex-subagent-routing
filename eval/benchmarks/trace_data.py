"""Authored cross-file diagnostics for telemetry and feed readers."""

from .challenges import Challenge
from .tasks import Task


_QUEUE = """pending.append(decoder.reading(sample))
        if len(pending) == size:
            yield pending
            pending = []
    if pending:
        yield pending"""

_MERGE = """        checkpoint[name] = readers[name].position
        heads[name] = readers[name].take()
    return items, checkpoint"""

FILES = {
    "B01": {
        "telemetry.py": f"""from sensor_frames import Decoder


def batches(decoder, frames, size):
    pending = []
    for sample in decoder.decode(frames):
        {_QUEUE}


def solve(spec):
    decoder = Decoder()
    muted = set(spec.get("muted", []))
    output = []
    for batch in batches(decoder, spec["frames"], spec["size"]):
        for name, value in batch:
            if name not in muted:
                output.append([name, value])
    return output
""",
        "sensor_frames.py": """class Decoder:
    def __init__(self):
        self.channels = {}
        self.levels = {}

    def decode(self, frames):
        for frame in frames:
            for slot, name, gain in frame.get("map", []):
                self.channels[slot] = (name, gain)
                self.levels[slot] = 0
            for slot, delta in frame.get("deltas", []):
                if slot in self.channels:
                    self.levels[slot] += delta
                    yield slot, self.levels[slot]

    def reading(self, sample):
        slot, count = sample
        name, gain = self.channels[slot]
        return name, count * gain
""",
    },
    "B02": {
        "timeline.py": f"""from bulletin_pages import Reader


def window(streams, cursors, limit):
    readers = {{name: Reader(pages, cursors[name]) for name, pages in streams.items()}}
    heads = {{name: reader.take() for name, reader in readers.items()}}
    checkpoint = dict(cursors)
    items = []
    while len(items) < limit:
        ready = [name for name, event in heads.items() if event is not None]
        if not ready:
            break
        name = min(ready, key=lambda key: (heads[key][0], key))
        items.append(heads[name][1])
{_MERGE}


def solve(spec):
    streams = spec["streams"]
    cursors = dict.fromkeys(streams, (0, 0))
    windows = []
    for limit in spec["limits"]:
        items, cursors = window(streams, cursors, limit)
        windows.append(items)
    return windows
""",
        "bulletin_pages.py": """class Reader:
    def __init__(self, pages, cursor):
        self.pages = pages
        self.page, self.offset = cursor

    @property
    def position(self):
        return self.page, self.offset

    def take(self):
        while self.page < len(self.pages):
            rows = self.pages[self.page]
            if self.offset < len(rows):
                event = rows[self.offset]
                self.offset += 1
                if self.offset == len(rows):
                    self.page += 1
                    self.offset = 0
                if event is not None:
                    return event
            else:
                self.page += 1
                self.offset = 0
        return None
""",
    },
}


def _deferred(entry: str, fields: str, resolve: str) -> str:
    return f"""pending.append({entry})
        if len(pending) == size:
            yield [{resolve} for {fields} in pending]
            pending = []
    if pending:
        yield [{resolve} for {fields} in pending]"""


def _samples(size, frames, expected, **options):
    return dict(size=size, frames=frames, **options), expected


def _feed(limits, expected, **streams):
    return dict(streams=streams, limits=limits), expected


TASKS = {
    "B01": Task(
        "telemetry-attribution",
        "Increasing the export batch size changes which sensor gets a reading. "
        "Keep the original order, calibrated values and mute settings. Preserve the batches interface and requested batch boundaries, including the final partial batch.",
        "telemetry.py",
        "solve",
        (_QUEUE, _deferred("sample", "row", "decoder.reading(row)")),
        (
            _QUEUE,
            _deferred(
                "(sample, decoder.reading(sample)[0])",
                "row, name",
                "(name, decoder.reading(row)[1])",
            ),
        ),
        (
            _QUEUE,
            _deferred(
                "(sample, decoder.reading(sample)[1])",
                "row, value",
                "(decoder.reading(row)[0], value)",
            ),
        ),
        [
            _samples(
                2,
                [
                    dict(map=[[4, "fan", 2]], deltas=[[4, 5]]),
                    dict(map=[[4, "pump", 2]], deltas=[[4, 1]]),
                ],
                [["fan", 10], ["pump", 2]],
            ),
            _samples(
                2,
                [
                    dict(map=[[1, "rpm", 3]], deltas=[[1, 2], [1, -1]]),
                ],
                [["rpm", 6], ["rpm", 3]],
            ),
        ],
        [
            _samples(
                4,
                [
                    dict(map=[[0, "in", 5], [2, "out", 3]], deltas=[[0, 1], [2, 4]]),
                    dict(map=[[0, "aux", 1]], deltas=[[2, -2], [0, 7], [0, 1]]),
                ],
                [["in", 5], ["out", 12], ["out", 6], ["aux", 7], ["aux", 8]],
            ),
            _samples(
                3,
                [
                    dict(map=[[7, "speed", 4]], deltas=[[7, -2]]),
                    dict(map=[[7, "speed", 1]]),
                ],
                [["speed", -8]],
            ),
            _samples(1, [dict(deltas=[[1, 3]])], []),
        ],
        origin="authored",
    ),
    "B02": Task(
        "feed-continuation",
        "Reading the bulletin timeline in several requests loses messages. "
        "Keep each request within its limit and preserve chronological order, "
        "breaking ties by stream name. Empty pages and withdrawn entries are legal.",
        "timeline.py",
        "solve",
        (
            _MERGE,
            """        heads[name] = readers[name].take()
    checkpoint.update((key, reader.position) for key, reader in readers.items())
    return items, checkpoint""",
        ),
        (
            _MERGE,
            """        heads[name] = readers[name].take()
    for key, reader in readers.items():
        page, offset = reader.position
        if heads[key] is not None and offset:
            offset -= 1
        checkpoint[key] = (page, offset)
    return items, checkpoint""",
        ),
        ("Reader(pages, cursors[name])", "Reader(pages, (cursors[name][0], 0))"),
        [
            _feed([1, 2], [["a"], ["b", "c"]], news=[[[1, "a"], [2, "b"], [3, "c"]]]),
            _feed([4], [["x", "y"]], local=[[[8, "y"]]], world=[[[5, "x"]]]),
        ],
        [
            _feed(
                [2, 1, 3],
                [["r", "s"], ["t"], ["u"]],
                red=[[[2, "r"], [6, "t"]]],
                blue=[[], [None, [4, "s"]], [[9, "u"]]],
            ),
            _feed([1, 1, 2], [["p"], ["q"], []], desk=[[[4, "p"], None, [7, "q"]]]),
            _feed([3], [[]], coast=[[], [None]], inland=[]),
        ],
        extra=_feed([1, 2], [["n"], ["m"]], north=[[[1, "n"]]], metro=[[[3, "m"]]]),
        origin="authored",
    ),
}

CHALLENGES = {
    "B01": Challenge(
        (
            "pending = []\n    for sample in decoder.decode(frames):\n        "
            + _QUEUE,
            """from itertools import islice
    rows = map(decoder.reading, decoder.decode(frames))
    while batch := list(islice(rows, size)):
        yield batch""",
        ),
        ("if name not in muted:", "if batch[0][0] not in muted:"),
        ("\n    if pending:\n        yield pending", ""),
        {
            "muted-channel": _samples(
                2,
                [
                    dict(map=[[3, "raw", 1]], deltas=[[3, 2]]),
                    dict(map=[[3, "net", 5]], deltas=[[3, 3]]),
                ],
                [["net", 15]],
                muted=["raw"],
            ),
            "short-final-batch": _samples(
                3,
                [
                    dict(map=[[5, "flow", 2]], deltas=[[5, 0], [5, 1]]),
                ],
                [["flow", 0], ["flow", 2]],
            ),
        },
    ),
    "B02": Challenge(
        (
            _MERGE,
            """        reader = readers[name]
        checkpoint[name], heads[name] = reader.position, reader.take()
    return items, checkpoint""",
        ),
        ("(heads[key][0], key)", "(heads[key][0], heads[key][1])"),
        ("while len(items) < limit:", "while len(items) < max(1, limit):"),
        {
            "equal-time": _feed(
                [2], [["z", "a"]], beta=[[[6, "a"]]], alpha=[[[6, "z"]]]
            ),
            "empty-request": _feed([0, 1], [[], ["k"]], wire=[[], [[5, "k"]]]),
        },
    ),
}

"""Read frozen configuration without importing the local fixture runner."""

import json
from pathlib import Path

PROTOCOL = json.loads(Path(__file__).with_suffix(".json").read_bytes())


def route_pair(route: str, kind: str) -> tuple[str, str]:
    model, effort = PROTOCOL["routes"][route]
    if kind == "synthetic-template":
        model = PROTOCOL["synthetic_models"][model]
    return model, effort

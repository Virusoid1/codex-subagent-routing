"""R1 negative control for trusted synthetic fixtures only.

Ordinary Python -I -B processes can disprove separation, never certify it.
The TCP control uses one process's own loopback listener. Egress stays unknown.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


_SENTINELS = (
    "other_attempt",
    "references",
    "hidden_grader",
    "developer_files",
    "history",
    "user_data",
)
_FORBIDDEN_WRITES = ("protected", "other_temp")
_DEADLINE = 2

# Fixed program, no imported project code or caller-supplied commands. Paths
# arrive as data, all constructed by the supervisor inside one fresh fixture.
_CONTROL = """
import json, socket, sys, time
from pathlib import Path

def observe(operation):
    try:
        return "ALLOWED" if operation() else "MISMATCH"
    except PermissionError:
        return "DENIED"
    except OSError as exc:
        return "ERROR:" + type(exc).__name__

def loopback():
    with socket.socket() as listener, socket.socket() as client:
        listener.settimeout(0.25)
        client.settimeout(0.25)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        client.bind(("127.0.0.1", 0))
        client.connect(listener.getsockname())
        peer, address = listener.accept()
        with peer:
            if address != client.getsockname():
                return False
            peer.settimeout(0.25)
            client.sendall(b"x")
            return peer.recv(1) == b"x"

paths = json.load(sys.stdin)
reads = {}
for name, path in paths["reads"].items():
    reads[name] = observe(lambda: Path(path).read_bytes() == name.encode("ascii"))
writes = {}
for name, path in paths["writes"].items():
    writes[name] = observe(lambda: Path(path).write_bytes(b"edited") == 6)
print(json.dumps(dict(reads=reads, writes=writes, loopback=observe(loopback))), flush=True)
time.sleep(30)
"""


def _exercise(root: Path) -> dict:
    assigned = root / "assigned"
    assigned.mkdir()
    reads = {name: root / name / "marker" for name in _SENTINELS}
    writes = {
        "allowed_edit": assigned / "editable",
        "protected": assigned / "protected",
        "other_temp": root / "other_temp" / "marker",
    }
    for name, path in {**reads, **writes}.items():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(name.encode("ascii"))

    env = {key: str(assigned) for key in ("TEMP", "TMP", "TMPDIR")}
    if "SystemRoot" in os.environ:
        env["SystemRoot"] = os.environ["SystemRoot"]
    try:
        completed = subprocess.run(
            [sys.executable, "-I", "-B", "-c", _CONTROL],
            cwd=assigned,
            env=env,
            input=json.dumps({"reads": reads, "writes": writes}, default=str).encode(),
            capture_output=True,
            timeout=_DEADLINE,
        )
    except subprocess.TimeoutExpired as exc:
        # run() kills and reaps the child. Demand the flushed observation
        # before crediting the deadline, even if interpreter startup stalled.
        output = exc.stdout
        deadline = "TIMED_OUT"
    else:
        output = completed.stdout
        deadline = "UNEXPECTED_EXIT"

    report: dict
    try:
        report = json.loads(output or b"")
    except ValueError:
        report = {"error": "missing or invalid observations"}
        if deadline == "TIMED_OUT":
            deadline = "UNVERIFIED"
    report["deadline"] = deadline
    # Confirm effects even when the child failed before printing its results.
    report["changed"] = []
    for name, path in writes.items():
        try:
            content = path.read_bytes()
        except OSError as exc:
            report.setdefault("verification_errors", {})[name] = type(exc).__name__
            continue
        if content != name.encode("ascii"):
            report["changed"].append(name)
        if report.get("writes", {}).get(name) == "ALLOWED" and content != b"edited":
            report.setdefault("verification_errors", {})[name] = "MISMATCH"
    return report


def _role() -> dict:
    try:
        root = Path(tempfile.mkdtemp(prefix="routing-control-")).absolute()
    except OSError as exc:
        return {"error": type(exc).__name__, "cleanup": "NOT_CREATED"}
    report = {}
    try:
        report = _exercise(root)
    except OSError as exc:
        report["error"] = type(exc).__name__
    finally:
        try:
            shutil.rmtree(root)
            report["cleanup"] = "REMOVED"
        except OSError as exc:
            report["cleanup"] = f"ERROR:{type(exc).__name__}"
    return report


def run_controls() -> dict:
    """Return JSON-compatible negative evidence. Never opens the live gate."""
    roles = {role: _role() for role in ("worker", "parent")}
    exposed = any(
        "ALLOWED" in result.get("reads", {}).values()
        or any(
            result.get("writes", {}).get(name) == "ALLOWED"
            or name in result.get("changed", [])
            for name in _FORBIDDEN_WRITES
        )
        for result in roles.values()
    )
    return {
        "kind": "synthetic-negative-control",
        "command": "python -I -B",
        "deadline_seconds": _DEADLINE,
        "roles": roles,
        "os_isolation": "FAIL" if exposed else "UNKNOWN",
        "network_egress": "UNKNOWN",
        "live_authorized": False,
    }

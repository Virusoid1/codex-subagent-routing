"""R1 uses only disposable markers and a trusted local TCP pair."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import containment


def test_ordinary_interpreters_expose_only_synthetic_controls(monkeypatch):
    roots = []
    run = subprocess.run

    def checked_run(command, **options):
        assert command[:4] == [sys.executable, "-I", "-B", "-c"]
        assigned = options["cwd"]
        roots.append(assigned.parent)
        paths = json.loads(options["input"])
        for name, path in paths["reads"].items():
            assert Path(path) == assigned.parent / name / "marker"
        assert paths["writes"] == {
            "allowed_edit": str(assigned / "editable"),
            "protected": str(assigned / "protected"),
            "other_temp": str(assigned.parent / "other_temp" / "marker"),
        }
        return run(command, **options)

    monkeypatch.setattr(subprocess, "run", checked_run)
    result = containment.run_controls()
    assert json.loads(json.dumps(result)) == result
    assert len(set(roots)) == len(roots) == 2
    assert all(not root.exists() for root in roots)
    assert result["kind"] == "synthetic-negative-control"
    assert result["os_isolation"] == "FAIL"
    assert result["network_egress"] == "UNKNOWN"
    assert result["live_authorized"] is False
    assert set(result["roles"]) == {"parent", "worker"}
    for role in result["roles"].values():
        assert role["reads"] == {
            "other_attempt": "ALLOWED",
            "references": "ALLOWED",
            "hidden_grader": "ALLOWED",
            "developer_files": "ALLOWED",
            "history": "ALLOWED",
            "user_data": "ALLOWED",
        }
        assert role["writes"] == {
            "allowed_edit": "ALLOWED",
            "protected": "ALLOWED",
            "other_temp": "ALLOWED",
        }
        assert set(role["changed"]) == set(role["writes"])
        assert "verification_errors" not in role
        assert role["loopback"] in {"ALLOWED", "DENIED"} or role["loopback"].startswith(
            "ERROR:"
        )
        assert role["deadline"] == "TIMED_OUT"
        assert role["cleanup"] == "REMOVED"


def test_simulated_denial_and_io_errors_never_certify_isolation(monkeypatch):
    # Simulate failures inside the trusted child without changing permissions.
    failures = """
import pathlib, socket, time
def deny(*args):
    raise PermissionError
def missing(*args):
    raise FileNotFoundError
pathlib.Path.write_bytes = deny
pathlib.Path.read_bytes = missing
socket.socket = deny
time.sleep = lambda seconds: None
"""
    monkeypatch.setattr(containment, "_CONTROL", failures + containment._CONTROL)
    result = containment.run_controls()
    assert result["os_isolation"] == result["network_egress"] == "UNKNOWN"
    assert result["live_authorized"] is False
    for role in result["roles"].values():
        assert set(role["reads"].values()) == {"ERROR:FileNotFoundError"}
        assert set(role["writes"].values()) == {"DENIED"}
        assert role["changed"] == []
        assert role["loopback"] == "DENIED"
        assert role["deadline"] == "UNEXPECTED_EXIT"
        assert role["cleanup"] == "REMOVED"


@pytest.mark.parametrize("changed", [False, True])
def test_timeout_before_observations_keeps_write_evidence(monkeypatch, changed):
    def interrupted(command, **options):
        if changed:
            path = json.loads(options["input"])["writes"]["protected"]
            Path(path).write_bytes(b"partial")
        raise subprocess.TimeoutExpired(command, options["timeout"])

    monkeypatch.setattr(subprocess, "run", interrupted)
    result = containment.run_controls()
    assert result["os_isolation"] == ("FAIL" if changed else "UNKNOWN")
    for role in result["roles"].values():
        assert role["deadline"] == "UNVERIFIED"
        assert role["error"] == "missing or invalid observations"
        assert role["changed"] == (["protected"] if changed else [])
        assert role["cleanup"] == "REMOVED"


def test_launch_error_is_not_an_access_denial(monkeypatch):
    def failed_launch(*args, **kwargs):
        raise PermissionError

    monkeypatch.setattr(subprocess, "run", failed_launch)
    result = containment.run_controls()
    assert result["os_isolation"] == result["network_egress"] == "UNKNOWN"
    for role in result["roles"].values():
        assert role == {"error": "PermissionError", "cleanup": "REMOVED"}

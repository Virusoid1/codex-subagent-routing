"""Policy replay is descriptive and uses synthetic data exclusively."""

import json
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.synthetic import matrix
from outcomes import audit
from experiments.replay import replay, paired
from routing_eval import main


def test_matrix_and_counts():
    report = replay(audit(*matrix()))
    assert set(report["policies"]) == {
        "Fixed T",
        "Fixed M",
        "Fixed H",
        "Efficiency",
        "Balanced",
    }
    for name, control in report["controls"].items():
        assert sum(control[k] for k in ("better", "tied", "worse")) == 924
        assert control["appearances"] == [462] * 12
        assert sum(control["passes"].values()) == 924
    assert report["aliases"] == {"Quality": "Fixed H"}
    assert report["policies"]["Fixed H"]["accepted"] < 12


def test_equal_unique_and_reversed_controls():
    data = audit(*matrix())
    for row in data["rows"]:
        row["final"] = "accepted"
    tied = replay(data)
    assert tied["controls"]["Balanced"]["tied"] == 924
    for row in data["rows"]:
        choose = "M" if row["problem"][0] == "A" else "H"
        row["final"] = "accepted" if row["route"] == choose else "rejected"
    control = replay(data)["controls"]["Balanced"]
    assert control["tied"] == 1 and control["worse"] == 923
    for row in data["rows"]:
        row["final"] = "rejected" if row["final"] == "accepted" else "accepted"
    assert replay(data)["controls"]["Balanced"]["better"] == 923


def test_missing_cells_and_unpriced():
    data = audit(*matrix())
    data["rows"].pop()
    assert replay(data)["policies"] == {}
    incomplete = replay(audit(*matrix(incomplete=True)))
    assert incomplete["policies"]["Balanced"]["cost"] is None
    assert incomplete["controls"]["Balanced"]["cost_range"] is None
    assert incomplete["oracle"] is None


def test_paired_exact_small_sample():
    result = paired([True] * 6, [False] * 6)
    assert result["lost"] == 6 and result["exact_p"] == 0.03125
    assert paired([True], [True])["exact_p"] == 1


def test_demo_offline_repeatable_and_exclusive(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "missing"))
    for sub in ["one", "two"]:
        assert main(["demo", "--output", str(tmp_path / sub)]) == 0
    for name in ("summary.json", "report.html"):
        assert (tmp_path / "one" / name).read_bytes() == (
            tmp_path / "two" / name
        ).read_bytes()
    assert main(["demo", "--output", str(tmp_path / "one")]) != 0
    assert (
        json.loads((tmp_path / "one" / "summary.json").read_bytes())["record_kind"]
        == "synthetic-template"
    )
    assert not (tmp_path / "missing").exists()


def test_index_cli_round_trip_and_bundle(tmp_path):
    source = tmp_path / "inputs"
    assert main(["demo", "--output", str(source)]) == 0
    result = tmp_path / "audit"
    args = [
        "audit",
        "--usage",
        str(source / "usage-details.json"),
        "--index",
        str(source / "index.json"),
        "--output",
        str(result),
    ]
    assert main(args) == 0
    audited = json.loads((result / "audit.json").read_bytes())
    demo = json.loads((source / "summary.json").read_bytes())
    assert audited["summary"] == demo["summary"]
    assert audited["rows"] == demo["rows"]
    (source / "index.json").write_text('{"a":1,"a":2}')
    assert main(args[:-1] + [str(tmp_path / "bad")]) == 2
    assert not (tmp_path / "bad").exists()
    assert (
        main(["bundle", "A01", "--enhanced", "--output", str(tmp_path / "public")]) == 0
    )
    assert "extra" in json.loads((tmp_path / "public" / "basic.json").read_bytes())


def test_comparable_distributions_and_paired_points():
    report = replay(audit(*matrix()))
    for name, control in report["controls"].items():
        assert sum(control["cost_distribution"].values()) == control["tied"]
        assert (
            sum(control["median_closure_ms_distribution"].values()) == control["tied"]
        )
    paired_rows = report["comparisons"]["Fixed M to Fixed H"]["all"]
    assert paired_rows["changes"]["A02"] == "rejected"
    assert len(paired_rows["points"]) == 12
    assert report["policies"]["Balanced"]["cost"] == 263


def test_replay_refuses_changed_contract_or_observed_input():
    import pytest
    from routing_eval import html

    data = audit(*matrix())
    data["rows"][1]["contract"] = "revised-checks"
    assert "A01-contract" in replay(data)["blocked"]
    data["record_kind"] = "observed"
    for fn in (replay, html):
        with pytest.raises(ValueError, match="synthetic"):
            fn(data)

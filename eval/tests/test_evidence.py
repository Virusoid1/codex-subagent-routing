"""Independent negative controls for the v0.3.1 review findings."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import test_subagent_usage as fixtures
from examples.synthetic import finish, matrix, seal, worked
from experiments.replay import replay
from outcomes import audit
from usage_data import make_report

home = fixtures.home


def test_parent_scope_is_not_proven_by_all_role_filter(home):
    for root, subtotal in [(None, 0.33), ("child", 0.22), ("nested", 0.11)]:
        snapshot = fixtures.run(home, root_thread=root)
        usage = make_report(
            snapshot,
            scope="all",
            details=True,
            prices={"gpt-6-luna": dict(input=1000, cached_input=1000, output=1000)},
        )
        _, index = worked()
        x = index["executions"][0]
        index.update(executions=[x], unrelated=[])
        x["parent"] = dict(
            execution_id=x["execution_id"],
            thread_id="root",
            events=[dict(activity="assignment", response_id="root", turn_id="turn")],
            manual={"review": "human-review"},
        )
        x["outcome"].update(model_replacement=True, first_delivery_accepted=False)
        x["links"] = []
        x["attempts"] = []
        for r in usage["responses"]:
            actor = r["thread_id"]
            link = dict(
                thread_id=actor,
                turn_id="turn",
                response_id=actor,
                evidence_ref="fixture",
                activity="assignment",
            )
            if actor != "root":
                link.update(activity="initial", attempt_id="worker-" + actor)
                x["attempts"].append(
                    dict(
                        attempt_id=link["attempt_id"],
                        thread_id=actor,
                        turn_ids=["turn"],
                        requested_model=r["context_model"],
                        requested_effort=r["effort"],
                        status="accepted" if actor == "nested" else "rejected",
                    )
                )
            x["links"].append(link)
        result = audit(usage, seal(usage, index))
        row = result["rows"][0]
        assert row["known"] == subtotal
        if root is None:
            assert row["cost"] == subtotal
        else:
            assert row["cost"] is None and "incomplete_subtree" in row["issues"]
            assert row["attribution"] == "partial"


def test_only_worker_cannot_claim_parent_work_or_missing_controls():
    usage, index = worked()
    x = index["executions"][0]
    index.update(executions=[x], unrelated=[])
    usage["responses"] = [usage["responses"][1]]
    x["links"] = [x["links"][1]]
    result = audit(*finish(usage, index))
    row = result["rows"][0]
    assert row["known"] == 10 and row["cost"] is None
    assert {"missing_assignment", "missing_review"} <= set(row["issues"])
    x["parent"]["events"] = []
    assert audit(usage, index)["rows"][0]["cost"] is None
    x["parent"]["manual"] = {"assignment": "human-1", "review": "human-2"}
    assert audit(usage, index)["rows"][0]["cost"] == 10
    x.pop("parent")
    assert audit(usage, index)["rows"][0]["cost"] is None


def test_swapped_parent_reviews_remain_unresolved():
    usage, index = worked()
    x, y, z = index["executions"]
    x["links"][2], y["links"][2] = y["links"][2], x["links"][2]
    result = audit(usage, index)
    assert result["reconciliation"]["unresolved"]["known"] == 7
    assert [r["cost"] for r in result["rows"]] == [None, None, 15]
    assert result["summary"]["known"] == 43


@pytest.mark.parametrize(
    "change", ["role", "turn", "activity", "execution", "root", "manual"]
)
def test_parent_claim_requires_scoped_event(change):
    usage, index = worked()
    x = index["executions"][0]
    parent = x["parent"]
    if change == "role":
        usage["responses"][0]["role"] = "child"
    if change == "turn":
        parent["events"][0]["turn_id"] = "unrelated"
    if change == "activity":
        x["links"][2]["activity"] = "polish"
    if change == "execution":
        parent["execution_id"] = "Y-H"
    if change == "root":
        usage["responses"][1]["root_thread_id"] = "other"
    if change == "manual":
        parent["manual"] = {"review": "free"}
    row = audit(usage, seal(usage, index))["rows"][0]
    assert row["cost"] is None and row["issues"]


def test_unsupported_success_and_regrade():
    usage, index = worked()
    x = index["executions"][0]
    x["attempts"][0]["status"] = "rejected"
    x["outcome"]["first_delivery_accepted"] = False
    row = audit(usage, index)["rows"][0]
    assert row["final"] == "unknown" and "unsupported_acceptance" in row["issues"]
    x["outcome"]["regrade_evidence_ref"] = "independent-recheck"
    assert audit(usage, index)["rows"][0]["final"] == "accepted"


def test_correction_needs_consistent_verdict():
    usage, index = worked()
    index["executions"][1]["outcome"]["parent_rewrite"] = False
    row = audit(usage, index)["rows"][1]
    assert "contradictory_correction" in row["issues"]
    assert row["final"] == "unknown" and row["cost"] is None


def test_rename_does_not_change_experimental_assignment():
    usage, index = matrix()
    left, _, right = index["executions"][:3]
    left["route"], right["route"] = right["route"], left["route"]
    report = replay(audit(usage, index))
    assert set(report["blocked"]) == {"A01-T", "A01-H"}
    assert not report["policies"] and not report["controls"]
    # Recheck at replay as well, including an edited audit artifact.
    audited = audit(*matrix())
    a, b = audited["rows"][0], audited["rows"][2]
    a["route"], b["route"] = b["route"], a["route"]
    assert not replay(audited)["policies"]


@pytest.mark.parametrize("final", ["cancelled", "rejected"])
def test_outage_preserves_incurred_usage_without_capability_credit(final):
    usage, index = worked()
    x = index["executions"][0]
    x["operational_failure"] = True
    x["attempts"][0]["status"] = "interrupted"
    x["outcome"].update(
        final_status=final,
        first_delivery_accepted=None,
        first_delivery_evidence_refs=[],
        parent_first_accepted=None,
    )
    s = audit(usage, index)["summary"]
    assert s["known"] == 50 and s["incurred_cost"] == 50
    assert s["capability_decided"] == 2 and s["capability_accepted"] == 1
    assert s["capability_rate"] == 0.5 and s["operational"] == 1
    assert s["accepted_per_planned"] == 1 / 3
    if final == "cancelled":
        assert s["cost_per_success"] is None


def test_interruption_cannot_silently_enter_comparison():
    usage, index = matrix()
    index["executions"][0]["operational_failure"] = True
    assert replay(audit(usage, index))["blocked"] == ["A01-T"]


@pytest.mark.parametrize(
    "fingerprints",
    [[], [{}], [{"thread_id": "other", "sha256": "0" * 64, "bytes_captured": 1}]],
)
def test_observed_source_requires_complete_fingerprints(fingerprints):
    usage, index = worked()
    usage.pop("record_kind")
    index["record_kind"] = "observed"
    for x in index["executions"]:
        x["record_kind"] = "observed"
    usage["source_fingerprints"] = fingerprints
    with pytest.raises(ValueError):
        audit(usage, seal(usage, index))


def test_recovery_requires_a_link_to_the_accepted_attempt():
    usage, index = matrix()
    repaired = next(x for x in index["executions"] if x["task_id"] == "A02-T")
    repaired["outcome"].update(
        first_delivery_accepted=None, first_delivery_evidence_refs=[]
    )
    assert audit(usage, index)["rows"][3]["final"] == "accepted"
    # Moving the repair label to the rejected attempt cannot explain success.
    initial, repair = [c for c in repaired["links"] if "attempt_id" in c]
    initial["activity"], repair["activity"] = "repair", "initial"
    report = audit(usage, index)
    assert report["rows"][3]["final"] == "unknown"
    assert replay(report)["blocked"] == ["A02-T"]


@pytest.mark.parametrize("flag", ["model_replacement", "parent_rewrite"])
def test_unknown_handling_cannot_prove_complete_cost_or_comparability(flag):
    usage, index = worked()
    x = index["executions"][0]
    x["outcome"][flag] = None
    row = audit(usage, index)["rows"][0]
    assert row["known"] == 15 and row["cost"] is None
    assert row["first"] is None and not row["capability_eligible"]
    assert "unknown_handling" in row["issues"]
    if flag == "model_replacement":
        x["outcome"][flag] = True
        assert "missing_replaced_attempt" in audit(usage, index)["rows"][0]["issues"]


def test_parent_cannot_be_its_own_worker():
    usage, index = worked()
    x = index["executions"][0]
    for row in (usage["responses"][1], x["attempts"][0], x["links"][1]):
        row["thread_id"] = "parent"
    result = audit(usage, seal(usage, index))
    assert result["reconciliation"]["unresolved_ids"] == ["X-M-initial"]
    assert result["rows"][0]["cost"] is None

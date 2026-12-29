"""Check export coverage against the execution's separate participant records."""

from .records import WORKER, Record


def matches(item: Record, link: Record, response: Record) -> bool:
    if any(link[k] != response.get(k) for k in ("thread_id", "turn_id")):
        return False
    parent = item.get("parent")
    if parent and response.get("root_thread_id") != parent["thread_id"]:
        return False
    if link["activity"] in WORKER:
        if response["thread_id"] == response.get("root_thread_id"):
            return False
        return response.get("role") == "child" and any(
            a["attempt_id"] == link["attempt_id"]
            and a["thread_id"] == response["thread_id"]
            and response["turn_id"] in a["turn_ids"]
            for a in item["attempts"]
        )
    if not parent or parent["execution_id"] != item["execution_id"]:
        return False
    if response.get("role") != "root" or response["thread_id"] != parent["thread_id"]:
        return False
    return any(
        all(event[k] == link[k] for k in ("response_id", "activity", "turn_id"))
        for event in parent["events"]
    )


def participant_gaps(item: Record, linked: list[Record], delivered: bool) -> set[str]:
    gaps: set[str] = set()
    parent = item.get("parent")
    if not parent or parent["execution_id"] != item["execution_id"]:
        gaps.add("missing_parent")
        parent = {}
    events = parent.get("events", [])
    manual = set(parent.get("manual", {}))
    charged = {r["response_id"] for r in linked if r["activity"] not in WORKER}
    if charged != {e["response_id"] for e in events}:
        gaps.add("missing_parent_usage")
    activities = {r["activity"] for r in linked}
    if manual & activities:
        gaps.add("conflicting_manual_evidence")
    covered = activities | manual
    if item["started"] and "assignment" not in covered:
        gaps.add("missing_assignment")
    if delivered and covered.isdisjoint({"review", "unsplit"}):
        gaps.add("missing_review")
    if item["outcome"]["parent_rewrite"] and covered.isdisjoint(
        {"correction", "unsplit"}
    ):
        gaps.add("missing_correction")
    outcome = item["outcome"]
    if delivered and (
        outcome["parent_rewrite"] is None or outcome["model_replacement"] is None
    ):
        gaps.add("unknown_handling")
    if outcome["model_replacement"] and len(item["attempts"]) < 2:
        gaps.add("missing_replaced_attempt")
    if not item["complete_links"]:
        gaps.add("incomplete_links")
    if not linked:
        gaps.add("no_charges")
    if not item["attempts"] and item["started"]:
        gaps.add("no_attempt_evidence")
    return gaps

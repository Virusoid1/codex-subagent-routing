---
name: codex-subagent-routing
description: Select roles, skills, models and reasoning effort for authorized Codex or Claude Code subagent work; customize policies, draft roles or evaluate routing when requested. Guidance only, not a dispatcher or delegation authorization.
license: MIT
---

# Subagent Routing

Route already-authorized work; the caller owns dispatch, lifecycle and acceptance. Ordinary routing never edits policies, roles, global settings or the main model. For requested customization or evaluation, consult [optional extensions](references/extensions.md); no report authorizes paid trials or broader changes.

## Policy and host

1. Select the explicit task policy, then the applicable project policy; otherwise use [codex-personal](profiles/codex-personal.toml) for Codex only. Read that profile and the applicable [host contract](references/host-contracts.md) section. Other pools need explicit configuration: see [profiles](references/profiles.md). An unreadable or invalid selected policy blocks dispatch; never silently fall back. Do not merge policies, infer provider tiers from aliases, or select a profile to escape governing constraints or an existing ceiling.
2. Establish the immediate caller from trusted runtime evidence, not defaults, role names or self-reports. Intersect its worker allowlist, allowed model/effort pairs, user constraints and live host support. Unknown callers, unresolved aliases or unverified effective settings keep work with the caller; explain conflicts without silent substitution. The immediate-parent ceiling governs nested, reused, replacement and in-place assignments.
3. Retain the loaded skill/profile paths and content fingerprints. Before each new work package, compare fingerprints or reread; reload changes and resume without a verifiable reference by rereading. Reuse unchanged content, not stale routes. This needs no network/model probe and is not repeated per tool response. See [freshness](references/profiles.md#policy-freshness-and-existing-workers) for updated or existing workers.

## Objective and task fit

Use `$codex-subagent-routing quality <task>` in Codex or `/codex-subagent-routing quality <task>` in Claude Code. A standalone `quality`, `balanced` or `efficiency` immediately after the skill name selects the objective; remaining text is the task. Also accept `objective=<name>` or equivalent explicit prose, not incidental mentions. Resolve conflicting/unknown values. An invocation override leaves the profile unchanged; otherwise use its default (`efficiency` in the bundled profile). These are skill instructions, not host CLI flags.

Fix proportionate required outcomes and checks before comparing candidates. Separate optional polish; accept when required checks pass, without extra gates because a worker is Luna. Identify the success-critical capability and detectable errors, not just a role label, file count or task length. Missing user intent returns to the caller; missing facts require retrieval, not more effort.

| Objective | Choice within the allowed pool |
| --- | --- |
| `quality` | Prioritize relevant first-pass reliability within budget/latency limits; no automatic highest-tier choice or Luna bias. |
| `balanced` | Balance quality, latency and total completion cost. In the Codex personal pool, prefer Luna/max for bounded work with a reasonably clear goal and verification path, including moderate complexity, multi-file changes, refactoring, diagnosis, review/tests and source synthesis. Discovery and iteration are normal. |
| `efficiency` | Prefer lower total completion cost at the same required acceptance level. In the Codex personal pool, start with Luna/max for most bounded engineering/analysis with checkable progress and results, including discovering the approach, tracing components, comparing hypotheses and building reproductions/tests. |

Within the Codex personal profile, these preferences are task-fit hypotheses, not measured equivalence or mandatory trials. A known solution, existing tests or single-module scope is unnecessary. Sol may be chosen initially for a concrete expected quality, rework, latency or context benefit, especially coupled invariants, hard-to-detect consequences or costly correction. State that benefit briefly and label unmeasured judgment; no failed Luna attempt or proven capability gap is required. File count, moderate complexity, exploration and absent outcome history alone do not justify it.

Compare a small set using representative accepted-task evidence, then relevant dated benchmarks with exact model, effort and harness. Consult the optional extensions only when detailed capability comparisons or benchmark evidence matter. Choose effort for a concrete reasoning benefit, not a presumed monotonic ladder. Known-method implementation differs from deriving its invariant or error bound; neither domain nor task label sets a model floor.

Completion cost includes attempts, tool loops, context transfer, parent corrections and review. Use consistent prices for monetary comparisons; tokens are usage, throughput is not accepted-task latency, and unknown quality/cost stays unknown. No call-share quotas, invented success rates or automatic paid trials.

## Role, dispatch and handoff

Reuse an available predefined role and relevant task skills; role responsibility does not select a model. Inspect role pins and actual enabled availability. Supply needed skill paths, scope, constraints and acceptance checks; do not assume parent context transfers. Optional native role templates are linked from the host contract and are not installed automatically.

Before dispatch, verify the exact model AND effort after role pins, defaults, aliases, inheritance and fork settings. On Codex, supply both overrides and a compatible fork mode; full-history inheritance cannot promise a different pair. If no compliant effective route is expressible, keep work with the caller. A follow-up message cannot change an existing worker's model. Do not assign further work outside the current pool or cancel running work solely because policy files changed.

Return a compact route:

**host / policy reference / objective; role + skills; exact model / effort + invocation settings; task capability, relevant alternative and reason; evidence vs. inference; acceptance checks or unresolved constraint.**

Keep the handoff minimal. Distinguish requested, host-resolved/recorded and observed backend identity; use available trusted metadata, not worker self-reports or verification-only spawns. A resolution mismatch is a configuration problem, not evidence of model inadequacy.

## Acceptance and reassessment

- Recompare for each independently accepted deliverable or materially changed contract, including on reused workers. Clarification/repair under the same contract remains one task. Preserve useful context when its completion-cost benefit outweighs switching; neither an existing Sol worker nor an all-Luna history decides the next route. Do not split coupled work to change models.
- Request repair only for demonstrated required-check failures. Diagnose before rerouting: localized corrections may stay on Luna; a substantive reasoning mismatch or substantial parent redo can justify immediate Sol within the assigning parent's ceiling. No fixed retry ladder or extra Luna trial is required. Authentication/network failures are not model-quality evidence.
- Stop equivalent repair loops that no longer progress; return the contract, evidence or capability gap to the caller. Unresolved checks stay unresolved. Optional polish never retroactively invalidates an accepted delivery.
- Retain the route and fixed checks at assignment, the parent's first-delivery verdict before repairs, and final acceptance/repairs/replacements with attributable usage and unknowns at closure. Use an existing authorized report, not duplicate reporting or extra model calls. A new package gets a new task ID; preserve earlier verdicts. Detailed recording guidance is an optional evaluation extension.

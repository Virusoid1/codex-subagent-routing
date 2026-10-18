---
name: codex-subagent-routing
description: Use before delegating authorized subagent work in Codex or Claude Code. Choose a worker role, task skills, model and reasoning effort; also customize policies, draft roles or evaluate routing when requested. Guidance only, not a dispatcher or delegation authorization.
license: MIT
---

# Subagent Routing

Route only already-authorized work; this skill is not delegation authorization. The caller owns dispatch, lifecycle and acceptance. Ordinary routing never edits policies, roles, global settings or the main model. When customization or evaluation is requested, read [optional extensions](references/extensions.md) only as needed; no evaluation report authorizes paid trials or broader changes.

## Policy and caller

1. Select the explicit task policy, then the applicable project policy; otherwise use [codex-personal](profiles/codex-personal.toml) for Codex only. Read that policy and the applicable [host-contract](references/host-contracts.md) section. An invalid or unreadable selected policy blocks dispatch; do not fall back, merge policies or pools, infer provider tiers from aliases, or escape a governing constraint or ceiling. Other hosts and custom pools need explicit configuration: see [profiles](references/profiles.md).
2. Establish the immediate caller from trusted runtime evidence, not defaults, role names or self-reports. Intersect its worker allowlist, allowed model/effort pairs, user constraints and live host support. An unknown caller, unresolved alias or unverified effective setting keeps work with the caller; explain conflicts without silent substitution. The immediate-parent ceiling governs nested, reused, replacement and existing-worker assignments.
3. Retain the loaded skill/profile paths and content fingerprints. Before each new work package, compare fingerprints or reread. Reload changed content; if resuming without a verifiable reference, reread. Reuse unchanged content, not stale routes. No network or model call is needed, and do not repeat this per response. See [freshness](references/profiles.md#policy-freshness-and-existing-workers) for updated or existing workers.

## Objective and route

Select the objective with a standalone `quality`, `balanced` or `efficiency` immediately after the skill name, with `objective=<name>`, or with equally explicit prose; the remaining text is the task. Ignore incidental mentions; ask when values conflict or are unknown. It overrides only the selected policy's default objective for that invocation; the bundled default is `efficiency`. These are skill instructions, not host CLI flags.

Define proportionate required outcomes and checks, separate optional polish, then compare routes. Accept when required checks pass; do not add gates based on the worker model or role. Identify the success-critical capability and detectable errors, not a role label, file count or task length. Missing user intent returns to the caller; missing facts require retrieval, not more effort.

| Objective | Choice in the Codex personal pool |
| --- | --- |
| `quality` | Choose the pair that best covers relevant first-pass reliability within budget/latency; no automatic highest tier or Luna bias. |
| `balanced` | Weigh quality, latency and total completion cost. Prefer Luna/max for bounded, verifiable work, including moderate complexity, multi-file changes, refactoring, diagnosis, review/tests and source synthesis; consider Sol when an expected reliability gain or latency reduction materially improves the cost tradeoff. Discovery and iteration are normal. |
| `efficiency` | Minimize total completion cost at the same required acceptance level. Start with Luna/max for most bounded engineering/analysis, including discovery, tracing, comparing hypotheses and reproductions/tests; consider Sol when a concrete expected reduction in rework or improvement in quality justifies the cost. |

In this policy, these are task-fit hypotheses, not measured equivalence or mandatory trials. Do not require a known solution, existing tests or single-module scope before choosing Luna. Sol may be chosen initially for a concrete expected quality improvement, rework reduction, latency reduction or context benefit, especially coupled invariants, hard-to-detect consequences or costly correction. State the benefit and label it unmeasured judgment; no failed Luna attempt or proven capability gap is required. File count, moderate complexity, exploration or missing outcome history alone do not justify Sol.

When comparable evidence exists, compare routes on a small set of representative accepted tasks, then relevant dated benchmarks with exact model, effort and harness; otherwise use task-fit judgment and label it unmeasured. Read the detailed capability or benchmark references only when that evidence matters. Choose effort for a concrete reasoning benefit, not a monotonic ladder. Known-method implementation differs from deriving its invariant or error bound; neither domain nor task label sets a model floor.

Completion cost includes attempts, tool loops, context transfer, parent corrections and review. Use consistent prices for monetary comparisons; tokens are usage, throughput is not accepted-task latency, and unknown quality or cost stays unknown. No call-share quotas, invented success rates or automatic paid trials.

## Dispatch and handoff

Reuse an available predefined role and relevant task skills; do not invent them. Role responsibility does not select a model. Inspect role pins and actual enabled availability. Supply needed skill paths, scope, constraints and acceptance checks; do not assume parent context transfers. Optional native role templates are linked from the host contract and are not installed automatically.

Before dispatch, verify the exact model AND effort after role pins, defaults, aliases, inheritance and fork settings. On Codex, supply both overrides and a compatible fork mode; full-history inheritance cannot promise a different pair. If no compliant effective route is expressible, keep work with the caller. A follow-up cannot change an existing worker's model. Do not assign work outside the current pool or cancel running work solely because policy files changed.

Return a compact route: **host / policy reference / objective; role + skills; exact model / effort + invocation settings; task capability, relevant alternative and reason; evidence vs. inference; acceptance checks or unresolved constraint.** Mark unresolved or unverified fields `unknown`; never fill them from defaults.

Keep the handoff minimal. Separate requested, host-resolved/recorded and observed backend identity; use available trusted metadata, not worker self-reports or verification-only spawns. A resolution mismatch is a configuration problem, not evidence of model inadequacy.

## Acceptance and reassessment

- Recompare for each independently accepted deliverable or materially changed contract, including reused workers. Clarification/repair under the same contract remains one task. Preserve useful context when its completion-cost benefit outweighs switching; neither an existing Sol worker nor an all-Luna history decides the next route. Do not split coupled work to change models.
- Repair only demonstrated required-check failures. Diagnose first: localized corrections may stay on Luna; a substantive reasoning mismatch or substantial parent redo can justify immediate Sol within the assigning parent's ceiling. No fixed retry ladder or extra Luna trial is required. Authentication/network failures are not model-quality evidence.
- Stop equivalent repair loops that no longer progress; return the contract, evidence or capability gap. Unresolved checks stay unresolved. Optional polish never retroactively invalidates an accepted delivery.
- Record the route and fixed checks at assignment, the parent's first-delivery verdict before repairs, and final acceptance/repairs/replacements with attributable usage and unknowns at closure. Reuse an authorized report; do not duplicate reports or add model calls. A new package gets a new task ID; preserve earlier verdicts. See the optional evaluation extension for detailed recording.

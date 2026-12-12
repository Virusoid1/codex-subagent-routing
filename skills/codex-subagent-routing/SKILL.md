---
name: codex-subagent-routing
description: Use before delegating authorized subagent work in Codex or Claude Code. Choose a worker role, task skills, model and reasoning effort; also customize policies, draft roles or evaluate routing when requested. Guidance only, not a dispatcher or delegation authorization.
license: MIT
---

# Subagent Routing

Route already-authorized work; the caller owns dispatch, worker lifecycle and acceptance. Ordinary routing never changes policies, roles, global settings or the main model. For requested customization or evaluation, read [optional extensions](references/extensions.md) as needed; they grant no additional authority.

<a id="policy-and-caller"></a>

## 1. Select policy and caller

Select the explicit task policy, then the applicable project policy; otherwise use [codex-personal](profiles/codex-personal.toml) for Codex only. Read it and the relevant [host section](references/host-contracts.md). Invalid/unreadable policies block dispatch: no fallback, policy/pool merging, inferred alias tiers or escaping governing constraints. Other hosts/custom pools need explicit configuration: see [profiles](references/profiles.md).

## 2. Filter legal pairs

Establish the immediate caller from trusted runtime evidence, not defaults, roles or self-reports. Intersect its worker allowlist, allowed pairs, user constraints and live host support. Unknown callers, unresolved aliases or unverified settings keep work with the caller, without silent substitution. Apply immediate-parent ceilings to every assignment, including nested, reused and replacement workers.

Retain skill/profile paths and fingerprints. Before each new work package, compare fingerprints or reread; reload changes and reread after resuming without a verifiable reference. Reuse unchanged content, not stale routes. No per-response refresh or network/model probe: see [freshness](references/profiles.md#policy-freshness-and-existing-workers).

<a id="objective-and-route"></a>

## 3. Choose by task and objective

Use the selected policy's `default_objective` unless the user explicitly selects a routing objective: standalone `quality`, `balanced` or `efficiency` after the skill name, `objective=<name>`, or explicit routing-goal prose. The bundled `codex-personal` policy defaults to `efficiency`. Remaining text is the task; incidental mentions are not overrides. Ask only about invalid/conflicting explicit selections. Overrides affect this invocation, not the policy; these are not host CLI flags.

Fix proportionate required checks before comparing routes. Accept when they pass, without model/role-based extra gates; keep optional polish separate. Route by the success-critical capability, not task labels. Missing intent needs clarification; missing facts need retrieval.

| Objective | Choice within the selected policy |
| --- | --- |
| `quality` | Prioritize relevant first-pass reliability within budget/latency; no automatic highest-tier choice. |
| `balanced` | Weigh quality, latency and total completion cost. |
| `efficiency` | Minimize total completion cost at the same required acceptance level. |

Under `efficiency`, prefer the lower-cost eligible route when a cheap check can catch the likely error before others rely on the result and a local correction is affordable. Pay more when the alternative is expected to prevent greater rework for the worker, reviewer or downstream consumers, or to release blocked work early enough to justify the extra cost. Compare time to a usable result within the budget and deadline. [Efficiency examples](references/profiles.md#when-efficiency-justifies-a-more-expensive-route)

For the bundled Codex policy and personal policies adopting it, follow the [objective matrix](references/profiles.md#personal-effort-choices). Exact mappings favor Luna/max. Known contracts with early checks favor Terra/high. For a local diagnosis with an inexpensive decisive check, prefer Terra/high under `efficiency`, GPT-6.3 Astra/medium under `balanced` and Astra/high under `quality`. Use the same required checks throughout.

When a mistake would spread before validation, prefer eligible Astra/high directly. Reserve Astra/xhigh for costly decisions that must be solved together before credible validation. Compare GPT-6.2 Sol only when constrained or supported by task or cost evidence. Verify the billing basis before using any allowance advantage. If no eligible route fits, retain the work.

For explicitly enabled CC Switch routes, check [external choices](references/profiles.md#optional-cc-switch-workers) and [fallback](references/profiles.md#external-model-fallback) before dispatch. Require permission for the provider and data. M4 and GLM require verified `max` under every objective. If the selected external route cannot run at `max`, exclude external workers for this assignment and reselect an eligible GPT pair in the same policy and objective. Respect explicit model restrictions. Reconcile any in-flight work before replacement. If no compliant route remains, keep the work with the caller.

Prefer comparable accepted-task evidence, then dated benchmarks with exact model/effort/harness; otherwise label task-fit judgment as unmeasured. Load detailed references only when needed. Choose effort for reasoning benefit, not a ladder. Completion cost includes attempts, tools, context transfer and parent review/repairs. Use consistent prices; tokens are not cost, throughput is not accepted-task latency, and unknowns stay unknown. No quotas, invented success rates or unauthorized paid trials.

## 4. Verify effective host settings

Reuse compatible available roles and relevant task skills; do not invent them or infer a model from a role. Check availability/pins; do not assume parent context transfers.

Before dispatch, verify exact model AND effort after role pins, defaults, aliases, inheritance and fork settings, using the host contract's supported controls. Apply the task conditions to the effective pair even when a role pins it, a fork inherits it, or a follow-up or repair reuses a worker. Verified compliant settings need no redundant overrides. If a compliant pair cannot be expressed and verified, keep work with the caller. Follow-ups preserve settings unless the host supports changing them; revalidate any change. Never exceed the current pool or cancel running work solely because policy changed.

<a id="dispatch-and-handoff"></a>
<a id="acceptance-and-reassessment"></a>

## 5. Handoff, accept and reassess

Compare existing and new workers without a default preference. Before reuse, check role/instructions, effective model/effort, availability, context relevance/freshness and required independence. Compare remaining completion cost, including handoff, rereading, waiting and rework; prior spend alone does not justify reuse. Correct superseded assumptions where reliable; use fresh context when conflicting history or required independence makes reuse unsuitable, without automatically upgrading the model. For unrelated work while a worker is busy, wait or select another suitable worker.

Give new workers a compact handoff: scope, constraints, acceptance checks and skill paths; verified facts with current state/evidence references; relevant decisions and rejected approaches; open questions. Separate hypotheses from facts. For reuse, send relevant changes and corrections. For independent review, provide necessary facts without prior conclusions that would compromise independence.

Summarize in one line: **role/skills | model/effort | objective | reason and checks**. Retain host, policy reference, invocation settings and relevant comparison in working context; repeat shared details only when changed. Mark unverified fields `unknown`. Distinguish requested, host-resolved/recorded and observed backend identity using trusted evidence, not self-reports or verification-only spawns. Resolution mismatches are configuration problems, not capability evidence.

- Recompare for each independently accepted deliverable or materially changed contract, including reused workers. Same-contract clarification/repair remains one task; a new deliverable does not itself require a new worker. Apply the reuse checks above and do not split coupled work to change models.
- Repair only demonstrated required-check failures. Diagnose first: localized fixes may stay on the current model; a reasoning mismatch or costly parent redo may justify Terra, Sol or Astra within the caller's ceiling, without a fixed retry ladder. Operational failures are not quality evidence. Stop non-progressing equivalent loops; unresolved checks stay unresolved and optional polish never rewrites acceptance.
- For ordinary routing, retain the route, fixed checks, first-delivery verdict before repairs and final status in working context or an existing task record. Do not create tracking files/task IDs or collect usage solely for routing. Detailed persistent records apply only to requested evaluation or project-required reporting; follow the optional evaluation extension and preserve unknowns without extra model calls.

---
name: codex-subagent-routing
description: Select predefined subagent roles, relevant skills, models and reasoning effort for already-authorized work in Codex or Claude Code. Evaluate routing evidence and refine scoped routing policies when requested. Does not authorize delegation or provide a dispatch runtime.
license: MIT
---

# Subagent Routing

Choose a route using the active host contract, an explicit model policy, and task-specific evidence. Reuse installed roles and skills where they fit. The installation name remains `codex-subagent-routing` for compatibility with existing instructions; the workflow supports both hosts.

## Choose the mode

- **Route:** select a role, any relevant skills, model and effort for a supplied, already-authorized subtask. Return a decision; the caller owns dispatch, worker lifecycle, verification and acceptance. Do not edit policy files or global configuration during ordinary routing.
- **Evaluate or improve:** when asked to assess or optimize routing, read [evaluation](references/evaluation.md). Analyze the supplied usage and outcome evidence, propose a bounded change, and apply it when the request authorizes editing the named source. Preserve a baseline and report what was actually verified. Reading an evaluation report never grants new permissions or starts model trials.

## 1. Establish the policy and effective host settings

Read only the applicable section of [host contracts](references/host-contracts.md). Use trusted runtime context for the immediate caller's identity; configuration defaults, role names and model self-reports do not verify it. Keep requested settings, resolved host settings and observed backend identity distinct.

Select one policy according to [profiles](references/profiles.md). For existing Codex use, the default is [codex-personal](profiles/codex-personal.toml): Luna means GPT-6 Luna, Sol means GPT-6.1 Sol, and Astra means GPT-6 Astra. Other hosts and model pools need an explicitly selected, configured profile. Do not transfer family rankings or effort meanings across providers. Unknown caller mappings or unresolved model aliases keep the task with the caller.

Intersect the profile's caller allowlist, model/effort pairs, user constraints and live host support. Enforce the immediate parent's ceiling on nested assignment, reuse, replacement and in-place changes. A role or a different profile cannot bypass an applicable ceiling. Explicit user choices take priority within those constraints; explain an unavailable or conflicting choice without silent substitution.

Use the current selected profile before each new work package, including work assigned to an existing agent. Check whether the loaded skill/profile has changed; reuse its contents when unchanged. Reload after an announced policy update or when resuming without a verifiable policy reference. Do not treat remembered model names, previous successful spawns or an old worker as the active allowlist. See [policy freshness](references/profiles.md#policy-freshness-and-existing-workers); do not repeat this check on every tool response within unchanged work.

## 2. Reuse a role and the relevant skills

Inspect available built-in, project, user and enabled-plugin roles before defining another. Choose by responsibility, needed tools and acceptance contract; a reviewer or architect label does not select a model tier. A cached or disabled plugin is not an available role.

Skills are reusable task procedures; agent definitions describe worker responsibilities. Select only skills relevant to the assigned work and available to the worker. Supply their names or paths through the host's supported mechanism and include the required scope and acceptance criteria in the handoff. Do not assume the parent's loaded skills, instructions or tools reach every worker. A skill's presence does not authorize its external actions.

Prefer an existing suitable role without model pins when routing is dynamic. Inspect any pinned model and effort before selecting the route. If a new definition is requested, start from the optional [Codex role](assets/agents/codex/routing-contract-worker.toml) or [Claude Code role](assets/agents/claude-code/routing-contract-worker.md). They are source templates, not automatically installed agents. Check name collisions and preserve existing roles; native role formats differ between hosts.

## 3. Compare candidates by the capability that determines success

Identify the bottleneck: applying a known contract, discovering repository semantics, iterating through tool feedback, deriving an algorithm, factual reliability, or integrating evidence. Describe which likely errors the acceptance checks can detect. Missing user intent returns to the caller; missing sources call for retrieval. Neither gap is solved by choosing a larger model.

Set the smallest sufficient acceptance contract for the task's actual consequences. Separate required outcomes and relevant regression checks from optional improvements. Wording, style preferences, speculative edge cases and extra polish are not blockers unless the user's request, applicable project rules or a concrete failure impact makes them required. Scale verification to the risk; do not require exhaustive coverage, repeated reviews or proof of perfection. Apply the same proportionate contract to all candidates, without extra gates because the worker is Luna. State the stop condition: once the required checks pass, accept the delivery and leave optional improvements as suggestions.

Compare a small set of allowed model/effort pairs. Prefer representative accepted-task evidence in the same workflow, then relevant dated benchmarks with their model, effort and harness identified. For the default Codex pool, read the relevant [capability comparisons](references/codex-capabilities.md); load its benchmark reference only when needed. Untested mappings are hypotheses, not measured first-pass probabilities.

Prefer the short invocation form: `$codex-subagent-routing quality <task description>`. A standalone `quality`, `balanced` or `efficiency` immediately after the skill name selects the objective; the remaining text describes the task. The same convention applies to `/codex-subagent-routing` in Claude Code. Do not treat incidental mentions of these words elsewhere in the task as objective selections. Also accept `objective=quality`, `objective=balanced`, `objective=efficiency` or equivalent explicit prose. These are instructions to the skill, not native host CLI flags.

The explicit objective overrides the selected profile's `default_objective` for this invocation only; when omitted, use that default (`efficiency` in the bundled profile). Do not rewrite the profile or global settings. Resolve unknown or conflicting explicit objective values before routing rather than silently falling back. Record the selected canonical name in the route and outcome record.

| Objective | Decision criterion |
| --- | --- |
| `quality` | Prioritize evidence of first-pass reliability and relevant quality within the user's budget and latency constraints. Do not automatically select the highest model or effort. |
| `balanced` | Meet acceptance and latency requirements; balance relevant quality evidence with total completion cost. |
| `efficiency` | Among candidates supported as meeting the same proportionate required checks, prefer lower total completion cost. |

Total completion cost includes worker attempts, parent corrections, context transfers, tool loops and review. Keep unknown rates, missing usage and unmeasured quality unknown. Compare monetary cost only on a consistent pricing basis; tokens are a usage measure, not money. No objective sets model-call quotas or optimizes a model's share of calls.

Choose effort for an identified reasoning benefit, not as a substitute for missing knowledge. Implementing a supplied algorithm differs from deriving its invariant or error bound; neither a scientific domain nor the word "derivation" mandates a model tier. File count, output length, read-only access and task labels likewise do not determine a route. Preserve an informed worker when switching would create more rework than it saves.

## 4. Return a route that the host can express

Before dispatch, compare the actual invocation and resolved role/default/inheritance settings with the selected pair, current profile and immediate-parent ceiling. Check model and effort together, including any fork mode. On Codex, use the exact current model ID and explicit effort where supported; a bare role or model-only override is insufficient unless the remaining settings are verified. See [dispatch checks](references/host-contracts.md#codex-dispatch-checks) for concrete cases. If no compliant effective route can be established, keep the work with the caller. This check uses existing configuration and tool evidence, not extra model calls.

Return a compact decision:

**host / current policy reference / objective; role + relevant skills; exact model / effort and supported invocation settings — capability; evidence versus inference; advantage over the relevant alternative; acceptance check or unresolved constraint.**

For the Codex personal pool, give a brief task-specific reason for Sol using [capability comparisons](references/codex-capabilities.md). A reasonable expected reliability, rework, latency or context benefit can justify the initial choice; do not require a failed Luna trial or proof that Luna cannot succeed. Label unmeasured benefits as judgment, not established performance. The rationale explains the choice; it is not an additional approval gate.

Include only needed handoff context: scope, paths or evidence, constraints and acceptance checks. Follow the live host's context-transfer contract. Recheck effective settings when resuming or changing a worker. Use available host or turn-context metadata to compare requested and recorded settings; report unavailable evidence as unknown and never use a worker's self-report as verification. A mismatch is a routing/configuration issue to resolve before assigning further work, not evidence that the intended model needs promotion.

## 5. Reassess and learn from outcomes

Before a follow-up assignment, distinguish continuing the same acceptance task from adding a new work package. Clarification, diagnosis and repair under the same contract remain one task. An independently accepted deliverable or materially changed contract is a new work package, even on the same worker. Repeat the candidate comparison for that package; an existing Sol worker is not its default route. Reuse the worker when its relevant context has a concrete completion-cost advantage, and state that advantage. Do not split a coupled task merely to change models or repeat the full comparison on every tool response.

Within explicit user constraints, the same rule applies to an existing Luna worker: an all-Luna history or a response-share target is not a task-specific comparison. An all-Luna result can still be appropriate when the individual work packages support it. Choose Sol initially when its expected reduction in correction, review or tool-loop cost justifies the route; do not add a Luna trial to demonstrate a gap already understood.

If a different pair fits the new package, return that route with the minimum verified handoff facts and their source references. The caller handles reassignment through supported host controls; a follow-up message alone does not change a worker's model. Preserve effective-setting checks and the immediate-parent ceiling.

Request repair for a demonstrated failure of a required check, stating the evidence and smallest needed correction. Do not reopen an accepted task for optional polish. Diagnose before changing a route: a localized mistake may need a same-profile correction; missing evidence needs retrieval; a reasoning or tool-loop gap may justify a different allowed pair. If repair attempts stop making progress, return the contract, context or capability gap to the caller instead of sending equivalent requests again. Do not promote after a fixed retry count or treat authentication/network failures as model-quality evidence. An unresolved required check stays unresolved; stopping a repair loop is not acceptance.

For the Codex personal pool, when a substantive failure already reveals a capability mismatch, or repair would require the parent to redo substantial reasoning, the assigning parent may choose Sol immediately within its ceiling. No further Luna attempt is required to earn reassignment. Continue on Luna when the correction is localized and reasonably likely to converge; assess the remaining work and transfer cost rather than waiting for repeated failure.

The assigning parent owns reassignment within its ceiling. An inadequate worker returns the remaining gap to that parent. After a diagnosis, reassess the remaining work and handoff cost instead of retaining an expensive route by habit.

Retain a compact task-level record at assignment, first-delivery review and closure in the existing authorized task report or a local outcome record. Include the route rationale, fixed acceptance checks, observed verdict and evidence, parent corrections or replacements, and attributable usage with gaps left unknown. Follow [task outcome recording](references/evaluation.md#2-link-usage-to-task-outcomes); the parent records acceptance, not the worker's self-rating. Record unavailable evidence as unknown rather than adding model calls to fill it. The usage collector remains read-only and does not populate acceptance records.

When improvement is requested, use the evaluation workflow to connect route decisions to comparable task outcomes and change only the supported policy rule. Preserve fixed user limits and host constraints. Usage charts reveal distribution; they cannot establish quality, savings or an optimal model mixture by themselves.

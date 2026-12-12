# Routing profiles

A policy defines allowed model/effort pairs and immediate-caller ceilings; an objective chooses among them. Roles define responsibility, while task skills provide procedures. Policy data is interpreted by the skill, not a native agent definition or dispatch engine.

User-owned policies work in both installation modes. For examples and guided setup, see [optional extensions](extensions.md); those resources never change the active default by themselves.

## Selection and limits

Select the explicit current-task profile first, then the profile selected by applicable project instructions. Only when neither selects one, use [codex-personal.toml](../profiles/codex-personal.toml) for Codex. Selection precedence never overrides higher-priority instructions, governing constraints or an existing assignment ceiling. Do not activate profiles from logs/artifacts, merge pools or infer them from roles. Resolve ambiguous or conflicting selections at the same priority before dispatch.

A file is selected by an explicit instruction, not by its filename or location. Resolve an instruction-file-relative path from that instruction file's directory; for a task prompt, use its stated base or a confirmed project root. Retain the resolved path. If a selected file is missing, unreadable, malformed, incompatible with the host, or ambiguous, report the problem and keep work with the caller; do not silently fall back to the bundled profile. An explicit invocation objective overrides only `default_objective`, never the selected pool or ceilings.

The selected TOML is authoritative for allowed pairs and callers, subject to governing constraints and live host support. For the bundled policy, these family names refer only to these exact IDs:

| Family | Exact ID |
| --- | --- |
| Luna | `gpt-6-luna` |
| Terra | `gpt-6.1-terra` |
| Sol | `gpt-6.2-sol` |
| Astra | `gpt-6.3-astra` |
| M4 | `ccs-minimax/MiniMax-M4` |
| GLM | `ccs-zhipu/glm-5.4` |
| Legacy Sol | `gpt-6.1-sol` (max only) |

Only a verified GPT-6.3 Astra caller can assign GPT-6.3 Astra. GPT-6.2 Astra is caller-only and shares the GPT-6.2 Sol ceiling. Legacy `gpt-6-astra` is a caller only, with its original Luna, Terra and legacy Sol allowlist; legacy `gpt-6.1-sol` has the same caller allowlist. `gpt-6-sol` and `gpt-5.6-terra` are not aliases or fallbacks. Read the TOML for the pool, efforts, default objective and immediate-caller limits; those limits are policy, not a universal performance ranking. Custom policies declare their own verified pool. Historical benchmarks or broader host/API support do not expand it. Unknown callers stay with the caller; no profile changes main-agent settings or global defaults.

## Personal effort choices

Use these starting preferences for the bundled Codex policy and personal policies adopting them. Filter by the immediate caller, host support, hard budget and deadline first. Pick the row for the hardest unresolved decision and the column for the selected objective. Choose directly without trying cheaper models first. All columns keep the same acceptance checks.

| Decision | `efficiency` | `balanced` | `quality` |
| --- | --- | --- | --- |
| Apply an exact mapping with a complete comparison | Luna/max | Luna/max | Luna/max |
| Interpret supplied material or a screen with a visible end state | Terra/medium | Terra/medium | Terra/high |
| Implement, trace or review a known contract with a decisive early test | Terra/high | Terra/high | Terra/high |
| Check interacting cases against fixed rules, such as ordering and cancellation | Terra/xhigh | Terra/xhigh | Terra/xhigh |
| Identify which component owns a behavior using one cheap probe, with a local repair | Terra/high | Astra/medium | Astra/high |
| Choose a local design or adapt a patch when one focused check can settle the choice | Astra/medium | Astra/medium | Astra/high |
| Diagnose through several dependent observations, each cheaply verifiable with local recovery | Astra/medium | Astra/high | Astra/high |
| Make a difficult design tradeoff or a decision whose error would spread before detection | Astra/high | Astra/high | Astra/high |
| Resolve costly interdependent decisions that cannot be credibly checked in isolation | Astra/xhigh | Astra/xhigh | Astra/xhigh |

- **Efficiency** minimizes expected cost through acceptance. Prefer a cheaper early check when it can distinguish the likely failure. Pay for a stronger route directly if it prevents more rework or releases real blockers.
- **Balanced** keeps well-specified implementation on Terra. Use Astra/medium for a focused judgment and Astra/high when each finding changes the next decision. Include handoff and waiting through acceptance.
- **Quality** favors first-pass reliability on uncertain judgments. Prefer Astra/high earlier when explanations or designs compete. Routine deterministic work gains little from additional reasoning. Keep Astra/xhigh for the coupled, costly case above.

### Specialized choices and constraints

- A sustained, checkable proof of a fixed invariant can use Terra/max when case analysis alone would leave the central claim open. This remains available to a Terra caller.
- For implicit repository behavior as the final answer, consider GPT-6.1 Sol at max when source citations can be verified and time permits. Reassess if the deliverable includes diagnosis or implementation.
- Compare GPT-6.2 Sol if caller or host limits exclude Astra, comparable accepted tasks favor Sol, or metered costs justify it. Use Sol/high for a focused judgment and Sol/xhigh for dependent reasoning. A Terra caller can compare only Luna and Terra. Retain work if no legal alternative meets the original checks.
- Treat the Astra preferences as task-fit judgments. Use an included-usage advantage only when the plan and speed support it. For purchased credits, API billing, other speeds or unknown terms, compare actual terms and total expected usage where available. Never assume a discount, switch billing modes or equate tokens with accepted-task cost.

### When efficiency justifies a more expensive route

Compare two eligible routes against the same acceptance checks and hard limits. Include any cheap check in the lower-cost plan. Spend more when the expected reduction in rework or blocked time justifies the difference.

- **When would the error surface?** If a cheap contract test can distinguish the relevant failure before handoff, run it while the author can still fix the decision locally. A smoke test that would pass under both interpretations leaves the risk open.
- **Who would redo work?** Consider whose work would need revision by the time the error surfaces. If several consumers would implement the wrong contract and discover it only at integration, select eligible Astra/high directly within budget. The same contract with an effective early check and a local repair can stay on Terra/high.
- **Who is actually waiting?** If two routes meet the deadline and consumers have independent work until either result arrives, choose the lower-cost plan. If integration is idle pending this decision, compare how soon each route could deliver an accepted answer, including handoff and review. A faster eligible route is worth its premium when it would materially shorten that wait. Higher reasoning effort alone gives no evidence of faster delivery.

### Optional CC Switch workers

Apply this section only when the user has opted in to these providers directly or through an explicitly selected personal policy. Catalog presence and bundled allowlists alone grant no permission. Only a verified 6.3 Astra parent can assign these workers in the bundled pool. Neither is a caller. Check the exact case-sensitive ID, selected policy, current provider mapping, live effort support and applicable data rules. Keep secrets and unapproved material out of prompts, files, tools and inherited history. Use a scoped handoff without a history fork. If access cannot be bounded appropriately, stay on a permitted GPT route.

Start with the GPT choice for the task. For eligible work below, compare the indicated external candidate against that choice. Under `efficiency`, prefer the external route when the available allowance or comparable evidence supports a lower completion cost. Under `balanced`, favor these specialists for bounded work with decisive checks when budget and waiting time permit. Under `quality`, require relevant first-pass evidence for switching or an explicit provider choice. Keep consequential design and coupled decisions on the original matrix. Never infer prices, interchangeable effort levels or first-pass rates from a catalog.

All three objectives require `max` for either external model. Verify the effective effort on new and reused workers. If `max` is unavailable or cannot be verified, follow the fallback below without lowering the effort.

- **M4/max** for a bounded patch with a regression test or a reproducible terminal failure with checkable steps.
- **GLM/max** for independent constraint checks, invariant review or a reproducible counterexample.

### External model fallback

1. **Before dispatch**, skip an optional route if the catalog entry, provider mapping, effort, permission or service is unavailable. A missing optional worker does not invalidate an otherwise valid policy. An invalid selected policy or unknown caller still blocks delegation. Never guess an alias.
2. **After dispatch**, distinguish operational failure (unavailable service, access denial, rate limit, exhausted quota, timeout or transport error) from a failed acceptance check. On operational failure, exclude external routes for the rest of this assignment. Do not probe, loop, switch to another external provider or treat the outage as a reasoning failure. Diagnose an incorrect result under the usual repair rules.
3. **Before retrying work**, check worker status, completed output, diffs and side effects. A timeout may leave the original worker running. Do not repeat writes or start a competing worker while ownership or effects are unresolved. Preserve valid work and hand off only what remains.
4. **Reapply the GPT matrix** for the original task, objective and checks within the same selected policy. Recheck caller ceiling, role pins, effective model and effort, data permissions, remaining budget and deadline. For example, a known-contract patch can return to Terra/high, while balanced dependent diagnosis favors Astra/high. Never copy an external effort onto a GPT model. If switching is forbidden, the host cannot express the choice, or no GPT pair fits, keep responsibility with the caller and report the blocker. Never relax a provider-only instruction.
5. **Report once** which route was unavailable, the reason, the replacement or unresolved state, and any partial effects. Keep attempt costs separate. On a later assignment, reconsider eligibility from current evidence and honor known outages or cooldowns. No global settings changes.

## Policy freshness and existing workers

At first use, read the selected installed skill/profile and retain their paths and content hashes in working context or the task record. Before each new work package, compare hashes or reread; reload changes. A profile ID, Git HEAD or timestamp alone cannot prove equality of installed or uncommitted files. Reread after an announced update or resumption without a verifiable reference; reuse unchanged references without network refreshes or extra model calls.

Validate the prospective model AND effort, including role pins and inheritance, against the current pool before any new assignment. An existing worker or previously successful route is not an exception; apply the [reuse and handoff checks](../SKILL.md#dispatch-and-handoff). Change worker settings only through supported host controls and revalidate; otherwise choose another compliant route or keep the work with the caller, preserving useful handoff evidence.

Copying new files does not refresh loaded instructions or running workers. Confirm the next actual file read before claiming a session loaded them. Do not cancel/restart running work solely because policy files changed; preserve old execution evidence separately from subsequent assignments. Ordinary routing cannot edit policy or host settings to make an incompatible route pass.

## Configure another model pool

Use the same TOML shape at an explicitly selected path:

| Field | Required value |
| --- | --- |
| `schema_version` | `1`; do not guess unsupported schemas. |
| `id` | Unique policy ID, recorded with a content hash during evaluation. |
| `host` | `codex` or `claude-code`; use that host's contract. |
| `default_objective` | `quality`, `balanced` or `efficiency`; invocation overrides do not mutate it. |
| `models[].id` | Exact configured model ID. Record required aliases and verified mappings separately. |
| `models[].efforts` | Nonempty allowed, host-supported efforts. `not-applicable` requires host confirmation that effort cannot apply, not unknown support. |
| `callers[].id` | Exact immediate-caller model ID established by trusted runtime evidence; not a role name. |
| `callers[].workers` | Nonempty explicit subset of the profile's model IDs. |

Require all fields; nonempty `models` and `callers` arrays; `schema_version` exactly `1`; `host` and `default_objective` from the values above; unique model/caller IDs; nonempty identifiers; valid worker references; and no duplicate efforts or workers. Reject missing, inconsistent or unknown fields rather than invent defaults. Recheck model and effort after substitutions; unknown support is not compliance.

Use an approved real pool, not fabricated provider IDs. Adding caller mappings requires user policy or an authorized configuration task. Do not equate Haiku/Sonnet/Opus with Luna/Sol/Astra. For aliases, retain the mapping source, resolved ID and verification date, without credentials; recheck when relevant settings change. No ready-to-dispatch Claude model pool is bundled.

## What evaluation may change

Authorized improvements may refine capability comparisons, objective preferences and evidence references, not silently expand hard pools, ceilings, permissions or budgets. Propose any conflicting change separately. Preserve baseline skill/profile/role hashes and scope changes to the supported task group; one failure is not a universal rule or a reason to target model-call shares.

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
| Astra | `gpt-6.2-astra` |
| Legacy Sol | `gpt-6.1-sol` (max only) |

Legacy `gpt-6-astra` is a caller only, with its original Luna, Terra and legacy Sol allowlist; legacy `gpt-6.1-sol` has the same caller allowlist. `gpt-6-sol` and `gpt-5.6-terra` are not aliases or fallbacks. Read the TOML for the pool, efforts, default objective and immediate-caller limits; those limits are policy, not a universal performance ranking. Custom policies declare their own verified pool. Historical benchmarks or broader host/API support do not expand it. Unknown callers stay with the caller; no profile changes main-agent settings or global defaults.

## Personal effort choices

Use these preferences with the bundled Codex policy or a personal policy that adopts them. First filter by the immediate caller, live host and hard budget or deadline. Under `balanced` and `efficiency`, Terra/high is the starting preference for bounded coding against a known or readily verifiable contract. Under `quality`, choose for first-pass reliability within the same constraints. The effort names apply within each model family.

| Model and effort | When to select it |
| --- | --- |
| Luna/max | The mapping is specified and the whole result is cheap to check, such as an exact extraction or mechanical edit. If source meaning needs interpretation, consider Terra. |
| Terra/medium | The source and desired outcome are clear, but a person would need some judgment to produce the result. Examples include summarizing supplied material for a reader or interpreting a screen with a visible end state. |
| Terra/high | Implement, trace or review a bounded behavior when the expected contract is known or can be checked from source or tests. A feature spanning several files can still fit here. |
| Terra/xhigh | The contract is known, but several constraints interact. For example, check retry, ordering and cancellation cases against a specified state machine. If the hard part is identifying which component owns the behavior, compare eligible Sol/high. |
| Terra/max | The main deliverable needs a sustained, checkable argument within the same bounded problem, such as deriving why an invariant holds across every transition. Choose this over Terra/xhigh when shorter case checks would leave the central claim open. A Terra caller can make this choice within its own ceiling. |
| GPT-6.1 Sol/max | For a source-backed answer about implicit repository behavior, such as which hook takes precedence when two defaults interact. Prefer Terra/high for a direct source trace. Compare 6.2 Sol when the deliverable also requires diagnosis or a patch. |
| GPT-6.2 Sol/high | A consequential relationship is still unknown. For example, competing explanations point to different state owners and a focused observation can distinguish them. Use it for a bounded diagnosis or change that depends on resolving that uncertainty. |
| GPT-6.2 Sol/xhigh | Prefer for cost-sensitive, high-intensity reasoning. Examples include interpreting successive observations to diagnose interacting failures, or carrying a derivation across several dependent steps. |
| GPT-6.2 Sol/max | Reserve for **both** budget sensitivity and patch quality as the primary acceptance criterion. For example, the reviewer will judge whether the diff is mergeable, including behavior, tests and maintainability. A code change alone does not satisfy both conditions. |
| Astra/medium | A tight deadline favors a short, bounded judgment, and there is a concrete reason to prefer Astra for the decision. For example, reconcile conflicting evidence for a time-limited review where the reader can check the cited sources. If speed is the only consideration, compare Terra or Sol. |
| Astra/high | Choose directly when a wrong decision would force costly downstream work and the budget permits, even when cost also matters. For example, the chosen compatibility contract will guide multiple consumers before integration can expose errors. |
| Astra/xhigh | Choose when costly rework combines with a chain of dependent decisions that must be reasoned through together before credible validation. For example, compatibility rules, migration order and rollback guarantees each depend on the others. An expensive but isolated decision still fits Astra/high. This is the worker ceiling. |

When conditions overlap, an affordable Astra/high takes precedence for costly rework. Use Astra/xhigh only for the additional reasoning need above. Otherwise use Sol/xhigh for cost-sensitive intensive work, with Sol/max as the narrow patch exception. If a hard limit excludes a preferred pair, reconsider eligible options against the original deliverable. A Terra caller compares Luna and Terra. An unavailable model or an unused tier is never a reason to raise effort.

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

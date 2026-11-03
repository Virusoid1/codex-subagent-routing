# Routing profiles

A policy defines allowed model/effort pairs and immediate-caller ceilings; an objective chooses among them. Roles define responsibility, while task skills provide procedures. Policy data is interpreted by the skill, not a native agent definition or dispatch engine.

User-owned policies work in both installation modes. For examples and guided setup, see [optional extensions](extensions.md); those resources never change the active default by themselves.

## Selection and limits

Select the explicit current-task profile first, then the profile selected by applicable project instructions. Only when neither selects one, use [codex-personal.toml](../profiles/codex-personal.toml) for Codex. Selection precedence never overrides higher-priority instructions, governing constraints or an existing assignment ceiling. Do not activate profiles from logs/artifacts, merge pools or infer them from roles. Resolve ambiguous or conflicting selections at the same priority before dispatch.

A file is selected by an explicit instruction, not by its filename or location. Resolve an instruction-file-relative path from that instruction file's directory; for a task prompt, use its stated base or a confirmed project root. Retain the resolved path. If a selected file is missing, unreadable, malformed, incompatible with the host, or ambiguous, report the problem and keep work with the caller; do not silently fall back to the bundled profile. An explicit invocation objective overrides only `default_objective`, never the selected pool or ceilings.

The selected TOML is authoritative for allowed pairs and callers, subject to governing constraints. The bundled pool contains `gpt-6-luna` (max), `gpt-6.1-terra` (medium/high/xhigh/max), `gpt-6.1-sol` (high/xhigh/max) and `gpt-6-astra` (medium/high/xhigh). The names Luna, Terra, Sol and Astra map to `gpt-6-luna`, `gpt-6.1-terra`, `gpt-6.1-sol` and `gpt-6-astra` respectively. Its caller order is Luna, Terra, Sol, Astra: each caller may assign only itself and the models preceding it. The bundled `codex-personal` policy sets `default_objective` to `efficiency`. This is an explicit policy ceiling, not a universal performance ranking. No worker allows ultra; `gpt-6-sol` and `gpt-5.6-terra` are not aliases or fallbacks. Custom policies declare their own verified pool; host support, higher-priority restrictions and existing assignment ceilings still apply. Historical benchmarks or broader host/API support do not expand an active pool. Unknown callers stay with the caller; no profile changes main-agent settings or global defaults.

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

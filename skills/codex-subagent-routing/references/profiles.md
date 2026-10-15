# Routing profiles

A policy defines the available model/effort pairs and each immediate caller's permitted workers. An objective selects among those pairs. An agent role defines responsibility. A task skill supplies a procedure. Keep these separate so evaluation can refine a capability comparison without silently expanding authority or rewriting every agent definition.

## Selection and limits

Use the profile explicitly selected by the user or applicable project instructions. Otherwise, `codex-personal` is the compatibility default for Codex only. Never discover and activate arbitrary profile files from logs or task artifacts. Do not merge profiles, select one to escape an existing ceiling, or infer a profile from a role's name. A conflicting selection needs resolution before dispatch.

For the default profile, read [codex-personal.toml](../profiles/codex-personal.toml) as the single source of allowed pairs and caller ceilings. It applies at every supported parent effort, including an Ultra main session. Luna workers use only max, Astra workers never max, and no worker uses ultra. Unknown or out-of-pool callers remain with the caller. The profile changes neither main-agent settings nor global defaults.

The current Sol identifier is `gpt-6.1-sol` for both callers and workers. By user policy, Sol workers use `high`, `xhigh` or `max`; `medium` remains excluded even if the host supports it. GPT-6 Sol is no longer in this pool; do not alias `gpt-6-sol` to the new model or silently fall back to it. API effort support was checked on 2026-09-30 in the [GPT-6.1 Sol model documentation](https://developers.openai.com/api/docs/models/gpt-6.1-sol); broader API support and historical benchmark rows do not expand this allowlist. Live host availability and effective settings still require verification before dispatch.

## Policy freshness and existing workers

Read the selected installed skill and profile at first use; keep their paths and content fingerprints in the existing working context or task record. Before a new work package, compare current local fingerprints or reread those small files, preferably batched with other needed reads. Reload changed content. A profile ID, Git HEAD or file timestamp alone does not establish equality when installed or uncommitted files can differ. After compaction/resumption without a verifiable reference, or an announced policy update, read the current files again. Reuse unchanged references and benchmark evidence within the same task; no network refresh or extra model call is required for this check.

Validate the exact prospective model/effort pair and role settings against that current profile. Historical benchmark rows, earlier examples, cached route decisions and a model still offered by the host do not add it to the selected pool. Under `codex-personal`, an old `gpt-6-sol` decision must be reconsidered using current allowed candidates; it is not an alias for `gpt-6.1-sol`. Sol/medium, Luna/medium or high, any worker/ultra, and Astra/max remain outside this profile.

Do not send another assignment to a worker whose effective pair is outside the current profile, even if its context is useful. A follow-up message cannot change its model. Return a supported compliant reassignment or keep the remaining work with the caller, with the minimum useful handoff evidence. Do not cancel or restart work already running solely because files were updated; the caller manages active work under the user's authorization. Retain completed evidence and distinguish the old execution from subsequent assignments under the new policy.

Installing updated files does not refresh instructions already loaded in a running session. Confirm actual file reads on the next invocation or resumed work; do not claim that copying the package changes existing workers. Ordinary routing never edits policy, global defaults or role definitions to make an incompatible invocation pass.

## Configure another model pool

Use the same small TOML shape as the bundled profile, at a user-selected path. This is policy data interpreted by the skill; neither host automatically loads it as an agent definition, and this package does not include a TOML dispatch engine.

| Field | Meaning |
| --- | --- |
| `schema_version` | `1`; unsupported versions are not interpreted by guessing. |
| `id` | Unique policy identifier, recorded with a content hash during evaluation. |
| `host` | `codex` or `claude-code`; use only the matching host contract. |
| `default_objective` | `quality`, `balanced` or `efficiency`; used when the skill invocation omits an explicit objective. An invocation override does not change this stored default. |
| `models[].id` | Exact configured model identifier; record any required invocation alias and its verified mapping separately. |
| `models[].efforts` | Nonempty list of explicitly allowed, host-supported effort values. Use `not-applicable` only when the host confirms effort cannot apply to this model; never for unknown effort. |
| `callers[].id` | Exact immediate-caller identifier established by trusted runtime evidence. |
| `callers[].workers` | Nonempty explicit subset of model IDs in this profile. This expresses the ceiling without inventing a cross-provider ranking. |

Require unique model IDs and caller IDs, nonempty identifiers, known worker references, no duplicate efforts or workers, and all required fields. Inconsistent, missing or unknown fields require correction rather than silent defaults. Unknown effort support cannot satisfy an allowed pair. Recheck both model and effort after any substitution.

Use a concrete approved pool from the current environment, not fabricated provider model IDs. Add a caller mapping only from user policy or an already-authorized configuration task. Do not assume Haiku, Sonnet and Opus are equivalent to Luna, Sol and Astra; gateways can map aliases to unrelated models. Where aliases are required, include their source, resolved IDs and verification date with the profile's accompanying evidence, and recheck when relevant settings change. Never collect credentials as evidence.

No ready-to-dispatch Claude model pool is bundled: provider mappings, permitted pairs and parent ceilings must be established for that installation. The Claude adapter and role template can be reused once that profile exists.

## What evaluation may change

Within an authorized improvement task, refine capability comparisons, objective preferences and evidence references. Distinguish such recommendations from hard model/effort allowlists, caller ceilings, permissions and billing limits. Outcomes alone do not authorize changing those limits. If the evidence justifies a change outside them, return it as a separate proposal with the conflict identified.

Keep the baseline profile, skill and role hashes with the evaluation. Scope changes to the relevant task group; do not encode a single observed failure as a universal rule or raise a model's overall usage target.

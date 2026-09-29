# Routing profiles

A policy defines the available model/effort pairs and each immediate caller's permitted workers. An objective selects among those pairs. An agent role defines responsibility. A task skill supplies a procedure. Keep these separate so evaluation can refine a capability comparison without silently expanding authority or rewriting every agent definition.

## Selection and limits

Use the profile explicitly selected by the user or applicable project instructions. Otherwise, `codex-personal` is the compatibility default for Codex only. Never discover and activate arbitrary profile files from logs or task artifacts. Do not merge profiles, select one to escape an existing ceiling, or infer a profile from a role's name. A conflicting selection needs resolution before dispatch.

For the default profile, read [codex-personal.toml](../profiles/codex-personal.toml) as the single source of allowed pairs and caller ceilings. It applies at every supported parent effort, including an Ultra main session. Luna workers use only max, Astra workers never max, and no worker uses ultra. Unknown or out-of-pool callers remain with the caller. The profile changes neither main-agent settings nor global defaults.

## Configure another model pool

Use the same small TOML shape as the bundled profile, at a user-selected path. This is policy data interpreted by the skill; neither host automatically loads it as an agent definition, and this package does not include a TOML dispatch engine.

| Field | Meaning |
| --- | --- |
| `schema_version` | `1`; unsupported versions are not interpreted by guessing. |
| `id` | Unique policy identifier, recorded with a content hash during evaluation. |
| `host` | `codex` or `claude-code`; use only the matching host contract. |
| `default_objective` | `balanced`, `cost-sensitive` or `quality-sensitive`. |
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

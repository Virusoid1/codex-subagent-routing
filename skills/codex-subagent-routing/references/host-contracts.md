# Host contracts

Use the dates in each host section. Current tool schemas and installed host versions take precedence. Read only the applicable host section. Inspect relevant model/effort/role settings, not credentials or unrelated configuration.

## Codex

For Codex CLI with ChatGPT sign-in, [OpenAI lists](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) **0.177.1+** for GPT-6.3 Astra and **0.166.0+** for GPT-6.2 Astra or Sol (checked 2026-12-12). GPT-6.1 Terra requires Codex CLI **0.159.0+** ([official model documentation](https://learn.chatgpt.com/docs/models), checked 2026-10-27). This model requirement does not establish full routing compatibility; verify account availability, the live tool schema and effective model/effort settings on the actual host.

Custom roles use TOML in `.codex/agents/` or `~/.codex/agents/`, with `name`, `description` and `developer_instructions`. Precedence, highest to lowest: role TOML `model` and `model_reasoning_effort` pins, explicit spawn settings, `[agents]` defaults, parent values. A model-only choice may inherit or default the effort: verify both. Live spawn surfaces can use different field names, so follow their current schemas for per-call settings.

Use verified inherited or role-pinned model/effort settings when compliant and useful; no redundant explicit overrides are required. When the effective pair must change, use supported controls and resolve any conflicting role pins. With `fork_turns`, full-history forks inherit settings and do not accept overrides. To select a different pair, use `none` and a self-contained handoff, or another live-schema-supported mode that permits overrides. Inherited Ultra and Persistent remain outside the bundled worker pool. Do not assume other Codex surfaces expose the same fields.

On the current collaboration surface, `followup_task` continues an existing worker, starting a turn when idle or delivering instructions during active work; `send_message` does not wake an idle worker. Neither exposes model, effort or role overrides. Check the live schema before using another host's controls; a follow-up does not clear prior context or replace role instructions.

Reuse compatible roles. If the full package's role assets are present, the optional model/effort-unpinned Codex example is at `../assets/agents/codex/routing-contract-worker.toml`; it is not part of a minimal install. Supply accessible task-skill paths in the brief; copying definitions does not prove session loading.

Source checked 2026-10-17: [OpenAI subagent documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents).

### Codex dispatch checks

The concrete model/effort examples below use the bundled `codex-personal` policy. For an explicitly selected custom policy, check its allowed pairs with the same host, inheritance and verification rules.

| Situation | Required check |
| --- | --- |
| Verified inherited or role-pinned pair | Verify both effective settings against the policy, immediate caller's allowance, user constraints and live host support. A Terra/high caller may use a full-history fork with a compatible unpinned role when the inherited Terra/high pair is verified and eligible. |
| Luna/max with supported explicit overrides | `model="gpt-6-luna"`, `reasoning_effort="max"`, compatible fork mode such as `fork_turns="none"`; no inherited Ultra or unspecified effort. |
| Terra with supported explicit overrides | `model="gpt-6.1-terra"` with explicit `medium`, `high`, `xhigh` or `max`; check current host support and caller allowance. Do not inherit Luna/max or use `gpt-5.6-terra` as an alias. |
| Sol 6.2 with supported explicit overrides | `model="gpt-6.2-sol"` with `high` or `xhigh`. Legacy `gpt-6.1-sol` is `max` only. Never substitute historical `gpt-6-sol`. |
| Astra 6.3 with supported explicit overrides | `model="gpt-6.3-astra"` with `medium`, `high` or `xhigh`. Only a verified 6.3 Astra caller may select it. `gpt-6.2-astra` and `gpt-6-astra` are caller-only. |
| Bare role, model-only setting or pinned role | Resolve pins/defaults/inheritance and verify the effective pair. Retain compliant settings; use explicit supported controls only when a change is needed. If compliance cannot be established, retain work with the caller, without changing global settings. |
| Existing worker or changed policy | Verify the effective pair before further assignment. A follow-up preserves settings unless a supported host control changes them. |

Use overrides only when the live tool permits them. On 2026-12-12 one Codex surface exposed `fork_context` and listed all five worker models, including Luna. It restricted explicit model overrides to user requests. Other surfaces can expose `fork_turns` with different constraints. A model listing alone grants no override permission. Verify inherited settings and role pins, including when a full-history fork is required.

### CC Switch aggregation

[CC Switch's aggregation guide](https://github.com/farion1231/cc-switch/blob/main/docs/user-manual/en/4-proxy/4.6-aggregation.md) describes how published IDs select providers and how Codex subagent defaults are set. Check the active catalog and live worker controls, including `default_subagent_model` and `default_subagent_reasoning_effort` when present. Never change the default provider or client configuration as a routing side effect.

The personal policy uses two optional IDs observed on 2026-12-12. Verify both the namespace and the model name at dispatch. A suffix match, another provider with the same display name, or a sibling Flash model is insufficient. Recheck the effective target after any role pin or inherited setting. A published effort is a selectable control, not proof that the upstream service applied it. See [provider permissions](profiles.md#optional-cc-switch-workers) and [external model fallback](profiles.md#external-model-fallback). A GPT replacement still requires a verified working route if it shares the same proxy.

## Claude Code

Custom roles use Markdown with YAML frontmatter in `.claude/agents/` or `~/.claude/agents/`. Current Claude Code documentation resolves subagent model in this order: per-invocation model, role `model`, `CLAUDE_CODE_SUBAGENT_MODEL`, then the main conversation's model. Before v2.1.251 the environment variable took precedence; `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` (v2.1.257+) suppresses per-invocation and role choices. When both variables are set, `CLAUDE_CODE_SUBAGENT_MODEL` supplies the forced model; with only the force variable, the main conversation's model is used except for the built-in Explore subagent. A Claude Code `agent.spawn` hook may also replace the per-invocation model. Check the installed version, provider, allowlist substitutions and active overrides.

Resolve aliases and allowlist substitutions; never treat a family alias as a verified exact model ID. Role-frontmatter `effort` overrides session effort subject to model support, maximum-effort policy and the `CLAUDE_CODE_EFFORT_LEVEL` environment override. Claude Code documents a per-invocation `effort` parameter for non-fork subagents from v2.1.292; it overrides role effort but not that environment variable or maximum-effort policy. Use it only when the installed host and active tool schema expose it. Otherwise rely on verified compatible inherited or role settings, or report the limit; do not invent a field. Effort support and meaning vary by model, and a thinking toggle is not an effort level.

If the full package's role assets are present, the optional model/effort-unpinned Claude example is at `../assets/agents/claude-code/routing-contract-worker.md`; it is not part of a minimal install. No ready-to-dispatch Claude model pool is bundled: use an explicitly selected policy with verified model/effort pairs and caller limits. Supply relevant skills in the brief or supported frontmatter `skills`; do not preload the entire catalog.

Sources checked 2026-10-17: [Claude Code subagents](https://code.claude.com/docs/en/sub-agents) and [model configuration](https://code.claude.com/docs/en/model-config).

## Precedence is host-specific

Model and effort resolution differs by host: Codex ranks role pins above explicit spawn settings, while Claude Code ranks a per-invocation model above the role setting. Apply the order of the applicable host section and re-resolve the effective pair there; do not carry one host's precedence into the other.

## Evidence boundaries

A catalog proves definitions in its scope, not plugin enablement, registration or running workers. Roles cannot grant permissions or enforce a sandbox; do not enable plugins or rewrite/install host configuration as a routing side effect.

Dispatch arguments establish requested settings. Trusted host/turn metadata can establish recorded settings, not necessarily the gateway's served backend. Keep requested, resolved and observed identities separate. Aliases and worker self-reports are not backend proof; initial-context rows without matching usage are not consumption evidence. Preserve unknowns without verification-only workers or repeated polling.

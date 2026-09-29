# Host contracts

Checked against official documentation on 2026-09-29. The live tool schema and applicable host version remain authoritative. Inspect only relevant model, effort, role and skill settings; exclude credentials and unrelated configuration from reports.

## Codex

Custom roles use standalone TOML in `.codex/agents/` or `~/.codex/agents/`, with `name`, `description` and `developer_instructions`. A custom role's model/effort fields override dispatch settings. Before that layer, explicit spawn settings override agent defaults, then parent values. Selecting a model without an effort may use its default; a role that sets only the model can retain previously resolved effort. Check the resulting pair.

Where the active spawn tool supports `model` and `reasoning_effort`, set both. For a tool exposing `fork_turns`, use `none` plus a self-contained brief or a supported positive turn count when overriding settings; a full-history fork inherits settings and cannot promise a different routed profile. Do not assume another Codex surface exposes identical parameters.

Reuse existing roles. The optional [role template](../assets/agents/codex/routing-contract-worker.toml) leaves model and effort unpinned. Refer to required task skills in the brief and verify that their paths are accessible. Copying a skill or role file does not prove a new session loaded it.

Source: [OpenAI Docs: subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## Claude Code

Custom roles use Markdown with YAML frontmatter in `.claude/agents/` or `~/.claude/agents/`. On current versions, model resolution normally follows invocation parameter, role model, `CLAUDE_CODE_SUBAGENT_MODEL`, then main model. Before 2.1.251 the environment variable took precedence. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`, available from 2.1.257, changes this behavior; forks and inherited skill contexts need separate checking.

Inspect alias mappings and allowlist substitutions before treating a requested model as effective. Frontmatter `effort` can override inherited session effort, subject to model support. Do not invent a per-call effort field when the active tool does not expose one. Use a role with a verified compatible effort or a verified compliant inherited value; otherwise report the limitation. A per-subagent thinking toggle is not equivalent to effort.

Use the optional [role template](../assets/agents/claude-code/routing-contract-worker.md) only after resolving its effective settings. Available task skills can be named in the handoff; frontmatter `skills` can preload selected installed skills. Avoid preloading the whole catalog.

Source: [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents).

## Evidence boundaries

An agent catalog proves available definitions only for that catalog's scope. Installed plugins, enabled plugins, registered roles and running workers are different observations. Record the source and host version, not just a role count.

Role text does not enforce a sandbox. Tool and permission controls stay with the host and user's settings. Do not enable plugins, rewrite global settings, weaken tool restrictions or install agent definitions as a side effect of route selection.

An alias, configuration model string or worker self-report does not establish the backend served by a gateway. Preserve requested, resolved and observed values separately; unresolved conflicts are not evidence of a successful route.

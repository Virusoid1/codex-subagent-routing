# Guided policy and role configuration

Use this optional, agent-guided workflow only when the user requests configuration help. It is not an installer prompt, a dispatcher or a background optimizer. Full installation supplies the guide and templates but does not run this workflow. Minimal installations can still use existing policies and native roles.

The result is a reviewed proposal and, when requested, **inactive drafts outside the installed skill and all host discovery directories**. Never enable a policy or register a role as a side effect. Never overwrite existing configuration, even when the user asks to revise it: prepare a new candidate and show the differences.

## 1. Establish what the user wants

Reuse information already provided. Ask only about missing choices that affect the result, in small groups:

| Choice | Information needed |
| --- | --- |
| Host and scope | Codex or Claude Code; intended project or personal use; actual version and supported controls |
| Model pool | Exact configured worker IDs, supported efforts and allowed workers for each immediate caller |
| Objective | `quality`, `balanced` or `efficiency`; task-specific preferences, if any |
| Roles | Create a new role or revise a user-owned one; responsibility, task boundary, relevant skills, output and checks |
| Draft destination | A new user-owned directory outside the installed skill and auto-discovered skill/agent directories |

For Codex, offer the bundled policy as a starting point without silently selecting the narrower custom example. For Claude Code, obtain verified provider settings; do not translate Codex names or effort levels by analogy. Read only relevant non-secret settings or ask for sanitized values. Never request API keys or copy credentials into drafts.

When settings or caller identity cannot be verified, mark them unresolved and keep the proposal inactive. Do not dispatch workers or probe paid models to fill the gaps. See [host support](host-support.md) for the limits on other coding agents.

## 2. Separate policy from roles

| File | Responsibility |
| --- | --- |
| `routing-policy.toml` | Default objective, exact model/effort pool and caller allowlists; use the [profile contract](profiles.md#configure-another-model-pool) |
| `routing-preferences.md`, when needed | Short task-fit preferences within the selected policy and objective; no quotas or duplicated hard limits |
| Role draft in the host's native format | Responsibility, scope, relevant skills, expected output and checks |

Keep role model/effort settings unpinned unless the user explicitly needs a fixed pair. A reviewer role can be used with different allowed models; its responsibilities do not establish a model floor. If pins are requested, explain their host-specific precedence and check them against the policy. A role cannot grant permissions, enable tools or weaken the host sandbox.

Use the [Codex role template](../assets/agents/codex/routing-contract-worker.toml) or [Claude Code role template](../assets/agents/claude-code/routing-contract-worker.md) as a starting point, not as an activated role. Follow the [current host contract](host-contracts.md) and avoid unsupported fields. Give a new role a non-conflicting name; do not shadow a built-in, plugin or existing user role. Reference only skills that are actually available.

## 3. Preview before writing

Show the proposed paths, policy values, role responsibilities and unresolved constraints. For an existing configuration, read it without changing it and show the meaningful candidate differences. Explain which defaults remain unchanged and that drafts are not active.

Ask for a write decision unless the user's existing request already clearly authorizes generating those drafts. Declining or requesting discussion produces no files. A suggested destination such as `<project-root>/routing-drafts/<new-name>/` must be confirmed as outside that host's watched/discovery paths; do not assume a directory name makes it inert.

## 4. Write only new, inactive drafts

Check actual resolved paths, including symlinks/junctions. Refuse an existing destination and choose another with the user. Use exclusive file creation so a late-arriving file is not overwritten. Keep the output limited to requested policy, preferences and role drafts; do not copy logs or unrelated settings.

Do not write into `.codex/agents`, `.claude/agents`, skill discovery directories, host settings, `AGENTS.md` or `CLAUDE.md` during draft generation. Do not modify the installed default profile. Keep model IDs and limits in the policy, not in duplicated global instructions.

## 5. Validate and report the drafts

- Validate the TOML field contract, unique IDs, efforts and caller references; a caller need not itself be a worker model.
- Check native role syntax, required fields, name conflicts, accessible skill references and any model/effort pin conflicts.
- Resolve policy paths consistently and distinguish static validity from live host support, loaded instructions and actual dispatch.
- Report created paths and content hashes, meaningful differences and unresolved settings. State explicitly: **not activated**.

This workflow has no standalone configuration generator or policy validator. The coding agent performs the guided review using available parsers and verified host evidence. A valid TOML document or copied role file alone does not establish routing correctness or runtime loading.

## Activation is a separate operation

After reviewing the drafts, the user may separately request activation. Confirm the exact policy-selection rule and native role destinations; preserve existing files and stop on conflicts. A new policy reference may be supplied explicitly in a task, or added to an instruction file only when that edit is authorized. A preferences file is inert unless explicitly read or referenced as applicable guidance.

Likewise, copying a role to a verified discovery directory requires a separate request and must not replace an existing role. Confirm host loading separately, without verification-only worker spawns. Unknown caller identity or unsupported effective model/effort still blocks delegation. File edits do not change running workers or authorize cancelling them.

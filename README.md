# Subagent Routing

English | [Simplified Chinese](README.zh-CN.md)

A skill that helps **Codex or Claude Code choose suitable subagents for each task**, instead of giving every worker the same model and reasoning effort.

When your main coding agent delegates implementation, investigation or review, this skill guides which role, task skills, model and reasoning effort to use. The aim is to balance result quality, time and total completion cost, including retries and work the main agent has to redo.

**Highlights**

- **Task-specific choices:** `quality`, `balanced` and `efficiency` guide model/effort selection without changing the main agent, including Ultra.
- **Lightweight by default:** a Markdown skill with no extra routing service; start minimal, add evaluation and setup resources with Full.
- **Custom policies and roles:** manage model/effort limits and native role instructions separately, without automatic activation.
- **Local evaluation:** inspect Codex usage offline; assess routing with acceptance, rework and total cost, not call-share targets.

[Default routing](#default-routing) | [What is included](#what-is-included) | [Automatic routing](#automatic-routing-with-agentsmd) | [Quick start](#quick-start) | [Objectives](#choose-an-objective) | [Customize routing](#customize-routing) | [Documentation](#documentation)

## Default routing

For Codex, when no custom policy is selected:

- **`efficiency` is the default objective.** Prefer Terra `high` for bounded coding and investigation, including new features, cross-file changes, refactoring and tests. Retain Luna `max` for straightforward extraction, mechanical edits and repeatable tasks with cheap checks. `balanced` uses the same starting preference.
- **Choose effort and larger models for a concrete benefit.** Terra `medium` remains suitable for simpler writing or visual/computer-use tasks; `xhigh`/`max` need a specific reasoning benefit and comparison within the caller's eligible pool. Include Sol only when policy, caller limits, user constraints and verified host support allow it. Sol or Astra can be selected directly when justified and allowed, without a failed lower-model attempt.
- **The main agent stays unchanged, including Ultra.** Workers respect the immediate parent's model limits and do not use Ultra.
- **Minimal and Full use the same routing policy.** Full adds evaluation and customization resources, not different defaults.

See [objectives](#choose-an-objective) and [allowed model/effort pairs](#bundled-model-policy) for details. A selected custom policy replaces these defaults; Claude Code requires an explicitly configured model pool.

Terra is the profile's higher-capability alternative to Luna. The `high` coding default is a user-selected preference; official guidance starts at `medium`. [Evidence checked 2026-10-27](skills/codex-subagent-routing/references/benchmark-evidence.md#terra-evidence-checked-2026-10-27) does not establish measured local quality, latency or savings.

## What is included

| Part | What it does |
| --- | --- |
| **Routing skill** | Guides the main agent's choice of worker role, task skills, model and effort before delegation. |
| **Routing policy** | Defines allowed worker models, efforts and immediate-parent limits. It is separate from native role files, which describe a worker's role and instructions. |
| **Local evaluator** | The full install includes a standalone evaluator for Codex usage metadata; it does not read Claude Code logs. |

This is a Markdown-based skill, **not a model proxy or an agent runtime**. Codex or Claude Code still launches and manages workers. The skill does not change your main model, grant permissions, or guarantee lower costs; actual quality and savings need task-level evidence.

## Automatic routing with AGENTS.md

**For everyday use in Codex:** install the skill with the [agent guide](README_Agents.md), then add the short rule below to your project's `AGENTS.md`, or your Codex home `AGENTS.md` for use across projects. You can then describe tasks normally, without mentioning the skill each time.

```markdown
## Subagent routing

Before authorized delegation, read and follow `codex-subagent-routing`, using
the user's objective or profile default. Keep the main agent unchanged,
including Ultra; if compliant routing cannot be verified, keep work with the caller.
```

The rule tells Codex to read the skill before authorized delegation. Start a new session after adding it. Path-based references and loading checks are covered in the [Agent installation guide](README_Agents.md#optional-agentsmd-integration).

**Ultra stays with the main agent.** Workers use the selected objective and [allowed model/effort pairs](#bundled-model-policy), not inherited Ultra. Ultra does not automatically choose `quality` or authorize delegation. The same routing guidance works at other main-agent effort levels; it is not a UI-mode switch.

Existing and new workers are compared by task fit, context relevance and remaining completion cost; neither is preferred automatically. [Reuse and handoff checks](skills/codex-subagent-routing/SKILL.md#dispatch-and-handoff) cover busy workers, stale assumptions and independent review.

## Quick start

### Choose an installation mode

| Mode | Included | Use it for |
| --- | --- | --- |
| **Minimal** (default) | Routing entrypoint, license, default policy, profile and host contracts, and the extension index. Routing at runtime needs no Python. | Everyday subagent routing. |
| **Full** | Minimal plus capability comparisons and the evaluation, customization, configuration and host-support guides; policy and native role templates; an outcome-record template; six standalone evaluator files under `scripts/evaluation/`. | Local Codex usage analysis or the additional setup materials. |

The same package serves Codex and Claude Code; choose the confirmed skill destination for that host. Full-mode evaluation requires Python 3.10 or later and reads Codex logs only. User policies and native roles can still be created or customized outside the skill with a minimal install; full mode adds examples and guidance. Installing templates does not activate them.

### 1. Preview an installation

Give your coding agent one of these instructions from a trusted repository checkout:

```text
Read README_Agents.md and preview a minimal installation for my current host at personal scope. Do not write files.
```

For the full package, request:

```text
Read README_Agents.md and preview a full installation for my current host at personal scope. Do not write files.
```

For optional policy or role setup:

```text
Use the full skill's configuration guide to help draft an inactive policy or role.
Ask for missing host/model pool, default objective, task preferences, role intent and new destination.
Preview first; write only after I ask, and do not activate the draft.
```

The installer previews by default without writing files or creating directories. Its destination parent must already exist, and the target must be outside the source checkout. Review the resolved destination, file list and plan fingerprint. Apply must include that preview's fingerprint; if any plan input changes, preview again. Apply only when the user's request already authorizes that exact destination and mode; otherwise ask before applying. It writes only to a destination that does not already exist. The [agent guide](README_Agents.md) documents host paths, exact commands and verification.

> [!IMPORTANT]
> Installation does not change global settings, edit agent instructions, activate roles, or select a custom policy. Before routing, confirm the selected profile's model and effort pairs are available in your host.

GPT-6.1 Terra requires **Codex CLI 0.159.0 or later**, according to the [official model documentation](https://learn.chatgpt.com/docs/models) checked on 2026-10-27. This model requirement is not a full compatibility guarantee; see the [documented minimum and observed host coverage](README_Agents.md#check-host-compatibility).

### 2. Invoke the skill when needed

Prefer explicit control? Mention the skill and objective directly, with or without the optional `AGENTS.md` rule.

In Codex:

```text
$codex-subagent-routing balanced Review this change against its acceptance criteria.
```

In Claude Code, also select a profile configured for your provider:

```text
/codex-subagent-routing balanced Use the policy at <policy-path> to review this authorized change.
```

The routing skill itself needs no API key, Python, Node.js or background service. Worker execution uses the host's access, tools and billing.

## Choose an objective

| Objective | Prioritizes |
| --- | --- |
| `quality` | First-pass reliability and relevant quality, within budget and latency limits. |
| `balanced` | Quality, latency and total completion cost together. |
| `efficiency` **(default)** | Lower total completion cost at the same required acceptance level. |

In the bundled Codex pool:

- **Balanced:** prefer Terra/high for bounded coding and investigation, including moderate complexity and discovery.
- **Efficiency:** use the same Terra coding preference; retain Luna/max for straightforward, repeatable work and Terra/medium for simpler writing or visual tasks.
- **Quality:** compare relevant reliability evidence without a lower-model preference.

When eligible, Sol can be the initial choice for coupled invariants, difficult causal reasoning or costly correction. No failed lower-model trial is required. Terra/xhigh or max needs a specific reasoning benefit and comparison with eligible alternatives, including Sol only when allowed and available. A Terra caller compares Luna/Terra options, including lower-effort Terra where available; Sol's exclusion alone does not justify higher effort.

An objective overrides the profile default for that invocation only. It does not change permissions, acceptance criteria or the immediate parent's model ceiling.

## Customize routing

For a Codex project-specific model pool or caller limits, Full mode includes `profiles/codex-custom.example.toml` as an inert example and a [customization guide](skills/codex-subagent-routing/references/customization.md). Minimal mode includes neither, but existing user policies still work through the core [profile contract](skills/codex-subagent-routing/references/profiles.md). To author a new policy with the example and guide, use a full package or the trusted source checkout. Copy the example to the target project's `routing-policy.toml`, then edit documented fields. Neither installation mode creates or selects a project policy automatically. Keep the user-owned copy outside the installed skill and select it explicitly in a skill invocation or a short line in the project's existing `AGENTS.md` routing rule. The skill does not discover a policy by filename. Keep task-specific preferences in ordinary project instructions; do not add undocumented TOML fields.

The example keeps its worker pool at Luna/max and Sol/high or xhigh. Terra is a caller only and may assign Luna; the example does not inherit the personal profile's Terra worker allowance.

Native role files are separate from routing policies: a policy sets model/effort limits and caller ceilings, while a role describes a worker's responsibility and instructions. Full mode adds role templates and a [configuration guide](skills/codex-subagent-routing/references/configuration-guide.md); Minimal users can still create or customize user-owned native roles outside the skill. Templates are not registered or activated by installation. Verified compliant inherited or role-pinned settings need no redundant overrides; the host contract and caller ceilings still apply.

An explicit task policy takes precedence over a project selection. The bundled Codex default applies only when neither selects a policy; governing restrictions and caller limits still apply. An explicit objective changes only the selected policy's default objective for that invocation, not its model pool or constraints. If a selected policy is invalid, report it rather than silently falling back. See the [customization guide](skills/codex-subagent-routing/references/customization.md) for field validation and path resolution.

## Bundled model policy

The [Codex personal profile](skills/codex-subagent-routing/profiles/codex-personal.toml) is a project preference, not an official ranking or an account-access guarantee.

| Worker model | Allowed effort |
| --- | --- |
| Luna (`gpt-6-luna`) | `max` |
| Terra (`gpt-6.1-terra`) | `medium`, `high`, `xhigh`, `max` |
| Sol (`gpt-6.1-sol`) | `high`, `xhigh`, `max` |
| Astra (`gpt-6-astra`) | `medium`, `high`, `xhigh` |

**Parent ceiling:** Luna can assign Luna; Terra can assign Luna or Terra; Sol can assign Luna, Terra or Sol; Astra can assign any model in this pool. Each nested assignment uses its immediate parent's limit. This ceiling is a policy choice, not a universal performance ranking.

No worker uses `ultra`. The policy does not change the main agent's model or effort. The bundled callers are `gpt-6-luna`, `gpt-6.1-terra`, `gpt-6.1-sol` and `gpt-6-astra`; a main agent on another model needs a custom policy or keeps work with the caller.

**Claude Code:** host guidance and a role template are included, but no ready-to-dispatch provider model pool. [Configure a matching profile](skills/codex-subagent-routing/references/profiles.md#configure-another-model-pool); do not infer provider mappings from aliases.

## Evaluate routing

The optional [local evaluator](eval/README.md) reads Codex usage metadata and produces summaries and offline charts. The full install places its standalone files under `scripts/evaluation/`; it needs Python 3.10+, makes no network or model calls, and does not read Claude Code logs.

Usage is only part of the evidence. Compare similar tasks using acceptance results, failed attempts, parent rework, latency and full completion cost. **Model-call shares are observations, not optimization targets.** No paid model trials or measured local savings are claimed here.

## Before you use it

- Routing requires host tools and a verifiable effective model/effort. If a compliant route cannot be established, work stays with the caller.
- Installation and ordinary use do not change global rules or permissions. Adding the optional `AGENTS.md` rule is a separate, intentional step.
- Do not share real session logs, prompts, credentials or private task data. Read [Security and Privacy](SECURITY.md) before sharing reports.

## Documentation

| I want to... | Read |
| --- | --- |
| Install, verify or upgrade | [Installation guide for coding agents](README_Agents.md) |
| Prepare an optional inactive policy or role draft | [Configuration guide](skills/codex-subagent-routing/references/configuration-guide.md) |
| Understand the routing procedure | [Skill entrypoint](skills/codex-subagent-routing/SKILL.md) |
| Customize a project policy | [Customization guide](skills/codex-subagent-routing/references/customization.md) |
| Configure a supported host | [Host support](skills/codex-subagent-routing/references/host-support.md) and [profiles](skills/codex-subagent-routing/references/profiles.md) |
| Inspect host behavior contracts | [Host contracts](skills/codex-subagent-routing/references/host-contracts.md) |
| Inspect the reasoning behind preferences | [Capability comparisons](skills/codex-subagent-routing/references/codex-capabilities.md) and [dated benchmarks](skills/codex-subagent-routing/references/benchmark-evidence.md) |
| Analyze usage or improve a policy | [Evaluator guide](eval/README.md) and [evaluation workflow](skills/codex-subagent-routing/references/evaluation.md) |
| Contribute or report a vulnerability | [Contributing](CONTRIBUTING.md) and [Security and Privacy](SECURITY.md) |

## License

[MIT](LICENSE), with a license copy included in the skill package. Community-maintained; not an official OpenAI or Anthropic component.

# Subagent Routing

English | [Simplified Chinese](README.zh-CN.md)

Lightweight guidance for choosing subagents in the native Codex or Claude Code workflow, with an optional read-only collector for recorded Codex usage.

For users who want the host to manage workers while making explicit routing choices and inspecting recorded usage, the skill guides selection of role, task skills, model and reasoning effort. Its objective is to balance quality, time and total completion cost, including retries and parent rework.

**Highlights**

- **Task-specific choices:** `quality`, `balanced` and `efficiency` guide model/effort selection without changing the main agent, including Ultra.
- **Lightweight by default:** a Markdown skill with no extra routing service; start minimal, add evaluation and setup resources with Full.
- **Custom policies and roles:** manage model/effort limits and native role instructions separately, without automatic activation.
- **Read-only local evidence:** inspect Codex usage offline; assess outcomes separately using acceptance, rework and total cost.

[Default routing](#default-routing) | [What is included](#what-is-included) | [Automatic routing](#automatic-routing-with-agentsmd) | [Quick start](#quick-start) | [Objectives](#choose-an-objective) | [Customize routing](#customize-routing) | [Documentation](#documentation)

## Default routing

For Codex, when no custom policy is selected:

- **The default objective is `efficiency`.** Under `balanced` and `efficiency`, start with Terra `high` for bounded coding or investigation against a known or readily verifiable contract. Luna `max` suits exact, easily checked edits when the host supports it. Terra `medium` suits interpretation of supplied material, `xhigh` addresses interacting constraints, and `max` is for a sustained, checkable argument.
- **Sol 6.2.** Choose `high` when a targeted check can distinguish competing explanations across components. Prefer `xhigh` for cost-sensitive, high-intensity work such as a diagnosis requiring several dependent probes. Reserve `max` for budget-sensitive work judged primarily on patch quality. For questions about implicit repository behavior, also consider Sol 6.1 `max`.
- **Astra 6.2.** Consider `medium` for a time-limited, bounded decision when the task gives a specific reason to use Astra. Choose `high` directly when rework would be costly and the budget permits. Use `xhigh`, the ceiling, when several such decisions must be reasoned through together before they can be validated. [All model and effort choices](skills/codex-subagent-routing/references/profiles.md#personal-effort-choices)
- **The main agent stays unchanged, including Ultra.** Workers respect the immediate parent's model limits and do not use Ultra.
- **Minimal and Full use the same routing policy.** Full adds evaluation and customization resources, not different defaults.

See [objectives](#choose-an-objective) and [allowed model/effort pairs](#bundled-model-policy) for details. A selected custom policy replaces these defaults; Claude Code requires an explicitly configured model pool.

[Sol and Astra evidence checked 2026-11-19](skills/codex-subagent-routing/references/benchmark-evidence.md#astra-and-sol-evidence-checked-2026-11-19) informs these preferences; local outcomes remain unvalidated. Terra is the profile's higher-capability alternative to Luna. The `high` coding default is a user-selected preference; official guidance starts at `medium`. [Evidence checked 2026-10-27](skills/codex-subagent-routing/references/benchmark-evidence.md#terra-evidence-checked-2026-10-27) does not establish measured local quality, latency or savings.

## What is included

| Part | What it does |
| --- | --- |
| **Routing skill** | Guides the main agent's choice of worker role, task skills, model and effort before delegation. |
| **Routing policy** | Defines allowed worker models, efforts and immediate-parent limits. It is separate from native role files, which describe a worker's role and instructions. |
| **Usage collector** | The full install includes a read-only collector for Codex usage metadata; it does not evaluate outcomes or read Claude Code logs. |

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

The installer previews without writing. Review the destination, mode, files and fingerprint, then apply with that fingerprint when your request authorizes that exact destination and mode. It creates only an absent destination. See the [agent guide](README_Agents.md) for commands, receipts and upgrades. Installation does not activate roles or policies, change instructions or permissions, or prove runtime loading. Confirm host support before routing.

GPT-6.1 Terra requires Codex CLI **0.159.0 or later**, according to the [official model documentation](https://learn.chatgpt.com/docs/models) checked on 2026-10-27; this does not guarantee full compatibility. See [host coverage](README_Agents.md#check-host-compatibility).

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

An objective applies only to that invocation; it does not change permissions, acceptance criteria, the selected pool or the immediate parent's ceiling. See [default routing](#default-routing) for the personal profile's preferences.

## Customize routing

A routing policy defines allowed model/effort pairs and caller ceilings; native role files define responsibilities and instructions. Neither is activated by installation. Full mode includes examples and a [customization guide](skills/codex-subagent-routing/references/customization.md); the [profile contract](skills/codex-subagent-routing/references/profiles.md) defines selection and validation. Keep user-owned policies outside the installed skill and select them explicitly. An invalid selection is reported, not silently replaced.

Claude Code requires an explicit provider model pool. Do not infer provider mappings from aliases. See the [configuration guide](skills/codex-subagent-routing/references/configuration-guide.md) for inactive policy or role drafts.

## Bundled model policy

The [Codex personal profile](skills/codex-subagent-routing/profiles/codex-personal.toml) is a project preference, not an official ranking or an account-access guarantee.

| Worker model | Allowed effort |
| --- | --- |
| Luna (`gpt-6-luna`) | `max` |
| Terra (`gpt-6.1-terra`) | `medium`, `high`, `xhigh`, `max` |
| Sol (`gpt-6.2-sol`) | `high`, `xhigh`, `max` |
| Astra (`gpt-6.2-astra`) | `medium`, `high`, `xhigh` |
| Legacy Sol (`gpt-6.1-sol`), retained for repository Q&A | `max` |

**Parent ceiling:** Luna can assign Luna; Terra can assign Luna or Terra; Sol 6.2 can assign Luna, Terra, legacy Sol or Sol 6.2; Astra 6.2 can assign any worker in the pool. Legacy Sol 6.1 and Astra 6 callers can assign only Luna, Terra or legacy Sol. Each nested assignment uses its immediate parent's limit. This ceiling is a policy choice, not a universal performance ranking.

No worker uses `ultra`. The policy does not change the main agent's model or effort. The bundled callers are `gpt-6-luna`, `gpt-6.1-terra`, `gpt-6.1-sol`, `gpt-6.2-sol`, `gpt-6.2-astra` and `gpt-6-astra`; a main agent on another model needs a custom policy or keeps work with the caller.

**Claude Code:** host guidance and a role template are included, but no ready-to-dispatch provider model pool. [Configure a matching profile](skills/codex-subagent-routing/references/profiles.md#configure-another-model-pool); do not infer provider mappings from aliases.

## Evaluate routing

The optional [local collector](eval/README.md) reads Codex usage metadata and produces summaries and offline charts; it does not assess task outcomes. The full install places its standalone files under `scripts/evaluation/`; it needs Python 3.10+, makes no network or model calls, and does not read Claude Code logs.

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

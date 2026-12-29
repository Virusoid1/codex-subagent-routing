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

The bundled Codex policy defaults to `efficiency`. All three objectives share the same pool, permissions and required checks.

- **Known work.** Use Luna `max` for exact mappings with exhaustive comparison. Prefer Terra `high` for known behavior with a decisive test, `xhigh` for interacting cases and `max` for sustained proofs of fixed invariants.
- **Judgment.** For a local diagnosis with one cheap decisive check, efficiency favors Terra `high`, balanced favors Astra 6.3 `medium` and quality favors Astra 6.3 `high`. If mistakes would spread before validation, all three favor Astra `high`. Reserve `xhigh` for costly decisions requiring joint validation.
- **Exceptions.** Consider Sol 6.1 `max` for implicit repository behavior. Compare Sol 6.2 when Astra is excluded or task or cost evidence favors Sol. [Selection by task and objective](skills/codex-subagent-routing/references/profiles.md#personal-effort-choices)
- **The main agent stays unchanged, including Ultra.** Workers respect the immediate parent's model limits and do not use Ultra.
- **Minimal and Full use the same routing policy.** Full adds evaluation and customization resources, not different defaults.

See [objectives](#choose-an-objective) and [allowed model/effort pairs](#bundled-model-policy) for details. A selected custom policy replaces these defaults; Claude Code requires an explicitly configured model pool.

[Codex results and plan terms checked 2026-12-12](skills/codex-subagent-routing/references/benchmark-evidence.md#astra-and-sol-evidence-checked-2026-12-12) and [Terra evidence](skills/codex-subagent-routing/references/benchmark-evidence.md#terra-evidence-checked-2026-10-27) inform these preferences. Standard-speed included usage cannot predict purchased credits or API spending. Local acceptance, latency and savings remain unverified.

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

GPT-6.3 Astra requires Codex CLI **0.177.1 or later** with ChatGPT sign-in. See [host compatibility and sources](README_Agents.md#check-host-compatibility).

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

| Objective | Priority | Dependent probes with cheap local checks |
| --- | --- | --- |
| `quality` | Prefer first-pass reliability. Use `high` earlier for uncertain judgments. | Astra `high` |
| `balanced` | Weigh reliability, time through acceptance and cost. Use `medium` for a focused judgment. | Astra `high` |
| `efficiency` (bundled default) | Minimize total cost including checks and rework. | Astra `medium` |

Under `efficiency`, prefer a lower-cost route and a cheap check when the author can catch and fix the likely mistake before handoff. Spend more within budget when avoiding downstream rework or releasing a blocked task sooner justifies the extra cost at the same acceptance level. [When a more expensive route is worthwhile](skills/codex-subagent-routing/references/profiles.md#when-efficiency-justifies-a-more-expensive-route)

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
| Sol (`gpt-6.2-sol`) | `high`, `xhigh` |
| Astra (`gpt-6.3-astra`) | `medium`, `high`, `xhigh` |
| Legacy Sol (`gpt-6.1-sol`), retained for repository Q&A | `max` |
| MiniMax M4 (`ccs-minimax/MiniMax-M4`), optional | `max` |
| GLM 5.4 (`ccs-zhipu/glm-5.4`), optional | `max` |

**Each assignment uses the immediate parent.** Luna can assign Luna. Terra adds Terra. Legacy Sol 6.1 and Astra 6 callers can assign Luna, Terra and legacy Sol. Sol 6.2 and Astra 6.2 can assign those three plus Sol 6.2. Only Astra 6.3 can assign all five GPT workers and the two optional external workers. Neither external worker can delegate.

[CC Switch aggregation](skills/codex-subagent-routing/references/profiles.md#optional-cc-switch-workers) requires explicit provider opt-in and permission for the task data. Compare M4 for bounded patches and terminal diagnosis, GLM for constraint checks and counterexamples. If an external route fails, [reselect a permitted GPT route](skills/codex-subagent-routing/references/profiles.md#external-model-fallback) with the same objective and checks after reconciling pending work. No automatic switch between external providers.

`gpt-6-astra` and `gpt-6.2-astra` are caller-only. Workers exclude `ultra` and `persistent`. The main model and effort stay unchanged. Unverified callers or callers absent from the selected policy keep the work.

**Claude Code:** host guidance and a role template are included, but no ready-to-dispatch provider model pool. [Configure a matching profile](skills/codex-subagent-routing/references/profiles.md#configure-another-model-pool); do not infer provider mappings from aliases.

## Evaluate routing

Try the [offline demo](eval/docs/routing-evaluation-v1/offline.md#three-minute-walkthrough) from the repository root with Python 3.10+. It uses 12 scripted tasks to show how a failed first attempt, a parent correction or a disputed charge affects the comparison. No account or private logs are needed.

```sh
python -B eval/routing_eval.py demo
```

Open `report.html` in the directory printed by the command. Add `--incomplete` to see which costs become unknown. The demo uses fictional costs and ships only in the source checkout.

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

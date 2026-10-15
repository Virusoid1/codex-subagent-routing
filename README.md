# Subagent Routing

English | [Simplified Chinese](README.zh-CN.md)

A reusable routing skill for **Codex and Claude Code**: select an existing subagent role, relevant task skills, a model and reasoning effort for already-authorized work, then refine routing rules from evaluation evidence when requested. It provides instructions and presets, not a dispatch service or background optimizer.

The entry point is [SKILL.md](skills/codex-subagent-routing/SKILL.md). The installation name remains `codex-subagent-routing` so existing references keep working. Shared routing instructions are separate from [host contracts](skills/codex-subagent-routing/references/host-contracts.md), [model policies](skills/codex-subagent-routing/references/profiles.md), and the [evaluation workflow](skills/codex-subagent-routing/references/evaluation.md). Compare candidates by acceptance quality, first-pass reliability, latency and total completion cost, including failed attempts and parent rework. Model-call proportions are descriptive observations, never an optimization target.

## Route, reuse, evaluate and improve

| Capability | What is included |
| --- | --- |
| Reuse predefined agents and skills | Inspect available roles and relevant installed skills; account for model pins, tool availability and skill loading. Optional native role templates are under `assets/agents/`. |
| Select a routing objective | `quality` (high quality), `balanced` (balance), or `efficiency` (savings, the bundled default); explicitly select one in the skill invocation within the same acceptance requirements and allowed model pool. |
| Configure another model pool | A small TOML policy describes model/effort pairs and caller allowlists. This policy is separate from native agent definitions. |
| Evaluate and refine | Link usage to acceptance, failures, corrections and completion cost; preserve the baseline, make a scoped candidate change, then check it against retained evidence. |

Ordinary routing does not rewrite the skill. An explicit improvement task can edit its authorized source after analyzing the evidence. Usage alone supports a distribution report; it cannot prove better routing. The included [outcome record](skills/codex-subagent-routing/assets/task-outcome.example.json) is an unmeasured template for supplying the missing task-level evidence, not an automatically populated dataset.

Multi-day evaluations separate policy periods and primary-agent usage from the worker tasks a routing change can affect. Supplied billing totals remain separate until their window and coverage match the local records; average request costs cannot price replacement routes. The evaluation workflow preserves these limits before changing a preference.

Routing includes four explicit decisions and records:

- Check the current installed policy before a new work package and the actual model/effort/role/fork settings before dispatch. Reload changed instructions; remembered routes and existing workers do not override the current pool. Reuse unchanged references within the same task.
- Reassess each new work package before assigning it to a reused worker. Continuing or repairing the same acceptance task does not require a new agent; retain useful context when its benefit justifies the route.
- For Sol in the Codex personal pool, briefly state the reasonably expected reliability, rework, latency or context benefit for this task. Sol may be chosen initially without a failed Luna trial or proof of a capability gap. Checks can detect errors while repairs remain costly; label unmeasured benefits as judgment.
- Retain the assignment rationale, first-delivery verdict, final acceptance, rework and attributable usage in the existing task report or a local outcome record. Keep unknown evidence unknown. The read-only collector does not create these judgments or populate the template.

Acceptance is proportionate to the task: separate required checks from optional improvements and stop when the required checks pass. Do not add stricter gates because the worker is Luna, or request repeated repairs for optional wording, style or speculative edge cases. Explicit requirements and concrete correctness risks still matter. Optional polish does not erase first-pass acceptance; required repairs do. If repair attempts stop making progress, diagnose the gap with the caller instead of repeating the same request.

The [dispatch checks](skills/codex-subagent-routing/references/host-contracts.md#codex-dispatch-checks) distinguish incompatible requests, host setting mismatches and capability failures. Updating the files does not refresh a running session or change an existing worker's model; confirm the next actual file read and dispatch. Do not send new assignments to a worker outside the current pool, but do not cancel work already running solely because the policy files changed. An all-Luna project is neither automatically wrong nor evidence of savings; compare work packages by their requirements and accepted outcomes.

Codex has a configured personal preset and a local usage reader. Claude Code has host guidance and a native role template; its model pool must be configured for the actual provider, and the usage collector does not yet read Claude logs. Neither adapter has been validated here by paid model trials.

## Bundled Codex personal profile

The following limits belong to [codex-personal.toml](skills/codex-subagent-routing/profiles/codex-personal.toml), the compatibility default for Codex. **Sol means GPT-6.1 Sol (`gpt-6.1-sol`); Luna and Astra remain GPT-6.** These limits are not a universal ordering for other providers. The [capability comparisons](skills/codex-subagent-routing/references/codex-capabilities.md) use the [2026-09-30 benchmark evidence](skills/codex-subagent-routing/references/benchmark-evidence.md), separating current GPT-6.1 Sol results from historical GPT-6 Sol data and task-fit inferences.

| Example main agent | Allowed worker profiles |
| --- | --- |
| Astra / `ultra` | Luna / `max`; Sol / `high`, `xhigh`, `max`; Astra / `medium`, `high`, `xhigh` |
| Sol / `ultra` | Luna / `max`; Sol / `high`, `xhigh`, `max` |

Sol workers use `high`, `xhigh` or `max`; `medium` is outside the current policy even when the host supports it. Workers never use `ultra`, and Astra workers never use `max`. Nested delegation remains subject to the immediate parent's model ceiling: a Sol worker assigned by an Astra main agent cannot assign Astra. The same worker profiles apply at other main-agent effort levels; the skill does not change the main agent's settings.

Routing starts by identifying the capability that determines success: implementing a known contract, reconstructing implicit repository semantics, diagnosing through terminal feedback, scientific or algorithmic reasoning, factual reliability, or extracting versus synthesizing long-context evidence. Compare relevant capability evidence, the benefit of additional reasoning effort, acceptance coverage, and actual cost. File count and labels such as read-only, review, or architecture do not directly select a model.

Scientific coding distinguishes two kinds of work. For **implementing a known algorithm**, compare Luna/max with Sol/high or xhigh using the supplied method, assumptions, and acceptance criteria. For **deriving an algorithm**, first identify the missing recurrence, invariant, correctness argument, error bound, or complexity bound, then compare allowed profiles by that reasoning need. Derivation does not automatically require a higher model family; passing a few tests does not replace checking the algorithm's assumptions and argument.

The updated public results do not support a monotonic effort ladder. Artificial Analysis reports the following for GPT-6.1 Sol in its Codex harness, Coding Agent Index v1.5, checked 2026-09-30:

| Sol effort | Coding Agent Index | API USD per coding task |
| --- | ---: | ---: |
| medium | 61 | 0.70 |
| high | 60 | 0.89 |
| xhigh | 63 | 1.04 |
| max | 60 | 1.55 |

Source: [AA Codex results](https://artificialanalysis.ai/agents/coding-agents/comparisons/claude-code-vs-codex). The medium row remains dated evidence outside the current worker policy; it does not authorize that route or establish high's superiority. Compare high and xhigh for repository and terminal work using their own results and the concrete task need; max is also eligible when a concrete reasoning need supports it, not an automatic promotion. These are rounded benchmark point estimates, not local first-pass rates or subscription charges. Model-level Intelligence Index scores follow a different ordering and test mixture; keep the two evaluations separate.

For derivation, compare the exact current models on the missing argument or knowledge. [SciCode is under review](https://artificialanalysis.ai/evaluations/scicode) for possible dataset errors, so its small score differences cannot settle the route. Neither SciCode nor HLE directly separates implementation from derivation. Luna/max remains a candidate for known, checkable methods and source extraction; its lower token price does not imply lower latency on every task.

Prefer representative accepted-task evidence from the same workflow. Treat public benchmarks as dated references with model, effort, and harness details. Label untested capability mappings as inferences; do not invent success probabilities, composite weights, or automatic promotion thresholds. Load and reuse reference material as needed, without repeating web searches for every dispatch or automatically starting paid trials.

## Installation

Use a host that supports local skills. Actual dispatch also requires subagent tools and a way to establish the selected effective model/effort combination. If the caller's model or effective settings cannot be established, the skill keeps the task with the caller. No MCP server, plugin runtime, or background service is required.

Run one of the following from the repository root to copy the entire `skills/codex-subagent-routing` directory, including `SKILL.md`, `references/`, `profiles/`, `assets/`, and `LICENSE`. For Codex, the examples use the personal directory `~/.agents/skills`; a project can use `.agents/skills`. See [OpenAI Docs: skill locations](https://learn.chatgpt.com/docs/build-skills).

For Claude Code, change the destination root in the same commands to `~/.claude/skills` or the project's `.claude/skills`, following [Claude Code: skills](https://code.claude.com/docs/en/skills). Select a configured Claude policy when invoking the skill. Copying this package does not install its optional role templates into either host's agent directory.

Windows PowerShell:

```powershell
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath './skills/codex-subagent-routing').Path
$skillRoot = Join-Path $HOME '.agents/skills'
$target = Join-Path $skillRoot 'codex-subagent-routing'
if (Test-Path -LiteralPath $target) { throw "Target already exists; inspect or back it up first: $target" }
New-Item -ItemType Directory -Path $skillRoot -Force | Out-Null
Copy-Item -LiteralPath $source -Destination $target -Recurse
```

macOS / Linux:

```sh
skill_root="$HOME/.agents/skills"
target="$skill_root/codex-subagent-routing"
if [ -e "$target" ] || [ -L "$target" ]; then
  printf '%s\n' "Target already exists; inspect or back it up first: $target" >&2
  exit 1
fi
mkdir -p "$skill_root" && cp -R ./skills/codex-subagent-routing "$target"
```

If your host already loads this skill from `~/.codex/skills` or a custom directory, update that confirmed location by adjusting the target path above. Do not install another copy with the same skill name. Before upgrading, preserve local changes and back up the old directory, then copy the complete new directory so obsolete files do not remain. Confirm the skill appears in the skill list after installation; restart Codex and check again if it does not.

## Reference the skill in AGENTS.md

Add the following entry to Codex's `AGENTS.md` so authorized subagent work consistently uses this routing policy. Keep the skill instructions in the installed directory and reference the skill by name in `AGENTS.md`.

- Global scope: `~/.codex/AGENTS.md`, or `AGENTS.md` inside `CODEX_HOME` when that variable is set.
- Project scope: `AGENTS.md` at the project root.

```markdown
## Subagent routing

For authorized Codex subagent work, use the `codex-subagent-routing` skill to select the model, reasoning effort, and handoff context. Respect the immediate parent's ceiling and the live host tool contract. This rule does not itself authorize delegation.
```

Preserve the file's other instructions. If a nonempty `AGENTS.override.md` exists at the same level, update the effective entry point; it takes precedence over that level's `AGENTS.md`. More specific project instructions may also override global guidance. See [OpenAI Docs: AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md). Start a new session after editing and verify which instructions were loaded.

## Usage

Choose one of three objectives:

| Objective | Preference |
| --- | --- |
| `quality` | High quality: prioritize first-pass reliability and relevant quality within budget and latency limits; not automatically the highest model or effort. |
| `balanced` | Balance: meet acceptance and latency requirements while balancing quality and total completion cost. |
| `efficiency` | Savings: prefer lower total completion cost among candidates supported as meeting the same required checks, including attempts, parent corrections, context transfer, tool loops and review. This is the bundled default. |

With the bundled profile, `$codex-subagent-routing <task description>` defaults to `efficiency`.

Codex: `$codex-subagent-routing quality Use the codex-personal profile for this already-authorized subtask. Reuse a suitable available role and relevant skills.`

Claude Code: `/codex-subagent-routing efficiency Use the configured policy at <policy-path> for this already-authorized subtask.` Replace the path with your actual policy; an unresolved pool is reported rather than guessed.

Place `quality`, `balanced` or `efficiency` immediately after the skill name, followed by the task description. The named form, such as `objective=quality`, and equivalent explicit prose remain valid; incidental mentions elsewhere in the task do not select an objective. The explicit choice applies only to this invocation; omitting it uses the selected profile's `default_objective`. This prompt notation does not add a native CLI flag or persist a configuration change. Unknown or conflicting explicit objective values require clarification rather than silent fallback. All three objectives preserve the same acceptance requirements, allowed model pool and immediate-parent ceiling.

Evaluation: `Use the routing skill to review the usage report and task outcome records in eval/reports. Compare first-pass acceptance, rework and completion cost within comparable tasks. Report evidence gaps and a scoped candidate change; do not apply it yet.`

Improvement: `Use those evaluation results to improve the routing policy in this repository. Preserve the baseline and user limits, apply supported changes, and report policy checks separately from measured task outcomes.`

The route names the host, policy, objective, role, relevant skills, model/effort, capability, rationale and acceptance check. The caller owns dispatch and execution. Queues, waiting, cancellation, workspaces and worker lifecycle remain outside this skill's scope.

For Claude Code, an equivalent project `CLAUDE.md` entry can say: `For already-authorized subagent work, use the codex-subagent-routing skill with the project's configured Claude policy. This instruction does not authorize delegation.` Preserve other instructions and verify loading in a new session.

## Verification

### Installed file consistency

Run the following PowerShell commands from the repository root, adjusting `$target` to the actual installation directory. They compare the complete file set and SHA-256 hashes. Missing, extra, or changed files cause a failure.

```powershell
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath './skills/codex-subagent-routing').Path
$target = (Resolve-Path -LiteralPath (Join-Path $HOME '.agents/skills/codex-subagent-routing')).Path
function Get-PackageFingerprint([string]$Root) {
    Get-ChildItem -LiteralPath $Root -File -Recurse -Force | ForEach-Object {
        $relative = $_.FullName.Substring($Root.Length + 1).Replace('\', '/')
        '{0} {1}' -f $relative, (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
    } | Sort-Object
}
$expected = @(Get-PackageFingerprint $source)
$actual = @(Get-PackageFingerprint $target)
if ($expected.Count -eq 0 -or $actual.Count -eq 0) { throw 'Skill directory is empty' }
if (Compare-Object $expected $actual -CaseSensitive) { throw 'Installed files differ from the source' }
'PASS: Installed file set and SHA-256 hashes match'
```

On macOS / Linux, use `diff` to compare the complete directories. It prints PASS only when they match; differences or read errors produce a nonzero exit status:

```sh
diff -r ./skills/codex-subagent-routing "$HOME/.agents/skills/codex-subagent-routing" &&
  printf '%s\n' 'PASS: Installed file set and contents match'
```

### Structure and policy

If your installed `skill-creator` includes `scripts/quick_validate.py`, run its structural validator. The example below requires Python and PyYAML; locate the validator in your installed skill directory. If it is unavailable, record the check as not run.

```powershell
$ErrorActionPreference = 'Stop'
$codexConfigRoot = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$validator = Join-Path $codexConfigRoot 'skills/.system/skill-creator/scripts/quick_validate.py'
if (-not (Test-Path -LiteralPath $validator -PathType Leaf)) { throw 'Structural validator not found; check the skill-creator installation path' }
python -X utf8 -B $validator './skills/codex-subagent-routing'
if ($LASTEXITCODE -ne 0) { throw 'Skill structure validation failed' }
```

Structural validation checks metadata, naming, and unfinished placeholders. Policy review must examine the boundary examples below, especially the immediate-parent ceiling, Luna/max, excluded effort combinations, role overrides, full-history inheritance, and handling of unknown models. Recheck examples and citations after changing the instructions or references; interpret public benchmarks with their dates and sources.

### Session loading and task outcomes

In a new session, explicitly invoke `$codex-subagent-routing` and ask it only to read the skill and explain the entry rule and model ceilings, without spawning workers. Check the skill list, actual file-read records, and effective `AGENTS.md`. Merely mentioning the skill's name in a response does not confirm that it was loaded.

File consistency, structural validation, policy review, session loading, and real-task outcomes are separate kinds of evidence. Model identity requires host runtime records; cost and success rates require acceptance and usage data from representative tasks. This repository does not claim measured local cost savings or equivalent outcomes, and it does not automatically start paid model trials.

Keep release verification notes brief: date, revision or file hashes, commands, passed checks, and checks not run. Raw session logs and private task materials do not need to be distributed with the repository.

## Design references

These sources informed the design comparison. This skill's own constraints govern its behavior; it does not reproduce the complete upstream workflows or adopt their performance claims.

| Reference | Lesson incorporated | Differences retained |
| --- | --- | --- |
| [Superpowers: model selection](https://github.com/obra/superpowers/blob/5bf4e78011075bcfc0dc295f0724994cd123ee71/skills/subagent-driven-development/SKILL.md#model-selection) | Account for handoff and retry costs; select review profiles by actual needs | No generic difficulty ladder, file-count tiers, fixed-round promotion, or requirement to use the highest model for final review |
| [OMX: model arguments and provenance](https://github.com/Yeachan-Heo/oh-my-codex/blob/cdc24a71408ebd6bd0362f52170f0d7998f77007/src/team/model-contract.ts) | Distinguish requested, inherited, default, and effective settings | Explain parameter resolution separately from observed runtime identity; do not incorporate the team runtime |
| [DSH Agent Teams: model selection](https://github.com/NanmiCoder/dsh-agent-teams/blob/87c95c94d7847e4a242cb589916adc519981175f/src/members.ts#L274) | Recheck effort after model changes and resolve effective settings before use | Use this skill's explicit effort table, with Luna always at `max`; do not reproduce the recovery scheduler |
| [OpenAI Docs: subagent models and reasoning effort](https://learn.chatgpt.com/docs/agent-configuration/subagents) | Specify model and effort explicitly; distinguish defaults, inheritance, and role settings | The worker pool is a personal policy; main-agent Ultra is not inherited by workers |
| [Public benchmark evidence](skills/codex-subagent-routing/references/benchmark-evidence.md) | Compare software changes, repository understanding, terminal work, scientific coding, factual reliability, and long-context work separately | Distinguish AA model evaluations, the Codex harness, and OpenAI reports; do not substitute composite scores for specific capabilities or local first-pass rates |

## Boundary examples

These are policy-review cases for the bundled Codex preset, not model performance test results. For other pools, use the selected profile's explicit allowlists and host contract.

| Situation | Expected routing judgment |
| --- | --- |
| Sol parent; many independent field corrections following the same rule, with explicit checks | Consider Luna / `max`; the capability is applying a contract, and volume alone does not justify changing models |
| Sol parent; a minimal reproduction, a known function scope, and acceptance checks covering relevant inputs; locate a parameter-handling error | Compare Luna / `max` with Sol / `high`; prefer lower total cost when acceptance coverage is sufficient |
| Astra/ultra main; implementation requires understanding implicit return conventions in two functions, with direct regression checks | Consider Sol / `high` for reconstructing local semantics; do not inherit Ultra from the main agent |
| Sol/ultra main; read-only tracing of several callbacks and state ownership to explain when an exception occurs | Compare Sol / `high` and `xhigh`; the capability is semantic tracing across paths, not simple extraction just because access is read-only |
| Astra parent; implement two modules against an agreed interface, with integration checks | Consider Luna / `max`; crossing files or using the label "integration" does not determine the model |
| Sol parent; check a change against an agreed contract and fill gaps in tests | Consider Luna / `max`; reassess the relevant capability if implicit security semantics must be checked; the review role alone does not select a tier |
| Astra main; repeated builds and terminal probes require revising a failure hypothesis from feedback | Compare Sol / `high` and `xhigh`, retaining allowed Astra profiles when relevant task evidence favors them; preserve harness differences and rework cost |
| Astra main; implement a numerical algorithm from supplied pseudocode, input assumptions, error tolerances, and reference outputs | Compare Luna/max with Sol/high or xhigh and retain Luna as a candidate; "scientific coding" alone does not justify promotion |
| Sol main; the algorithm is known, but floating-point error accumulation and existing boundary semantics need analysis, with insufficient reference tests | Compare Sol/high and xhigh based on the specific numerical and integration gaps; higher effort alone does not establish a benefit |
| Astra main; derive a new recurrence and verify invariants, complexity, or error bounds | Identify the derivation gap, then compare allowed candidates; sustained derivation may suit Sol/high, xhigh, max, or Astra, without assuming Astra is better; label the mapping as an inference |
| Sol main; only two derivation steps using a known formula, with independently checkable results | Retain Luna/max or Sol/high as candidates; the word "derivation" sets no effort floor |
| Astra main; reliably synthesize conflicting sources that have already been retrieved | Compare factual reliability for Sol and Astra/medium or high; public scores are references, and source coverage still needs acceptance checks |
| Astra main; extract evidence and its locations from a long document using explicit fields and comparison checks | Compare Luna/max with Sol/high or xhigh; AA-LCR supports considering Luna, and length alone does not justify Astra |
| Sol/ultra main; search for counterexamples and maintain several state paths after ordinary reasoning misses key branches | Consider Sol / `xhigh` or `max` directly based on the concrete exploration gap; no requirement to try every effort level |
| Astra main; design a concurrent recovery mechanism without comparable local outcome evidence | Identify state-reasoning and causal requirements, compare candidates, and label the mapping as an inference; "architecture/concurrency" does not imply Astra |
| Similar task budgets; one candidate is stronger on the relevant capability while another has a higher composite score | Prefer relevant capability and acceptance evidence; small differences or results from different harnesses do not establish a reliable advantage |
| Sol already has the full repair context, with only a few related adjustments and final verification remaining | Retaining context may cost less overall; do not create a handoff merely to switch to Luna |
| An existing Sol worker finishes diagnosis and is offered a separately accepted documentation or specified-test task | Treat it as a new work package, compare eligible candidates again, and use a new task ID even if retaining the same worker |
| Sol is proposed only because a task is "complex," without a task-specific expected benefit | Briefly identify the relevant task feature and expected benefit; a reasoned hypothesis is sufficient, without inventing a Luna deficiency or forcing a quota |
| Checks cover likely errors, but coupled constraints make repair and parent review expensive; no comparable local outcomes exist | Sol is a reasonable initial choice based on the expected reduction in rework; label this judgment as a hypothesis and do not require a Luna trial |
| Sol is retained for an unresolved hypothesis and repair under the original acceptance contract | Keep one task record, preserve its first-delivery verdict, and record repairs; follow-up count alone does not measure rework |
| A worker reports success, but no parent acceptance evidence or attributable usage is available | Keep acceptance and completion usage unknown; do not count the report as an accepted outcome |
| Luna meets the required checks, but the reviewer prefers different wording or an out-of-scope refinement | Accept the delivery and list optional suggestions; no repair or loss of first-pass acceptance solely for that preference |
| A required regression still fails and equivalent repair requests make no progress | Return the specific gap to the caller for diagnosis or reassignment; do not repeat indefinitely or mark the failure accepted |
| Recent Sol calls greatly outnumber Luna calls | Do not change the next route because of that ratio or use it as an optimization metric |
| The request is only "make the whole system work," without a bounded subtask | Return to the caller for a goal and acceptance criteria; choosing Sol cannot supply a missing task definition |
| Sol parent; the user requests an Astra worker | Report the ceiling conflict; do not launch or silently substitute another model |
| A Sol child of an Astra main wants to assign Astra | Reject the route; nested delegation uses the immediate parent's ceiling, not the root agent's Astra eligibility |
| Astra/ultra main; a role pins the worker to Astra/max or Sol/ultra | Reject the noncompliant effective pair; host support does not override the personal worker pool |
| The user or a role requests Sol/medium, which the host supports | Report the current policy conflict; do not dispatch or silently substitute another effort |
| Luna parent; a role is pinned to Sol | Reject the noncompliant effective settings; an explicit Luna argument alone cannot establish compliance |
| Luna parent; the host does not support Luna / `max` | Report unavailability and keep the work with the caller; do not substitute Sol or another Luna effort |
| Failure is caused by authentication or networking | Handle or report the actual blocker; do not promote the model on that basis |
| Luna's first test fails, with the error isolated to a specific parameter name | Make a focused correction on Luna; one failure does not automatically justify promotion |
| Luna's first substantive failure exposes a reasoning mismatch or requires the parent to redo substantial analysis | The assigning parent may choose Sol immediately within its ceiling; no extra Luna retry or fixed failure count is required |
| Astra parent; the user explicitly chooses Sol/high for a simple task | Use Sol / `high` and state the user's choice without inventing a capability or value advantage |
| Luna routing is requested, but a full-history fork inherits the parent's settings | Use a host-supported mode that permits explicit routing; do not report an inherited route as a Luna route |
| The host's global worker default is Luna, but the current task suits Sol/high | Specify Sol / `high` explicitly and check effective settings; defaults do not replace task-specific judgment |
| A resumed session remembers GPT-6 Sol, while the selected current profile contains GPT-6.1 Sol | Reload the current skill/profile and reconsider the allowed candidates; do not dispatch the retired ID or relabel old usage as Sol 6.1 |
| A model-only Luna override resolves to high, or the parent is ultra | Supply supported explicit max and a compatible fork/role; the resolved pair must match the chosen route before dispatch |
| An old worker has useful context but its pair is outside the updated profile | Preserve its existing evidence; before assigning further work, use supported compliant reassignment or retain the task with the caller; a normal follow-up is not a model change |
| One project uses only Luna and another uses more Sol, without comparable acceptance records | Separate task mixes and policy versions; do not infer rework, savings or an optimal model ratio from the usage shares |

## Local usage evaluation

The standalone [local evaluator](eval/README.md) separates subagent usage from main-thread usage using the local Codex thread graph and per-response records. It supports date ranges, model/effort and daily summaries, subtree filters, compaction accounting, optional price estimates, and CSV/JSON exports with coverage diagnostics.

```sh
python eval/subagent_usage.py --timezone +08:00
python eval/subagent_usage.py --timezone +08:00 --format html --output eval/reports/agents.html
```

The offline HTML report compares main agents and subagents using adjacent stacked bars on a common scale. Switch between response counts and token usage, and show or merge reasoning-effort levels within each model. HTML includes both roles by default; use `--scope root` in any format to inspect main agents only.

It requires Python 3.10+ and only the standard library at runtime. It makes no network or model calls. The evaluator is repository tooling, outside the installable skill. Its counts describe observed usage; they do not measure acceptance quality or establish a target model ratio. See the evaluator guide for verification commands and evidence limits.

## Maintenance

This repository is the skill's authoring source. In the maintainer's local `agent-config` repository, the matching package is a distribution snapshot whose manifest `authoring_source` points here. The sync tool copies from that snapshot to the installed directory; it does not automatically read this repository.

After changing the package, refresh its `agent-config` snapshot and installed copy according to the active manifest version; the legacy content-hash layout also needs its directory name and manifest reference updated. Sync only this skill, preserve other in-progress configuration edits, and do not trigger a whole-repository configuration migration as a side effect. Compare all files across the source, snapshot, and installation to prevent stale overwrites. The package contains `SKILL.md`, `references/`, `profiles/`, `assets/`, and `LICENSE`. Other users can follow the copy-based installation above.

`README.md` is the primary English document, and `README.zh-CN.md` is the Chinese companion. Keep their content aligned when updating the documentation. Neither README is included in the installable package.

Report skill structure, routing-policy review, and distribution consistency separately. Updated files do not prove loading in a new session, actual model identity, cost savings, or equivalent outcomes.

## License

Original content in this repository is licensed under the [MIT License](LICENSE). The `LICENSE` inside the skill directory is a regular-file copy of the root license; refresh both when changing the license so the notice accompanies standalone copies of the skill. External references remain subject to their own licenses and terms of use.

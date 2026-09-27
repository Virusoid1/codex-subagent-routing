# Codex Subagent Routing

English | [Simplified Chinese](README.zh-CN.md)

A Codex skill focused on choosing **models and reasoning effort** for subtasks that are already authorized for delegation. It also supports reassessing a route when the task's capability requirements or performance evidence changes.

The entry point is [SKILL.md](skills/codex-subagent-routing/SKILL.md), with [benchmark evidence](skills/codex-subagent-routing/references/benchmark-evidence.md) loaded as needed. Compare candidates by the specific capabilities a task requires, balancing acceptance quality, first-pass reliability, latency, and total completion cost. That cost includes inference, tool loops, context handoffs, failed attempts, parent corrections, and review. Model-call proportions are neither a target nor an optimization metric.

| Example main agent | Allowed worker profiles |
| --- | --- |
| Astra / `ultra` | Luna / `max`; Sol / `medium`, `high`, `xhigh`, `max`; Astra / `medium`, `high`, `xhigh` |
| Sol / `ultra` | Luna / `max`; Sol / `medium`, `high`, `xhigh`, `max` |

Workers never use `ultra`, and Astra workers never use `max`. Nested delegation remains subject to the immediate parent's model ceiling: a Sol worker assigned by an Astra main agent cannot assign Astra. The same worker profiles apply at other main-agent effort levels; the skill does not change the main agent's settings.

Routing starts by identifying the capability that determines success: implementing a known contract, reconstructing implicit repository semantics, diagnosing through terminal feedback, scientific or algorithmic reasoning, factual reliability, or extracting versus synthesizing long-context evidence. Compare relevant capability evidence, the benefit of additional reasoning effort, acceptance coverage, and actual cost. File count and labels such as read-only, review, or architecture do not directly select a model.

Scientific coding distinguishes two kinds of work. For **implementing a known algorithm**, compare Luna/max with Sol/medium or high using the supplied method, assumptions, and acceptance criteria. For **deriving an algorithm**, first identify the missing recurrence, invariant, correctness argument, error bound, or complexity bound, then compare allowed profiles by that reasoning need. Derivation does not automatically require a higher model family; passing a few tests does not replace checking the algorithm's assumptions and argument.

For example, Sol/max and Astra/medium may both suit sustained derivation within an acceptable budget. In the cited public benchmarks, Sol/max has the higher SciCode point estimate, while Astra/medium has higher terminal, HLE, and factual-reliability point estimates. Choose by the capability the task actually needs. These benchmarks do not directly distinguish implementation from derivation, and their differences do not guarantee benefits in a particular workflow. Luna/max's lower token price likewise does not imply fewer output tokens or lower latency.

Prefer representative accepted-task evidence from the same workflow. Treat public benchmarks as dated references with model, effort, and harness details. Label untested capability mappings as inferences; do not invent success probabilities, composite weights, or automatic promotion thresholds. Load and reuse reference material as needed, without repeating web searches for every dispatch or automatically starting paid trials.

## Installation

Use a Codex host that supports local skills. Actual dispatch also requires subagent tools, explicit model and reasoning-effort parameters, and support for the selected combination. If the caller's model or effective settings cannot be established, the skill keeps the task with the caller. No MCP server, plugin runtime, or background service is required.

Run one of the following from the repository root to copy the entire `skills/codex-subagent-routing` directory, including `SKILL.md`, `references/`, and `LICENSE`. Following [OpenAI Docs: skill locations](https://learn.chatgpt.com/docs/build-skills), a new installation defaults to the personal directory `~/.agents/skills`. For use in a single project, select that project's `.agents/skills` directory instead.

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

Example: `Use $codex-subagent-routing to choose a model and reasoning effort for this already-authorized subtask, with a brief explanation.`

Return a compact decision: `model / effort — capability needed; quality/cost rationale relative to relevant alternatives; acceptance check or uncertainty`. The skill supplies the routing decision; the caller owns dispatch and execution. Planning, DAGs, queues, waiting, cancellation, workspaces, concurrency capacity, and acceptance workflows are outside this skill's scope.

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

These are policy-review cases, not model performance test results.

| Situation | Expected routing judgment |
| --- | --- |
| Sol parent; many independent field corrections following the same rule, with explicit checks | Consider Luna / `max`; the capability is applying a contract, and volume alone does not justify changing models |
| Sol parent; a minimal reproduction, a known function scope, and acceptance checks covering relevant inputs; locate a parameter-handling error | Compare Luna / `max` with Sol / `medium`; prefer lower total cost when acceptance coverage is sufficient |
| Astra/ultra main; implementation requires understanding implicit return conventions in two functions, with direct regression checks | Consider Sol / `medium` for reconstructing local semantics; do not inherit Ultra from the main agent |
| Sol/ultra main; read-only tracing of several callbacks and state ownership to explain when an exception occurs | Compare Sol / `high` and `xhigh`; the capability is semantic tracing across paths, not simple extraction just because access is read-only |
| Astra parent; implement two modules against an agreed interface, with integration checks | Consider Luna / `max`; crossing files or using the label "integration" does not determine the model |
| Sol parent; check a change against an agreed contract and fill gaps in tests | Consider Luna / `max`; reassess the relevant capability if implicit security semantics must be checked; the review role alone does not select a tier |
| Astra main; repeated builds and terminal probes require revising a failure hypothesis from feedback | Compare Sol / `xhigh` and `max` with allowed Astra profiles; use terminal-capability and rework-cost evidence, not just composite scores |
| Astra main; implement a numerical algorithm from supplied pseudocode, input assumptions, error tolerances, and reference outputs | Compare Luna/max with Sol/medium and retain Luna as a candidate; "scientific coding" alone does not justify promotion |
| Sol main; the algorithm is known, but floating-point error accumulation and existing boundary semantics need analysis, with insufficient reference tests | Compare Sol/medium and high based on the specific numerical and integration gaps; do not jump directly to xhigh/max |
| Astra main; derive a new recurrence and verify invariants, complexity, or error bounds | Identify the derivation gap, then compare allowed candidates; sustained derivation may suit Sol/xhigh, max, or Astra, without assuming Astra is better; label the mapping as an inference |
| Sol main; only two derivation steps using a known formula, with independently checkable results | Retain Luna/max or Sol/medium as candidates; the word "derivation" sets no effort floor |
| Astra main; reliably synthesize conflicting sources that have already been retrieved | Compare factual reliability for Sol and Astra/medium or high; public scores are references, and source coverage still needs acceptance checks |
| Astra main; extract evidence and its locations from a long document using explicit fields and comparison checks | Compare Luna/max with Sol/medium; AA-LCR supports considering Luna, and length alone does not justify Astra |
| Sol/ultra main; search for counterexamples and maintain several state paths after ordinary reasoning misses key branches | Consider Sol / `max` directly based on the concrete exploration gap; no requirement to try every effort level |
| Astra main; design a concurrent recovery mechanism without comparable local outcome evidence | Identify state-reasoning and causal requirements, compare candidates, and label the mapping as an inference; "architecture/concurrency" does not imply Astra |
| Similar task budgets; one candidate is stronger on the relevant capability while another has a higher composite score | Prefer relevant capability and acceptance evidence; small differences or results from different harnesses do not establish a reliable advantage |
| Sol already has the full repair context, with only a few related adjustments and final verification remaining | Retaining context may cost less overall; do not create a handoff merely to switch to Luna |
| Recent Sol calls greatly outnumber Luna calls | Do not change the next route because of that ratio or use it as an optimization metric |
| The request is only "make the whole system work," without a bounded subtask | Return to the caller for a goal and acceptance criteria; choosing Sol cannot supply a missing task definition |
| Sol parent; the user requests an Astra worker | Report the ceiling conflict; do not launch or silently substitute another model |
| A Sol child of an Astra main wants to assign Astra | Reject the route; nested delegation uses the immediate parent's ceiling, not the root agent's Astra eligibility |
| Astra/ultra main; a role pins the worker to Astra/max or Sol/ultra | Reject the noncompliant effective pair; host support does not override the personal worker pool |
| Luna parent; a role is pinned to Sol | Reject the noncompliant effective settings; an explicit Luna argument alone cannot establish compliance |
| Luna parent; the host does not support Luna / `max` | Report unavailability and keep the work with the caller; do not substitute Sol or another Luna effort |
| Failure is caused by authentication or networking | Handle or report the actual blocker; do not promote the model on that basis |
| Luna's first test fails, with the error isolated to a specific parameter name | Make a focused correction on Luna; one failure does not automatically justify promotion |
| Astra parent; the user explicitly chooses Sol/high for a simple task | Use Sol / `high` and state the user's choice without inventing a capability or value advantage |
| Luna routing is requested, but a full-history fork inherits the parent's settings | Use a host-supported mode that permits explicit routing; do not report an inherited route as a Luna route |
| The host's global worker default is Luna, but the current task suits Sol/medium | Specify Sol / `medium` explicitly and check effective settings; defaults do not replace task-specific judgment |

## Maintenance

This repository is the skill's authoring source. In the maintainer's local `agent-config` repository, the matching package is a distribution snapshot whose manifest `authoring_source` points here. The sync tool copies from that snapshot to the installed directory; it does not automatically read this repository.

After changing the installable package, refresh the complete `agent-config` snapshot, its content-hash directory name, and its manifest entry, then sync only this skill. Compare all files across the source, snapshot, and installation to prevent an old snapshot from overwriting a newer version. The installable package contains `SKILL.md`, `references/benchmark-evidence.md`, and `LICENSE`. This is the maintainer's distribution workflow; other users can follow the copy-based installation above.

`README.md` is the primary English document, and `README.zh-CN.md` is the Chinese companion. Keep their content aligned when updating the documentation. Neither README is included in the installable package.

Report skill structure, routing-policy review, and distribution consistency separately. Updated files do not prove loading in a new session, actual model identity, cost savings, or equivalent outcomes.

## License

Original content in this repository is licensed under the [MIT License](LICENSE). The `LICENSE` inside the skill directory is a regular-file copy of the root license; refresh both when changing the license so the notice accompanies standalone copies of the skill. External references remain subject to their own licenses and terms of use.

---
name: codex-subagent-routing
description: Route already-authorized Codex subtasks by task-specific capability evidence and expected cost per accepted result. Compare model and effort alternatives within caller limits; do not authorize delegation or manage workers.
license: MIT
---

# Codex Subagent Routing

Return a routing decision for the supplied subtask. Dispatch, task planning, worker lifecycle, and acceptance remain with the caller. Do not change global configuration while routing.

## 1. Apply caller and worker limits

Use the immediate caller's actual model from trusted runtime context. The following policy applies at any supported caller effort, including Astra/ultra and Sol/ultra main sessions:

| Immediate caller | Allowed worker profiles |
| --- | --- |
| `gpt-6-astra` | Luna: `max`; Sol: `medium`, `high`, `xhigh`, `max`; Astra: `medium`, `high`, `xhigh` |
| `gpt-6-sol` | Luna: `max`; Sol: `medium`, `high`, `xhigh`, `max` |
| `gpt-6-luna` | Luna: `max` |

Use exact model IDs `gpt-6-luna`, `gpt-6-sol`, and `gpt-6-astra`. This is the complete worker pool: child `ultra`, Astra `max`, and other unlisted pairs are excluded even if the host supports them. A main session's Ultra mode does not pass through to its workers; this skill does not change the main model or global defaults.

Apply the immediate-caller family ceiling and worker effort limits on nested delegation, reuse, replacement, and in-place changes. A Sol child of an Astra main cannot assign Astra. Effort labels do not raise a model's family ceiling or establish an ordering across models. If the caller's model is unknown or outside this table, keep the work with that caller until its mapping is established; a configuration file is not proof of the current runtime identity.

Honor explicit user choices within this pool and live supported combinations. Report conflicts or unavailable choices without silently substituting, bypassing a limit through a role, or promoting the caller. Use an alternative only when explicitly permitted.

## 2. Match the capability bottleneck, then compare cost

Balance delivered quality and total completion cost while meeting the task's acceptance, first-pass reliability, and latency requirements. At comparable quality, prefer lower total cost; at comparable cost, prefer stronger evidence on the capability this task needs. Pay more when the relevant quality gain, reduced rework, or latency benefit justifies it. Do not target, balance, or monitor model-call proportions as an optimization metric. Neither Luna nor a higher family has a usage quota.

Identify what determines success: applying a known contract, reconstructing repository behavior, operating an iterative tool loop, scientific/algorithmic reasoning, factual reliability, or extracting versus integrating long-context evidence. Also identify which errors the available checks can detect. Difficulty, file count, output length, read-only access, and role labels are not capability descriptions. Missing requested behavior goes back to the caller; a model change cannot supply the user's intent.

Compare a small set of allowed model/effort candidates suited to that bottleneck. Prefer representative accepted-task evidence from the actual workflow, then relevant public results with the model, effort, benchmark version, and harness identified. Use [benchmark evidence](references/benchmark-evidence.md) when public results distinguish the candidates; read the relevant rows once and reuse them. Its scores are dated priors, not routing thresholds or guarantees. Refresh material evidence when the model, benchmark, pricing, or observed behavior changes, not before every dispatch. Do not initiate paid trials while routing.

The following candidate comparisons are starting hypotheses, not measured first-pass rates or mandatory routes:

| Capability needed | Candidates and distinguishing condition |
| --- | --- |
| Apply a supplied contract: localized implementation, patterned edits, source extraction, focused tests | Consider Luna `max` when requirements and failure checks are explicit. Compare Sol `medium` or `high` when success depends on discovering implicit contracts or edge cases the checks would miss. A large volume of independently checkable edits can still fit Luna. |
| Reconstruct repository semantics: call paths, ownership, hidden invariants, causal review | Consider Sol `medium`/`high` for reconstructing implicit behavior; Luna `max` remains a candidate for narrowly specified source extraction. Codex repository-Q&A results support considering Sol for semantic tracing, but the cited rows only cover max profiles; the lower-effort choice is a hypothesis. Use `xhigh`/`max` when maintaining alternative traces or state interactions is the actual bottleneck. |
| Iterative terminal work: diagnose, act, inspect feedback, revise the hypothesis | Compare Sol `high`, `xhigh`, and `max` by the required tool-loop reliability. Known commands with explicit checks may fit Luna. When permitted, also compare Astra `medium`/`high`/`xhigh` if relevant terminal results and rework cost justify it. Model-family rank alone does not settle this comparison. |
| Implement a known algorithm or numerical method | Consider Luna `max` when the method, assumptions, and acceptance checks are supplied: for example, pseudocode plus reference outputs, boundary cases, or numerical tolerances. Compare Sol `medium`/`high` when integration semantics, precision/stability issues, or uncovered edge cases require additional reasoning. The scientific domain alone does not justify higher effort. |
| Derive or adapt an algorithm or numerical method | Name what remains to be established: a recurrence, invariant, correctness argument, error bound, complexity bound, or counterexample. Compare allowed profiles by that reasoning need; derivation alone imposes no family or effort floor. For sustained derivation, retain Sol `xhigh`/`max` alongside allowed Astra candidates, choosing Astra only for a relevant reasoning/knowledge or local-quality advantage. SciCode and HLE do not directly measure this implementation-versus-derivation split; treat the mapping as an inference. Check assumptions and the argument as well as executable cases. |
| Factual reliability and synthesis across conflicting sources | Obtain the missing evidence first. Compare Sol with allowed Astra `medium`/`high` for residual factual-reliability needs; the supplied AA-Omniscience results support this family comparison, not a claim that more Sol effort fixes missing knowledge. Source completeness and verification still determine acceptance. |
| Long-context extraction or document work | Compare Luna `max` and Sol `medium`/`high` for source-grounded extraction. AA-LCR does not justify automatic promotion for length. Cross-document decisions, deliverable completeness, and presentation are different capabilities; select using those requirements rather than the extraction score. |

Architecture, concurrency, security, and review do not have automatic model assignments. Name the underlying capability and evidence gap. Public data here do not directly establish an Astra advantage on architecture or concurrency; any such choice needs task-specific reasoning or local evidence and must be described as an inference. Required review and acceptance remain with the caller; do not automatically duplicate every task on a higher model.

Select effort for a concrete reasoning need within the chosen capability: `medium` for a focused contract or causal question; `high` for reconciling several constraints; `xhigh` for maintaining competing explanations or interaction paths; `max`, where allowed, for extended search, counterexamples, or tool-feedback reasoning with a plausible quality benefit. Do not use effort as a proxy for knowledge or insist on trying each setting. In particular, compare Sol `max` and Astra `medium` on the relevant subscore and total cost, not their family names; a small composite-score difference cannot decide the route.

Estimate cost across the whole accepted result: input/cache/output/reasoning use, tool-loop length, context transfer, failed attempts, parent corrections, and review. Use the user's billing or usage unit when known; public API task costs are only a labeled proxy. Cheap tokens need not mean low latency or fewer tokens. Keep missing costs and success rates unknown rather than inventing a numerical optimum. Preserve an informed worker when switching would add more rework than it saves; reconsider the remaining capability needs when the task changes.

## 3. Check the effective route

- Resolve defaults, inheritance, and role-pinned settings using the live host contract. Role names are independent of model tiers. Do not assume explicit arguments override a pinned role; reject any effective pair outside the caller's allowed worker pool.
- Supply both `model` and `reasoning_effort` explicitly for the selected profile; never rely on a global default or inherit the main agent's `ultra`. On tools exposing `fork_turns`, use `fork_turns="none"` with a self-contained brief containing scope, relevant paths/evidence, constraints, and acceptance checks, or a supported positive turn count. Full-history forks inherit settings and do not accept those overrides; they cannot promise a routed worker profile.
- On model or effort changes, recheck both dimensions against the worker pool and host support. Do not carry Astra effort to Luna, preserve an inherited `ultra`, or treat greater effort as equivalent to a more capable model.
- If the host cannot express or resolve a compliant route, keep the work with the caller and state the blocker. Recheck effective settings on reuse or reassignment rather than trusting a previous recommendation.

Return one compact decision: **model / effort — capability needed; why this beats the relevant alternative on quality/cost; acceptance check or uncertainty**. Distinguish observed evidence from a task-fit inference; a generic "hard task" reason is insufficient. For an explicit user choice, state that choice without inventing a performance claim. Include any effective-setting conflict. Distinguish a requested profile from runtime-observed identity; a worker's self-report does not verify its model.

## 4. Reassess on evidence

A clear local error may warrant a focused correction on the same profile. When a result misses acceptance, identify the failure capability, failed check, available evidence, attempted correction, and remaining gap. Missing source evidence calls for retrieval; omitted requirements call for a clearer acceptance contract; insufficient exploration may justify more effort; semantic or tool-loop failures call for a better-matched model/effort comparison. Do not promote automatically after a fixed round count or repeat identical attempts.

The assigning parent owns reassignment within its own ceiling: Luna cannot assign Sol/Astra, and Sol cannot assign Astra. Select the fitting profile directly; if none is adequate, keep the unresolved reasoning with the caller. After a diagnosis is resolved, reassess the remaining implementation or verification work by its current capability needs and handoff cost.

When representative task evidence is available, compare first substantive deliveries accepted without parent rewrites or model replacement, total cost per accepted result, latency, and failure type within comparable task groups. Count the unsuccessful attempts in completion cost. Do not treat call counts, a changed task mix, anecdotal success, or benchmark pass rates as the user's measured first-pass rate. Update the specific capability comparison supported by the evidence rather than globally increasing a model's usage.

Authentication, permissions, missing inputs/dependencies, and network failures are operational blockers, not reasons to promote the model. Keep unresolved work with the caller when no permitted route is adequate.

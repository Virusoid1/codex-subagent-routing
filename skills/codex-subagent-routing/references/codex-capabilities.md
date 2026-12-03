# Codex personal profile: capability comparisons

Use this reference only when a task-fit comparison needs more detail than [the routing procedure](../SKILL.md). These are hypotheses within [codex-personal.toml](../profiles/codex-personal.toml), not universal model tiers or measured local first-pass rates.

In the bundled pool, Sol and Astra mean GPT-6.2. GPT-6.1 Sol is named explicitly where its max effort is relevant. Policy limits and benchmark settings are recorded separately. [Current comparison](benchmark-evidence.md#astra-and-sol-evidence-checked-2026-11-19)

## Decision rules

Use the [personal effort choices](profiles.md#personal-effort-choices) for the starting route and tie-breaks across all allowed efforts. Compare only pairs supported by the host, immediate caller and selected policy. Give the expected task-specific benefit when choosing more reasoning or a different model. A prior failure on a cheaper worker is unnecessary.

For example, the same retry bug can justify different assignments. A failing test against a known retry contract suits Terra/high. If the retry contract is known but cancellation and ordering produce interacting cases, consider Terra/xhigh. If the contract depends on which of two components owns the retry, Sol/high can distinguish their predictions against a targeted trace. A cost-sensitive investigation requiring a series of dependent probes favors Sol/xhigh. If the conclusion will guide a costly change to multiple consumers before integration tests can expose a mistake, choose eligible Astra/high within budget.

On follow-up, check whether the original acceptance test still describes the work. Another observation in the same investigation may benefit from the existing worker's context. A new request for a mechanical edit after the diagnosis has its own fit and handoff cost. Neither the length of the thread nor its response count measures the difficulty of that edit.

## Task comparisons

| Success-critical capability | Distinction to consider |
| --- | --- |
| Bounded implementation, refactoring, review/tests or documentation | Terra/high may own a feature, cross-file edit, refactor or regression tests against clear requirements; it is not limited to tiny patches. New code and absent tests do not exclude it. Luna remains eligible for mechanical changes; simpler writing may use Terra/medium. Compare Sol for interacting invariants. Choose eligible Astra/high directly when rework would be costly and the budget allows. |
| Visual understanding, writing and computer use | Terra is an initial candidate for image/screen reasoning and audience-aware writing. Verify facts, saved state and completion reports; visual appeal or fluent prose alone is insufficient. Choose medium/high by reasoning need. |
| Reconstruct implicit repository behavior | Prefer Terra/high for verifiable source tracing, callbacks and state paths; Luna can handle straightforward lookup. For questions about implicit repository behavior, compare GPT-6.1 Sol at max with eligible 6.2 Sol efforts. The older model led the repository Q&A subscore in the dated Codex comparison. Use 6.2 Sol for difficult ownership or state interactions that need implementation or diagnosis. |
| Iterative terminal diagnosis | Terra/high may build reproductions and compare cross-component hypotheses through observable feedback; iterations that make progress are normal. Prefer Sol/xhigh for cost-sensitive, high-intensity diagnosis. Choose eligible Astra/high directly if a wrong diagnosis would require expensive changes and the budget allows. |
| Implement a known algorithm or numerical method | Prefer Terra/high for bounded implementation with assumptions and reference outputs/tolerances; Luna can perform mechanical translation. Compare Sol high/xhigh for difficult integration semantics, precision/stability or uncovered relevant edge cases. A scientific domain alone sets no effort floor. |
| Derive or adapt a method | Identify the missing recurrence, invariant, correctness/error/complexity argument or counterexample. Compare allowed pairs for that reasoning need; derivation sets no automatic floor. For sustained derivation, compare eligible Sol/xhigh and Astra efforts against cost and rework risk. Check the argument and assumptions, not just executable examples. |
| Factual reliability across conflicting sources | Retrieve missing evidence first. Compare each effort's relevant reliability evidence and verify source completeness. Use dated comparisons for the exact model and effort under consideration. Extra effort cannot supply missing knowledge. |
| Long-context extraction, synthesis or comparison | Luna remains eligible for straightforward extraction; compare Terra for synthesis or writing requiring judgment. Compare Sol for materially conflicting evidence, hard-to-check conclusions or consequential decisions. Length alone does not justify promotion; acceptance includes deliverable completeness. |

## Evidence and effort limits

- Terra/high is a user-selected default. The November Codex comparison reports Terra/max. Terra/high acceptance and completion cost on the user's tasks remain unmeasured.
- The Codex comparison favors 6.2 Sol/xhigh over its max effort on the rounded composite and favors max on FrontierCode-AA. The patch subscore supports keeping Sol/max as a budget-sensitive option when patch quality determines acceptance. A 6.1 Sol/max advantage on repository Q&A supports keeping that specific option.
- The Intelligence Index compares the two Astra generations at all three allowed efforts. The Codex coding table covers all three efforts for 6.2 Astra and only max for GPT-6 Astra. Assigning Astra to a particular architecture or concurrency task remains a task-fit judgment. [Benchmarks and settings](benchmark-evidence.md#astra-and-sol-evidence-checked-2026-11-19)
- Compare complete accepted-task cost: worker attempts, cache/input/output/reasoning use, tool waits, context transfer, parent corrections and review. Public API task prices are labeled proxies, not subscription charges. Fast generation is not end-to-end latency; missing cost/quality remains unknown.
- Preserve useful worker context when transfer would cost more, but reassess each new package. Never require every effort level, duplicate each task on a higher model, target model shares or launch paid trials as part of routing.

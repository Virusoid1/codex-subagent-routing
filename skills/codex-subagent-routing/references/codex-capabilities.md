# Codex personal profile: capability comparisons

Use this reference only when a task-fit comparison needs more detail than [the routing procedure](../SKILL.md). These are hypotheses within [codex-personal.toml](../profiles/codex-personal.toml), not universal model tiers or measured local first-pass rates.

Terra and Sol mean GPT-6.1; Luna/Astra remain GPT-6. Read the [Terra evidence checked 2026-10-27](benchmark-evidence.md#terra-evidence-checked-2026-10-27) or relevant dated benchmark rows. Keep exact model, effort, harness and benchmark version separate; older Sol/Luna results provide no Terra scores. Policy-excluded efforts do not become selectable through benchmark evidence.

## Decision rules

Apply the selected objective and caller ceiling first. Balanced/efficiency prefer Terra/high for bounded coding and investigation, including new implementation, moderate complexity and discovery. Retain Luna/max for straightforward extraction, mechanical edits and repeatable work with cheap checks. Terra/medium is an option for simpler writing and visual/computer-use tasks. Quality has no lower-model bias. These are task-fit preferences, not measured local first-pass rates or savings. Refresh evidence when models, prices or observed behavior change, not every dispatch.

All route comparisons below are limited to pairs eligible after the immediate caller's allowlist, policy, user constraints and verified host support are intersected. Excluded pairs are never prerequisites; apply this limit again at every nested assignment.

For Sol, give a brief task-specific expected reliability, rework, latency or context benefit. Coupled invariants, difficult state/ownership interactions, hard-to-detect consequences or expensive corrections can justify it initially. No prior Luna/Terra failure, proven capability gap or local success-rate threshold is required. File count, missing tests, exploration or absent outcomes alone are insufficient. Label unmeasured benefits as judgment.

Use proportionate acceptance checks: detectable, cheap-to-repair errors can favor Luna or Terra, but tests do not make every task low risk. Optional polish and out-of-scope hypothetical cases do not justify extra repairs or higher models. Architecture, security, concurrency and reviewer labels carry no automatic route.

## Terra effort selection

For Terra/xhigh or max, compare task-relevant eligible alternatives, including lower-effort Terra options where available. Include Sol only when eligible. A Terra caller compares within Luna/Terra; Sol's exclusion neither blocks a justified Terra effort nor justifies higher effort by itself. If no suitable compliant pair can be verified, keep work with the caller.

| Effort | Starting preference and boundary |
| --- | --- |
| `medium` | Simpler writing from supplied material, image interpretation or screen workflows with clear outcomes. Official starting recommendation; not a required first attempt. |
| `high` | Default for bounded coding and investigation: implement features, follow repository patterns, change multiple files, refactor and add meaningful tests. This user-selected preference spends more reasoning than the official starting point; no measured high-over-medium advantage is claimed. |
| `xhigh` | Select for a concrete need for deeper reasoning across interacting constraints, when the expected benefit outweighs added time/tokens. Include eligible Sol/high or xhigh pairs in the comparison. |
| `max` | Reserve for a specific sustained reasoning need or relevant accepted-task evidence; compare eligible alternatives and total cost. Neither price nor availability alone justifies it. |

Do not run an effort ladder or duplicate tasks to select a route. Terra's broader API effort support does not expand the personal pool. Do not infer effort from a role label. Verify the effective model/effort, retaining compliant inherited or role-pinned settings; use explicit overrides only when needed and supported.

## Task comparisons

| Success-critical capability | Distinction to consider |
| --- | --- |
| Bounded implementation, refactoring, review/tests or documentation | Terra/high may own a feature, cross-file edit, refactor or regression tests against clear requirements; it is not limited to tiny patches. New code and absent tests do not exclude it. Luna remains eligible for mechanical changes; simpler writing may use Terra/medium. Compare Sol for concrete invariant interactions or costly correction/review. |
| Visual understanding, writing and computer use | Terra is an initial candidate for image/screen reasoning and audience-aware writing. Verify facts, saved state and completion reports; visual appeal or fluent prose alone is insufficient. Choose medium/high by reasoning need. |
| Reconstruct implicit repository behavior | Prefer Terra/high for verifiable source tracing, callbacks and state paths; Luna can handle straightforward lookup. Compare Sol high/xhigh for difficult hidden invariants, coupled ownership/state or expensive causal mistakes. |
| Iterative terminal diagnosis | Terra/high may build reproductions and compare cross-component hypotheses through observable feedback; iterations that make progress are normal. Compare Sol for substantive reasoning gaps, persistent causal ambiguity or costly probes. Compare allowed Astra pairs for a concrete supported need, retaining missing allowed-effort Codex coverage. |
| Implement a known algorithm or numerical method | Prefer Terra/high for bounded implementation with assumptions and reference outputs/tolerances; Luna can perform mechanical translation. Compare Sol high/xhigh for difficult integration semantics, precision/stability or uncovered relevant edge cases. A scientific domain alone sets no effort floor. |
| Derive or adapt a method | Identify the missing recurrence, invariant, correctness/error/complexity argument or counterexample. Compare allowed pairs for that reasoning need; derivation sets no automatic floor. Sustained derivation may warrant Sol high/xhigh/max or allowed Astra. Check the argument and assumptions, not just executable examples. |
| Factual reliability across conflicting sources | Retrieve missing evidence first. Compare each effort's relevant reliability evidence and verify source completeness. Current Sol AA-Omniscience results are closer to Astra than historical GPT-6 Sol results; small rounded differences do not establish a blanket advantage. Extra effort cannot supply missing knowledge. |
| Long-context extraction, synthesis or comparison | Luna remains eligible for straightforward extraction; compare Terra for synthesis or writing requiring judgment. Compare Sol for materially conflicting evidence, hard-to-check conclusions or consequential decisions. Length alone does not justify promotion; acceptance includes deliverable completeness. |

## Evidence and effort limits

- Terra/high's coding default is provisional and user-selected. Consulted official documentation supports scoped code fixes and recommends medium as a starting effort; broader feature/refactor eligibility is a policy judgment. No same-harness Terra/Luna/Sol effort comparison or local accepted-task cost was established by this update.
- Sol high/xhigh/max are allowed choices, not a monotonic quality ladder. Medium remains dated evidence outside policy; neither its scores nor the policy floor prove high's superiority. Max leads the broader Intelligence Index but not the cited Codex coding results. Use task-relevant subscores, not a small composite-score difference.
- SciCode is under dataset review; neither it nor HLE isolates implementation from derivation. Vendor scientific-workflow results use another setup and do not establish an advantage for an allowed Astra effort.
- Luna and Sol/medium share a rounded AA-LCR score. It cannot be attributed to high or prove synthesis quality. GDP.pdf provides separate all-criteria document evidence; do not conflate it with extraction.
- Public evidence here does not directly establish Astra superiority for architecture/concurrency. Such choices require task reasoning or local evidence, labeled as inference.
- Compare complete accepted-task cost: worker attempts, cache/input/output/reasoning use, tool waits, context transfer, parent corrections and review. Public API task prices are labeled proxies, not subscription charges. Fast generation is not end-to-end latency; missing cost/quality remains unknown.
- Preserve useful worker context when transfer would cost more, but reassess each new package. Never require every effort level, duplicate each task on a higher model, target model shares or launch paid trials as part of routing.

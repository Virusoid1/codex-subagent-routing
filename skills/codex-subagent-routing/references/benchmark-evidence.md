# Capability evidence for routing

## Terra evidence checked 2026-10-27

The personal profile now includes `gpt-6.1-terra` at medium/high/xhigh/max, above Luna and below Sol in its explicit caller ceilings. This is a routing policy, not an official universal ranking. Existing benchmark tables below remain dated 2026-09-30; they have not been refreshed or relabeled as Terra results.

| Source checked | Established fact | Routing use and limit |
| --- | --- | --- |
| [Terra model documentation](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | API supports none/low/medium/high/xhigh/max; medium is the default. | The live host must support the chosen pair. API support alone proves no Codex dispatch or effort-specific quality. |
| [GPT-6 guide](https://developers.openai.com/api/docs/guides/latest-model) | Recommends starting Terra at medium, adding effort when quality warrants the added time/tokens. | Coding defaults to high here by user preference, not because a measured high-over-medium advantage was found. |
| [Model selection](https://developers.openai.com/api/docs/guides/model-selection) | Recommends Terra for visual/computer-use tasks, concise writing and scoped code fixes, with verifiable outcomes. | Bounded new features, cross-file work and refactoring are provisional task-fit extensions, not reported benchmark wins. |
| [Model catalog](https://developers.openai.com/api/docs/models) | Standard input/output USD per million tokens: Luna 0.10/0.50, Terra 1/5, Sol 2/10. | Terra is half Sol's and ten times Luna's uncached input/output unit prices. These exclude cache, reasoning-volume, tools, retries and parent work; they are not subscription billing or accepted-task costs. |

No matched Codex-harness Terra/Luna/Sol comparison across reasoning efforts, local acceptance rate or complete completion-cost evidence was established from the consulted documentation. This is a bounded official-documentation review, not an exhaustive benchmark survey. Do not infer missing scores, tokens saved or a latency multiplier. The documented spawn contract in [host contracts](host-contracts.md) advertises Terra, and GPT-6.1 Terra requires Codex CLI 0.159.0+; that is support evidence, not observed backend identity or a compatibility guarantee.

**Policy judgment:** the routing preference adopted with this update is stated in [capability comparisons](codex-capabilities.md#decision-rules): the Terra/high coding default for bounded coding and investigation, the retained medium role for simpler writing and visual work, Luna/max for straightforward repeatable work, the eligible-alternative comparison required for Terra/xhigh or max, and the cases where coupled invariants or expensive corrections justify eligible Sol pairs directly. These are unvalidated preferences; future improvements require comparable accepted-task evidence and complete cost accounting. No paid model trial was run for this update.

## Earlier evidence checked 2026-09-30

On 2026-09-30 the [Codex personal profile](../profiles/codex-personal.toml) selected GPT-6.1 Sol; that is a historical statement, because the current profile also lists `gpt-6.1-terra` and sets `default_objective = "efficiency"`. Its exact identifier is `gpt-6.1-sol`; the [official model documentation](https://developers.openai.com/api/docs/models/gpt-6.1-sol), checked on that date, supported `medium`, `high`, `xhigh` and `max`. The current user policy permits Sol `high`, `xhigh` and `max`. Sol `medium` rows below remain dated evidence, not selectable routes. API configuration support does not verify availability in every Codex host or performance in the user's workflow.

Performance tables below were last refreshed on **2026-09-30**. Sol means GPT-6.1 Sol; Luna and Astra mean GPT-6. Values retain the sources' displayed rounding. Retrieval date is not the evaluation date. Keep model-level, Codex-harness and vendor-run results separate. These public results do not measure the user's first-pass acceptance or billing. The profile's allowed pairs and caller ceilings remain authoritative.

## Model and effort comparisons from 2026-09-30

Artificial Analysis Intelligence Index v4.3.2. Higher scores are better. The composite is an index, not a success percentage. The cost column is the weighted average API cost per Intelligence Index task, not cost per successful task, a Codex subscription charge, or the user's actual completion cost.

| Profile | Composite | Terminal-Bench 4.0 | SciCode* | HLE | GDP.pdf | AA-Omniscience index | AA-LCR v1.1 | API USD/task | Source |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Luna / max | 37 | 13% | 55% | 39% | 20% | 1 | 83% | 0.07 | [Luna/Astra high](https://artificialanalysis.ai/models/comparisons/gpt-6-luna-vs-gpt-6-astra-high) |
| Sol / medium | 48 | 48% | 53% | 50% | 30% | 40 | 83% | 0.21 | [Sol efforts][sol-efforts] |
| Sol / high | 50 | 52% | 56% | 51% | 32% | 41 | 82% | 0.32 | [Sol efforts][sol-efforts] |
| Sol / xhigh | 51 | 54% | 56% | 53% | 32% | 41 | 80% | 0.39 | [Sol efforts][sol-efforts] |
| Sol / max | 52 | 56% | 54% | 53% | 31% | 42 | 83% | 0.72 | [Sol efforts][sol-efforts] |
| Astra / medium | 50 | 49% | 54% | 53% | 30% | 42 | 80% | 1.54 | [Astra medium/xhigh](https://artificialanalysis.ai/models/comparisons/gpt-6-astra-medium-vs-gpt-6-astra-xhigh) |
| Astra / high | 51 | 54% | 55% | 53% | 31% | 44 | 80% | 1.73 | [Luna/Astra high](https://artificialanalysis.ai/models/comparisons/gpt-6-luna-vs-gpt-6-astra-high) |
| Astra / xhigh | 52 | 60% | 56% | 55% | 32% | 43 | 80% | 2.31 | [Astra medium/xhigh](https://artificialanalysis.ai/models/comparisons/gpt-6-astra-medium-vs-gpt-6-astra-xhigh) |

[sol-efforts]: https://artificialanalysis.ai/models/comparisons?compare=gpt-6-1-sol%2Cgpt-6-1-sol-medium%2Cgpt-6-1-sol-high%2Cgpt-6-1-sol-xhigh

Terminal-Bench here uses mini-swe-agent, with pass@1 averaged over three attempts per task. HLE combines reasoning and knowledge; AA-LCR tests long-context reasoning; GDP.pdf reports all-criteria pass rates for professional document tasks. AA-Omniscience's index rewards correct answers, penalizes errors and permits abstention; it is not accuracy or a hallucination percentage. See [Intelligence Index methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking).

*SciCode is [under review](https://artificialanalysis.ai/evaluations/scicode) following an audit identifying possible dataset errors. Scores may change after corrections and reruns. Retain the reported values with this qualification; do not use small SciCode differences to select a derivation model. Neither SciCode nor HLE directly separates implementing a supplied algorithm from deriving a new one. Small differences in any benchmark do not establish a reliable winner without relevant uncertainty and task evidence.

## Codex-specific coding evidence from 2026-09-30

Artificial Analysis Coding Agent Index v1.5 uses the Codex harness for these rows. It averages DeepSWE v1.1, Terminal-Bench 4.0, and SWE-Atlas-QnA. Keep these results separate from the model-level table above, including its Terminal-Bench results and cost denominator.

| Profile in Codex | Coding Agent Index | DeepSWE v1.1 | Terminal-Bench 4.0 | SWE-Atlas-QnA | API USD/task | Active minutes/task |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna / max | 41 | 64% | 15% | 44% | 0.18 | 21.4 |
| Sol / medium | 61 | 72% | 52% | 61% | 0.70 | 10.9 |
| Sol / high | 60 | 71% | 50% | 60% | 0.89 | 13.3 |
| Sol / xhigh | 63 | 73% | 55% | 61% | 1.04 | 15.5 |
| Sol / max | 60 | 70% | 53% | 58% | 1.55 | 24.4 |

Sources: [Codex results](https://artificialanalysis.ai/agents/coding-agents/comparisons/claude-code-vs-codex), [Coding Agent Index methodology](https://artificialanalysis.ai/methodology/coding-agents-benchmarking). Scores aggregate three attempts per task. Active time excludes startup and grading; API cost excludes parent review and subscription billing. The same Codex results source publishes an Astra row at max, outside the worker pool, so it cannot establish performance for the allowed Astra efforts (medium/high/xhigh). These are benchmark attempts, not API-call counts or measurements of an Ultra main agent routing workers.

The effort order is not monotonic: medium has a higher index point estimate than high/max, while xhigh leads these Sol coding rows. Under the current user policy, compare high and xhigh for repository and terminal work; max is also eligible when a concrete reasoning need supports it, while medium remains a historical comparison point outside the pool. Restricting the pool does not establish that high outperforms medium, a universal winner, or a causal effect of effort. The Intelligence Index favors max on its broader mixture; it does not override the allowed pool or the more relevant coding breakdown.

## OpenAI launch evidence, separate setup

The [GPT-6.1 Sol release](https://openai.com/index/introducing-gpt-6-1-sol/) reports research/API evaluations, which differ from production Codex and Artificial Analysis. Selected published comparisons:

| Evaluation | Reported comparison | Boundary |
| --- | --- | --- |
| DeepSWE v1.1 | GPT-6.1 Sol exceeds GPT-6 Sol's best score by 6.4 percentage points at lower effort and cost. | The prose does not identify the exact compared efforts or absolute scores; do not fill them from another harness. |
| AutomationBench 1.0.6 | At medium, GPT-6.1 Sol gains 4.8 percentage points over GPT-6 Sol. | This is not the AA AutomationBench-AA result. |
| OSWorld 2.0, v2026.08.08 offline set | At max, GPT-6.1 Sol gains 7 percentage points over GPT-6 Sol and trails Astra/max by 2.1 points. | Partial reward, not all-or-nothing task pass rate; Astra/max is outside the worker pool. |
| Terminal-Bench Science 0.1 | GPT-6.1 Sol/max more than doubles GPT-6 Sol/max's score; reported API cost is USD 5.47/task. | Separate scientific-workflow evaluation, not Terminal-Bench 4.0 or SciCode. The prose does not state Sol's absolute score. |

## Routing implications, not measured local outcomes

- **Repository semantics and tool loops:** compare Sol/high and xhigh within the current user policy, retaining max when a concrete task need or local evidence supports it. Use additional effort when its expected reasoning benefit justifies the cost. Higher effort alone is not evidence of better first-pass reliability; the medium results do not authorize that excluded route.
- **Known implementation versus derivation:** the older Luna results concern supplied methods and checkable implementation; use the current Terra preference in [capability comparisons](codex-capabilities.md), without transferring those scores. For derivation, identify the missing invariant, proof, error bound or counterexample. SciCode's review status and aggregate scores cannot settle that choice; validate the argument as well as executable cases.
- **Sol versus Astra:** compare allowed efforts on the required dimension. Astra/xhigh's model-level terminal and HLE point estimates exceed Sol/max, whereas Sol is substantially cheaper in that index. Factual-index differences are small, and the old blanket Astra advantage no longer follows. Neither family wins every subscore or workflow.
- **Documents and latency:** Luna and Sol/medium share the rounded AA-LCR score, but GDP.pdf distinguishes broader document reasoning. Cheap tokens do not guarantee faster completion: the Codex active-time rows favor Sol/medium over Luna/max on this workload, without predicting every local task's latency. Sol/medium is outside the current pool, so that row is a dated comparison point, not a selectable route.

## Historical GPT-6 Sol baseline

These GPT-6 Sol values were recorded on 2026-09-27 under Intelligence Index v4.3.2. They are retained with their original attribution, not dispatched or relabeled as GPT-6.1 Sol. Historical costs are not recomputed using today's prices/cache behavior.

| GPT-6 Sol effort | Composite | Terminal-Bench 4.0 | SciCode | HLE | AA-Omniscience index | AA-LCR v1.1 | API USD/task | Original source |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| medium | 40 | 19% | 54% | 41% | 27 | 82% | 0.25 | [medium/high](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-high-vs-gpt-6-sol-medium) |
| high | 43 | 26% | 55% | 44% | 27 | 84% | 0.37 | [medium/high](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-high-vs-gpt-6-sol-medium) |
| xhigh | 44 | 30% | 55% | 46% | 27 | 81% | 0.53 | [xhigh/Astra high](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-xhigh-vs-gpt-6-astra-high) |
| max | 48 | 44% | 58% | 48% | 27 | 84% | 1.06 | [max/medium](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-vs-gpt-6-sol-medium) |

The historical Codex GPT-6 Sol/max row was index 57, DeepSWE 69%, Terminal-Bench 43%, SWE-Atlas-QnA 58%, USD 2.99/task. OpenAI separately reported DeepSWE 68.8% for GPT-6 Sol/max and 66.6% for Luna/max in its [earlier release](https://openai.com/index/introducing-gpt-6-sol-and-luna/); those vendor figures are not the Codex row.

Use the actual workload's acceptance quality, first-pass delivery, total completion cost, and latency to revise these comparisons. Model-call proportions have no target or monitoring role in this policy. Unknown measurements remain unknown; do not invent first-pass probabilities, scoring weights, or universal promotion thresholds from these benchmark values.

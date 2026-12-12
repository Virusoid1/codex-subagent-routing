# Capability evidence for routing

## External model evidence checked 2026-12-12

[Artificial Analysis compares MiniMax M4 and GLM 5.4](https://artificialanalysis.ai/models/comparisons/minimax-m4-vs-glm-5-4) in its Intelligence Index v5.0.2. At max, M4 scored 56.1% on Terminal-Bench 4.1 and 32.9% on FrontierCode-AA 2.0, versus 46.5% and 28.2% for GLM. On the CritPt v2 hard subset, GLM scored 52.0% and M4 49.0%. M4 medium and high both scored 28.1% on FrontierCode. Extra effort need not improve a particular result.

These are leads for [bounded implementation and independent reasoning](profiles.md#optional-cc-switch-workers). CritPt does not measure repository review. The comparison did not test the user's CC Switch routes or establish provider quotas, effective reasoning settings, local acceptance or cost. Keep these rows separate from the Codex Coding Agent Index below.

## Astra and Sol evidence checked 2026-12-12

[Artificial Analysis Coding Agent Index v2.1, Codex rows](https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-opencode). Scores are rounded. Time and API cost are benchmark averages, excluding the caller's review and repair.

| Codex worker | Index | FrontierCode-AA 2.0 | Terminal-Bench 4.1 | SWE-Atlas-QnA-AA | API USD/task | Min/task |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6.3 Astra / medium | 50 | 40 | 63 | 47 | 1.05 | 8.1 |
| GPT-6.3 Astra / high | 54 | 44 | 67 | 50 | 2.15 | 10.5 |
| GPT-6.3 Astra / xhigh | 54 | 43 | 66 | 52 | 3.35 | 14.4 |
| GPT-6.3 Astra / max (comparison only) | 55 | 45 | 66 | 55 | 6.20 | 22.7 |
| GPT-6.2 Astra / high (comparison only) | 52 | 42 | 60 | 55 | 2.37 | 15.8 |
| GPT-6.2 Sol / high | 47 | 38 | 54 | 51 | 0.76 | 10.6 |
| GPT-6.2 Sol / xhigh | 50 | 40 | 58 | 51 | 0.90 | 12.6 |
| GPT-6.2 Sol / max (comparison only) | 49 | 42 | 58 | 46 | 1.22 | 17.5 |
| GPT-6.1 Sol / max | 52 | 42 | 54 | 60 | 1.51 | 21.9 |

Astra medium matches 6.2 Sol xhigh on the rounded composite, with faster benchmark completion and a lower repository Q&A score. Astra high and xhigh tie on the composite. High performs well on terminal and patch tasks, while 6.1 Sol max leads these rows on Q&A. These observations motivate the [objective choices](profiles.md#personal-effort-choices). They do not establish local acceptance rates or savings.

[OpenAI's included-usage guidance](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) reports roughly three times the GPT-6.2 Astra allowance for GPT-6.3 Astra on eligible Plus, Pro and Business plans at Standard speed. The comparison is between Astra generations. For [purchased credits](https://learn.chatgpt.com/docs/pricing?codex-pricing-plans=individual), both Astra generations use 200 / 10 / 1,000 credits per million input / cached input / output tokens at Standard speed. GPT-6.2 Sol uses 50 / 2.5 / 250. Verify applicable terms before relying on these numbers.

The following sections preserve earlier measurements and the policies in effect at each date.

## Astra and Sol evidence checked 2026-11-19

**Astra at the efforts this policy permits.** Artificial Analysis reports higher rounded Intelligence Index v5.0.1 scores and lower average API cost per benchmark task for GPT-6.2 Astra at each matched effort. The index covers multiple domains. A five-point index difference is not a five-percentage-point change in task acceptance. [Artificial Analysis model results](https://artificialanalysis.ai/providers/openai)

| Effort | GPT-6 Astra index | GPT-6.2 Astra index | GPT-6 Astra USD/task | GPT-6.2 Astra USD/task |
| --- | ---: | ---: | ---: | ---: |
| medium | 52 | 57 | 2.73 | 1.62 |
| high | 55 | 60 | 3.24 | 2.07 |
| xhigh | 55 | 62 | 3.66 | 2.52 |

**Coding in Codex.** In Artificial Analysis Coding Agent Index v2.1, GPT-6.2 Astra/xhigh matches the previous generation at max on the rounded composite. The terminal subscore improves and repository Q&A declines. In the same harness, GPT-6.1 Sol/max has the strongest repository Q&A row among the variants below. Its active runtime and API cost exceed GPT-6.2 Sol/xhigh. [Codex results by model and effort](https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-opencode)

| Codex worker | Index | FrontierCode-AA 2.0 | Terminal-Bench 4.1 | SWE-Atlas-QnA-AA | API USD/task | Active min/task |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6 Astra / max (comparison only) | 53 | 43 | 58 | 59 | 7.63 | 26.0 |
| GPT-6.2 Astra / max (comparison only) | 53 | 42 | 64 | 55 | 5.12 | 25.1 |
| GPT-6.2 Astra / medium | 49 | 40 | 54 | 54 | 1.20 | 11.6 |
| GPT-6.2 Astra / high | 52 | 42 | 60 | 55 | 2.37 | 15.8 |
| GPT-6.2 Astra / xhigh | 53 | 43 | 62 | 54 | 3.20 | 16.5 |
| GPT-6.1 Terra / max | 49 | 41 | 51 | 54 | 1.53 | 28.1 |
| GPT-6.1 Sol / max | 52 | 42 | 54 | 60 | 1.51 | 21.9 |
| GPT-6.2 Sol / high | 47 | 38 | 54 | 51 | 0.76 | 10.6 |
| GPT-6.2 Sol / xhigh | 50 | 40 | 58 | 51 | 0.90 | 12.6 |
| GPT-6.2 Sol / max | 49 | 42 | 58 | 46 | 1.22 | 17.5 |

The published Codex rows cover only max for the older Astra. An equal-effort comparison on this harness is available at max, where both score 53. Neither Astra model uses max as a worker in this policy. The composite changed between v1.5 and v2.1, so compare generations within the November table. Active runtime excludes setup and grading. USD/task estimates API usage and excludes parent review and repair. [Coding Agent Index metrics](https://artificialanalysis.ai/agents/coding-agents/codex)

**Professional work and pricing.** OpenAI reports a 5.2-point gain on Agents’ Last Exam and a 6.2-percentage-point gain on GDPval v2 for GPT-6.2 Astra over GPT-6 Astra. These release results do not resolve the policy's individual effort choices. Standard short-context USD per million input / cached input / output tokens falls from 10 / 1 / 50 to 8 / 0.40 / 40. Both Sol generations are 2 / 0.10 / 10. [Launch evaluations](https://openai.com/index/introducing-gpt-6-2-astra-sol/) · [API rates](https://developers.openai.com/api/docs/pricing)

For accounts on the published token-based Codex credit schedule, Standard-speed credits per million input / cached input / output tokens are 250 / 25 / 1,250 for GPT-6 Astra, 200 / 10 / 1,000 for GPT-6.2 Astra and 50 / 2.5 / 250 for GPT-6.2 Sol. Actual task usage depends on tokens, cache use, speed and plan. [Codex pricing](https://learn.chatgpt.com/docs/pricing)

The policy replaces GPT-6 Astra as a worker, makes GPT-6.2 Sol the usual Sol choice, and retains GPT-6.1 Sol/max for repository questions where its subscore is relevant. Published task costs and scores support that choice. First-pass acceptance, elapsed time through review and actual charges for the user's workloads remain unknown.

## Terra evidence checked 2026-10-27

In October the personal profile added `gpt-6.1-terra` at medium/high/xhigh/max, above Luna and below Sol in its explicit caller ceilings. This is a routing policy, not an official universal ranking. Existing benchmark tables below remain dated 2026-09-30; they have not been refreshed or relabeled as Terra results.

| Source checked | Established fact | Routing use and limit |
| --- | --- | --- |
| [Terra model documentation](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | API supports none/low/medium/high/xhigh/max; medium is the default. | The live host must support the chosen pair. API support alone proves no Codex dispatch or effort-specific quality. |
| [GPT-6 guide](https://developers.openai.com/api/docs/guides/latest-model) | Recommends starting Terra at medium, adding effort when quality warrants the added time/tokens. | Coding defaults to high here by user preference, not because a measured high-over-medium advantage was found. |
| [Model selection](https://developers.openai.com/api/docs/guides/model-selection) | Recommends Terra for visual/computer-use tasks, concise writing and scoped code fixes, with verifiable outcomes. | Bounded new features, cross-file work and refactoring are provisional task-fit extensions, not reported benchmark wins. |
| [Model catalog](https://developers.openai.com/api/docs/models) | Standard input/output USD per million tokens: Luna 0.10/0.50, Terra 1/5, Sol 2/10. | Terra is half Sol's and ten times Luna's uncached input/output unit prices. These exclude cache, reasoning-volume, tools, retries and parent work; they are not subscription billing or accepted-task costs. |

No matched Codex-harness Terra/Luna/Sol comparison across reasoning efforts, local acceptance rate or complete completion-cost evidence was established from the consulted documentation. This is a bounded official-documentation review, not an exhaustive benchmark survey. Do not infer missing scores, tokens saved or a latency multiplier. The documented spawn contract in [host contracts](host-contracts.md) advertises Terra, and GPT-6.1 Terra requires Codex CLI 0.159.0+; that is support evidence, not observed backend identity or a compatibility guarantee.

**Policy judgment:** the routing preference adopted with this update is stated in [capability comparisons](codex-capabilities.md#decision-rules): the Terra/high coding default for bounded coding and investigation, the retained medium role for simpler writing and visual work, Luna/max for straightforward repeatable work, the eligible-alternative comparison required for Terra/xhigh or max, and the cases where coupled invariants or expensive corrections justify eligible Sol pairs directly. These are unvalidated preferences; future improvements require comparable accepted-task evidence and complete cost accounting. No paid model trial was run for this update.

## Earlier evidence checked 2026-09-30

The September profile selected GPT-6.1 Sol. At the time it allowed high, xhigh and max. The rows below preserve their original efforts and model IDs. [GPT-6.1 Sol documentation](https://developers.openai.com/api/docs/models/gpt-6.1-sol)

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

In this historical Codex comparison, medium scored above high and max on the rounded index, and xhigh led the GPT-6.1 Sol rows. Those measurements describe the v1.5 task mix.

## OpenAI launch evidence, separate setup

The [GPT-6.1 Sol release](https://openai.com/index/introducing-gpt-6-1-sol/) reports research/API evaluations, which differ from production Codex and Artificial Analysis. Selected published comparisons:

| Evaluation | Reported comparison | Boundary |
| --- | --- | --- |
| DeepSWE v1.1 | GPT-6.1 Sol exceeds GPT-6 Sol's best score by 6.4 percentage points at lower effort and cost. | The prose does not identify the exact compared efforts or absolute scores; do not fill them from another harness. |
| AutomationBench 1.0.6 | At medium, GPT-6.1 Sol gains 4.8 percentage points over GPT-6 Sol. | This is not the AA AutomationBench-AA result. |
| OSWorld 2.0, v2026.08.08 offline set | At max, GPT-6.1 Sol gains 7 percentage points over GPT-6 Sol and trails Astra/max by 2.1 points. | Partial reward, not all-or-nothing task pass rate; Astra/max is outside the worker pool. |
| Terminal-Bench Science 0.1 | GPT-6.1 Sol/max more than doubles GPT-6 Sol/max's score; reported API cost is USD 5.47/task. | Separate scientific-workflow evaluation, not Terminal-Bench 4.0 or SciCode. The prose does not state Sol's absolute score. |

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

# Capability evidence for routing

Checked 2026-09-27. This is a dated public-evidence snapshot for the [Codex personal profile](../profiles/codex-personal.toml), not a live leaderboard or a measurement of this user's workflow. Read the rows relevant to the current capability comparison. That profile's worker pool remains authoritative; a benchmark does not grant permission to use another profile or establish a mapping to another provider.

## Model and effort comparisons

Artificial Analysis Intelligence Index v4.3.2. Higher scores are better. The composite is an index, not a success percentage. The cost column is the weighted average API cost per Intelligence Index task, not cost per successful task, a Codex subscription charge, or the user's actual completion cost.

| Profile | Composite | Terminal-Bench 4.0 | SciCode | HLE | AA-Omniscience index | AA-LCR v1.1 | API USD/task | Source |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Luna / max | 37 | 13% | 55% | 39% | 1 | 83% | 0.07 | [Luna](https://artificialanalysis.ai/models/comparisons/gpt-6-luna-vs-gpt-6-astra) |
| Sol / medium | 40 | 19% | 54% | 41% | 27 | 82% | 0.25 | [Sol medium/high](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-high-vs-gpt-6-sol-medium) |
| Sol / high | 43 | 26% | 55% | 44% | 27 | 84% | 0.37 | [Sol medium/high](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-high-vs-gpt-6-sol-medium) |
| Sol / xhigh | 44 | 30% | 55% | 46% | 27 | 81% | 0.53 | [Sol xhigh/Astra high](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-xhigh-vs-gpt-6-astra-high) |
| Sol / max | 48 | 44% | 58% | 48% | 27 | 84% | 1.06 | [Sol max](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-vs-gpt-6-sol-medium) |
| Astra / medium | 50 | 49% | 54% | 53% | 42 | 80% | 1.54 | [Astra medium/xhigh](https://artificialanalysis.ai/models/comparisons/gpt-6-astra-medium-vs-gpt-6-astra-xhigh) |
| Astra / high | 51 | 54% | 55% | 53% | 44 | 80% | 1.73 | [Sol xhigh/Astra high](https://artificialanalysis.ai/models/comparisons/gpt-6-sol-xhigh-vs-gpt-6-astra-high) |
| Astra / xhigh | 52 | 60% | 56% | 55% | 43 | 80% | 2.31 | [Astra medium/xhigh](https://artificialanalysis.ai/models/comparisons/gpt-6-astra-medium-vs-gpt-6-astra-xhigh) |

Terminal-Bench here uses mini-swe-agent, with pass@1 averaged over three attempts per task. SciCode measures scientific coding; HLE combines reasoning and knowledge; AA-LCR tests long-context reasoning. AA-Omniscience penalizes incorrect answers and permits abstention; its index is not accuracy or a hallucination percentage. Small differences without uncertainty estimates do not prove a reliable winner. See [Intelligence Index methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking).

## Codex-specific coding evidence

Artificial Analysis Coding Agent Index v1.5 uses the Codex harness for these rows. It averages DeepSWE v1.1, Terminal-Bench 4.0, and SWE-Atlas-QnA. Keep these results separate from the model-level table above, including its Terminal-Bench results and cost denominator.

| Profile in Codex | Coding Agent Index | DeepSWE v1.1 | Terminal-Bench 4.0 | SWE-Atlas-QnA | API USD/task |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luna / max | 41 | 64% | 15% | 44% | 0.18 |
| Sol / max | 57 | 69% | 43% | 58% | 2.99 |

Sources: [Codex results](https://artificialanalysis.ai/agents/coding-agents/comparisons/claude-code-vs-codex), [Coding Agent Index methodology](https://artificialanalysis.ai/methodology/coding-agents-benchmarking). These are task-level benchmark attempts, not individual API calls. The checked sources do not provide a complete same-Codex-harness comparison across the eight allowed worker profiles, nor a measurement of an Ultra main agent routing them.

OpenAI separately reports DeepSWE v1.1 at 66.6% for Luna/max and 68.8% for Sol/max. Its research/API setup is not identical to the independent Codex run. Preserve each result's attribution rather than averaging the scores. See [OpenAI release evaluation](https://openai.com/index/introducing-gpt-6-sol-and-luna/).

## What these comparisons support

These are routing hypotheses; validate against comparable accepted tasks when such evidence exists.

- **Known-contract implementation versus semantic discovery:** the Codex DeepSWE gap is smaller than the repository-Q&A and terminal gaps. Consider Luna for well-specified, verifiable implementation; distinguish that from reconstructing hidden behavior. This does not measure every local fix or prove that Sol/medium matches Sol/max.
- **Known algorithm versus algorithm derivation:** implementing a supplied method with explicit assumptions and checks keeps Luna/max and Sol/medium or high in consideration. Deriving a method requires identifying the missing invariant, correctness argument, error/complexity bound, or counterexample before selecting a profile. Neither "scientific code" nor "derivation" sets a minimum tier. SciCode's aggregate score does not separate these workflows or measure the validity of a new algorithm's argument; this routing distinction is a task-fit inference, not a benchmark-established split.
- **Terminal reliability versus generic intelligence:** Sol/xhigh to max has a larger Terminal-Bench gain than the composite suggests. Extra effort may be useful for tool-feedback reasoning. It is not automatically useful for factuality: the supplied Sol AA-Omniscience scores are unchanged across efforts.
- **Sol/max versus Astra/medium within a compatible budget:** their benchmark costs are different, USD 1.06 and 1.54 per task. Sol/max has the higher SciCode point estimate; Astra/medium has higher terminal, HLE, and factual-reliability point estimates. Choose the relevant dimension, account for uncertainty, and estimate the actual workflow cost. Neither dominates all capabilities.
- **Astra effort selection:** medium/high/xhigh differ more on Terminal-Bench than on HLE or factual reliability. Name the capability likely to benefit before paying for more reasoning. These data do not directly establish an Astra advantage for architecture, concurrency, or security review.
- **Context length and speed:** Luna/max's AA-LCR result supports considering it for long-context evidence work, not assuming it can integrate every long document. Its weighted output usage is 51k tokens per Intelligence Index task versus Sol/medium's 6k; low token price is not proof of lower latency. See [Luna/Sol usage comparison](https://artificialanalysis.ai/models/releases/comparisons/gpt-6-luna-vs-gpt-6-sol).

Use the actual workload's acceptance quality, first-pass delivery, total completion cost, and latency to revise these comparisons. Model-call proportions have no target or monitoring role in this policy. Unknown measurements remain unknown; do not invent first-pass probabilities, scoring weights, or universal promotion thresholds from these benchmark values.

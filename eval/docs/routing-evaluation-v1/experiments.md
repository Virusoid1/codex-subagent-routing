# Experiment protocol and decision rules

[Execution plan](README.md) · [Task set](task-set.md) · [Measurement](measurement.md)

Use this protocol to plan a run. E0 and synthetic E2 run offline. Live work uses the existing host and requires its own authorization. The [offline demo](offline.md) uses invented outcomes. All live volumes below remain proposals.

## Run budget

| Experiment | Planned new initial executions | Reuse and limits |
| --- | ---: | --- |
| E0 ledger and grader calibration | 0 | [Synthetic fixtures](measurement.md#e0-acceptance-fixtures) |
| E1 initial route comparison | 36 | 12 tasks × 3 routes. The 12 pilot cells count toward 36 only if unchanged. |
| E2 static policy replay | 0 | One frozen matrix, multiple selections |
| E3 verification | 12 | 6 tasks × 2 enhanced arms, reusing 12 qualifying E1 controls |
| E4 parent alone | 6 | 6 fresh solo runs, reusing the two delegated selections per task |
| E5 ordinary work | 0 dedicated trials | Observe 20–30 separately authorized natural tasks |
| Confirmation | Separate | Plan up to 6 paired baseline/candidate comparisons for one candidate, normally 12 new initial executions |

Core volume is 36. Extended volume is 54 before confirmation. Counts exclude follow-ups, grading, parent time, retries, repeats and replacements. They are neither request counts nor spend limits. If reuse breaks, recalculate and authorize extra work before proceeding.

## Live preflight

Record the following in a private run manifest before the first live assignment. Fail the relevant preflight if any required entry is absent.

- [ ] **Scope and authority.** Identify operator, purpose, authorized provider, exact models and efforts, data classes, tools, permitted files, isolation method and evidence retention. Exclude credentials, personal prompts, user session bodies, unapproved repositories and external providers.
- [ ] **Eligibility.** Verify the immediate caller, current policy fingerprint, host version, tool contract, worker role pins, inheritance, data permission and live support for each route. The [personal policy](../../../skills/codex-subagent-routing/profiles/codex-personal.toml) restricts Astra 6.3 workers to a verified Astra 6.3 parent. Keep the main agent unchanged. If an arm cannot be expressed or verified, mark it blocked and revisit the design.
- [ ] **Inputs.** Freeze task and split manifests, brief and bundle hashes, allowed skills and tools, common parent instructions, visible check set, hidden grader, environment, verification source, cache assumptions, role and fresh-context mode. Retain random seed and realized order.
- [ ] **Budget.** Specify total authorized currency or allowance units, stage envelopes, per-execution time and resource limits, parent rescue limit, maximum operational retries, reserve for failures and manual stop procedure. Record unit source, monitoring method and any rate uncertainty. Do not assume free use.
- [ ] **Feasibility.** Reserve the remaining commitment for work already in flight. Start a cell only if that commitment plus the next cell's authorized maximum fits the remaining cap. Pause on unobservable spend where a hard cap is required, approaching a limit, changed model resolution, lost isolation or missing evidence capture.
- [ ] **Comparability.** Predeclare outcome authority, acceptable quality and latency limits, criteria for material benefit, evaluator involvement, exclusion and rerun rules. Confirm each reference repair and grading environment without model calls.

During the pilot, measure cost through closure including parent work. Reforecast each remaining arm with observed pilot ranges and a separate retry reserve. Preserve the approved cap. Escalating the budget, widening data access or changing configurations requires a separate decision.

## E1 Core matrix

| Route | Requested worker model | Reasoning effort | Cells |
| --- | --- | --- | ---: |
| T | `gpt-6.1-terra` | high | 12 |
| M | `gpt-6.3-astra` | medium | 12 |
| H | `gpt-6.3-astra` | high | 12 |

This experiment assigns each route deliberately. It measures route outcomes given a common brief. It cannot establish that the host chose the right row, loaded the skill correctly or would autonomously follow the replayed policy. E5 checks those behaviors. T versus M changes both model and effort. M versus H isolates the requested effort on one model.

### Order and execution

v0.3.2 freezes the [allocation](../../benchmarks/population.py) with seed 1222, including the block IDs, within-block orders and all 36 planned cells in the [manifest](../../benchmarks/manifest.json). Shuffle problem IDs separately within class. Draw two orders with different starts per class, conditioning the second pair on coverage of all three starting routes. Shuffle each remaining four orders. Interleave A and B without consulting the scripted outcome matrix. The pilot covers two tasks per class and starts H, M, T, H. This is a restricted design. The first position is balanced as closely as possible over four tasks. Other positions in this small pilot need not be balanced.

| Block pair | A task and order | B task and order |
| --- | --- | --- |
| Pilot 1 | A02 HTM | B01 MTH |
| Pilot 2 | A01 THM | B02 HMT |
| 3 | A03 MHT | B06 HTM |
| 4 | A06 TMH | B04 MHT |
| 5 | A04 MTH | B05 TMH |
| 6 | A05 HMT | B03 THM |

Keep the original pilot and schedule as historical calibration only. The schedule above grants no authorization to execute a cell.

1. Assign the six orders `TMH`, `THM`, `MTH`, `MHT`, `HTM` and `HMT` once each within A and once each within B using a recorded seed. Freeze execution blocks and order before seeing outcomes. Interleave classes. Use the first two of each class as the pilot.
2. Prepare an independent initial tree and fresh parent and worker contexts for every cell. Match parent model and settings, task evidence, file layout, permissions, tool versions and timeouts. Prevent access to prior patches, reference history, hidden tests and other run summaries. Log residual cache, scheduling or host differences.
3. Start timing at receipt of the task. Record the intended route, eligible pool, actual request, host-recorded context and any independently observed backend. An unavailable backend identity stays unknown. A resolution mismatch is a configuration finding. Do not silently substitute an arm.
4. Freeze the first substantive patch and delivery. Have the parent conduct the same required review on every arm. Capture the verdict before requesting any repair. Use only evidence available in that arm. Keep the independent grader sealed until the execution closes.
5. Stop on required acceptance. On demonstrated failure, allow one same-worker repair under unchanged settings and then, if still failing, one bounded parent takeover. Stop on the first applicable budget or safety limit. Preserve the failed attempts. Do not request additional polish to fill a budget.
6. On an operational interruption, preserve evidence, verify outstanding effects and stop unresolved work safely under the host's rules. Permit only preauthorized operational retries. Keep failed expenses, distinguish infrastructure from capability and mark contaminated cells. Resolve scope changes as new tasks.
7. Freeze the final patch, then independently grade both snapshots against the same checks from clean state. A hidden failure after parent acceptance remains a failure. No post-grade repair can replace the original verdict.
8. Link usage and reviews, reconcile totals and record missing evidence using the [measurement procedure](measurement.md#attribution-procedure). Record results even when the route fails, a check is unavailable or the case times out.

### Pilot decision

Inspect all 12 pilot cells before scheduling the remaining 24. Verify isolation, immutable first patches, expected settings, grader stability, correct identity links, credible cost and time monitoring, and recovery limits. Continue only when the protocol still applies and the remaining budget is adequate. A revised brief, grader, route, cap or recovery rule invalidates affected controls. Retain them as development evidence and plan fresh comparable cells. Never rerun only unfavorable outcomes to improve a score.

## E2 Static policy replay

For each policy select one execution per task from E1, retaining that execution's actual downstream handling and cost. No splicing across attempts. Replay is valid only for interchangeable initial selections with common context, checks and recovery rules. It cannot simulate a new handoff, changed review, dynamic escalation or policy-specific overhead.

| Policy | A | B | Interpretation |
| --- | --- | --- | --- |
| Fixed T, M or H | Same route | Same route | Three single-route baselines |
| Efficiency | T | M | Six T and six M |
| Balanced | M | H | Six M and six H |
| Quality | H | H | Identical to fixed H on this subset. Count once. |
| Matched efficiency | 6 T and 6 M across all 12 tasks | Same global allocation | Shuffle assignments while preserving route counts |
| Matched balanced | 6 M and 6 H across all 12 tasks | Same global allocation | Shuffle assignments while preserving route counts |
| Hindsight | Cheapest observed accepted route per task | Same rule | Optimistic diagnostic with known prices only. Flag tasks with no accepted route. |

For each matched control choose the six tasks assigned the first route from all twelve. Assign the second route to the complement. Do not shuffle within A and B separately, which would leave each policy unchanged. Verify 924 unique assignments, six of each route per assignment and 462 appearances of each route for every task. Both routes must be eligible on all twelve tasks. A smaller common subset needs a separately named analysis with its own counts. Never fill missing cells with zero.

Report the policy's position in the acceptance distribution, counts of worse, tied and better allocations and the distribution of cost and time at comparable quality. Equal route counts can have different realized costs. Report quality and money independently if only numeric quality is complete. Compare against the fixed baselines even if the policy beats most shuffled allocations.

Check the implementation with synthetic matrices where all routes tie, where only the assigned class benefits and where the preferred direction is reversed. In the tie case all 924 allocations tie on identical inputs. In the class-specific case with only one passing route per task and a six/six split, exactly one allocation passes all twelve. Include a missing-cell test.

### Paired analysis

- Show both-pass, first-only, second-only and neither counts for every comparison. List tasks gained and lost. Report the paired acceptance difference and exact McNemar result on discordant pairs when applicable. A non-significant result cannot prove equivalence.
- Compute H minus M acceptance within A and B, then subtract the A effect from the B effect. A larger gain on B supports the rule's direction. It does not establish an economic gain without costs.
- Show paired elapsed and cost differences, medians and raw points. Where useful, resample tasks with all arms together within class. Save the bootstrap seed and replicate count. Recompute each ratio on each draw and identify undefined draws. Treat intervals with six tasks per class as exploratory.
- Preserve one row per independent problem for inference. Repeated runs estimate variability within tasks. Do not count 36 cells, 924 allocations or repeated attempts as independent task samples. Report limitations from shared repositories, exposure and single runs.

## E3 Verification

The frozen v0.3.2 E3 subset contains A01, A03, A05, B02, B04 and B06. Freeze any replacements by class and reason before E1. For each task compare M and H with baseline checks and with one enhanced check. Use the cutoff boundary, plain terminal mode, repeated requesters, buffered stream heads, disabled discovery entries and a stable snapshot respectively. Keep hidden grading independent and identical.

1. Freeze the same handoff and inputs except for the extra visible check. Confirm it rejects an additional plausible mutant. Record availability, whether the worker ran it, feedback quality and any misleading failures.
2. Reuse E1 baseline arms only when environment, model version, parent, limits, brief, grader, order effects and time window remain comparable. Document the residual risk of running enhanced arms later. If meaningful drift is likely, seek a separately budgeted interleaved four-cell run.
3. For each effort calculate enhanced minus baseline first-pass and final acceptance. Compute the interaction as the H gain minus the M gain. A negative value suggests greater M benefit, a positive value suggests greater H benefit. Report raw counts, repairs and costs alongside it.
4. Compare enhanced M directly with baseline H at the required quality. Report marginal cost for an existing check, full one-off construction cost and a transparent reuse scenario dividing construction cost by a stated number of uses. Include execution time and avoid double charges.

The question is whether the extra check changes the preferred route. A more sensitive check alone does not prove that workers fix more defects or that the combined route costs less.

## E4 Parent-only comparison

The frozen v0.3.2 E4 subset contains A02, A04, A06, B01, B03 and B05. A03 and A06 changed subsets when the new verification cases were selected before any trials. Freeze any replacements before E1. For each task run the same eligible parent alone from a fresh context with the original request, tools, visible checks, total limits and grading rules. Do not supply a worker diagnosis, answer or prior review. Freeze the solo first delivery and allow one bounded self-repair within the common total budget. Document this recovery difference.

Compare solo with both E1 policy selections for that task. Reuse only under the E3 comparability checks. Include assignment, worker execution, parent review, repairs, tools and takeover for delegation. Count actual solo reasoning, checks and edits for the parent. Report solo minus delegated cost and elapsed time, paired acceptance and idle dependency time where observed. A small isolated task cannot establish parallel workflow savings. Report any missing routing overhead explicitly.

## E5 Everyday use

Choose an authorized observation window and record the first 20–30 eligible independent deliverables using a frozen inclusion rule. Log skipped and unclassifiable cases. Do not create extra work, dispatch workers to gather data or enable default tracking. Use existing task records or explicitly authorized minimal local records. Do not retain prompts or raw conversations.

At assignment capture the actual objective, policy evidence, expected matrix row, legal options, decision and exception reason. At first review and closure record the [outcome and cost evidence](measurement.md#write-evidence-at-three-moments). Include retained parent tasks where eligible. Record time spent maintaining the evidence and fields routinely missing.

Report observed alignment, justified exceptions, unknown settings, classification gaps, parent rework, missed defects and resource coverage. Compare the field task mix to A/B and document work the benchmark misses. Keep personal observations descriptive. Selection into a route prevents a causal estimate of the alternatives.

## Independent confirmation

1. Select at most one rule change based on development and evaluation evidence. Freeze the exact decision, affected population, alternative explanation, quality and latency guardrails, minimum useful benefit, analysis and rollback condition before opening the holdout.
2. Qualify the six reserved cases using the [holdout procedure](task-set.md#holdout-reservation). Verify independence and access history. Run baseline and candidate on each in randomized order with identical budgets and checks. Use a fresh authorized budget. If selections coincide, report how few decisions the change can actually affect.
3. Apply the predeclared rules. Reject an unacceptable regression, unresolved critical check or unauthorized route. Keep the baseline when benefit, quality, pricing or attribution is inconclusive. State the additional evidence needed. Six pairs may support a local follow-up without establishing broad non-inferiority.
4. Record the recommendation as an untested candidate, policy-reviewed candidate or outcome-validated change using the [evaluation guidance](../../../skills/codex-subagent-routing/references/evaluation.md). Distinguish configuration fixes from performance improvements. Do not tune on this set after inspection. A revised candidate needs fresh confirmation.

## Report and review

| View | Required content | Review check |
| --- | --- | --- |
| Strategy overview | Objective, baseline, coverage, first and final verdict counts, cost per success, parent rework and elapsed time | Show units and denominators. Preserve unknowns. |
| Quality and cost | Acceptance vs completion cost, fixed routes, matched-count distributions and uncertainty | Suppress unpriced points and avoid ranking incomparable cohorts. |
| Task matrix | Route, first-pass, repaired, parent-rescued, rejected, outage and unknown states | A task opens its verdict and frozen evidence references. |
| Cost breakdown | Primary activities, optional work, unresolved usage, time and price basis | Reconcile to the ledger without adding overlapping totals. |
| Rule diagnosis | Cases gained and lost, reviewer disagreement, verification effects, counterevidence and decision | Every recommendation names a rule, uncertainty, confirmation step and rollback condition. |

The private report should answer which route to keep and why. The public demo should let a reviewer reproduce one comparison, trace one repair and explain why one cost is unknown using synthetic fixtures alone. Keep measured results, historical observations and the synthetic walkthrough visibly separate. No publication or live policy change follows automatically.

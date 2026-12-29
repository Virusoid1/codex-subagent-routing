# Routing Evaluation v1 execution plan

[Evaluator guide](../../README.md) · [Task set](task-set.md) · [Measurement](measurement.md) · [Experiments](experiments.md) · [Local evidence layout](../reports.md)

**Status — v0.3.4 offline rehearsal, containment blocked.** [Run the demo or inspect a ledger](offline.md). P0–P3 cover scripted examples and benchmark calibration. P4–P6 are pending. No live execution, host isolation, pricing, policy benefit or independent confirmation has been established.

| Stage | Offline evidence | Scope |
| --- | --- | --- |
| P0 | [Protocol](../../benchmarks/protocol.json) and [locked manifest](../../benchmarks/manifest.json) | No provider access or spend. Live thresholds remain unset. |
| P1 | [E0 checks](../../tests/test_outcomes.py) | Explicit ownership, incomplete evidence and distinct quality denominators |
| P2 | [Active fixtures](../../benchmarks/population.py) and [calibration checks](../../tests/test_benchmark.py) | 4 development and 12 evaluation tasks, 7 states each, 3 clean passes in v0.3.2. Six future families reserved. |
| P3 | [Replay](../../experiments/replay.py), [known results](../../tests/test_replay.py) and [browser checks](../../tests/test_routing_browser.py) | Two matched-count controls, five views, complete and disputed examples |

## Preparation before P4

Follow the [v0.3 execution plan](v0.3.md) before any live preflight. The [v0.3.1 checks](v0.3.md#v031-acceptance-record) address the identified false passes and attribution gaps. P2 acceptance covers the named calibration variants only. See the [v0.3.2 task selection](task-set.md#frozen-selection-for-v032) and [pilot order](experiments.md#order-and-execution). Preserve previous reports under their own locks. The [private intake](evidence.md) accepts trusted synthetic scripts only. The [offline exercise](rehearsal.md) reproduces the 36 scripted cells. The ordinary-process controls failed separation. Await supervisory review. P4 remains closed.

## Decisions this plan supports

| Question | Comparison | Decision the evidence can inform |
| --- | --- | --- |
| Q1 Which initial choices suit local and multi-step diagnosis? | E1 and E2, `balanced` vs `efficiency` and three fixed routes | Keep, simplify or investigate a specific row of the [objective matrix](../../../skills/codex-subagent-routing/references/profiles.md#personal-effort-choices) |
| Q2 Does task assignment add value at the same route counts? | E2, two matched-count permutations | Decide whether task classification is worth maintaining |
| Q3 Does more reasoning help on the same model? | E1, Astra medium vs high within each task | Identify gains, losses and overhead from increasing effort |
| Q4 Does parent work erase worker savings? | E0 and E1, review and repair costs through closure | Find which failures justify an earlier change of route |
| Q5 Can a better check substitute for higher effort? | E3, two efforts and two verification conditions | Choose a targeted check, more reasoning or both |
| Q6 When does delegation pay off? | E4, parent alone vs delegated routes | Identify situations worth investigating in everyday use |
| Do the findings transfer? | E5 and separate holdout confirmation | Distinguish a usable recommendation from a benchmark-only result |

## Milestones and dependencies

One developer can own the work. Keep the roles of task author, run operator and reviewer explicit. Record when one person fills multiple roles. Independent hidden checks must remain outside the execution context throughout each run.

| Stage | Needs | Work estimate | Exit artifact |
| --- | --- | ---: | --- |
| [P0](#p0-protocol) | Existing guidance | 1–2 days | Agreed evaluation protocol and experiment manifest specification |
| [P1](#p1-outcomes-and-attribution) | P0 | 3–5 days | **v0.1** audited synthetic outcomes and cost ledger |
| [P2](#p2-benchmark-qualification) | P0, P1 for grading integration | 5–8 days | 4 development cases, 12 qualified evaluation tasks and 6 reserved holdout slots |
| [P3](#p3-offline-comparison-and-demo) | P1, P2 | 3–4 days | **v0.2** offline replay and reproducible portfolio demo |
| [v0.3](v0.3.md) | P3 | 8–14 days | Grader, ledger, task, intake and isolation gates |
| [P4](#p4-core-trial) | v0.3 and authorized E1 | 2–4 days | 36 planned initial executions and E2 analysis |
| [P5](#p5-verification-and-delegation) | Comparable P4 data and authorized E3/E4 | 3–5 days | 12 enhanced-check runs and 6 parent-only runs if controls are reusable |
| [P6](#p6-confirmation-and-handoff) | P4, relevant P5 evidence and separate approvals as applicable | 2–3 days | **v1.0** decision report, confirmation record and demo walkthrough |

The original estimate of 19–31 development days plus 8–14 days for v0.3 excludes approval, model wait time, collecting 20–30 ordinary tasks and any reruns. P3 is independently useful if no model budget is available. Track offline readiness, core evidence, extended evidence, field observations and confirmation separately. Never mark a pending experiment complete to close a milestone.

### How to close a stage

For each work item record its ID, owner, input revision, output reference, check result, reviewer and any limitation. Mark a stage **passed**, **blocked** or **pending**. Keep incomplete runs and record the smallest recovery step. A new evidence run gets a new ID. Keep personal details and run-specific checklists local. Checked items record offline acceptance only. Live gates remain separate.

Use the [report layout](../reports.md) for retained evidence. Put task outcomes and analyses under `eval/reports/usage/YYYY-MM/RUN_ID/`, repository verification under `eval/reports/maintenance/YYYY-MM/RUN_ID/` and disposable work under `eval/reports/scratch/`. Store reusable synthetic fixtures separately from generated evidence. Do not modify frozen runs.

For a usage run, start with `analysis.md` for the question and decision log, `baseline/` for the frozen manifest, `usage-details.json` for the collector export, `outcomes/TASK_ID.json` for each observed deliverable and `checks/` for grading and reconciliation evidence. Index each execution to its outcome and checks. A reviewer should be able to follow one decision in either direction without opening a conversation.

## P0 Protocol

**Work**

- [x] **P0.1** Map each question above to a population, comparison, primary measure, failure definition and evidence source. Use [measurement rules](measurement.md) and the existing [evaluation workflow](../../../skills/codex-subagent-routing/references/evaluation.md).
- [x] **P0.2** Specify the experiment manifest, IDs, review sequence, timing boundaries and permitted inputs. Document how an unchanged contract, a repair and a new deliverable differ.
- [x] **P0.3** Freeze task selection, class criteria, exclusions, randomized order, run limits, rescue rules and conditions for reusing controls before seeing outcomes. Version any change.
- [x] **P0.4** Define the hard acceptance checks, unacceptable regressions, budget basis and the decision owner. Declare any acceptable quality loss and minimum worthwhile resource benefit before a confirmatory comparison. Leave unsupported thresholds unset.

**Exit checks**

- [x] A reviewer can trace every Q1–Q6 comparison to its inputs, denominator and decision rule, including an inconclusive outcome.
- [x] Walk through one accepted task, one corrected task and one missing-price failure. The protocol gives each a unique identity, verdict and cost status. Any unknown live limits block live execution only.

## P1 Outcomes and attribution

**Work**

- [x] **P1.1** Specify and implement validation, attribution and metrics under `eval/outcomes/`. Reuse the [task outcome template](../../../skills/codex-subagent-routing/assets/task-outcome.example.json) with a separate experiment index. Preserve existing record meanings.
- [x] **P1.2** Consume frozen detailed usage exports and explicit task links. Keep the existing collector independent and read-only. Reject ambiguous charges and retain unresolved usage.
- [x] **P1.3** Add the [E0 synthetic cases](measurement.md#e0-acceptance-fixtures) under `eval/tests/`. Include a hand-calculated reconciliation and explicit negative tests.
- [x] **P1.4** Produce a per-execution ledger, coverage summary and cohort metrics. Separate estimated prices, measured usage and documented account charges.

**Exit checks**

- [x] All E0 cases return the expected verdicts, totals and gaps. Every included response is charged at most once. A missing or disputed charge suppresses full cost claims.
- [x] A second calculation reproduces the worked ledger. Invalid or synthetic records cannot enter observed denominators. Existing collector behavior and read-only tests still pass.

## P2 Benchmark qualification

**Work**

- [x] **P2.1** Build D01–D04 first. Use them to rehearse workspace preparation, evidence capture, patch replay and independent grading without models.
- [x] **P2.2** Follow the [task construction procedure](task-set.md#construction-procedure) for A01–A06 and B01–B06. Record the actual provenance and justify the class before trials.
- [x] **P2.3** Review every visible bundle for leaked fixes. Validate reference repairs, mutants, protected paths, grader sensitivity and clean resets. Keep the six holdout families separate.
- [x] **P2.4** Freeze the task manifest, hashes, environment requirements, E3/E4 subsets and replacement log. Resolve any missing dependencies before exposing tasks to workers.

**Exit checks**

- [x] Four development tasks and twelve evaluation tasks pass the offline parts of the [qualification checklist](task-set.md#qualification-checklist). Live worker containment is a separate preflight. Each diagnostic class contains six offline fixtures. T3 records classification disagreements and the remaining uncertainty. No development case enters the evaluation matrix.
- [x] A clean replay reproduces every recorded grade three times. Six holdout slots have reserved sources, split checks and a named custodian. No holdout answer or result enters development.

## P3 Offline comparison and demo

**Work**

- [x] **P3.1** Build a synthetic 12-by-3 result matrix with known wins, regressions, repairs and a separate incomplete variant. Specify one documented offline command to replay it in a clean checkout with documented dependencies.
- [x] **P3.2** Implement the [E2 comparisons](experiments.md#e2-static-policy-replay) under `eval/experiments/`. Keep the synthetic demo under `eval/examples/`. Exclude live data and generated reports from the distribution package.
- [x] **P3.3** Generate a machine-readable summary and standalone HTML with the [five report views](experiments.md#report-and-review). Provide a brief walkthrough from policy result to task to individual charge.
- [x] **P3.4** Verify the demo offline with no account, model calls, private home or remote assets. Test missing fields, unsafe labels, broken embedded data, keyboard access and narrow screens.

**Exit checks**

- [x] A reviewer reproduces the numerical summary from a fresh copy. Synthetic labels are visible on all views. Both 924-allocation controls pass the count, symmetry and known-result checks.
- [x] The incomplete example identifies its missing evidence and withholds unsupported comparisons. The HTML and machine-readable totals agree. No private identifiers or absolute machine paths appear in the demo.
- [x] Run the relevant [local checks](../../../CONTRIBUTING.md#local-checks) for implemented changes. Preserve both independent 80% coverage gates. Include the new modules in coverage review. Record skipped checks and verify browser behavior before claiming it works.

## P4 Core trial

**Work**

- [ ] **P4.1** Complete the [live preflight](experiments.md#live-preflight). Verify caller eligibility, actual host settings, authorized models and data, time and spend limits. Freeze the parent, worker role, checks and environment.
- [ ] **P4.2** Run E1 on two A and two B tasks across all three routes. Audit all 12 records before continuing. Retain pilot cells only if the protocol and inputs remain identical.
- [ ] **P4.3** Complete the remaining 24 initial assignments. Record outages, failed attempts, repairs, replacements and stopping decisions. Reconcile cost and elapsed time.
- [ ] **P4.4** Run E2 against the frozen matrix. Inspect every task where a higher effort lost a success, a parent rescued a failure or the reviewer missed a defect.

**Exit checks**

- [ ] Account for every planned cell, including blocked or failed ones. A full 12-by-3 comparison requires 36 comparable observations with valid identities and independent grades. Otherwise publish only a bounded local analysis with explicit missing cells.
- [ ] Reproduce both objectives from the task rows, all fixed baselines and applicable permutation results. Report quality, resource coverage and price completeness separately. No full savings claim survives missing attribution.

## P5 Verification and delegation

**Work**

- [ ] **P5.1** Run [E3](experiments.md#e3-verification) on six preselected tasks with a frozen stronger check. Record check authoring and execution costs, mutant detection and feedback use.
- [ ] **P5.2** Run [E4](experiments.md#e4-parent-only-comparison) on six preselected tasks from the same initial states. Give the parent no prior worker solutions.
- [ ] **P5.3** Review negative cases, including a misleading check, increased effort without benefit and a task whose handoff or parent repair dominates. If a pattern is absent, report that absence.

**Exit checks**

- [ ] Each complete E3 task has four comparable cells. Each complete E4 task has one independent parent-only result and two delegated comparisons. Document control reuse or the approved replacement runs.
- [ ] Report paired effects, check construction costs, end-to-end time and remaining gaps. Distinguish a verification benefit from evidence that a cheaper route can replace a more expensive one.

## P6 Confirmation and handoff

**Work**

- [ ] **P6.1** Prepare one decision record per proposed change. Freeze at most one primary candidate for the reserved comparison. Follow [confirmation rules](experiments.md#independent-confirmation). Retain the baseline when evidence is inconclusive.
- [ ] **P6.2** Conduct [E5](experiments.md#e5-everyday-use) only on authorized ordinary work. Record compliance, applicability, review burden and unknowns separately. Report pending field work as pending.
- [ ] **P6.3** Deliver the private decision report with evidence links, counterexamples, limits and rollback conditions. Keep policy edits, installation, publication and additional trials as separate decisions.
- [ ] **P6.4** Prepare a portfolio walkthrough using only synthetic examples. Document the reproducible command, one failed first delivery, one attribution conflict and one comparison where more effort loses. Explain the limits of each measurement.

**Exit checks**

- [ ] Each recommendation has a baseline, decision row, benefit hypothesis, adverse cases, confirmation status and rollback trigger. A no-change conclusion states what evidence would change the decision. Unrun confirmation cannot validate an improvement.
- [ ] A reviewer can reproduce the offline demo and trace its figures without access to private projects. Review [safe sharing](../../../SECURITY.md#safe-sharing-checklist). Keep any future root README edits aligned in English and Chinese.
- [ ] Close with separate results for structural checks, policy review, distribution consistency, host execution, task outcomes and field evidence. Explicitly identify anything outside the completed scope.

## Boundaries

The native host owns dispatch and worker lifecycle. The proposed evaluator consumes evidence offline. Scope excludes a dispatch runtime, workspace manager, automatic tracking during ordinary routing, trained router, online optimization and automatic policy updates. Existing installation and policy rules remain in force. This plan grants no permission to use private material, initiate paid calls, edit installed copies, commit, push or publish.

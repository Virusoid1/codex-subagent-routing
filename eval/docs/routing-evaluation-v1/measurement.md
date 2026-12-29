# Outcome and cost measurement

[Execution plan](README.md) · [Task set](task-set.md) · [Experiments](experiments.md)

P0 defines the contract. P1 implements it and verifies the synthetic examples below. Use the [existing workflow](../../../skills/codex-subagent-routing/references/evaluation.md) and [outcome template](../../../skills/codex-subagent-routing/assets/task-outcome.example.json) as the starting point. The [v0.3.1 index](offline.md#audit-an-evidence-pair) implements the offline subset. Preserve full experiment and host metadata separately for any future live work.

## Evidence and identity

| Record | Key and minimum evidence |
| --- | --- |
| Run manifest | Unique run ID, protocol version, question, split and task hashes, comparison arms, sequence and seed, frozen checks, timing and budget limits, exclusions, approvals, environment and reviewer |
| Benchmark problem | `benchmark_task_id`, family, source, class, contract hash, fixture and grader versions. This ID joins the same problem across routes. |
| Independent execution | `execution_id`, benchmark problem, route, verification condition, replicate, initial state, assignment time, closure time, status and evidence references |
| Outcome | A unique template `task_id` for the accepted unit of work within the execution. For the single-deliverable v1 benchmark use the execution ID as this ID. An unchanged-contract repair keeps the same record. A changed contract starts a related task outside the original comparison. |
| Assignment and attempt | `attempt_id`, role, skill and policy hashes, caller, requested and recorded model/effort, available backend evidence, route decision reference, worker thread and turns, start/end, snapshot, failures and disposition |
| Review and grade | First and final snapshot hashes, check IDs, verdicts, reviewer identity or judge protocol, evidence references, parent edits, reason for repair, replacements and observed limitations |
| Charge | Source/export fingerprint, thread, turn, response ID, usage components, execution and activity link, price reference, currency, assignment evidence and unresolved reason |

Keep observations, synthetic fixtures and retrospective estimates distinguishable. The template starts as `synthetic-template`. Only verified real records may use `observed`. Missing evidence remains unknown. Preserve corrections with provenance in a new related run.

### Write evidence at three moments

1. **Assignment.** Freeze the brief, acceptance and stop rule, role, eligibility, route rationale and expected failure modes. Record the task class before opening any solution. Capture the parent work that prepares the assignment.
2. **First substantive delivery.** Freeze the patch and delivery summary before any correction. Record the parent's verdict against the required checks. Reserve that exact patch for blind grading after closure. A status update is not a delivery.
3. **Closure.** Freeze the final patch and reviewer decision. Link every attempt, required parent correction, replacement, optional improvement and outcome. Independently grade both saved snapshots in fresh environments. Preserve disagreement between the parent and grader.

For ordinary use keep the existing parent verdict and source of acceptance. For controlled benchmarks designate the independent mandatory checks and scope checks as the scoring authority before execution. Track the parent's assessment separately. An unresolved mandatory check cannot pass. An initial worker replacement or required parent rewrite disqualifies first-pass credit. Save the raw first-patch grade even if later work changes the outcome. Optional polish after meeting the contract leaves first-pass credit intact.

## Attribution procedure

1. Use the [detailed JSON export](../../README.md#inspect-a-task-or-freeze-collection) for an authorized window, explicit timezone, cutoff and all relevant roles. The collector needs `--scope all`, `--format json` and `--details` for parent and child attribution. Confirm that any subtree filter includes every participating parent and replacement. Preserve filters, fingerprints, diagnostics and exit status. The default child-only JSON omits parent work.
2. Identify candidate responses by thread and turn, then verify response ID and task evidence. Record which assignment, attempt, review or correction justifies ownership. Timestamps can narrow candidates. They cannot establish task ownership on their own.
3. Reconcile duplicate exports before aggregation. Count a verified identical response once. Quarantine conflicting identities, mismatched owner or different token payloads. Check source coverage before claiming complete evidence. Explain any gap proved unrelated to this execution.
4. Partition relevant usage into unique charges. A worker reused for two tasks contributes only its linked responses to each. A response spanning tasks with no defensible split stays unresolved. Never add a parent subtotal to its included descendants. Reconcile across executions as well as within each one.
5. Keep unrelated parent work outside the cohort with an evidence reference. Retain unresolved charges in a separate bucket. For each token component verify that distinct usable source totals equal assigned plus unrelated plus unresolved amounts. Report any dropped, absent or unmeasurable events separately. Arithmetic balance alone cannot establish complete capture.
6. Apply a compatible price schedule per response only after ownership is established. Record whether a pricing basis covers all resources. Keep infrastructure, independent services and operator labor in separate columns with units. Record explicit exclusions and shared costs.

### Mutually exclusive primary activities

| Activity | Include |
| --- | --- |
| Assignment and handoff | Route selection, scoped brief, evidence extraction and transfer |
| Initial execution | Worker work before first delivery, including its own model-based checks. For E4 record parent solo execution here with actor `parent`. |
| Parent review | Routine inspection against the fixed requirements, including re-review |
| Worker rework | Required post-delivery repair by the worker or a replacement |
| Parent correction | Diagnosis, corrective instructions, direct edits and takeover required to fix a failed check |
| Other attributable work | Distinct validator calls, pre-delivery replacement overhead, attributable operational retries and separately labeled optional polish |

Each charge has one activity, actor, attempt where applicable and reason. Record operational failure, optional polish, verification and replacement as tags where they overlap an activity. Do not add tag totals to primary totals. If ownership is clear but a response mixes review and correction, retain it once as unsplit task work. Mark the rework breakdown partial even if the execution total is complete.

### Usage, price and time

- Retain total input, cached input, uncached input, output, reasoning and cache writes separately. Uncached input equals input minus cached input. Reasoning is a subset of output. Use recorded total tokens without adding the subsets again.
- Under the [collector's pricing convention](../../README.md#optional-price-estimates), an estimate is `(uncached input × input rate + cached input × cached rate + output × output rate) / 1,000,000`. Keep full precision through aggregation. Missing rates and unsupported cache writes leave affected estimates unknown. Distinguish a verified zero rate from a missing rate.
- Maintain separate series for measured tokens, verifiable allowance use, attributed billed charges and estimates at a common documented rate schedule. Record currency, date, plan, speed, unit and source. Never convert subscription fees into per-task prices by token share. Do not mix incompatible price bases in one comparison.
- Track attribution and pricing independently as `complete`, `partial` or `unknown`. Full monetary cost requires both complete and all relevant resources covered within the declared scope. Otherwise show the known non-overlapping subtotal, missing items and counts. A model-only estimate must be labeled with that scope.
- Start the end-to-end clock when the parent receives the task, before routing. Record handoff, first delivery, first review, last required correction, acceptance and closure. Also retain dispatch-to-delivery time. Use elapsed wall time, never summed parallel durations. Keep first-review acceptance distinct from independent scoring time. Report grader overhead separately if run after closure.
- Report actual blocked time only with evidence of an idle dependency. Separate active labor, model elapsed time, tool time, queue time and overlapping intervals. Record optional work after acceptance separately while retaining its linked spend.

## Metric definitions

Use one row per independent execution in a cohort. Replaying a policy selects one row per task. Keep initial route as the grouping key through all repairs. Report planned, started, delivered, decided, pending, cancelled, operationally interrupted, unknown and excluded counts with reasons. Show denominators beside every rate.

| Measure | Calculation and treatment |
| --- | --- |
| Final acceptance | Accepted divided by accepted plus rejected. Show resolved successes per planned assignment separately to expose missing work. |
| First-pass acceptance | Accepted on first substantive delivery without required parent rewrite or prior replacement divided by observed first-delivery decisions. No delivery stays outside this denominator. |
| Cost per accepted task | Sum all attributable completion costs in the declared cohort, including rejects, failures, repairs and replacements, divided by accepted tasks. Unknown for zero successes or incomplete full costs. |
| Parent rework | Sum parent correction charges and show the number of tasks requiring correction. Also show routine review and unresolved mixed activity separately. |
| Time to acceptance | Median and individual elapsed times for accepted executions. Report failed closure times, timeouts and pending work separately. |
| Operational failure | Planned executions with at least one observed operational failure divided by planned executions. Also report the started denominator and pre-start blocks. A recovered outage still counts. |
| Worker repair and parent takeover | Distinct executions requiring each action divided by executions with observed handling. Show a task counted in both groups only once per group. |
| Escaped defect | Parent-accepted first patches rejected by independent grading divided by parent-accepted first patches with both verdicts. Show false rejection in the reverse direction too. |
| Coverage and identity | Show linked and unresolved usage by component, priced responses, complete-cost tasks, missing first/final grades and requested vs recorded model/effort mismatches. |

Classify causes as required-check failure, operational issue, configuration mismatch, scope change or unresolved. Attribute reasoning or tool-use failure only when evidence supports the diagnosis. A service outage cannot establish a capability deficit. Pending and unknown outcomes never become zero-cost successes.

## E0 acceptance fixtures

These fixtures must be checked before processing live outcomes. Every expected result is synthetic.

| ID | Input | Required result |
| --- | --- | --- |
| F01 | Clean first delivery, then optional polish | First and final accepted. Polish is charged once and separately tagged. |
| F02 | Rejected delivery followed by same-worker repair | First rejected, final accepted, one task and two attempts |
| F03 | Parent fixes a failed check | First fails, parent correction charged, final grade retained |
| F04 | Failed worker replaced with a successful worker | Both attempts retained under the original route, no first-pass credit |
| F05 | One worker serves two tasks, plus a duplicated export | Each linked response charged once to its correct task |
| F06 | Timeout before delivery, later resolved or unresolved | Operational flag survives recovery. No invented first verdict. |
| F07 | Pending, cancelled or missing final grade | Separate counts, no success credit and no silent removal from planned counts |
| F08 | Missing rate, unsupported cache write and explicit zero-price control | Known subtotal retained, full cost unknown for the affected cohort, verified zero preserved |
| F09 | Unrelated parent work and one ambiguous shared response | Unrelated work excluded with evidence, shared amount unresolved, affected costs partial |
| F10 | Two tasks claim the same response or two owners report conflicting payloads | Flag conflict, prevent double-counting, withhold full cost |
| F11 | Parent accepts a patch that fails hidden checks | Preserve disagreement and count an escaped defect |
| F12 | Synthetic data mixed into real input, empty success set or overlapping parallel runs | Separate synthetic data, return unknown cost per success when undefined and use wall time |

### Worked reconciliation

Use fictional currency units on a single compatible basis. Each number represents a distinct charge. An independent calculation must match these totals.

| Execution | Assignment | Initial | Review | Worker repair | Parent correction | Total | First | Final |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| X | 2 | 10 | 3 | 0 | 0 | 15 | Pass | Pass |
| Y | 2 | 6 | 4 | 3 | 5 | 20 | Fail | Pass |
| Z | 2 | 8 | 2 | 3 | 0 | 15 | Fail | Fail |

Expected first-pass acceptance is 1/3 and final acceptance is 2/3. The cohort costs 50 units including Z. Cost per accepted task is 25 units. Parent correction costs 5 units and routine review costs 9. With 7 more units proved unrelated, the source total is 57 and the cohort still costs 50.

In a second fixture add a 4-unit charge that could belong to X, Y or unrelated work. Reconcile 61 source units as 50 assigned, 7 unrelated and 4 unresolved. Keep 50 as a known subtotal and withhold full per-task cost and cohort cost per success until the charge is resolved. If subsequent evidence establishes only cohort ownership, a separately labeled cohort total can be reconciled while X and Y remain individually incomplete.

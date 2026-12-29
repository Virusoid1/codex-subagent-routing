# Offline contract for v0.3.2

[Plan](README.md) · [Measurement](measurement.md) · [Experiment decisions](experiments.md) · [Protocol](../../benchmarks/protocol.json)

## Three-minute walkthrough

From the repository root use Python 3.10+ with the standard library. Keep the source tree intact. No installation, API key, client log, account, web server, Node.js or provider is required for these two commands.

```sh
python -B eval/routing_eval.py demo
python -B eval/routing_eval.py demo --incomplete
```

Each command prints a **new** directory under `eval/reports/usage/YYYY-MM/`. Open its `report.html` locally. `summary.json` contains the same data. `index.json` and `usage-details.json` are the synthetic inputs. The results follow a [scripted matrix](../../examples/synthetic.py) independently of the qualification grades. They test the evaluation method. The scripted results carry over for regression coverage, independent of the revised task families and execution order. Do not compare outcomes across versions by matching slot IDs. They provide no evidence that a particular model or policy performs better.

1. **Overview.** Select Balanced. Ten tasks pass immediately and twelve pass by closure. Total estimated work is 263 fictional units. Dividing by 12 gives 21.92 units per accepted task. Fixed H has eleven successes. Quality selects exactly the same cells as Fixed H.
2. **Quality & cost.** Balanced assigns six M and six H. Among all 924 allocations with those counts, 126 tie its final acceptance and 798 do worse. Even the ties span 246–299 units. Each task receives each route 462 times. The comparisons reuse twelve problems.
3. **Task matrix.** Select B02 on T, a Fixed T cell. The initial 11 units grow to 35 after assignment (2), review (4), a worker repair (6) and parent correction (12). Locate `B02-T-correction` in both input files and in the row's charges. The final pass preserves the failed first delivery.
4. **Cost ledger.** Check assigned, unrelated and unresolved responses against the export. In the incomplete demo two executions claim `A01-M-assignment`. It enters the unresolved bucket once. Inspect A01-M and A01-H. Their full costs and affected policy comparisons are withheld. Quality stays visible.
5. **Rule review.** M to H gains two successes and loses A02. Select A04-T to inspect a parent acceptance overturned by the grader. Keep the policy unchanged. A real decision needs comparable measured outcomes, reliable prices and a separate confirmation.

Keyboard users can tab to controls and press Enter to open a view or a task. All input IDs in the demo are invented. Keep private reports local. Use only freshly generated synthetic examples for a portfolio.

## Audit an evidence pair

For a rehearsal, replace both occurrences of `RUN` with the same directory printed by the first command.

```sh
python -B eval/routing_eval.py audit --usage RUN/usage-details.json --index RUN/index.json
```

The new directory contains private `audit.json`. Compare its `rows` and `summary` to the original. Inspect `reconciliation` before interpreting any total. A successful audit can report unresolved ownership. Invalid input or an existing output directory gives exit 2. Use `--output NEW_DIRECTORY` to select a fresh destination for any mode.

For an authorized local audit, start from a frozen [all-role detailed export](../../README.md#inspect-a-task-or-freeze-collection) with no model filter. Prepare an explicit index using the generated example for structure and the [task template](../../../skills/codex-subagent-routing/assets/task-outcome.example.json) for field meanings. A blank template alone cannot be audited.

| Scope | Required evidence |
| --- | --- |
| Index | Schema version 1, run ID, evidence kind, currency, pricing basis reference and `usage_digest`. Use [digest](../../outcomes/records.py) on the parsed export, SHA-256 of UTF-8 sorted-key compact JSON with ASCII escapes. Preserve original files. |
| Executions | Match `task_id` and `execution_id`. Include the problem, route, unchanged contract reference, evidence kind, started, operational failure and link completeness flags. Preserve each template attempt and outcome. |
| Attempts and verdicts | Identify attempts, worker thread and turns, settings and status. Supply first and final grades, judge and evidence references, parent verdict, replacement, rewrite and wall-clock milliseconds. Use null for unknown optional results. |
| Links | Give one thread, turn, response, evidence reference and activity per claim. Initial and repair claims need an attempt ID. Document each unrelated response separately. No attribution by timestamp. |

Use `synthetic-template` for exercises. Observed inputs require a matching index of `observed` records and collector fingerprints. Reviewers verify authenticity, completeness, price schedule, role and linked evidence outside the program. The digest detects changes to a paired export. It does not authenticate the author. The audit never reads referenced conversations, verifies served model identity, fetches rates or infers account charges. Replay and HTML generation are limited to synthetic data.

## Audit changes in v0.3.1

The collector export remains schema 1. An index now needs a separate `parent` record per execution to support complete costs. Older indexes without this evidence can be inspected as incomplete. Keep old reports intact. Generate a fresh demo pair to inspect the current shape.

| Evidence | Rule |
| --- | --- |
| Parent | Bind `execution_id` and root `thread_id` to the participant record. Capture `events` independently at assignment and review. Each event declares activity, turn ID and response ID. Check every charge against the frozen records. |
| Manual work | Use `parent.manual` with a nonempty evidence reference for an assignment, review or correction that generated no model usage. A simultaneous model charge for that activity needs reconciliation. Record operator time separately. |
| Worker | Child role, common root, named attempt, worker thread, turn and response must agree. Capture every attempt, including failures. The worker must differ from the root. A worker subtree cannot stand in for the root. The current parent contract covers one root per execution. |
| Verdict | Supply independent verdict references. A failed delivery needs an accepted repair, replacement, supported parent correction or a documented `outcome.regrade_evidence_ref` to justify success. A worker repair must identify the accepted attempt. A contradiction makes the verdict unknown. Unknown handling on delivery or a claimed replacement without a prior attempt prevents a complete cost. |
| Identity | The synthetic models in the [protocol](../../benchmarks/protocol.json) stand in for the intended pairs. Check the arm, request and charged context. Identity gaps, replacements and interruptions exclude contaminated comparisons. Observed fingerprints need unique thread IDs, byte counts, valid SHA-256 fields and coverage of the response threads. |

The [negative controls](../../tests/test_evidence.py) exercise missing parents, swapped reviews, interrupted assignments, false acceptance, unverified fingerprints and mislabeled routes. A claimed complete link set never overrides a detected gap. Capture parent events separately from the cost claims. Reconstructing the event list from the same claims cannot establish independent ownership. The reviewer remains responsible for source authenticity, manual evidence, capture boundaries and unlogged calls.

- `known` retains the priced portion of assigned usage. Unrelated and unresolved responses have separate buckets.
- `incurred_cost` requires attributable, fully priced captured work even if the result is undecided. `cost` additionally requires closure with a usable verdict. Full cost per success includes failures and is withheld if a total is incomplete or no task succeeds.
- `accepted_per_planned` includes blocked and interrupted work in its denominator. `capability_rate` uses `capability_accepted / capability_decided` on delivered, decided cases with known handling and without operational interruption, identity gaps or replacement. This is a descriptive subset. Retain the underlying task records and coverage counts.

## P0 freeze

The local reviewer runs scripted cases only. The policy maintainer owns decisions. Author and reviewer coincide in this offline exercise. No observed trial, personal data collection, provider call, spend, policy change or live promotion is in scope. Null live budgets, benefit thresholds and quality margins block promotion. Future live work must freeze a separate authorized manifest. Never treat this document as approval.

| Decision | Population and primary comparison | Failure or inconclusive result |
| --- | --- | --- |
| Q1 | 12 qualified A/B problems, balanced vs efficiency final acceptance and cost per success | Keep disagreements, withhold incomplete cost, no automatic winner |
| Q2 | Same tasks, count how many of 924 assignments beat, tie or lose to each matched policy on final passes | Missing cell or invalid identity blocks full replay |
| Q3 | Per task H vs M, report both gained and lost first and final passes by class | No effort claim from T vs M or a tie |
| Q4 | Every execution through closure, parent correction relative to total cost and number of rescues | Unsplit review and correction gives only a lower bound |
| Q5 | Reserved six verification cases, H and M by check condition | No live effect from mutant coverage. Require four comparable cells. |
| Q6 | Reserved six solo cases, parent alone vs both policies | No delegation benefit estimate without independent solo results |

Use the [frozen splits and qualification rules](task-set.md). Use the [frozen allocation](experiments.md#order-and-execution) with the protocol seed and all six T/M/H orders once per class. Keep development cases and holdouts outside the matrix. Freeze the realized order and artifact hashes before grading. Never replace a poor outcome. Invalidate affected controls after any change to a brief, grader, environment, settings or recovery. One assignment begins before handoff and closes on acceptance, rejection or budget stop. At most one same-worker repair and one takeover. No operational retries in this version. Preserve failures. A changed contract receives a related task ID and a separate comparison.

## Evidence handoff

Bind one detailed, all-role export to one experiment index by digest. Keep an execution's template task ID across attempts. Use independent first and final verdicts with frozen evidence references, record the parent's initial verdict separately, and capture elapsed milliseconds from receipt through acceptance or closure. No attempts before delivery is possible for blocked work. Use explicit thread, turn, response, activity and evidence references for every charge. The ledger measures model estimates only. Unpriced work has no full monetary total. Other expenses, account allowance and user waiting require separate evidence and never follow from token counts.

Review the [worked cases](measurement.md#worked-reconciliation) before admitting an input. X has one accepted delivery at 15 units. Y retains its rejected first delivery, correction and 20-unit total. Z contributes 15 despite rejection. Remove Z's price and the 2/3 final rate remains, while cost per success becomes unknown. First and final outcomes without evidence remain undecided. This walkthrough and the demo are synthetic.

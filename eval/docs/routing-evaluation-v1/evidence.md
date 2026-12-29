# Private evidence intake · v0.3.3

[Stage record](v0.3.md#033--evidence-intake-and-analysis) · [Trial design](experiments.md) · [Accounting rules](measurement.md) · [Public demo](offline.md)

**Synthetic rehearsal only.** The [CLI](../../evidence.py) has no collector or dispatch operation. It accepts invented participants and exact, trusted local scripts. No provider, model, private logs, host configuration or account data are needed. Do not feed it personal files. Real submissions and observed records stay outside this interface.

## Reproduce one intake

From the repository root in PowerShell, with the [local prerequisites](../../../CONTRIBUTING.md#local-checks) installed, run

```powershell
$inputPair = python -B eval/evidence.py make --scope pilot --case complete
python -B eval/evidence.py import --bundle $inputPair[0] --digest $inputPair[1]
```

Use `--scope full` for all 36 cells. Every `make` allocates a fresh dated ID and prints the input path and canonical SHA-256 pin on separate lines. Retain the pin independently before import. An optional `--run-id YYYY-MM-DD-label` uses lowercase ASCII letters, digits and hyphens. Use the same environment for both commands. A digest detects changes relative to a trusted pin. Anyone able to replace both can reseal a fabrication.

The input directory and the separate intake directory live under [local usage reports](../reports.md). The printed intake directory contains `bundle.json` and `report.json`. The importer reserves it exclusively by run ID. Reimporting even a renamed copy fails. No attempt overwrites an existing run. Preserve the source when a check fails. Inspect sanitized `rejection.json` receipts in the reserved directory or a fresh `-denied` directory for earlier failures. Fix the source, allocate a new ID and retain both attempts.

| Exit | Interpretation |
| --- | --- |
| 0 | The requested synthetic scope passed its checks. A complete pilot has no full analysis. |
| 3 | Partial audit retained. Inspect row exclusions, attribution and pricing before using a metric. |
| 2 | Rejected input, duplicate, failed check process or command error. A directory alone establishes no result. |

### Exercise the boundaries

| Case | Expected evidence |
| --- | --- |
| `complete` | Pilot has 12 cells. Full has 36, including failed submissions, repairs and takeovers. |
| `manual` | A 500 ms human review replaces one model review. Only that intervention has observed human time. |
| `disputed`, `disputed-rework` | Competing claims on assignment or on repair and takeover leave the disputed responses unresolved. Keep the independent grades. |
| `unpriced` | An absent model rate prevents affected totals and cost comparisons. |
| `unknown-identity` | One missing scripted identity blocks the full comparison. Record available estimates independently. |
| `disagreement`, `missing` | Keep the declared and recomputed verdicts or a missing final patch. Withhold unsupported credit. |
| `interrupted`, `before-response`, `before-review`, `during-repair` | Preserve the available prefix, including any first submission, cancellation and charges. |
| `stopped` | Six cells started. Retain all planned cells and the budget stop. |

## What to freeze and verify

The [fixture builder](../../examples/rehearsal.py) constructs the following JSON records. The [contract](../../experiments/contract.py) pins the v0.3.2 task lock, seed, basic checking condition, single replicate and order. The [intake](../../experiments/intake.py) reconstructs the expected manifest before any private checks. No alternative settings, rate basis or acceptance definitions are selectable by the file.

| Record | Required content and cross-check |
| --- | --- |
| Envelope | `schema = routing-evidence/0.3.3`, `record_kind = synthetic-rehearsal`, section `digests` over manifest, usage, index and captures. Hash sorted compact JSON using [digest](../../outcomes/records.py), including ASCII escapes. Duplicate JSON keys and non-finite values fail. |
| Manifest | Run, experiment, scope, zero provider access and spend, seed, limits, environment, reviewer, judge, price basis, required captures, sequence and per-cell roster. Each slot fixes participant IDs, requested pairs, fictional skill and role pins, window, file allowlist, baseline, grader and grading-tree hashes. Synthetic time starts at zero. |
| Usage and index | [Schema 1 all-role detail and index](offline.md#audit-an-evidence-pair), both `synthetic-template`. Each execution has an outcome, attempts, separate parent events, manual references and links. The index binds the usage digest. No unrelated source rows. |
| Captures | One entry per cell with scripted identities, activity receipts, manual work, resources, snapshots, receipt, review, acceptance and closure times, and a reason. Match thread, root, turn, attempt, response, timestamp, activity and evidence IDs. Manual exceptions need a reason, matching parent reference and time within the activity interval. |
| Snapshots | Stage, task, cell, condition, contract, baseline, allowed file map, content hashes, capture time, activity references, check IDs, variant and declaration. Outcome references pin both stages when present. An unchanged delivery cannot silently become a new patch. |

### Follow a decision

1. Find the selected cell in `analysis.policies`, then its `rows[].id`. Follow `capture_digest` to the keyed capture and the corresponding execution in the retained bundle. For example, B02-T contains a worker repair and a parent takeover in the complete rehearsal.
2. Follow `first_refs` and `final_refs` to the two snapshots. Compare `parent_first`, `recorded_final`, the per-check receipts in `grades` and the verified `first` and `final` fields. Parent acceptance and independent grading can disagree. Preserve cancellations, pending outcomes, interruptions and missing grades separately. Check `exclusions` for quality and `issues` for accounting.
3. Trace each `charges[].response_id` back to the all-role source and the activity capture. Reconcile assigned, unrelated and unresolved buckets against unique source responses. An ownership dispute does not erase a captured repair. A correction and a worker repair each incur their own charge.
4. Inspect `summary` and `by_route` for practical completion per planned cell, operational failures per start and capability on comparable deliveries. Read `first_decided`, `decided`, `graded` and `capability_decided` separately. A regraded disagreement counts as graded, with no credit for the disputed endpoint. No 36-cell comparison is issued when a required cell is missing or excluded.

Only [verified local script variants](../../experiments/submissions.py) can run. The importer validates every cell before regrading a single snapshot. It rebuilds each submission on a fresh local grading tree using the pinned source, with the same checks as qualification. Never expose these private captures to a parent or worker. They include answer variants and descriptive check IDs. The order rehearses review before judging. **Actual blindness and host containment are unverified.**

### Accounting and statistics

- `known` is the priced subtotal of assigned charges. `incurred_cost` requires full attribution and pricing. `cost` also requires supported closure. An affected total, cost per success, matched spending distribution or oracle remains null. Unaffected estimates can survive. Unknown costs never become zero. Cached input is included in input, and reasoning output in output.
- Rates are fictional model-usage units per million tokens. `backend_identity` is always null. Scripted settings exercise reconciliation only. Account allowance, actual billing, tools, full human time and blocked time remain separate null series. A documented manual intervention is a subtotal. No reported interval measures actual model latency. Offline regrading occurs outside the simulated clock.
- [Analysis](../../experiments/comparisons.py) reports five distinct policy selections and eight paired comparisons. Deltas are after minus before. Report exact paired tests, discordant tasks, A and B changes, H-versus-M class interaction, time to acceptance on joint successes, closure on all measured pairs, and model estimates through closure. Each mixed policy has 924 six/six allocations on the same twelve tasks. Time and cost distributions condition on matching the target success count. Raw distributions and coverage accompany the estimates.
- Omit each task in turn and inspect paired results on eleven remaining tasks. Ranking reversals change one binary endpoint at a time. Shared cells cancel. A recovery cannot gain first-pass credit. Strict reversal needs one more change than the absolute count margin, when enough mutable outcomes exist. A tie has no ordering to reverse. This is mathematical sensitivity of a single endpoint, without an alternative execution history or any modification to frozen grades.

Synthetic outcomes exercise the interface only. No policy, model quality or savings inference follows. Source authenticity, manual evidence, reliable capture boundaries, actual backend identity, rates, isolation, monitoring and separate live authorization remain open.

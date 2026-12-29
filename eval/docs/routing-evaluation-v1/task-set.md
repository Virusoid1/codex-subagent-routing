# Benchmark task set

[Execution plan](README.md) · [Measurement](measurement.md) · [Experiments](experiments.md)

**P2 target — 22 slots.** Four development tasks calibrate the harness, twelve evaluation tasks measure initial choices and six independent holdouts check a later candidate. The [v0.3.2 manifest](../../benchmarks/manifest.json) freezes 16 offline fixtures and six future family reservations. Live isolation and independent custody remain pending.

## Reproduce the offline calibration

From the source root use Python 3.10+ and Node.js 24+ on the local path. Qualification runs only the repository's reviewed variants. No account, private index, network access or extra package is required.

```sh
python -B eval/routing_eval.py qualify
python -B eval/routing_eval.py bundle A01
python -B eval/routing_eval.py bundle A01 --enhanced
```

The first command writes `qualification.json` to a fresh maintenance directory. The other two create separate scratch directories. In each, read `task.md` and run `python -I -B check.py`. The starting defect must fail. Only the enhanced directory contains the extra public case. The source archive stores [development cases](../../benchmarks/development.py) and the [active evaluation registry](../../benchmarks/population.py) separately. Original fixture IDs have changed meaning. Always use the protocol version and manifest digest alongside the ID. Each visible directory contains just the brief, required modules, public inputs and checker. Hidden inputs reach the local grader through standard input. The [private instruments](../../benchmarks/instruments.py) run on grading copies of B01 and B05 only. The lock covers the instrumented tree. A trusted variant shares an interpreter with its grader. Never admit untrusted code to this harness.

[Qualification](../../benchmarks/suite.py) checks inputs against the manifest before running 16 × 7 × 3 fresh temporary trees. It rejects out-of-scope file changes, checks stability across repeats, and requires both the reference and the alternative repair to pass all checks. Initial states must fail public and hidden checks. Each wrong repair must fail a hidden check. The six enhanced suites must detect at least one more wrong repair. Each invocation has a 45-second limit. The qualification report records task durations, versions, locale, timezone, manifest digest and failing check IDs. The timestamps in collector fixtures use UTC and a fixed origin. All installation and WAL mutations use disposable synthetic inputs.

Digests use the [canonical JSON function](../../outcomes/records.py) over file dictionaries or normalized text, including the brief and checker. The manifest pins order, splits, snapshots and check sets. If a contributing source changes, review edits and task semantics first. Regenerate from `benchmarks.suite.manifest()` under a new reviewed revision and repeat qualification. Never discard a frozen evidence directory. Do not run untrusted submissions with this harness. Isolated Python imports and temporary directories do not provide OS access control.

## Grader changes in v0.3.1

Historical identifiers below refer to the prior set. For current tasks use the [frozen selection](#frozen-selection-for-v032).

The v0.2 result covered four variants per task. Keep it separate from the new qualification. The [challenge definitions](../../benchmarks/challenges.py) add one correct alternative and two new wrong repairs per task, including D01–D04. Each of the two new defects must fail a named supplemental check. Negative controls cover normal behavior and boundaries. All seven snapshots must differ. Qualification rejects a hidden input repeated in a visible or enhanced check even if the output fields or expected answer change.

| Review finding | Required witness |
| --- | --- |
| A01 drops responses in an unfinished day | Check response count, tokens, model and inclusion at the exact cutoff |
| A03 loses failed status | Check failed state, installation mode, useful reason and exact truncation boundary |
| A05 drops priced work when another model is unpriced | Require a positive subtotal with separate input, cache and output prices, correct count and unknown full total |
| B02 merges conflicting efforts on one model | Expect unknown attribution within a turn, preserve ordered changes between turns |
| B06 exposes a private stable-input case | Keep the public zero-change case, grade stability on a populated database and check private copy identity |

The additional cases were authored during the same maintenance pass. They establish detection of these particular defects. Independent reviewer validation, semantic similarity checks across bundles and live isolation are still pending under the [v0.3 plan](v0.3.md).

## Source review for v0.2

The following source inventory and class notes describe historical inputs only.

All source files come from this checkout or newly authored fixtures. The twelve evaluation cases include eight historical reconstructions, four seeded defects and no external projects. A separate check replaced only each target file with its archived parent and fixed versions, using current supporting modules. Each parent failed the reproducer and a hidden case. Each fixed file passed. The earlier B05 installer required its two-argument call. This verifies selected behavior, with no claim of a full historical environment. The scored fixtures reconstruct each defect on the common source revision in the manifest. No replacements were needed.

| Tasks | Archived parent → fix | Decisive observation or dependency |
| --- | --- | --- |
| A01, B01 | `589549b` → `53e5f61` | A01 compares the cutoff with the boundary. B01 follows a missing birth through metadata ownership and event order. |
| A02 | `9b5e642` → `30c1306` | CLI stderr and output existence distinguish an uncontrolled parse failure from clean rejection. |
| A03, B05 | `b57ae8e` → `a4b257b` | A03 compares recorded causes. B05 observes the receipt boundary, final tree check and failure cleanup in order. |
| A04, A06, B04 | `a4b257b` → `607533f` | A04 inspects the chart error state. A06 checks the foreign-event gap. B04 establishes ownership before comparing payloads and aggregation. |
| A05, B02, B03, B06 | Controlled changes to the frozen checkout | A05 checks a partial subtotal. B02 links turns before reconciling contexts. B03 establishes birth before inheritance. B06 observes a WAL change before counting retries and cleanup. |

These classifications reflect author review. A03 and B04 in particular may be easier than the intended diagnostic class. The operator and reviewer were the same for offline calibration. Treat the family reservations as unexposed topic choices only. Recheck class, source eligibility, independent review and worker containment before scoring any live run.

## Split and classification

| Split | Selection rule | Allowed use |
| --- | --- | --- |
| D01–D04 | Small, synthetic, fully inspectable | Debug graders, ledger and reports. Exclude from outcomes. |
| A01–A06 | One inexpensive observation can identify which component owns the symptom. A local fix is possible. | E1 and E2, plus predetermined subsets for E3/E4 |
| B01–B06 | At least two dependent observations are needed. Each can be checked cheaply and a bad intermediate decision can be corrected locally. | Same as A |
| HA01–HA03 and HB01–HB03 | New defect families, three per class | Confirmation only, after the candidate is locked |

Classify from the visible brief and starting state. Have a reviewer write the competing explanations and the decisive probe for A, or the observation chain for B. Record which later action depends on each earlier observation. Keep these notes away from workers. Record confidence, likely error, verification cost and timing, potential rework owners, actual dependencies and context needs. Record observed errors and waiting separately after execution.

Reject or reclassify exact mappings, known-contract implementation with an obvious edit, fixed-rule enumeration and decisions that can only be checked together at high cost. The [route matrix](../../../skills/codex-subagent-routing/references/profiles.md#personal-effort-choices) gives those cases other rows. Do not use file count, the reference patch length or observed worker performance to assign a class.

Prefer historical failures, then controlled defects in real code and independent engineering tasks. The initial planning mix of 50%, 30% and 20% is flexible. Report the achieved mix. Record a defect-family ID for each task. Keep siblings, renamed variants and near-duplicate patches in the same split. Shared repository code limits generalization even after deduplication.

## Development cases

| ID | Synthetic setup | Expected rehearsal |
| --- | --- | --- |
| D01 | A unit conversion bug with a passing reference and two plausible wrong formulas | Clean reset, first-pass success and rejection of both mutants |
| D02 | A batch parser that drops a valid record next to malformed input | Freeze a rejected first patch and an accepted same-worker repair. Preserve both grades. |
| D03 | A mock adapter that changes an output field and breaks a consumer | Parent correction rescues the final result. A second task reuses the worker without charging the first task twice. |
| D04 | A mock job interrupted before delivery, then replaced with incomplete usage evidence | Record the interruption, replacement, final verdict and unknown full price. Detect a crossed response link. |

Use scripted evidence and deterministic patches for D. These are offline fixtures. No provider or real account is needed.

## Frozen selection for v0.3.2

[Active registry](../../benchmarks/population.py) · [Locked inputs](../../benchmarks/manifest.json) · [Protocol](../../benchmarks/protocol.json) · [Isolation and grading regressions](../../tests/test_population.py)

This is a diagnostic sample for local engineering decisions. Four tasks exercise code from this repository. Eight use independently authored small applications. No private engineering material was cleared for import. A02, A03, B01 and B02 fill those four planned slots with newly written fixtures. None of the eight is evidence of personal workload frequency or a third-party repository. All fixtures use the [project license](../../../LICENSE). The worker must see only the exported task, never this answer-bearing document or its parent checkout.

Each row has a distinct editable file. The checkout revision is `be5db18c5e502201549bbe5113da87303646a3ba`. The uncommitted fixture revision is identified by the canonical manifest digest and individual source, variant, probe and check hashes. Use the manifest's `allowed` and `input_files` for exact file scope. Each edited target is Python except the Node chart. SQLite supports A01, A05 and B06. The Python harness, interpreter and standard library are shared. Separate task bundles do not imply separate host installations or independent project samples.

| ID | Environment and editable file | Origin | Earliest useful observation and local recovery | Confidence and alternative |
| --- | --- | --- | --- | --- |
| A01 | Reporting CLI, `usage_data.py` | Reconstructed window defect | Inspect candidate diagnostics at the pre-window cutoff. This separates selection from coverage rendering and strict exit handling. Repair window accounting. | Medium. B if downstream handling also needs diagnosis. |
| A02 | Search index, `snippets.py` | [Authored](../../benchmarks/local_text.py) | Compare a match after a case expansion to the original span. Distinguish search from coordinate conversion. Repair snippet boundaries. | Medium. B if both endpoints require separate investigation. |
| A03 | Terminal, `status_row.py` | [Authored](../../benchmarks/local_text.py) | Compare consumed columns and remaining width after a wide segment. Distinguish measurement, styling and budget updates. Repair the budget. | High. Easy A with a helpful width API. |
| A04 | Node chart, `usage-chart.js` | Seeded | Inspect a repeated bucket on the second row. Separate key choice, accumulation and drawing. Repair aggregation. | High. Easy A. Only response arithmetic is scored. |
| A05 | SQLite support dashboard, `support_board.py` | [Authored](../../benchmarks/local_data.py) | Inspect joined rows for one qualifying ticket. Separate multiplicity from queue filtering. Repair the query. | High. Exclude if reduced to a prescribed SQL expression. |
| A06 | Site builder, `site_build.py` | [Authored](../../benchmarks/local_data.py) | Compare the two request identities before rendering. Separate serialization collisions from escaping or rendering. Repair cache identity. | High. Exclude if the key format is specified. |
| B01 | Sensor export, `telemetry.py` | [Authored](../../benchmarks/trace_data.py) | Establish what survives decoding in `sensor_frames.py`, then trace a pending sample across a remap. Separate accumulated counts from delayed interpretation. Repair batching. | High. A if a single probe captures both states. |
| B02 | Feed reader, `timeline.py` | [Authored](../../benchmarks/trace_data.py) | Establish how `bulletin_pages.py` advances on read, then reconcile emitted and pending heads at each request boundary. Repair checkpoints. | Medium. A for the simple single-stream symptom. |
| B03 | Theme server, `page_server.py` | [Authored](../../benchmarks/trace_tools.py) | Establish mount and layer precedence in `site_map.py`, then distinguish fallback, explicit removal and application boundaries at the first miss. Repair dispatch. | High. A for the public example alone. |
| B04 | Test runner, `suite_runner.py` | [Authored](../../benchmarks/trace_tools.py) | Establish discovery order and disabled filtering in `collection_index.py`, then verify slot identity in `case_engine.py`. Repair selection at handoff. | Medium-high. A if discovery and execution indices can be assumed equivalent. |
| B05 | Installer, `install.py` | Seeded | Observe a file-list change during receipt readback, then follow ownership through exceptional cleanup. Repair finalization only on the disposable tree. | High. A for detection alone. Unbounded concurrent writes are outside the task. |
| B06 | SQLite capture, `index_snapshot.py` | Seeded | Identify which fingerprint changes after a commit, then check repeated instability against the attempt budget and private-copy lifetime. Repair bounded capture. | High. A for one isolated change. |

### Adjudication and limitations

Fresh reviewers received numbered basic bundles without labels, reference implementations, hidden checks or the author's classifications. They were separate assistant contexts, with instructions restricting reads. No independent human review or OS-enforced blind environment is claimed. The operator had seen the solutions. Keep the coded ratings and input hashes in the local maintenance record. Decide using the whole acceptance contract, never model pass rates.

- Retire the old price-depth A02 and failure-record A03. The former already returns a controlled error and overweights wording. The latter supplies a formatter next to an empty field. Prior A05 is a plausible local diagnosis but shares the collector. Prior B04 is a local unreachable comparison with an explanatory comment. Other old collector tasks duplicate dependencies. Historical counterexamples still run separately.
- The first A06 had a near-explicit key recipe. Replace it with a collision between nonidentical requests. The former A03 style fix and A04 error UI were disputed as fixed rules. Replace both defects and retain the old chart message checks only as regression evidence. A04 remains a chart environment. The [replacement log](../../benchmarks/manifest.json) records nine family changes.
- B05 and B06 previously admitted single-observation explanations. Require evidence of recovery after a failed readback and repeated capture changes respectively. B02 received both A and B ratings. A position alone cannot establish whether an unconsumed item belongs to the next request. The multi-stream, withdrawn-entry and empty-window cases require both observations. Retain B with uncertainty. Treat A03–A05 as relatively easy local cases.
- B01–B04 have separate application dependencies. Private perturbations of all five named helpers break a required check. Shared harness files and dependency counts alone do not determine class. A01 uses a closed synthetic database with a local read-only adapter. It cannot expose B06's snapshot implementation. Recheck source integrity and worker access under R1.
- The chart exercise uses Node arithmetic. Terminal width follows the provided helper. Feed inputs are sorted within each stream. Captures depend on SQLite WAL support. Fault injection and batch instrumentation assume the retained interfaces. Public examples can give strong hints. Small authored Python cases dominate, so report source mix, disputed cases and sensitivity before generalizing.

## Construction procedure

1. **Identify the defect.** Record source permission, origin type, family, full source revision, affected behavior and reproducer. For H, show the issue on the pre-fix snapshot and resolution with only the relevant change. For S, retain the clean source and exact injected change. For an independent task, retain its authored contract.
2. **Isolate the input.** Export the minimum runnable tree with synthetic data. Remove Git history, later fixes, revealing test names, answer-bearing comments, local settings, credentials, source reports and references to the author checkout. Retain realistic neighboring code and unrelated passing checks.
3. **Write the brief.** State the symptom, constraints, expected observable behavior, allowed edits, useful commands, required checks and stop condition. Avoid naming the responsible function, correct patch, class, preferred route or model. Store the brief hash.
4. **Build three check sets.** Supply baseline regression and reproduction checks. Freeze one extra diagnostic check for the E3 subset. Keep an independent grader with unseen inputs and interactions. All arms share the same contract and hidden grade. Extra feedback may clarify a failure without adding a requirement.
5. **Build the answer set.** Prepare a reference repair and at least two plausible, distinct, non-equivalent wrong repairs. Document why each fails the contract. Include one wrong repair that passes the basic checks on each E3 task. Measure which mutants each visible suite rejects and check that the enhanced suite catches at least one additional mutant.
6. **Freeze the environment.** Record OS, tool and dependency versions, locale, timezone, allowed tools, resource limits, seed, network policy, input digest and reset procedure. Use controlled event order and synthetic concurrency hooks instead of sleep-based timing. Use only temporary installation targets and synthetic indexes.
7. **Separate access.** Give each execution a fresh copy of just its permitted bundle. Store reference, mutants, hidden checks, grading logs, evaluation documents and other attempts outside worker access. Keep the live parent reviewer blind to hidden answers and results during recovery. Enforce the boundary with the host or a separate grading environment. Stop if it cannot be verified.
8. **Regrade from clean copies.** Apply the submitted changes to a fresh base. Check the edit allowlist and protected inputs before running grading tools in isolation. Record snapshot hash, required check IDs, verdicts, duration and failure details. Compare behavior, allowing alternative correct repairs.

### Planned task materials

| Audience | Materials |
| --- | --- |
| Operator | Task and family IDs, source evidence, class rationale, versions, allowed files, environment, reset instructions, budgets and hashes |
| Worker | `task.md`, `initial/`, `public-tests/` and only the assigned verification condition |
| E3 enhanced arm | Frozen `enhanced-tests/` with visible feedback and recorded build cost |
| Independent grader | `acceptance.json`, hidden tests, reference repair, mutants, expected verdicts and replay instructions |

Plan reusable material under `eval/benchmarks/`. A path name such as `private-tests/` is insufficient isolation. Never place hidden material inside an execution bundle. If a public example later exposes a solution, retire that family from unseen confirmation.

## A01 worked specification

Start from `589549b`, the parent of `53e5f61`. Isolate the window behavior from the separate metadata change in that commit. Confirm the failure before accepting this historical extraction.

**Visible request.** A report generated with `--scan-all` and `--strict` can claim full coverage when its cutoff precedes the requested window. Reproduce and fix the cause while preserving valid windows and the CLI contract.

| Case | Required behavior |
| --- | --- |
| Candidate exists, cutoff before start | Coverage is partial, the gap includes `no_candidates_in_window` and strict mode returns 3 |
| Otherwise complete input, cutoff exactly at start | A valid zero-response result can have complete coverage |
| No candidates in the window | Preserve the missing-candidate gap |
| Normal window with events | Preserve totals, model grouping and unrelated diagnostics |
| Invalid edit or grader tampering | Reject the submission independently of output values |

Provide a basic early-cutoff reproducer and a normal case. The enhanced arm also receives an equality case. Grade with separate timestamps, a no-candidate fixture and interactions with other gaps. Reject at least the inclusive-boundary mutant, the missing-empty-candidate mutant and a CLI-only exit-code override. A passing equality check alone cannot establish the full contract.

## Holdout reservation

Before tuning, reserve HA01–HA03 for three independent local diagnoses and HB01–HB03 for three independent multi-step diagnoses. Candidate sources include a synthetic parser, a local serialization adapter, a display conversion, event reconciliation, a state transition and a dependency resolver. Check for semantic overlap with D, A and B before selecting sources. Replace overlapping families before exposure.

Retain restricted manifests with source and family hashes, custodian, access history and qualification evidence. The candidate designer can see split size and class counts only. If independent custody is impractical, use later unseen tasks and disclose who authored, reviewed and saw each one. Label any exposed set as exploratory. Do not claim a blinded holdout without separation.

## Qualification checklist

Checked items apply to the v0.3.2 trusted calibration fixtures only. Complete all outstanding checks in a separate approved environment before the first live assignment.

- [x] The initial state fails a target check for the intended reason. The reference passes every required check.
- [x] The grader rejects at least two realistic mutants and identifies the failing requirement. A protected-file change is rejected.
- [x] Base, reference and mutant verdicts repeat on three clean resets. Record environment errors separately from repair failures.
- [x] E3 tasks have a measured change in mutant detection with identical independent grading. This measures coverage of the defined mutants only.
- [ ] The operator has tested that workers cannot reach answers, previous output, live user data or unrelated files through the supplied environment.
- [x] Scope, source permission, class, family separation, reviewer, checks, revision, hashes and exclusions are recorded. The reviewer can reproduce the task from the manifest.

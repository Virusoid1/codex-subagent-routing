# Local report layout

[Evaluator guide](../README.md) | [Evaluation workflow](../../skills/codex-subagent-routing/references/evaluation.md)

Keep source code and reusable tests in `eval/`. Keep generated evidence in the Git-ignored `eval/reports/` tree. The CLI remains `python eval/subagent_usage.py`; no extra report manager or installation is needed.

## Where files belong

```text
eval/
  subagent_usage.py          CLI entry point
  index_snapshot.py         Read-only index capture
  usage_data.py             Collection and aggregation
  usage_html.py             Offline HTML renderer
  assets/                   Chart source and templates
  tests/                    Synthetic regression fixtures and tests
  docs/reports.md            This guide
  reports/                  Local only; never publish this tree
    usage/YYYY-MM/RUN_ID/    Traffic, routing analysis and task outcomes
    maintenance/YYYY-MM/RUN_ID/
                            Policy reviews, doc audits and install checks
    scratch/                Disposable experiments and test copies
```

| Category | Keep here | Not evidence of |
| --- | --- | --- |
| `usage/` | Collected usage, coverage, analysis, related policy baselines and observed task outcomes | Acceptance or savings without the corresponding task and cost evidence |
| `maintenance/` | Structural checks, policy walkthroughs, public-readiness audits and before/after snapshots | Live routing quality or fresh-session loading |
| `scratch/` | Temporary renders, synthetic installation homes and intermediate files | A retained result until the necessary evidence is moved into a run |

Create categories and subdirectories only when needed. Do not add `.gitkeep` files, change Git ignore rules, or store real reports in `tests/` or the skill package. Existing source modules stay together so CLI imports, test imports and asset paths remain stable.

## Name a run

- `YYYY-MM` is the run's creation month, not necessarily the month of all events analyzed.
- `RUN_ID` is unique in that month. Use `DD-topic-NN`, such as `17-weekly-routing-01`, or a timestamp plus a short topic. Use filesystem-safe names without colons, spaces or private project names.
- Use a new ID for a new collection or revised analysis. Do not reuse `today.json`, `latest/` or another mutable name as a frozen baseline.
- Existing runs may retain their original names when moved into this layout. A cleanup manifest maps old paths to new paths; the move does not reclassify their historical evidence.

## Contents of a usage run

Keep only files needed for that run. These names are conventions, not mandatory placeholders:

| Path | Purpose |
| --- | --- |
| `analysis.md` | Question, window/timezone/cutoff, filters, provenance, coverage, observations and limitations |
| `usage.json` **or** `usage-details.json` | Canonical collected evidence; use details only when attribution or fingerprints are needed |
| `usage.html`, `usage.csv` | Optional views or exports |
| `outcomes/TASK_ID.json` | Observed acceptance and cost records, when available |
| `baseline/` | Frozen policy/configuration or comparison evidence required by the analysis |
| `checks/` | Relevant verification evidence, if separate from the analysis |

For a multi-window comparison, use explicit names such as `current.json` and `previous-same-cutoff.json`, with both windows documented. Keep related usage, analysis and policy-change baselines together. Repository housekeeping unrelated to that comparison goes in `maintenance/`.

### Generate and compare

1. Choose a new run directory. Record the question, host/profile revisions, evidence window, timezone, scope and filters in `analysis.md` when producing an analysis.
2. Pass its filename to `--output`, for example `eval/reports/usage/2026-10/17-weekly-routing-01/usage.json`. The collector creates missing parents and refuses to overwrite existing files. This is a directory convention, not a new CLI flag or an enforced naming validator.
3. Use the same explicit scope, window and `--as-of` cutoff for exports intended to be compared. HTML otherwise defaults to all roles, while table, JSON and CSV default to child roles. Separate invocations still read separate input snapshots; a matching cutoff alone does not make them byte-equivalent or atomic. Preserve inputs and fingerprints for repeatable audits.
4. Read coverage diagnostics and record the command and exit status. Coverage is `partial` whenever a record was dropped or could not be attributed; the JSON report names those gaps in `coverage.gaps`, and a cutoff that leaves nothing to scan is reported as `no_candidates_in_window`. Under `--strict`, exit `3` can leave a report with coverage gaps; its presence is not a PASS. Do not overwrite it while retrying.
5. Keep source reports frozen. Put later evidence or corrections in a new related run and refer back to the original. Do not edit old outcomes to match a new policy.

The collector only writes the requested export. It does not create `analysis.md`, outcomes, manifests or directories for other categories, and it never changes routing policy.

## Clean up without losing evidence

| Artifact | Retention rule |
| --- | --- |
| Python/test caches and disposable synthetic copies | Remove once no active process needs them and their verification result is retained |
| Redundant exports | Remove only when reproducible from retained evidence and no review depends on that exact artifact |
| Unique usage reports, analyses, outcome records and policy baselines | Preserve unless the user explicitly requests their removal after the loss is clear |
| Original Codex indexes, logs and session files | Outside report cleanup; never delete or relocate them as part of this process |

Before migrating or deleting existing runs, inventory files and SHA-256 hashes, confirm the resolved paths stay under the intended local root, reject symbolic links/junctions, and check for active writers. Keep a local maintenance manifest recording old path, new path or deletion reason, size and hash. After moving, verify each retained file against its original hash. Do not rewrite frozen reports just to update embedded paths; use the migration map to resolve old references.

There is no age-based automatic deletion. Do not deduplicate baselines merely because their bytes match: copies in separate runs may establish separate historical states. Temporary reports belong in `scratch/`, but that name alone is not permission for another task to delete them.

All three categories remain local and Git-ignored. Detailed metadata and even aggregate usage can be sensitive. Publish synthetic examples only; see [security guidance](../../SECURITY.md).

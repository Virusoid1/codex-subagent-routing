# Local subagent usage evaluation

`subagent_usage.py` is a standalone, read-only analyzer of local Codex records. It separates child agents (including nested agents) from main threads, attributes recorded responses to model/effort pairs, and summarizes usage. It makes no network or model calls and does not change routing policy, settings, or sessions.

This directory is the authoring source for evaluation tooling. A **full** skill installation copies only the six runtime files and assets listed in [the install manifest](../scripts/install-manifest.json) into `scripts/evaluation/` under the installed skill. A **minimal** installation excludes them. Tests, development dependencies, caches and local reports are never installed.

Commands below run from the source checkout. For a full installation, replace `eval/subagent_usage.py` with `<installed-skill>/scripts/evaluation/subagent_usage.py`, and write reports to a new local directory outside the installed skill. Run it with `python -B` so the installed skill directory keeps only its installed files and no bytecode caches. The installed [evaluation guide](../skills/codex-subagent-routing/references/evaluation.md#run-the-installed-collector) includes a standalone example. Neither installation mode runs the collector automatically.

## Routing Evaluation

Track the [v0.3 execution plan](docs/routing-evaluation-v1/v0.3.md) for grader, attribution and pilot readiness checks. See the [v0.3.2 population](docs/routing-evaluation-v1/task-set.md#frozen-selection-for-v032) and [frozen pilot](docs/routing-evaluation-v1/experiments.md#order-and-execution) before interpreting any task ID. The [v0.3.3 private rehearsal](docs/routing-evaluation-v1/evidence.md) imports invented evidence, regrades trusted scripts and checks attribution and sensitivity. The [v0.3.4 exercise](docs/routing-evaluation-v1/rehearsal.md) adds interruption recovery, budget stops and containment controls. OS isolation is unverified. P4 remains closed.

Run the offline portfolio demo from this checkout with Python 3.10+.

```sh
python -B eval/routing_eval.py demo
```

Open `report.html` in the directory printed by the command. The five views compare scripted outcomes on 12 tasks, including repairs, rejected work and parent corrections. Use `demo --incomplete` to see an attribution conflict. Both examples use fictional units and run without an account, Codex home, Node.js or network access. These source-only tools leave the installed collector and routing policy unchanged.

See the [three-minute walkthrough and audit guide](docs/routing-evaluation-v1/offline.md), [task catalog](docs/routing-evaluation-v1/task-set.md) and [stage checklist](docs/routing-evaluation-v1/README.md).

**Benchmark exposure.** The source checkout includes reference repairs and grading inputs. A check described as hidden is withheld from the exported task bundle. Anyone with the full checkout can inspect it. Record prior exposure before interpreting results and keep the checkout outside the execution environment for any blind evaluation.

## Contents

- [Quick start](#quick-start)
- [Filter and export](#filter-and-export)
- [Report layout and cleanup](docs/reports.md)
- [Routing Evaluation v1 execution plan](docs/routing-evaluation-v1/README.md) (P0–P3 offline, P4–P6 pending)
- [Privacy and sharing](#privacy-and-sharing)
- [Interpret results](#interpret-results)
- [Collection and coverage](#collection-and-coverage)
- [Price estimates](#optional-price-estimates)
- [Development checks](#development-checks)

## Quick start

Requires **Python 3.10+**. Runtime dependencies are all in the standard library. Run commands from the repository root:

```sh
# Today in Shanghai time; UTC is the default when --timezone is omitted.
python eval/subagent_usage.py --timezone +08:00
```

### Input and time zone

The input directory defaults to `CODEX_HOME`, then `~/.codex`. Use `--codex-home PATH` for another local installation or a preserved dataset. The script chooses the highest numeric `state_<version>.sqlite`; an unsupported schema produces an explicit error rather than falling back silently to an older index.

Use a trusted index: its rollout paths can be absolute or point outside the selected home, as preserved datasets may reference logs elsewhere. The selected home is not a file-read containment boundary. Detailed reports can include byte counts and hashes of those indexed files; see [Security and privacy](../SECURITY.md#boundaries).

`--timezone` accepts `UTC`, a fixed offset such as `+08:00`, or an IANA name when timezone data is available. On Windows, fixed offsets work without installing `tzdata`. Use an IANA zone with installed timezone data when daylight-saving transitions matter.

## Filter and export

### Select dates, roles and models

```sh
# A specific day, excluding main threads.
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00

# A range: start inclusive, end exclusive.
python eval/subagent_usage.py --start 2026-09-27 --end 2026-09-30 --timezone +08:00

# Compare all thread roles, or filter one or more models.
python eval/subagent_usage.py --timezone +08:00 --scope all
python eval/subagent_usage.py --timezone +08:00 --scope root
python eval/subagent_usage.py --timezone +08:00 --model gpt-6-luna --model gpt-6.1-sol
```

### Save a summary or chart

Keep each collection in `eval/reports/usage/YYYY-MM/RUN_ID/`. The examples below use a dated run; choose a new ID for each collection. Missing parent directories are created automatically. See [report layout and cleanup](docs/reports.md) for naming, comparison and retention rules.

```sh
# Save summaries with both main and child usage. Existing files are never overwritten.
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --scope all --format json --output eval/reports/usage/2026-09/29-routing-01/usage.json
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --scope all --format csv --output eval/reports/usage/2026-09/29-routing-01/usage.csv

# Compare main agents and subagents in a portable, interactive offline chart.
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --scope all --format html --output eval/reports/usage/2026-09/29-routing-01/usage.html

# Initially use tokens excluding cached input, split by reasoning effort.
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --scope all --format html --metric tokens --show-effort --output eval/reports/usage/2026-09/29-routing-01/usage-effort.html
```

### Inspect a task or freeze collection

```sh
# Add response IDs, thread IDs, per-thread groups and input fingerprints.
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --scope all --format json --details --output eval/reports/usage/2026-09/29-routing-01/usage-details.json

# Restrict output to a known thread and its descendants.
python eval/subagent_usage.py --timezone +08:00 --root-thread THREAD_ID --format json --details

# Freeze the event cutoff when comparing two reports.
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --as-of 2026-09-29T20:10:04.455593+08:00

# Read every indexed log if the index's updated_at hints may be stale.
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --scan-all --strict
```

JSON contains totals, agent-role groups, model/effort groups, daily groups, diagnostics and coverage metadata. Role summaries count each active thread once even when it changes model. `--details` adds response and thread records; it requires JSON. CSV contains model/effort groups, and writes coverage diagnostics to stderr. Potential spreadsheet formula prefixes in CSV string fields are escaped.

Table, JSON and CSV default to `--scope child`, including all descendant depths. **HTML defaults to `--scope all`** so both main and child usage are available. The table format is the default output and, like JSON and CSV, lists child roles only. An explicit scope always takes precedence. `--scope root` selects positively identified main threads. `--scope all` also exposes threads whose role cannot be resolved. `--root-thread` selects a subtree; the scope filter still applies. IDs for filtering are available through a detailed JSON report.

### Interactive HTML comparison

Open the generated `.html` file in a modern browser. It contains its own data, JavaScript and styles, works offline, and needs no web server or charting package. It is a fixed report snapshot; rerun the command with a new output filename to refresh it.

- Two adjacent stacked bars show **main agents** and **subagents** on the same zero-based axis. Heights represent actual totals, not independently normalized percentages.
- The measure selector switches between recorded response count, tokens excluding cached input, and total tokens including cached input. The corresponding CLI defaults are `--metric responses`, `--metric tokens`, and `--metric total-tokens`.
- **Show reasoning effort** splits each model into model/effort segments. Turn it off to merge all efforts for the same model within each role. This is a display setting, not a change to model inference configuration.
- A model keeps its color across both bars; effort levels use shades of that color. Hover, focus with the keyboard, or tap a segment for the exact count and its share of its own bar. The breakdown table includes all segments, including ones too small to label inside the bars.
- The chart also shows each role's share of the combined classified usage, the subagent/main total ratio, and distinct active-thread counts. These percentages use different denominators, stated alongside them.
- An explicitly excluded role says **Not included**, rather than being presented as measured zero. Unclassified usage is reported outside the bars. Coverage gaps remain visible.
- **Save chart as SVG** exports the current plot. The HTML itself retains the interactive selectors and full breakdown table.

## Privacy and sharing

HTML embeds aggregate metadata only, even if the Python renderer receives a detailed report. It does not embed thread IDs, response IDs, prices, or source paths. Model labels are treated as text; embedded JSON is escaped so labels cannot inject executable markup.

Reports under `eval/reports/` are ignored by Git. Exports contain metadata, not prompts, messages, reasoning text, command output, credentials, or project paths. Detailed reports include correlation IDs, so keep them local unless sharing is intentional. The script refuses output inside Codex home or at an indexed log path, including a missing log, and uses exclusive file creation elsewhere.

Before sharing reports or opening issues, read [SECURITY.md](../SECURITY.md). Even aggregate usage can be sensitive; use synthetic reproductions in public discussions.

## Interpret results

### Metric definitions

| Metric | Definition |
| --- | --- |
| `responses` | Distinct `response_id` values with valid per-response usage in the window |
| `active_threads` | Distinct threads with a selected response; a reused worker is still one thread |
| `new_threads` | Threads created in the window, grouped by their first attributable context; threads without responses can still be new |
| `observed_route_changes` | Changes between unambiguous observed model/effort contexts; changes do not establish failures or promotions |
| `compaction_responses` | Responses explicitly linked by `compaction_response_id`; included in total responses and usage |
| `tokens_excluding_cached_input` | `total_tokens - cached_input_tokens`, matching dashboards that omit cached input |
| `estimated_cost` | A user-price estimate, or `null` when any selected response is unpriced; never a claim of actual billing |
| `known_estimated_cost` | Subtotal for priced responses, accompanied by `priced_responses`; not the full cost of a partially priced group |
| `coverage.gaps` | Names of the diagnostics that made the coverage status `partial` |

Input tokens already include cached input; output tokens already include reasoning tokens. Do not add those subsets to `total_tokens` again. The raw token components are retained in JSON and CSV. Active-thread counts across model/effort rows can overlap when a worker changes profile; the overall total counts each worker once. New-thread and response counts are different denominators.

The analyzer does not infer HTTP retry counts, successful dispatch counts, acceptance quality, first-pass success, parent rework, or cost savings from these metrics. A thread reused through several follow-ups is not several new dispatches. Call proportions are diagnostic observations, not routing quotas.

### Use reports to inform routing changes

The generic skill's [evaluation workflow](../skills/codex-subagent-routing/references/evaluation.md) combines these reports with explicit task acceptance, rework and completion-cost records. Its [synthetic worked example](../skills/codex-subagent-routing/references/evaluation.md#synthetic-worked-example) demonstrates task links, a repair, worker reuse and unknown cost. Copy the [outcome record template](../skills/codex-subagent-routing/assets/task-outcome.example.json) into the run's `outcomes/` directory and replace its synthetic marker and unknown fields only with observed evidence. Keep these records in the ignored [report tree](docs/reports.md). The [offline audit](docs/routing-evaluation-v1/offline.md#audit-an-evidence-pair) can reconcile a prepared index against a detailed export. The reviewer supplies outcomes and ownership evidence. No policy changes are automatic.

The collector currently reads Codex records only. Claude Code evidence can be reviewed using the same task-level methodology, but needs a separate source; this script does not ingest Claude logs. Use comparable tasks and preserve failed attempts and parent corrections when judging cost. Usage shares alone never justify promoting or demoting a model.

## Collection and coverage

### Read-only snapshot

The analyzer opens the source index and its WAL only as read-only files. It copies them into an isolated system temporary directory outside Codex home, then re-reads the sources to verify matching metadata and content hashes. SQLite opens only this verified copy, checks its integrity, and reads `threads` and `thread_spawn_edges` in a read-only transaction (`mode=ro`, `query_only=ON`). Committed data still in the WAL is included; SQLite cannot create or update source-side WAL or shared-memory files. Temporary copies contain index metadata and are removed when the operation exits.

If the index keeps changing, capture fails explicitly after three attempts. A present rollback journal also causes failure rather than an unsafe or incomplete read. Retry when the index is idle, or use a preserved database together with its WAL.

### Thread roles and context attribution

The source field and rollout `session_meta` can supply missing parent edges. Unknown ancestors, multiple parents and cycles remain visible instead of being labeled as main agents.

For each selected candidate log it captures a byte boundary, reads that prefix, and hashes it. It first collects context and response metadata, then joins `token_usage_record` to `turn_context` by **thread ID + turn ID**. This handles context records that arrive after usage records. The current model stored on the thread is never used to overwrite historical attribution. Contradictory contexts remain unknown; conflicting duplicate responses are excluded. Response records copied into another thread's inherited history are not counted there.

Contexts predating the thread's creation, or explicitly belonging to another thread, are excluded from model attribution, initial-model groups and route-change counts. Creation time comes from the index, with matching `session_meta.timestamp` no later than its event as a fallback; the same time determines `new_threads`. A zero index timestamp means an absent time, not the Unix epoch, so an unknown age never becomes an ancient thread. An unresolved creation time produces an `unknown_creation_time` gap because births may be missing. For a child or an unknown-role thread without a creation boundary, only an explicit matching context owner can establish attribution. Otherwise `unverified_context_ownership` makes coverage partial. `inherited_contexts` counts excluded history as informational evidence and does not alone make coverage partial.

Only three diagnostics are informational and never make coverage partial: `duplicate_responses` (a repeated copy of one record carries no new usage), `legacy_token_events` (cumulative notifications that are never summed into request counts) and `inherited_contexts` (parent history excluded from attribution by design). Every other non-zero diagnostic is a coverage gap. A usage record that was dropped is therefore a gap: `foreign_usage_records` — a record whose thread does not own it — marks the run partial, because that response was never counted.

`context_model` identifies the model in the local runtime context. A requested route, a runtime context and the backend actually served by a gateway are distinct evidence. This tool does not independently prove gateway model identity. Per-response usage records measure recorded responses; failures or retries without those records require provider or gateway evidence.

### Candidate selection and coverage

Default candidate selection uses the index's creation/update timestamps, then filters individual events by their actual timestamps. A zero index timestamp is read as unknown, so such a thread is scanned instead of being filed in 1970 and skipped. `--scan-all` avoids reliance on those time hints. Both modes cover **indexed local Codex logs only**: unindexed logs, other clients, direct API calls and remote-only sessions are outside coverage. Archived threads are included when their indexed logs are accessible.

Older `token_count` events are cumulative/notification records and are never summed into request counts. A legacy-only thread makes coverage partial. Missing or unreadable logs, incomplete trailing lines, malformed usage, missing response IDs, unknown contexts and unresolved ancestry are also reported. A response id claimed by two threads is reported separately as `reused_response_ids`, because that is a reused identifier rather than a repeated copy of one record; both records are then excluded. Diagnostics cover scanned candidates before output filters; a narrow model or subtree filter does not hide collection problems elsewhere in the scanned data.

`--as-of` is a cutoff on event time. When no indexed thread falls in the requested window, or the cutoff is earlier than the window start, the run is reported as the `no_candidates_in_window` gap: coverage becomes partial and `--strict` exits 3. With `--scan-all`, logs can still be scanned for diagnostics even when the cutoff precedes the window. The JSON report names the gaps behind a partial status in `coverage.gaps`.

`complete_for_indexed_candidates` means no detected gaps in the supported records scanned, not completeness against an account bill. Active files can change during collection: the per-file byte boundary and `--as-of` make the scope explicit, but they do not create an atomic snapshot of the whole machine. Use preserved inputs plus detailed fingerprints for repeatable audits.

### Exit codes

- `0`: report produced; inspect its coverage status when not using `--strict`.
- `2`: invalid arguments, unsupported or unstable index, inaccessible input, output failure, or an unexpected internal failure reported as an error rather than a traceback.
- `3`: report produced with detected coverage gaps and `--strict` enabled.

## Optional price estimates

Pass `--prices PATH` with your own model rates. All rates must use the same currency and represent amounts per million tokens. This illustrative model and rates are fictitious:

```json
{
  "example-model": {
    "input": 1.0,
    "cached_input": 0.1,
    "output": 2.0
  }
}
```

The formula is `(uncached_input * input_rate + cached_input * cached_rate + output * output_rate) / 1_000_000`. Unknown models stay unpriced. Responses with nonzero cache-write usage also remain unpriced because this version does not assume a cache-write billing rule. No pricing information is fetched automatically.

## Development checks

Tests use synthetic SQLite databases and rollout files. They do not require a real Codex home.

Follow the [offline checks in CONTRIBUTING.md](../CONTRIBUTING.md#local-checks) for the current test commands and coverage targets. Use Python 3.10+ and Node.js 24+. Node.js runs the chart tests and the A04 benchmark probe. Neither collection nor the synthetic strategy demo requires Node.js.

The suite covers parent/child separation, nested agents, cross-day boundaries, multi-day grouping, worker reuse, inherited/late/conflicting contexts, diagnostics before subtree filtering, deduplication, reused response identifiers, compaction, stale index hints, zero index timestamps, legacy formats, malformed and non-UTF-8 records, unreadable and truncated logs, unverified context ownership, privacy, prices, CSV/HTML escaping, the table format, per-format scope defaults, `--strict` exit codes and source/output protection. Closed and live WAL fixtures check that committed usage metadata is preserved and source file hashes and file sets remain unchanged. Capture tests cover concurrent commits, checkpoints, bounded failures and temporary-file cleanup. The Node tests use only built-in modules and check chart aggregation, shared scaling, effort grouping, token definitions, empty data and tiny segments.

Optional browser tests exercise the offline page, controls, actual SVG bar-height ratios, mobile layout, keyboard focus, SVG downloads, untrusted labels and an unreadable embedded payload. Without Playwright or Chromium these tests are skipped; they are not needed to run the evaluator. To enable them:

```sh
python -m pip install -r eval/requirements-browser.txt
python -m playwright install chromium
python -m pytest eval/tests/test_usage_browser.py eval/tests/test_routing_browser.py -q
```

The parser supports the metadata schema observed on 2026-09-29. Codex's internal log schema may evolve; update fixtures and parsing rules when new host evidence requires it. No paid model experiments are needed to run this evaluator.

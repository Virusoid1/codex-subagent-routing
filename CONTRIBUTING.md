# Contributing

## Contribution path

1. Confirm the boundaries in [Project scope](#project-scope) and [Documentation and distribution](#documentation-and-distribution).
2. Follow [Local checks](#local-checks) in order: create a virtual environment, run the offline Python and Node checks, then run the optional browser checks when needed.
3. Use [Before publishing](#before-publishing) to review files, data, validation and authorization.

## Project scope

This repository is the source for a reusable subagent-routing skill and its offline usage evaluator. Keep changes focused on routing guidance, evidence-based policy evaluation, and their documentation. Do not add a dispatch runtime, task orchestrator, workspace manager, or general development workflow.

The Codex personal model policy and direct-parent ceiling belong in `skills/codex-subagent-routing/profiles/codex-personal.toml`. They describe that personal profile; they are not capability guarantees for every host or a model pool for other providers. Other hosts need an explicit model pool, and routing must follow the current host and tool contract rather than infer equivalence from model aliases.

## Documentation and distribution

- **Language:** use English except for root `README.zh-CN.md`, the single Chinese companion. Keep it aligned with `README.md`.
- **Installation:** keep coding-agent instructions in `README_Agents.md`, linked from both READMEs and outside the runtime skill package.
- **Context budget:** keep the skill entrypoint compact without weakening routing constraints. Put conditional detail in linked references and load only what the task needs.
- **Install modes:** maintain the explicit allowlist in `scripts/install-manifest.json`. Minimal must be self-contained; full adds evaluation and customization resources without auto-activation. Never distribute reports, credentials, caches or test data. Keep user-owned policies and roles outside the installed package.

This repository is the editable source. Contributors do not need access to maintainers' private `agent-config` snapshots or installed copies; maintainers handle downstream distribution separately.

## Evaluation and data

Use the same proportionate acceptance checks when comparing routes. Usage shares are diagnostic only: they do not establish quality, savings, or an appropriate model quota. Claims of improved routing need comparable task outcomes, explicit acceptance results, rework, and complete attributable cost evidence; leave unavailable evidence unknown. Label preference changes without that evidence as unvalidated policy choices, not measured improvements.

The test suite uses synthetic databases, rollout records, and reports in temporary directories. Keep it offline and synthetic. Never add real Codex logs, prompts, session records, credentials, or generated `eval/reports/` output to a change. Do not add paid model calls or automatic model experiments to CI.

## Local checks

Use **Python 3.10+** and **Node.js 24+**. These checks do not need a Codex account or API key.

### 1. Prepare the environment

Prefer a virtual environment. From the repository root:

```sh
python -m venv .venv
```

| Shell | Activate |
| --- | --- |
| Bash | `source .venv/bin/activate` |
| PowerShell | `.\.venv\Scripts\Activate.ps1` |

If activation is unavailable, replace `python` below with `.venv/bin/python` or `.\.venv\Scripts\python.exe`. There is no need to change the system execution policy.

### 2. Run the offline checks

Install and run the offline Python, lint, type and Node checks:

```sh
python -m pip install -r eval/requirements-dev.txt
python -m pip install -r eval/requirements-tools.txt
python -m pytest tests -q --cov=scripts --cov-report=term-missing --cov-fail-under=80
python -m pytest eval/tests -q --ignore=eval/tests/test_usage_browser.py --cov=usage_data --cov=subagent_usage --cov=usage_html --cov=index_snapshot --cov-report=term-missing --cov-fail-under=80
python -m ruff check .
python -m pyright
node --test eval/tests/chart.test.cjs
```

The two coverage gates stay separate: each suite fails below its own 80% threshold. Running `pytest` without a path collects both suites through `testpaths`; the optional browser module is skipped when Playwright is not installed. The PyPI `pyright` package downloads its own Node runtime on first use; the chart tests still need Node.js 24+.

### 3. Run browser checks when relevant

The optional suite has four Chromium tests:

```sh
python -m pip install -r eval/requirements-browser.txt
python -m playwright install chromium
python -m pytest eval/tests/test_usage_browser.py -q
```

On Linux, Chromium may need system packages; use Playwright's `install --with-deps chromium` only where you are authorized to install them. [CI](.github/workflows/ci.yml) defines Windows and Linux Python jobs, a lint/type-check job, Node chart checks, and a separate Chromium job. Local results do not establish that these hosted jobs have passed.

## Before publishing

- [ ] Read [SECURITY.md](SECURITY.md). Review the candidate files and reachable Git history for secrets and private data; ignore rules alone are insufficient.
- [ ] Inspect `git diff --cached --name-only`. Keep reports, raw sessions, credentials and OpenSpec artifacts out of commits and release attachments. Do not force-add ignored files.
- [ ] Build source archives from a reviewed Git revision, not the working directory. Ignored files can contain local data even when Git status is clean.
- [ ] Run relevant checks and inspect hosted CI for the revision to publish. Report unrun checks and known limitations.
- [ ] Obtain explicit authorization for each intended action: commit, push, release or repository visibility change.

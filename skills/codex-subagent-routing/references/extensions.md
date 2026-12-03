# Optional extensions

Both installation modes use the same routing core. Minimal includes the profile schema and host contracts, so existing user policies and compatible native roles still work. Full adds the resources below; load only what the requested task needs.

Paths are relative to the installed skill directory. Check that the requested resource exists before reading it. If absent, explain that it needs a full installation or the trusted source checkout; do not invent its contents, fetch it automatically or change the installation.

| Requested work | Full-install resource |
| --- | --- |
| Guided policy and role customization | `references/configuration-guide.md` |
| Edit a user-owned policy | `references/customization.md`, `profiles/codex-custom.example.toml` |
| Create a native role draft | `assets/agents/codex/routing-contract-worker.toml` or `assets/agents/claude-code/routing-contract-worker.md` |
| Detailed Codex task-fit comparison | `references/codex-capabilities.md` |
| Dated benchmark evidence | `references/benchmark-evidence.md` |
| Evaluate routing and record outcomes | `references/evaluation.md`, `assets/task-outcome.example.json` |
| Collect local Codex usage | `scripts/evaluation/subagent_usage.py` (Python 3.10+); see evaluation guidance first |
| Assess another coding-agent host | `references/host-support.md` |

Installing resources does not run scripts, select a custom policy, register roles, edit host settings or authorize dispatch. Configuration guidance produces inactive drafts only; activation requires explicit authorization, which may already be included in the request. The source checkout keeps the collector in `eval/`; installation copies its allowlisted runtime files without reports, tests or private data.

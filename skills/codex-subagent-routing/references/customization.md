# Customize routing

Use a user-owned TOML policy to change the default objective, worker models, reasoning efforts and immediate-parent limits. Keep it outside the installed skill so an upgrade does not replace your choices. This is configuration read by the agent, not a model proxy or a native host setting.

Full installation includes this guide and the example. For an interactive, agent-guided proposal covering both policies and native roles, use [Guided configuration](configuration-guide.md). It produces inactive drafts only when requested; installation never starts it. Minimal installations can still read existing custom policies using the core [profile contract](profiles.md).

## Choose the level of customization

| Change | Where to make it |
| --- | --- |
| Use quality, balanced or efficiency for one task | State the objective in the skill invocation; no file edit is needed |
| Set a persistent default or change the allowed worker pool | Copy and edit a policy TOML, then select it explicitly |
| Express a task-specific preference within that pool | Add a short preference to the task or applicable project instructions |

Changing an objective never changes model availability, permissions, parent ceilings or acceptance requirements. This guide does not activate a custom policy for you.

## 1. Make your own policy

Copy [codex-custom.example.toml](../profiles/codex-custom.example.toml) to `routing-policy.toml` in your target project's root. In an installed package, the source is `profiles/codex-custom.example.toml` beside the other profiles. Choose another destination if it already exists; preserve local edits rather than overwriting them. A personal path outside the project is also valid if the agent can read it.

The example is deliberately different from the bundled default:

| Setting | Example value |
| --- | --- |
| Default objective | `balanced` |
| Worker pool | Luna/max and Sol/high or xhigh |
| Luna or Terra caller | Luna workers only |
| Sol or Astra caller | Luna or Sol workers |
| Terra or Astra worker | Excluded; both can still be callers |

This is a starting point, not a benchmark-backed recommendation. It does not alter `codex-personal.toml`, whose default remains `efficiency`. Do not edit the installed example as your active configuration.

## 2. Edit the fields you need

| Field | How to customize it |
| --- | --- |
| `id` | Give the policy a recognizable identifier; record a content hash when evaluating revisions |
| `host` | Match the actual host: `codex` or `claude-code` |
| `default_objective` | Choose `quality`, `balanced` or `efficiency` |
| `models[].id` | List exact worker model IDs supported by your host |
| `models[].efforts` | Restrict each worker to the efforts you want and the host supports |
| `callers[].id` | List exact immediate-caller IDs, which need not be available as workers |
| `callers[].workers` | List which worker IDs each caller may assign |

Keep `schema_version = 1`. A model listed in `models` is not automatically available to every caller. An unknown caller cannot dispatch under this policy. Every worker reference must have a matching model entry; arrays must be nonempty and contain no duplicates. See the [complete field contract](profiles.md#configure-another-model-pool).

Common edits:

- **Change the default:** set `default_objective = "quality"`. It changes selection priorities, not the worker pool, and does not force the highest-tier model.
- **Remove a worker model:** remove its `[[models]]` block and its references from every `workers` list. Keep a caller-only entry if that model may still assign work; the example does this for Terra and Astra.
- **Restrict efforts:** narrow a model's `efforts` list, then verify that the remaining values are supported by the live host. Do not infer support from a label or another provider's model.
- **Change who may assign whom:** edit the caller allowlists explicitly. A broader future policy needs the user's authorization and must still respect governing constraints; switching profiles cannot bypass a ceiling already applying to an assignment.

For Claude Code, use verified provider model IDs and supported efforts; changing `host` alone does not convert the Codex example. Do not infer Haiku/Sonnet/Opus mappings from Luna/Sol/Astra. Credentials, provider URLs, budgets and concurrency controls are not fields in this policy schema.

## 3. Select the policy

### For one task

State the file in the task, relative to a confirmed project root or as an absolute path:

```text
$codex-subagent-routing Use ./routing-policy.toml from this project's root to route this authorized review.
```

That invocation uses the file's `default_objective`. To override just the objective:

```text
$codex-subagent-routing quality Use ./routing-policy.toml from this project's root to route this authorized review.
```

In Claude Code, use `/codex-subagent-routing` with the same explicit request and a policy configured for that host. These are natural-language skill instructions, not new CLI options or an automatic filename search.

### For a project

If you already use the short routing rule in the project's root `AGENTS.md`, add:

```markdown
Use routing policy `./routing-policy.toml`, relative to this AGENTS.md.
```

For Claude Code, put the equivalent instruction in the applicable `CLAUDE.md` and name that file as the path base. If the rule lives in a subdirectory or a personal instruction file, adjust the relative path or use an absolute path; do not accidentally select a different project's policy.

Add this only to the instruction file you intend to change. It does not authorize worker dispatch. Do not automatically create a second skill installation or modify global settings. Creating a TOML file alone does not select it.

Selection order is explicit current-task policy, then applicable project policy, then the bundled Codex default only if neither selects one. This order cannot bypass higher-priority instructions, governing constraints or an existing assignment ceiling. Resolve ambiguous or conflicting selections at the same priority before routing; a broken selected file is not permission to fall back.

## 4. Add preferences without changing limits

For task-specific choices, use plain project instructions rather than inventing extra TOML keys. For example, with the example pool selected:

```markdown
Within the selected policy and objective, prefer Luna for bounded documentation
and test updates when results are readily checkable; consider Sol when coupled
invariants make review or correction materially harder. Treat this as a preference,
not a model quota or a requirement to try Luna first.
```

Preferences cannot add an excluded model or effort, override a parent limit, change permissions, or lower required acceptance checks. Profile-specific capability guidance is not a universal ranking for a different pool. Keep model IDs and hard limits in the policy rather than duplicating them across instruction files.

## 5. Check and use it

Ask the agent to review the configuration without launching workers:

```text
Read ./routing-policy.toml from this project's root and the routing skill.
Check the schema, unique IDs, efforts and caller-to-worker references. Report the
resolved policy path, content hash, default objective and allowed routes for my
current caller. Separate verified host support from unknowns. Do not spawn workers
or change settings.
```

The agent should apply the [profile validation rules](profiles.md#configure-another-model-pool), then check the relevant [host contract](host-contracts.md). TOML syntax alone does not establish valid references, available models, effective role settings or a valid caller. This package has no standalone policy validator or runtime enforcement service; disclose the checks actually performed.

If an explicitly selected policy is missing, unreadable, malformed or incompatible, report the problem and keep work with the caller. Do not silently replace it with the bundled default. Likewise, an excluded route is not made valid by a higher reasoning setting or by changing the main agent.

On the next authorized work package, reread or compare policy fingerprints and validate the actual worker model and effort, including role pins and inheritance. Configuration review, fresh-session loading and observed dispatch are separate evidence. Do not run paid trials or verification-only workers merely to validate this file.

## Updates and rollback

Keep a previous version before changing a policy used by ongoing work. Preserve prior run evidence, and apply the new policy to subsequent assignments; a file edit does not change an existing worker's model. Do not cancel running workers solely because a policy changed.

To return to the bundled Codex default, remove the custom-policy selection from the relevant task or instruction file and confirm that no other applicable rule selects it. Do not delete the custom file to simulate a reset: a broken explicit reference is an error, not a fallback request. Keep your copy for later use and verify the selected path on the next task.

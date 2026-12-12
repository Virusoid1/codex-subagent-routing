# Installation and Upgrade Guide

This guide covers user-authorized installation, manual upgrades, and separately requested policy or role drafts for Codex and Claude Code. The root [README](README.md) and [Chinese companion](README.zh-CN.md) explain the project to people; this guide describes the manifest-based installer and its boundaries.

[Operation boundaries](#operation-boundaries) | [Prepare](#prepare) | [Host compatibility](#check-host-compatibility) | [Install](#install) | [Verify](#verify-the-installation) | [Draft configuration](#prepare-inactive-policy-and-role-drafts) | [AGENTS.md integration](#optional-agentsmd-integration) | [Confirm loading](#confirm-runtime-loading) | [Upgrade](#upgrade-an-existing-copy) | [Completion report](#report-completion)

**Completion standard:** report preview, installation receipt verification, and runtime loading separately. A verified copy does not prove that a host loaded it, and loading does not authorize or prove worker dispatch.

## Operation boundaries

- **Preview:** `scripts/install.py` defaults to a no-write preview and defaults to `minimal` mode.
- **Apply:** `--apply` writes only when the exact destination does not exist. An existing directory, including an empty one, is refused.
- **Upgrade:** the installer has no overwrite or automatic-upgrade mode. An existing destination requires a separately authorized, staged manual upgrade.
- **`AGENTS.md` integration:** editing project or home instructions is a separate operation and requires explicit authorization. Do not infer it from an install or upgrade request.
- **Policy and role drafts:** guided setup is optional, agent-led, and separate from installation. Write only new, inactive drafts after the user asks for them.

Installation does not activate roles, select a custom policy, edit `AGENTS.md` or `CLAUDE.md`, change global settings or permissions, authorize worker dispatch, run trials, or make paid model calls. Keep each operation within the user's stated host, scope, and destination.

## Prepare

### Select a trusted source

Use a trusted checkout or a repository/archive explicitly supplied by the user.

- Record the source path or URL and the pinned tag or commit.
- For a local checkout, inspect `git status --short` and record `git rev-parse HEAD`.
- Review working-tree changes before including them.
- Do not pipe remote content into a shell or run an arbitrary remote installer.

No private maintainer repository or `agent-config` access is required.

The installer uses `scripts/install-manifest.json` as an explicit allowlist. It installs only listed files; do not replace this with a blind folder copy. The root READMEs and this guide are not part of the skill package. Evaluation tests, reports, private data, caches, and other unlisted files are never installed.

### Choose one host and scope

Use a confirmed custom path if the host already loads this skill there. Do not create a second copy with the same name.

| Host | Personal destination | Project destination |
| --- | --- | --- |
| Codex | `$HOME/.agents/skills/codex-subagent-routing/` | `.agents/skills/codex-subagent-routing/` under the target project |
| Claude Code | `$HOME/.claude/skills/codex-subagent-routing/` | `.claude/skills/codex-subagent-routing/` under the target project |

Use the same package for both hosts. Confirm the host's actual skill root and any custom path first; do not create a second copy when an existing custom installation is already loaded. The destination passed to the installer is the complete `codex-subagent-routing` folder, not its parent `skills` directory.

Source documentation: [Codex skills](https://learn.chatgpt.com/docs/build-skills), [Codex `AGENTS.md` configuration](https://learn.chatgpt.com/docs/agent-configuration/agents-md), and [Claude Code skills](https://code.claude.com/docs/en/skills).

### Select the routing profile

The bundled `profiles/codex-personal.toml` is the Codex default. Claude Code requires an explicitly configured provider model pool. Follow the [profile contract](skills/codex-subagent-routing/references/profiles.md) for selection and validation, and the [host contract](skills/codex-subagent-routing/references/host-contracts.md) for effective settings. If a compliant route cannot be verified, report it and keep work with the caller.

### Check host compatibility

| Evidence | Scope |
| --- | --- |
| Documented minimum | For Codex CLI with ChatGPT sign-in, [OpenAI lists](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) **0.177.1+** for GPT-6.3 Astra and **0.166.0+** for GPT-6.2 Astra or Sol (checked 2026-12-12). [Terra guidance](https://learn.chatgpt.com/docs/models) lists **0.159.0+** for GPT-6.1 Terra (checked 2026-10-27). Verify the actual host separately. |
| Locally observed | On one maintainer workstation (Windows, 2026-10-27), `codex.exe --version` returned `codex-cli 0.164.0-alpha.11.1`. Hosts differ: on a different Windows setup (2026-11-03) the npm-installed CLI reported `codex-cli 0.163.0`. These are point observations on particular machines, not host guarantees. Separately, a collaboration session recorded Luna/max and Terra/high assignments; that record does not establish which executable the session used. |
| Not established | The complete model/effort pool, standalone CLI at the minimum version, other desktop/IDE versions, and Claude Code end-to-end routing. Package and installer tests do not establish these. |

Check the actual host's model availability, tool schema and effective worker settings before dispatch. A qualifying version alone does not establish support for every routing control or account; see the [host contract](skills/codex-subagent-routing/references/host-contracts.md#codex).

### Stop conditions

Stop before writing when the source revision is not trusted, source changes are unreviewed, the active host path is uncertain, or a second copy could conflict with an existing custom installation. If a fresh-install destination already exists, stop and obtain upgrade authorization before replacing anything. During an authorized upgrade, preserve local edits and unknown files; if they cannot be retained safely, stop and report the conflict. For `AGENTS.md` integration, do not edit through conflicting overrides, duplicate rules, or unresolved instruction precedence. Do not resolve any conflict by deleting or overwriting user content.

> [!IMPORTANT]
> An existing target is an upgrade, not a fresh install. Follow [Upgrade an existing copy](#upgrade-an-existing-copy) and preserve local edits. Project installation does not authorize staging or committing files.

## Install

Use four steps: (1) confirm host, scope, destination and mode; (2) preview; (3) apply the matching fingerprint when the request authorizes that destination and mode; (4) inspect the receipt and failure marker. Existing destinations require the separate [upgrade procedure](#upgrade-an-existing-copy).

Run the installer from the trusted repository root with Python 3.10 or later. It reads `scripts/install-manifest.json` as an explicit file allowlist; do not substitute a recursive folder copy.

Use a trusted source and destination, including their parent directories, and prevent other processes or users from changing those paths throughout preview and apply. Path checks detect existing symlinks and reparse points but are not atomic with file operations: concurrent replacement can redirect a write and may escape detection. The fingerprint and receipt do not protect against such concurrent filesystem changes.

The `--destination` value is the complete target folder ending in `codex-subagent-routing`. The target's parent directory must exist, and the destination must be outside the source checkout. `--mode` accepts `minimal` or `full`; minimal is the default. Omitting `--apply` previews the resolved source and destination, mode, exact file list and a plan SHA-256 fingerprint without writing or creating directories. The fingerprint binds the source, destination, mode, manifest and selected file hashes. `--apply` requires the exact fingerprint from that preview via `--expect-plan`; if any plan input changes, rerun the preview and use its new fingerprint.

```sh
python scripts/install.py --destination "<complete-skill-folder>"
python scripts/install.py --destination "<complete-skill-folder>" --mode full
```

Review the preview. Apply only if the user's existing request clearly authorizes this exact resolved destination and mode; otherwise ask before applying. The existing authorization can cover apply without a repeat confirmation, but the current preview fingerprint is always required:

```sh
python scripts/install.py --destination "<complete-skill-folder>" --expect-plan "<preview-fingerprint>" --apply
python scripts/install.py --destination "<complete-skill-folder>" --mode full --expect-plan "<preview-fingerprint>" --apply
```

`--apply` creates only an absent destination. An existing directory, even an empty one, is refused. The installer has no force, overwrite or automatic-upgrade option.

If the parent directory is missing, a preview-only request must leave it untouched and report that the preview cannot run yet. As part of an installation already authorized for that exact destination and mode, the agent may create only the confirmed missing parent directory after checking the resolved path, all existing components for symlinks/reparse points, and that the path is outside the source checkout. Then rerun the preview and use its new fingerprint. Apply only if the existing authorization covers the resolved target and displayed mode; otherwise ask before `--apply`.

| Mode | Installed files | Requirements and use |
| --- | --- | --- |
| `minimal` | Six core files: `SKILL.md`, `LICENSE`, `profiles/codex-personal.toml`, `references/profiles.md`, `references/host-contracts.md`, and `references/extensions.md`. | Default. No Python is needed to use the routing skill at runtime. |
| `full` | All 16 skill-package files plus six allowlisted evaluator runtime files under `scripts/evaluation/`. | Includes customization, configuration and host-support guides, policy and native role templates, an outcome-record template, comparisons, and evaluation guidance. The standalone evaluator needs Python 3.10+ and reads Codex logs only. |

After a successful apply, the installer verifies the copied file set and hashes and writes `<destination>/installation.json`, containing the mode, manifest hash and per-file hashes. Record the resolved destination and plan fingerprint from the installer output; neither is in the receipt. Evaluation tests, reports, private data, caches and unlisted files are excluded. Templates remain inactive: installation does not select a policy or register roles in `.codex/agents/` or `.claude/agents/`.

If apply fails after creating the destination, partial files may remain with `installation-failure.json`. That failure marker invalidates any receipt in the target. Do not claim completion, use the directory, or automatically delete, overwrite or retry there. Inspect the failure record, report the partial state, and use a new absent destination after resolving the issue; ask before cleaning up the partial directory.

## Verify the installation

The installer performs post-copy file-set and SHA-256 verification after `--apply`; retain and inspect the resulting `installation.json` receipt, and confirm that `installation-failure.json` is absent. A failure marker invalidates any receipt. A preview is not an installation, and a matching receipt proves the copied files only. It does not prove that a host loaded the skill or that worker settings are supported at runtime.

## Optional AGENTS.md integration

Do this only when the user requests persistent routing guidance. Installing the skill alone must not modify agent rules.

1. Confirm the target: the project's `AGENTS.md`, or `AGENTS.md` under the user's actual Codex home for cross-project use. Respect `CODEX_HOME`; do not assume the default home. Inspect any applicable `AGENTS.override.md` and existing routing rules so an inactive or conflicting rule is not reported as integrated.
2. Add the name-based rule below, or use the path-based alternative when the host cannot discover the installed skill by name. Preserve unrelated instructions and do not add a duplicate. Resolve any relative link from the target instruction file's directory, not from this source checkout.
3. Keep the routing procedure in the skill package. A project-specific policy is user-owned data outside the installed skill; reference its path briefly in an existing `AGENTS.md` or `CLAUDE.md` rule rather than copying its model table or full instructions. Do not force a routing objective based on Ultra, or change main-agent settings or delegation permissions.
4. Confirm the link target exists when using a file reference. Start a new session and follow the loading checks below. Report rule integration, skill loading and actual dispatch as separate results.

### Name-based rule

Paste this self-contained rule into the authorized target `AGENTS.md`:

```markdown
## Subagent routing

Before authorized delegation, read and follow `codex-subagent-routing`, using
the user's objective or profile default. Keep the main agent unchanged,
including Ultra; if compliant routing cannot be verified, keep work with the caller.
```

Codex may discover the skill from this instruction when preparing a relevant task. This is prompt-guided loading, not a UI event hook that detects Ultra or grants dispatch permission.

### Path-based alternative

For example, when `AGENTS.md` is at a project's root and a **minimal or full skill copy is installed in that project**, use:

```markdown
Before authorized delegation, read and follow [codex-subagent-routing](.agents/skills/codex-subagent-routing/SKILL.md), using the user's objective or profile default.
Keep the main agent unchanged, including Ultra; if compliant routing cannot be verified, keep work with the caller.
```

For personal or custom installations, use the verified installed location instead; do not copy that project-relative link unchanged. In this authoring repository, `AGENTS.md` intentionally links to `skills/codex-subagent-routing/SKILL.md`, the editable source, rather than installing another copy.

## Prepare inactive policy and role drafts

This optional workflow is agent-guided, not an installer mode or standalone wizard. Minimal users can still use or customize user-owned policies and native roles outside the installed skill. Full mode adds the [configuration guide](skills/codex-subagent-routing/references/configuration-guide.md), [host-support guide](skills/codex-subagent-routing/references/host-support.md), and templates. Those resources do not activate anything.

To request guided setup, use a prompt like this when the full resources are available. From a source checkout, the guide path is `skills/codex-subagent-routing/references/configuration-guide.md`; from an installed skill, it is under that skill's `references/` directory:

```text
Read the full skill's references/configuration-guide.md and help me prepare a policy or role draft.
Ask about any missing host, model pool, default objective, task preferences, role
intent, and new draft destination. Preview the proposed content first; write only
after I explicitly request it. Do not overwrite, activate, or register anything.
```

The agent should distinguish the artifacts: a routing policy defines the default objective, allowed model/effort pairs and caller limits; task preferences describe choices within those limits; a native role file defines responsibility, boundaries, skills, output and checks. Role model pins can affect effective routing, so check them against the selected policy and host contract. Never use a role to grant permissions or infer a model pool.

Before drafting, establish the host and scope, exact configured model IDs and supported efforts, caller limits, requested objective and task preferences, role intent, and a new user-owned destination. Do not request credentials. Show proposed paths and contents, plus unresolved settings, before writing. Write only after the user asks for the drafts and only into a new inactive directory outside the installed skill and all host skill/agent discovery paths. Check resolved paths and symlinks; refuse an existing destination. If revising an existing policy or role, leave it untouched and create a new candidate with a meaningful comparison.

Drafts are not active. The agent does not write to `.codex/agents/`, `.claude/agents/`, skill discovery directories, `AGENTS.md`, `CLAUDE.md`, or host settings in this workflow. Copying an approved role to a native host directory or adding a policy-selection rule are separate actions that need their own explicit request. Creating a policy file does not select it; existing installation or full mode never auto-selects a policy or registers roles.

The configuration guide provides a review procedure, not a generator or validator CLI. Static file checks do not prove live host support, effective role settings, skill loading or actual dispatch. Other coding-agent hosts receive methodology only; do not invent a host adapter, schema or native role format.

## Confirm runtime loading

Skill loading, worker dispatch, and task acceptance are separate states. A visible skill entry and host read evidence can confirm loading; an instruction file being edited or a correct summary alone does not prove that the active session read it. Never dispatch a worker just to verify installation or loading. The rule guides routing only for separately authorized work that the host and selected policy can support.

1. Start a new session or restart the host if needed.
2. Check its visible skill inventory.
3. Make a read-only request to summarize the skill's objectives and model limits. Do not request worker dispatch.
4. If the host exposes read evidence, confirm it read the installed `SKILL.md`. A mention of the name alone is not proof of loading.

When verifying the optional `AGENTS.md` integration, also use a read-only prompt without the skill name, such as: "Without spawning workers, explain which routing guidance you would apply before authorized delegation, its default objective, and how you would keep workers within policy when the main agent uses Ultra." Confirm the applicable rule and skill were actually read; a correct summary alone is not proof of automatic dispatch. Do not start verification-only workers.

If the skill does not appear, recheck the selected host path and scope, then consult the host's current documentation.

## Upgrade an existing copy

The installer does not upgrade or replace an existing destination. Proceed only when the user separately authorized the upgrade; a request to install is not permission to overwrite an active copy.

1. Inspect the active relative file list and hashes. Identify user edits and unknown files, and make a recoverable backup before any replacement work.
2. Choose a new, absent staging destination outside the active host discovery path. Preview the desired mode there, then apply only when authorized for that exact staging destination and mode, passing the matching `--expect-plan` fingerprint. If the source, destination, mode, manifest or selected file hashes change, preview again and use the new fingerprint. Verify its `installation.json` receipt and confirm that no failure marker exists.
3. Compare the staged candidate with the active installation. Preserve custom and unknown files; prepare a new candidate for modified policies or roles rather than overwriting them. Do not blindly copy the staged tree over the active one.
4. If replacement or merging is separately authorized, make the change manually with a recovery path. The installer does not provide this operation. Recheck the final active file set and hashes, and report any preserved local files separately from the staged receipt.
5. Confirm host loading in a new session. Keep the backup until loading is verified.

Do not stage, commit or publish the upgrade without separate authorization.

## Report completion

Report each item that applies:

- Operation performed and its authorized host, scope, mode, and exact destination.
- Source path or URL, pinned revision when available, and whether reviewed local edits were included.
- Preview result and plan fingerprint; whether `--apply` ran with the matching `--expect-plan`; and the `installation.json` receipt's file-set and SHA-256 verification result, including whether a failure marker is absent.
- Selected routing profile, or unresolved host/profile constraint.
- Policy or role draft paths and hashes, if separately requested; state clearly that drafts were not activated.
- Optional `AGENTS.md` integration status and the exact target path, if separately authorized.
- Runtime loading as confirmed or unverified, with the evidence used.
- Dispatch status separately; installation or loading alone never authorizes or proves dispatch.
- Any conflicts or limitations that remain.

Do not dispatch workers, run trials, or make paid calls merely to complete this report.

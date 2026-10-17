# Host support

Full-package reference. This file is not required by the minimal skill install. Host coverage here describes packaged guidance and configuration examples; it does not add a dispatcher, adapter, or runtime integration.

## Shipped coverage

| Host | Included guidance and assets | Policy and evidence boundary |
| --- | --- | --- |
| Codex | Native subagent guidance and an optional model/effort-unpinned role example. The usage collector reads Codex usage sources only. | `codex-personal.toml` is the only bundled ready-to-use model pool and applies to Codex only when no explicit task or project policy is selected. A configured model does not prove account access or backend identity. |
| Claude Code | Native subagent guidance and an optional model/effort-unpinned Markdown role example. | No Claude model pool is bundled. Select an explicit `claude-code` policy with verified model/effort pairs and caller limits, then resolve host version, native role overrides, provider settings and the active tool schema before dispatch. |
| Other coding agents | General routing method only. No host adapter, native role package, profile, or usage collector is shipped. | Do not treat the guidance as an implemented or verified integration. The policy schema currently supports only `codex` and `claude-code`; do not add host identifiers from analogy. |

Native role examples are optional resources and may be absent from minimal installs. When present, their model and effort fields are intentionally unpinned so the selected policy and host contract can govern routing. Skill installation only copies templates; it does not place them in host role-discovery directories.

## Check a host before routing

For an existing supported host, use the current host contract and inspect the live invocation surface. For any proposed additional host, verify each capability before claiming support or adding profile configuration:

- **Skill access:** Confirm how the host discovers skills and whether the assigned worker can read the exact installed entry point and any referenced files. A copied file or skill name alone does not prove loading.
- **Delegation:** Confirm a native delegation mechanism, its supported task and context fields, and how replies, follow-ups, resumes, forks and nested work behave.
- **Exact settings:** Check whether the live tool can express both model and effort, the accepted field names and values, defaults, inheritance, alias resolution, substitutions, and native role pins. Resolve the effective pair after all precedence layers; do not infer one provider's tier names from another's.
- **Caller and ceilings:** Establish the immediate caller from trusted runtime evidence. Confirm that caller-specific worker limits can be checked for first-level, nested, reused and replacement assignments. If the parent ceiling cannot be determined, retain the task with the caller.
- **Native roles and overrides:** Check which role catalog is actually available, its precedence, its model/effort pins, and any provider, settings, environment or hook overrides that can change them. Role labels do not establish effective settings.
- **Identity evidence:** Keep requested settings, host-resolved or recorded settings, and observed backend identity separate. Record the source and host version for each. Do not treat an alias, role definition or worker self-report as backend evidence.
- **Permissions:** Determine the host's real permission and sandbox inheritance. Role instructions do not enforce isolation or grant authority.

If any required capability is absent or unknown, report that boundary and keep work with the current caller. Documentation compatibility is not a substitute for a verified profile, a live tool contract, or runtime evidence. Do not invent CLI flags, model aliases, host adapters or runtime behavior.

Sources checked 2026-10-17: [OpenAI subagent documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents), [Claude Code subagents](https://code.claude.com/docs/en/sub-agents), and [Claude Code model configuration](https://code.claude.com/docs/en/model-config).

## Extending coverage

Keep the routing method portable and isolate host-specific facts. A new integration should add a verified host contract, a native role example and an explicit policy schema entry, not a new orchestration runtime or a guessed provider tier mapping.

1. **Document the control surface.** Complete the capability checks above against the actual host/version. A readable Markdown skill is enough to share the method, but not enough to promise routed delegation. If effort truly does not apply, record that verified constraint; do not use `not-applicable` to hide unknown support.
2. **Add narrowly scoped resources.** Document discovery paths and native role fields, extend the accepted host identifiers deliberately, and provide an opt-in policy example using verified IDs. Keep permissions and provider credentials in the host, not the skill. The installer already accepts an explicit destination and need not guess a new host's paths.
3. **Test configuration before claiming execution.** Add offline fixtures for inheritance, role overrides, missing controls, invalid policies and immediate-parent ceilings. Validate the minimal and full package layouts. These checks prove structure and policy behavior only; report host loading and observed dispatch separately when evidence comes from an actual authorized task, not a verification-only spawn.
4. **Add observation independently.** A host-specific usage collector is optional and separate from routing compatibility. Require read-only access, main/child attribution, coverage reporting and task-outcome linkage before comparing results across hosts. Never feed another host's logs into the Codex collector or treat missing evidence as zero usage.

Until these steps are supported by evidence, label the integration as methodology-only or configuration-reviewed, not runtime-verified. Keep host differences visible instead of promising one universal role format, model pool or reasoning scale.

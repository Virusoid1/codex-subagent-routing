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

Use the applicable [host contract](host-contracts.md) and the live invocation surface with the [routing core](../SKILL.md). A copied skill or catalog is not proof of loading, permissions or backend identity. If a required capability is absent or unknown, keep work with the caller. Do not invent flags, aliases, adapters or runtime behavior.

## Extending coverage

Keep the routing method portable and isolate host-specific facts. A new integration should add a verified host contract, a native role example and an explicit policy schema entry, not a new orchestration runtime or a guessed provider tier mapping.

1. **Document the control surface.** Document skill discovery, native delegation and lifecycle, exact model/effort controls and precedence, caller ceilings, identity evidence and permission inheritance against the actual host/version. A readable Markdown skill is enough to share the method, but not enough to promise routed delegation. If effort truly does not apply, record that verified constraint; do not use `not-applicable` to hide unknown support.
2. **Add narrowly scoped resources.** Document discovery paths and native role fields, extend the accepted host identifiers deliberately, and provide an opt-in policy example using verified IDs. Keep permissions and provider credentials in the host, not the skill. The installer already accepts an explicit destination and need not guess a new host's paths.
3. **Test configuration before claiming execution.** Add offline fixtures for inheritance, role overrides, missing controls, invalid policies and immediate-parent ceilings. Validate the minimal and full package layouts. These checks prove structure and policy behavior only; report host loading and observed dispatch separately when evidence comes from an actual authorized task, not a verification-only spawn.
4. **Add observation independently.** A host-specific usage collector is optional and separate from routing compatibility. Require read-only access, main/child attribution, coverage reporting and task-outcome linkage before comparing results across hosts. Never feed another host's logs into the Codex collector or treat missing evidence as zero usage.

Until these steps are supported by evidence, label the integration as methodology-only or configuration-reviewed, not runtime-verified. Keep host differences visible instead of promising one universal role format, model pool or reasoning scale.

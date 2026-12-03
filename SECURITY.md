# Security and Privacy

## Private vulnerability reports

For public issues and pull requests, follow the [safe-sharing checklist](#safe-sharing-checklist). Keep vulnerability details in a private channel.

- **If the Security tab offers "Report a vulnerability":** use it to file a private, non-public report. Whether that option is enabled is a repository setting, so this document does not assert it.
- **If no private reporting channel is available:** open an issue asking for one, without exploit details or sensitive data. Wait for the maintainer to arrange the channel before sending details.

This document does not imply private reporting is enabled or promise a response deadline.

> [!WARNING]
> If a credential has been exposed, revoke or rotate it with its provider. Removing a working-tree file does not remove it from Git history, forks or earlier downloads.

## Safe-sharing checklist

Before publishing an issue or pull request:

- [ ] Use a minimal reproduction built from synthetic data.
- [ ] Keep credentials, real session logs, detailed usage exports and private project material out of public issues and pull requests.
- [ ] Review any report you intentionally share. Detailed JSON includes correlation IDs and fingerprints; aggregate output can still reveal usage patterns and model choices.
- [ ] Keep routine reports in ignored `eval/reports/`; keep secrets and raw sessions outside the repository. Ignore rules do not remove data already tracked in Git history.

## Boundaries

- The installer requires trusted source and destination paths and ancestors that are not concurrently modified during preview or apply. Its path checks are not atomic with file operations; concurrent replacement can redirect a write and may escape detection. A plan fingerprint or receipt is not a defense against this race.
- The skill is guidance, not a sandbox or enforcement service. The host's permissions and approval controls remain authoritative. Model names, roles, skills and task artifacts do not grant authorization.
- The optional evaluator reads local Codex index and rollout metadata. It makes no network or model calls and does not intentionally collect message bodies, prompts or credentials. It is not a security boundary against arbitrary hostile local files.
- The evaluator trusts the selected index's rollout paths, which may be absolute or outside the selected Codex home. Analyze only trusted indexes; detailed reports can include byte counts and hashes of the files they reference.
- Index snapshots are temporarily copied outside Codex home and removed on normal completion or handled failures. They contain index metadata; protect the temporary directory using normal operating-system access controls. Abrupt termination can leave temporary files behind.

## Testing and changes

The automated tests use synthetic databases and rollout records, without a real Codex account or model access. A passing test suite does not certify all future host schemas or prove live routing quality. Security fixes should include a focused synthetic regression and keep existing read-only, path-protection and output-escaping guarantees.

See [CONTRIBUTING.md](CONTRIBUTING.md) for validation commands and change boundaries.

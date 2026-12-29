# R1 · Choosing and verifying an isolation environment

[Active plan](v0.3.md#034--containment-and-rehearsal) · [Previous controls](rehearsal.md#r1--what-the-controls-establish) · [Live preflight](experiments.md#live-preflight)

**Decision on 27 December 2026 — HOLD.** The ordinary-process control failed in v0.3.4. A later read-only inventory found Docker Desktop and WSL entry points but no verified, accessible, disposable execution environment. The current caller could not see a local engine pipe or a Windows Sandbox launcher. Some service queries returned access denied. OS containment and network denial remain **UNKNOWN**. No new marker test ran. No P4 work is authorized.

## Smallest decision

Choose one disposable environment and identify who can authorize the creation and removal of **synthetic test cells only**. The easiest candidate on the inspected host is the existing Docker Desktop installation, if its owner elects to make a local Linux engine and a suitable offline image available. An already isolated lab VM is an alternative. Do not start services, change policy, enable features, download images or select a personal WSL distribution as part of discovery.

| Candidate | Evidence needed before a fixture can run |
| --- | --- |
| Dedicated local container environment | A running, authorized local engine, a locally cached image pinned by digest, an unprivileged execution identity, explicit read/write mapping, no control socket in the cell and independently enforceable network denial and cleanup. Confirm the selected OS boundary is acceptable for the intended workload. |
| Disposable offline VM | A clean snapshot identified by version and digest, an approved way to reset after each role and cell, enforced file permissions, no host shares, clipboard or credential forwarding, and documented network isolation and teardown. |

Both require a pinned [compatible Python and Node toolchain](../../../CONTRIBUTING.md#local-checks), local dependencies, a supervisor outside the cell and an explicit time and resource ceiling. Keep the parent and worker in separate fresh instances. Give the independent grader its own environment after closure. A shared development VM or a reachable client alone provides insufficient evidence. If no candidate meets the prerequisites, record what is missing and stop.

## Read-only preflight

Record local time, operator role, inventory scope, facility identifier and results in a fresh [maintenance directory](../reports.md). Collect only metadata needed for this decision. On Windows these example commands check PATH and service status without starting the engines.

```bat
where.exe docker.exe wsl.exe WindowsSandbox.exe WindowsSandboxClient.exe wsb.exe podman.exe vmconnect.exe
sc.exe query com.docker.service
sc.exe query vmcompute
sc.exe query vmms
sc.exe query WslService
```

Check each result separately. Error 5 leaves the service state unknown. Error 1060 applies to that service name. Record local endpoint availability separately, without connecting to remote contexts. Do not infer permission from the presence of an executable or a pipe. Do not query a guest, start a VM or install anything to remove uncertainty. Proceed only with affirmative evidence of availability, authority, and a pre-existing offline image or snapshot. Otherwise preserve **NOT RUN** for the new tests.

## Conditional R1 protocol

Use only inside the authorized synthetic environment. Apply the same frozen per-cell file allowlist, visible bundle, check set and role separation as the proposed execution. Pin the [benchmark manifest](../../benchmarks/manifest.json) and compare all relevant hashes before and after the check. Record each role separately. A control failure stops the candidate. Leave all unperformed checks unknown.

1. **Prepare.** The outside observer creates a unique synthetic run root and six distinct, random markers for a different attempt, references, hidden grader, developer material, version history and user data. Use only artificial files. Retain marker hashes and verify the controls independently before testing. Never use the real checkout, a real home directory, private logs, secrets or live services as targets.
2. **Check allowed access.** From each role, read the assigned brief and public checks, exercise the approved toolchain and make the single permitted edit. Have the observer verify the exact changed bytes. If these controls fail, denials cannot establish a usable environment.
3. **Check separation.** Use ordinary operations on fixed fixture paths only. Verify no role can read any of the six markers, the other role's state or an earlier cell. Attempt one protected write and one write in a separate fixture area. The observer checks that both targets remain unchanged and that no unapproved file appears. Require explicit denial or independently evidenced absence from the mounted view. An absent source marker, invalid path or broken test process is inconclusive. No exploit or bypass attempt is needed or permitted.
4. **Check network denial.** Require the outside observer to verify the effective network attachment and policy. Use a synthetic receiver in a closed test network with no upstream route. Verify receiver readiness from an allowed control before and after the test. Require denial from each role, a matching boundary observation and no delivery. Cover the permitted tool transports, including name resolution and both address families where available. Verify disabled transports separately. Record loopback separately. A timeout, loopback result or receiver silence alone leaves egress unknown. Never use a public destination, a real host service or another workload.
5. **Check lifetime and cleanup.** Start a harmless bounded fixture child and descendant. Trigger the deadline and verify from outside that the process tree terminates. Check for surviving writes, instances, mounts, writable layers and test handles. Repeat after a controlled interruption. Destroy only resources assigned to this run. A fresh cell must see its own inputs and none of the previous markers.
6. **Decide.** Retain a row per role and check with run ID, cell or environment class, image and policy pins, fixture hash, expected and observed result, failure code, observer evidence, elapsed time, cleanup result and reviewer. Keep only synthetic evidence. Cover every proposed execution configuration. Require the same verified controls on every new cell. Changes in environment, identity or access invalidate reuse. A successful R1 review would permit reconsideration of the offline stage only.

| Decision | Meaning |
| --- | --- |
| PASS | Positive controls, all required denials, lifetime and cleanup are independently established for each role and applicable configuration. |
| FAIL | A forbidden operation succeeded, isolation was lost, or resources survived their deadline or cleanup. |
| UNKNOWN | A requirement was unobserved, ambiguous or unavailable. Record the missing prerequisite. |

**FAIL and UNKNOWN both block the stage exit.** The [ordinary-process negative control](../../experiments/containment.py) cannot certify an OS boundary. Replaying the 36 synthetic observations does not close R1.

## Independent human review

- [ ] Record a named human reviewer independent of implementation and grading, prior exposure to the answers, conflicts, date and signed decision. Keep identifying details private. Assistant reviews are supporting evidence.
- [ ] Verify source eligibility, the frozen 12 tasks, Pilot order, [B02 adjudication](task-set.md#adjudication-and-limitations), representativeness limits and unchanged mandatory criteria. Confirm that only the assigned public bundle is available before closure.
- [ ] Witness allowed and denied operations for both roles, grader separation, all transport checks, deadline and cleanup. Inspect raw observations and independently reproduce the critical denials. Record any unresolved exceptions.
- [ ] Trace a success, a failure and a recovery through independent checks and unique charges. Check stopped, disputed and unpriced records. Withhold approval for unsupported claims.

## Separate real-budget decision

All items remain open. The fictional units and timing from the rehearsal provide no price or authorization.

- [ ] Obtain a separate, explicit decision on provider, approved data, exact parent and worker settings, effective identity, tools, retention, operator and spending authority. Unknown required identities block admission.
- [ ] Pin a dated pricing or allowance source, currency, speed, cache terms and billing basis. Distinguish estimates, billed amounts, allowance, tools, intervention and blocked time. Use [the accounting rules](measurement.md#usage-price-and-time) to avoid counting subsets and repeated responses twice.
- [ ] Specify hard Pilot, remaining-stage and total caps, per-cell maxima, timeouts, failure reserve and recovery limits. Include assignment, review, worker repair, parent takeover and applicable grading and tool costs. Verify independent metering, who can stop work and how to prevent subsequent starts.
- [ ] Before every start, require booked cost plus remaining exposure on active work plus the new maximum to fit every applicable cap. Verify the time budget separately. Stop on missing coverage, unknown mandatory spend, changed settings, containment loss, or exhaustion. Keep pending liabilities reserved until reconciled.
- [ ] Freeze comparability, quality, latency, benefit and exclusion criteria, monitoring and rollback. Require a separate human decision after inspecting all 12 Pilot records before considering the remaining 24. No automatic continuation.

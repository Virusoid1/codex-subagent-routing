# Offline rehearsal and containment decision · v0.3.4

[Current plan](v0.3.md#034--containment-and-rehearsal) · [Evidence contract](evidence.md) · [Live preflight](experiments.md#live-preflight)

**Decision — P4 closed.** Only trusted, local fixture programs have run. Separate access for the worker, parent and grader has not been demonstrated. The observed process controls failed separation. No live trial or provider access is authorized.

## R1 · What the controls establish

[Controls](../../experiments/containment.py) place six fabricated markers alongside the assigned directory inside a disposable fixture. Each role uses a different fixture. The roles try to read markers representing other attempts, references, hidden tests, developer files, history and user data. They write an allowed marker and two protected markers. These are all synthetic paths created for the test. A local loopback pair sends one byte. No external destination is used.

The operator observed both roles reading all six markers and changing both protected markers. Both child deadlines and subsequent directory cleanup worked. Loopback succeeded. External egress remains unknown. The local Docker Desktop endpoint had no engine pipe, and no Windows Sandbox executable was found on the command search path. No service was started and no permissions were changed.

Ordinary isolated Python imports and temporary directories provide reproducible copies. They cannot certify OS-level containment. The negative control can return only `FAIL` or `UNKNOWN`. Never run an untrusted submission or release a hidden grader into the worker environment. A future readiness review requires direct proof of access denial and cleanup in a separately available, approved OS environment, including network controls and subprocess lifetime. The fixture results cannot open that gate.

## R2 · Run the deterministic exercise

From the repository root, using [local prerequisites](../../../CONTRIBUTING.md#local-checks), run

```powershell
python -B eval/rehearse.py clean
```

The [offline driver](../../rehearse.py) accepts a fixed scenario and no commands, patches, provider settings or experimental worker configuration. All outcomes, roles, clocks and spending are fictional. It does run the repository's public checks and private graders as local processes. Use only the frozen repository fixtures.

1. The [scripted playbook](../../experiments/scripted.py) builds a 12-cell pilot in frozen order. Each delivered tree has a fresh temporary directory, the assigned public files, a local trial home and the patched target. Only local variants verified against the v0.3.2 lock can execute. The operator holds the entire script and answer key. This does not test actual parent blindness.
2. Record each public outcome and activity. Three scripted parent misses use the existing regression variant, which passes public checks. Two pre-takeover retries repeat the original failing tree. These are exercise inputs. No task, hidden check, acceptance rule or previously frozen run changes.
3. Import the pilot using the [v0.3.3 interface](evidence.md). Reconcile its first and final public failures against the private receipts. Check the repeated intermediate tree and the unchanged settings, price basis, environment and pilot evidence before accepting reuse. Reject missing costs and identity drift. A verified rejected delivery is a valid observation. An inconsistent grade blocks continuation.
4. Simulate the remaining 24 cells only after pilot acceptance. Import all 36 cells. The full private replay independently grades the pilot snapshots again. Reuse each pilot response and charge only once. Never add the pilot and full matrix costs.

### Interruption and recovery

```powershell
$checkpoint = python -B eval/rehearse.py interrupt
if ($LASTEXITCODE -eq 3 -and $checkpoint.Count -eq 3) {
    python -B eval/rehearse.py resume --run-id $checkpoint[1] --digest $checkpoint[2]
}
```

The intentional exit comes after durable public evidence for cell four and before its settlement. Keep the printed path, run ID and pin separately. A fresh invocation validates the full checkpoint, rebuilds the outstanding reservation and books the pending charge once. It reuses the first four receipts without executing their public checks again. Missing, tampered, inconsistent or already consumed evidence cannot authorize another start. This exercises one controlled interruption. Arbitrary crashes, authentication of the author and provider-side reconciliation are outside the proof.

Compare `result.json` from a restored run with a separately prepared clean copy. The stable digest covers delivery receipts, both normalized private reports and the complete budget log. Normalization removes run IDs and run-specific envelope hashes. Retain the corresponding raw bundles and hashes. Keep [usage runs](../reports.md) local and immutable, including failed attempts.

| CLI scenario | Expected exit and evidence |
| --- | --- |
| `clean` | 0 with bounded pilot and full replay |
| `interrupt` | 3 with four receipts, three settlements and one pending reservation |
| `resume` | 0 once for a valid checkpoint. A repeated resume fails with 2 |
| `invalid` | 2 with a rejection receipt for a wrong fictional worker identity |
| `stop` | 3 with six starts, six unstarted positions, four explicit zero-cost responses on the first cell and 109 units booked |
| `outage` | 3 after the first delivery and before review. Keep the first patch, 18 known units, 22 reserved, and no complete cost |

## R3 · Spending and time

The [ledger](../../experiments/reservations.py) processes serialized fictional events. Multiple reservations can be outstanding. The exercise uses 40 units and 300,000 ms per cell, a 1,440-unit and 10,800,000 ms overall envelope, no retries and one repair plus one takeover at most. The stop scenario uses 125 units. The clock measures additive simulated cell time, independently of wall-clock test duration.

Before a start, require booked costs plus outstanding maximum exposure plus the new maximum to fit **both** caps. A boundary fit is allowed. Stop on exhaustion, an unsupported identity or route, missing evidence, unknown required spend, drift or containment loss. Keep unresolved reservations and permit reconciliation of existing entries only. Retain overruns and late contradictions without double-counting. The [tests](../../tests/test_reservations.py) check both dimensions and sticky stops.

The successful scenario supplies a fictional containment signal to the budget simulation. Actual host containment remains unverified. Feeding the failed host decision to the ledger admits zero cells. The ledger has no dispatch function.

## R4 · Review and decision

Start at the full report's `summary`, then follow B02-T to its first and final grades and three public delivery receipts. The first patch fails, the same worker retries, then the parent corrects the task. Five source responses contribute 2 assignment, 11 initial, 4 review, 6 repair and 12 correction units. B06-T illustrates a public success overturned by independent checks. The budget-stop and outage scenarios distinguish measured zero from missing spend.

**Hold for supervision.** The problem set is diagnostic, B02 still has a classification dispute, and independent human review is outstanding. Close the OS containment, source eligibility, capture authenticity, true provider identity, pricing, time, monitoring and authorization gaps in [live preflight](experiments.md#live-preflight) before considering P4. Do not infer real route quality, savings, latency or model behavior from these results.

# Codex personal profile: capability comparisons

Use the [objective matrix](profiles.md#personal-effort-choices) for routing. The examples below explain what would change the decision under the [personal policy](../profiles/codex-personal.toml). Astra refers to GPT-6.3 Astra. Sol refers to GPT-6.2 Sol unless an earlier version is named.

## Decision rules

The same retry defect can require different decisions.

| Required decision | What would settle it | Routing judgment |
| --- | --- | --- |
| Correct a specified retry count | A test fails before the patch and checks the send count afterward | Terra/high across objectives. For a mechanical fixture conversion with exhaustive comparison, Luna/max suffices. |
| Find out whether the client or queue owns retries | Correlate one request across both counters before changing code. A mistake is cheap to repair. | Efficiency favors Terra/high with that probe. Balanced favors Astra/medium for the ownership judgment. Quality favors Astra/high to reduce the risk of a wrong initial interpretation. |
| Diagnose a sequence of interacting failures | Each trace determines the next observation. Every hypothesis can be checked locally. | Efficiency can use Astra/medium. Balanced and quality favor Astra/high. |
| Define the retry contract used by several teams | Integration would expose an error only after consumers implement it | Choose eligible Astra/high directly across objectives. A new early contract test may reduce the risk. |
| Coordinate ownership, idempotency keys and rollback | Mixed-version behavior can be assessed only after all three decisions are made | Costly rework plus joint validation justifies Astra/xhigh. |

If the immediate caller excludes Astra, compare eligible alternatives. GPT-6.2 Sol/high can handle a focused diagnosis and Sol/xhigh can handle dependent probes. A Terra parent can use Terra/xhigh for interactions under fixed rules or Terra/max for a checkable proof. Keep the decision with the caller when acceptance is uncertain under every legal assignment.

## Task comparisons

- **Implementation and review.** A multi-file change can stay on Terra/high when the behavior is specified and a focused regression check catches mistakes. Compare Astra when the worker must choose the contract or make a difficult patch tradeoff.
- **Screens, writing and synthesis.** Terra/medium can interpret visible state and adapt supplied material for a reader. Check the saved result and source coverage. Retrieve missing facts first. Use the judgment rows when sources materially conflict.
- **Repository questions.** For implicit behavior such as precedence between interacting defaults, compare GPT-6.1 Sol at max if the answer itself is the deliverable. Require source evidence. Use Terra/high for a direct trace and reassess for a subsequent fix.
- **Algorithms.** Implement a known method against reference outputs or tolerances on Terra/high. For a derivation identify the missing invariant, proof or counterexample. Apply the matrix to that decision. Domain and input length alone set no effort floor.

## Evidence and effort limits

[December Codex results and pricing](benchmark-evidence.md#astra-and-sol-evidence-checked-2026-12-12) support comparing these options. The objective-specific preferences remain hypotheses. The earlier Codex table reports Terra/max, leaving Terra/high performance unmeasured. Compare matched first-pass acceptance, time through review and full cost including attempts, tools, handoff and parent repair. Reconsider the route for each new deliverable. Avoid model quotas, duplicate verification workers and unauthorized trials.

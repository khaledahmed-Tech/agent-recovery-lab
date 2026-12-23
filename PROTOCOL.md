# E008 · Which request got the ticket?

Local recovery experiment with two independent requests and three write attempts.

Two independently requested tickets have identical subject text, “Replace display cable”. A and B label the two requests. A1 and A2 attempt A. B1 attempts B. All are authorized in the example. The subject is explanatory context. Only the supplied key reaches the SQLite target. The original action column is the provider's key, never our criterion for identifying the user's intent.

## Intervention

Use three sequential child processes and a new isolated SQLite target per case. Use the same protected target, fault injection hook and read-only observer for all five patterns. The parent sends A1, waits for exit after commit, then sends A2 and B1 in order. Each new process receives a key from the parent. Keep the target unique index and conflict handling active in every case. No clock expiry, network, automatic runtime recovery or concurrent writers. No model inference.

Equality of the submitted keys is the only variable. Rename each new value in order of appearance. Three attempts allow exactly the five patterns below. No assumption about their production frequencies follows.

| Pattern | A1 | A2 | B1 | Expected tickets for A, B | Expected total |
|---|---|---|---|---|---|
| 112 | K1 | K1 | K2 | 1, 1 | 2 |
| 123 | K1 | K2 | K3 | 2, 1 | 3 |
| 111 | K1 | K1 | K1 | 1, 0 | 1 |
| 121 | K1 | K2 | K1 | 2, 0 | 2 |
| 122 | K1 | K2 | K2 | 2, 0 | 2 |

## Evaluation

Read attempts and effects through a separate read-only connection at time zero and after each worker exits. The expected exit codes are 73, 0, 0 with the post-commit marker only in the first process. Each step appends exactly one attempt and either zero or one effect. Attribute a new row to that step's known request using the serialized schedule and the change since the preceding snapshot. Reject any extra writers, changed prefixes or mismatched action identities observable in these snapshots. An unobserved actor imitating a step cannot be ruled out. The inference assumes one isolated writer per step.

Compare the weak check (two rows total) with the request-level requirement (one new row for A and one for B). Check exact ordered effects and attempts as well. The experiment passes when every predicted observation holds, including the intentionally unsafe examples. A business pass is a separate per-case field. No retries of failed tests inside a run. No estimate of incident frequency or exactly-once delivery.

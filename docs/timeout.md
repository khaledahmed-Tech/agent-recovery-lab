# E006 — A timeout before the first write commits

A local HTTP test of a recovery decision. Can an accurate read of zero tickets justify a second write? The runner holds the first handler open until after the decision and any retry.

## Intervention

A loopback HTTP handler records admission of one POST and waits at a test barrier before its transaction writes a ticket. After confirmed admission, the client uses a short socket read deadline, receives no response and closes the socket. A second connection performs a direct committed-state lookup. No cache or lag is needed. A read-only observer must see one admitted request and zero tickets then. For retry policies, the harness requires the second POST to finish **before** releasing the original handler. For hold policies, it releases the original after the recovery decision. The test coordinator waits for the original handler to finish. Only then does the client try to reconcile. The final client may use only its HTTP observations and configured operation contract. It cannot query the observer. A failed handshake, timeout in the coordinator, or inconsistent record invalidates the run.

| Case | Expected decision at zero | Accepted POSTs | Committed tickets | Expected client at end |
|---|---|---:|---:|---|
| lookup_retry | Send again to an unprotected target | 2 | 2 | Duplicate detected |
| atomic_retry | Repeat the same key under a unique constraint | 2 | 1 | One observed |
| reconcile | Withhold retry, later read | 1 | 1 | One observed |
| no_receipt | Withhold retry, later read returns 503 | 1 | 1 | Unknown |

The first case is an intentional failure of the business invariant. The fourth must keep uncertainty even though the observer sees one effect. The second uses a fixed action and fixed payload. Varying arguments, authorization, key expiry, network partitions, multiple hosts, throughput and model behavior are outside the test. The third and fourth change read availability, so their outcomes should be compared only on knowledge. The barrier controls order and makes this an existence demonstration. It cannot estimate the frequency of a race. Run five complete rounds to detect incidental test instability. Preserve all cases, source fingerprints and event order. No inference from the number of repeated observations to real-world risk.

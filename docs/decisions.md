# Engineering decisions

## Separate the caller from the observer

A tool caller can use the HTTP responses and its configured contract. A separate read-only database connection checks the result after each step. In the unavailable-lookup control, the final HTTP request returns 503 while the database has a ticket. The caller must report an unknown outcome. The observer has privileged test access. In production, reconciliation would require an authorized receipt or a reliable status API.

## Control ordering before counting effects

The original handler pauses before its write. The coordinator explicitly releases it after the recovery decision. The short socket timeout exercises a real loss of the reply. The test does not rely on winning a scheduling race. Five repetitions of each of four cases check reproducibility under this ordering. A passing negative control means the expected business failure was observed.

## Keep intent independent of the key under test

In the second experiment the controller runs three processes in sequence. Exit code 73 marks the forced stop after the first commit. A fresh process gets the next supplied key. Consecutive snapshots can attribute new rows because each target has one writer at a time. A busy production service would need explicit correlation with an independent request ledger. Matching records by the candidate key alone could hide the defect.

## Avoid extrapolating the fixture

The lab uses synthetic data, ephemeral stores and loopback networking. The service's random in-memory token is for local isolation. The fixture is unsuitable for public exposure or untrusted callers. Do not use it to handle real tickets. Model quality, authorization races, key expiry, competing hosts, payload changes and downstream notifications are outside these tests.

A real tool integration should define the key scope, enforce a match on immutable request details, check current authority, bound retries and expose unresolved work to an owner. Those are design recommendations. They are not measured outcomes here.

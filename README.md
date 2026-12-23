# Agent recovery lab

**HTTP and SQLite · Python 3.12** · Download the repository and open [replay.html](replay.html) locally in a browser. Use the Python commands below to run the real experiment.

**One request. Two tickets.** A correct lookup can return zero while a previously accepted request is still able to write. This small Python lab reproduces that failure with a loopback HTTP service and SQLite, then tests a second problem. Can a system save exactly two tickets for two requests while failing one of the people it serves?

Khaled Ahmed · Applied AI engineering

Read the [Curiosity Space article](https://khaledahmed.tech/perspectives/should-an-ai-agent-retry-after-a-timeout/) for the display cable example. The [workflow comparison](docs/frameworks.md) explains why successful recovery can still leave two tickets.

## What the evidence shows

The service accepts an HTTP request and waits at a barrier. A real socket read times out. A second connection looks up the ticket. Both the service and an independent database read report zero. On the retry path, the second call finishes first. The original is released last.

| After each event | Unprotected | Unique index on request ID |
|---|---:|---:|
| Original accepted, read timed out | 0 | 0 |
| Retry committed | 1 | 1 |
| Original completed | 2 | 1 |

Both attempts already used the same ID. The service must enforce the rule at the write. A local log at the caller would leave a remote write unprotected.

The second experiment varies how three calls identify two requests. A1 and A2 serve request A. B1 serves B. All five equality patterns are tested. Three resulted in two tickets. Only one fulfilled both requests. In the other two, A received both. The test knows the intended owner from its input schedule, independently of the potentially incorrect supplied keys.

## Reproduce locally

Tested with CPython 3.12 on Linux. The standard library is sufficient. The tests start local child processes and bind an HTTP fixture to a temporary port on 127.0.0.1. They need a writable temporary directory. No cloud credentials, model endpoint or installation is required.

From this directory, verify the supplied records and run the tests.

```sh
python -B verify.py
python -B -m unittest -v
```

For an independent execution, generate fresh records and compare their observed outcomes against the saved ones. The runners refuse to overwrite existing files.

```sh
python -B -m late_commit.experiment --out my-timeout.json
python -B e008.py --out my-identity.json
python -B verify.py --timeout my-timeout.json --identity my-identity.json
```

The evidence checker expects exact source digests, including line endings. The sample reports contain the measured host's Python and SQLite versions. The repeated observations are deliberately scheduled cases, not a production incident rate.

## Where to inspect the design

| Question | Source |
|---|---|
| Why is a correct zero insufficient? | [Timeout protocol](docs/timeout.md), [client decision](late_commit/client.py), [service](late_commit/service.py) |
| Who knows what happened? | [Read-only observer](late_commit/observer.py), [saved HTTP observations](evidence/timeout.json) |
| How do wrong IDs hide an unfulfilled request? | [Identity protocol](PROTOCOL.md), [process controller](e008.py), [target SQL](aeil/target.py), [case records](evidence/run.json) |
| How do we detect a misleading pass? | [Checker](audit.py), [HTTP controls](test_late_commit.py), [identity controls](test_e008.py) |
| Where are the assumptions and security boundaries? | [Engineering decisions](docs/decisions.md) |

## Scope and authorship

The experiments isolate the execution layer around an agent. The action and inputs are fixed. No model selected a tool or chose a retry. The harness tests a specific failure schedule, not a general exactly-once guarantee. This export covers the HTTP and request-identity experiments only. The related workflow-runtime comparison is a separate investigation.

Khaled Ahmed directed the investigation, ran earlier Windows experiments, reported a SQLite cleanup issue and verified the correction. AI assistance supported implementation, the Linux runs, tests and writing. The accompanying evidence was generated from this extracted code.

## Related work

- [HTTP semantics, section 9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)
- [AWS Builders’ Library on late requests and caller intent](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)
- [SQLite UPSERT](https://www.sqlite.org/lang_upsert.html)
- [Anthropic on evaluating agents and their outcomes](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

These references describe existing ideas. The contribution here is an inspectable pair of failure reproductions and controls.

## Further evidence

See the [reproduction record](docs/reproduction.md) for expected outcomes and the [framework comparison](docs/frameworks.md) for related LangGraph and Temporal observations. The latter summarizes separate research. This repository reproduces the local HTTP and identity experiments only.

## Licence

[MIT](LICENSE). No external runtime packages are needed for the core experiments. Browser automation is an optional development check.

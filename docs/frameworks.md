# Can successful recovery hide duplicate writes?

Yes, under the tested conditions. In a separate synthetic study, a worker stopped after the database committed a ticket and before the workflow recorded completion. The next attempt used the same action ID. We counted the writes in the target database independently of workflow completion.

| Scheduled case | LangGraph attempts / tickets | Temporal attempts / tickets |
|---|---:|---:|
| Normal completion | 1 / 1 | 1 / 1 |
| Crash after commit, unprotected | 2 / 2 | 2 / 2 |
| Same crash with a unique action ID constraint | 2 / 1 | 2 / 1 |

LangGraph used a SQLite checkpoint and resumed an unfinished node. Temporal retried an Activity after a start-to-close timeout. The two crash cases returned the same Temporal workflow result, including attempt number 2 and completion status. Only the database distinguished the duplicate.

The archived Temporal SDK replay accepted the original workflow for all three histories and rejected an intentionally incompatible change for each one. A replay checks compatibility with recorded history. It does not rerun the Activity or inspect the ticket database.

## Evidence boundary

These are summaries of archived Linux runs. A subsequent offline audit recomputed 54 checks over five LangGraph cases and 35 across three Temporal cases. Only three cases were shared. The other two LangGraph cases involved approvals. Versions were LangGraph 1.3.3, langgraph-checkpoint-sqlite 3.2.0, Temporal Python SDK 1.38.0 and CLI 1.10.2.

These cases do not rank frameworks, estimate incident rates or establish an exactly-once guarantee. No language model selected the action. The original worker records include execution identifiers and stay private. The repository includes no framework runtime, histories or independent framework reproduction. Run the HTTP experiment for a related failure in which the first request is still pending rather than already committed.

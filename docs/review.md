# Housekeeper 0.2.1 implementation review

Gemini 4 Neon (High) challenged the planner over ten exchanges in one session. Codex reproduced the cases locally, evaluated the suggested changes and added [regression tests](../tests/test_housekeeper.py). The review used plugin source and invented examples. It did not exercise live desktop writes or send a real conversation to DeepSeek.

The title formats, rename thresholds, manual-title rule and archive timers stayed fixed. The CLI now requires a `proposalId` for checking and confirming a write. The bundled desktop skill passes it through.

| Round | What we reproduced | Decision |
| --- | --- | --- |
| 1 | A check at 580 seconds could lose its proposal to another run at 601 seconds. | Reserve the full two-minute confirmation window. Match plans, checks and confirmations by ID. |
| 2 | A corrected merge timestamp could invalidate the archive and leave the rejected proposal blocking the next plan. | Recheck merge time and consume a failed matching check. The old code already prevented archiving if work continued after the corrected merge. |
| 3 | An abandoned lock file blocked even the forget command. | Let the operating system own the lock until the worker closes the file or exits. |
| 4 | An archive could be reported as confirmed without a title in the readback. | Require a nonblank observed title and compare it with the saved title hash. |
| 5 | An omitted project keyword was absent from offline inspection but included in the API request. | Resolve the stored keyword and PR from the same binding for a preview with both IDs and for the plan. |
| 6 | A database connection string exposed an invented password after screening. | Mask locations across URI schemes, including database drivers. |
| 7 | A response with two conflicting `improve` values silently used the last one. | Reject duplicate JSON fields in responses, snapshots, config and saved records. |
| 8 | An empty icon passed config validation and failed every time the active template required it. | Check for a nonblank icon when the selected template needs one. |
| 9 | A simulated file replacement failure left a second copy of private state on disk. | Clean up temporary files after serialization or replacement errors and preserve the existing record. |
| 10 | A filter reduced a request about a Windows filename to “Fix [location]”, losing the task description. | Preserve the text after quoted paths and identifiable filenames. Keep automatic masking for recurring requests. |

## Do users need to redact each prompt?

No. A user can authorize screened requests once for a specific watch. The API key authenticates the request. The watch defines what the user has agreed to share.

Neon pointed out that masking project names, URLs and long identifiers can remove the best search terms. It favored an optional, previewed way to retain more context for one-off requests while still masking credentials. We kept the current disclosure policy. A user-selected project keyword can preserve a recognizable name even if the path containing it disappears.

The filter is best effort. It can miss sensitive details or hide useful words. This review did not measure retrieval quality or establish that screened text is anonymous. The desktop check and write also remain separate operations, so a manual edit during that gap is still possible.

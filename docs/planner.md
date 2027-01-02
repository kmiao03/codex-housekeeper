# Planner and verification

For a read-only assessment, pass one verified archive snapshot to `python scripts/plan.py preview --scan` from the tidy-chats skill directory. The output is `{"action":"preview","eligible":true}` or `{"action":"skip","reason":"…"}`. The same archive rules apply. The planner reads existing state without acquiring a write lock, so its answer is advisory. Never use it to authorize a desktop action. Plain `preview` without `--scan` is for naming.

The [planner](../plugins/housekeeper/skills/tidy-chats/scripts/plan.py) takes one UTF-8 JSON snapshot on stdin. One-time and scheduled scans use `plan --scan` → `check --scan` → desktop archive → `confirm --scan` for each target. Each call requires `operation: archive`, `boundHostId` and `boundThreadId` from history, and matching `hostId` and `threadId` from the target. For unenrolled chats a temporary `.scan` proposal is removed on confirmation, failed safety check or the next visit after expiry. No naming permissions are created.

Supply `worktreeSafe` and `childrenSafe` independently as true (verified safe), false (known risk) or null/omitted (unknown). Strict and balanced reject malformed values.

For unenrolled chats, `--scan` treats an omitted, null, blank or ID-only `currentTitle` as untitled. The same host and thread must pass all checks, including an explicit archived state on readback. A title appearing, disappearing or changing during verification stops the run for that chat. Enrolled chats require a matching title throughout archive cleanup. This preserves the manual-edit check. Cleanup never generates a title, so an untitled archive has no keywords for `$search` to match.

For an individual watch, use `enroll` → `plan` → `check` → desktop change → `confirm`. Use `forget` to remove the local record. Neither a proposal nor a successful check changes Codex by itself.

For enrolled previews include both thread IDs to inspect the saved keyword and PR binding. Starting with 0.2.1, copy the `proposalId` from your own plan into both `check` and `confirm`. A failed safety check consumes that proposal. Never reuse another run's ID. Let older pending proposals expire before upgrading. The empty `.lock` files are intentional. Only an active operating system lock blocks another worker.

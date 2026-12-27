# Housekeeper guide

[English README](../README.md) · [简体中文](../README_ZH.md)

## Automatic cleanup

In a new Codex desktop chat, select `$tidy-chats` and send “Enable daily auto-archive for all my Codex chats.” The default is 9 am local time. You can specify another time. Verify the local automation is active and keep its control chat available. Pause or delete the automation to stop future scans. The plugin has no background service. Runs depend on the Codex desktop scheduler and access to each host.

Each run lists unarchived Codex chats again, including new ones. It skips the control chat and checks each candidate independently against the [archive rules](#configuration). An unloaded chat or incomplete evidence about schedules still blocks archiving. Since 0.7.0, unavailable worktree or subagent metadata alone no longer blocks cleanup by default. A missing title alone does not block cleanup of an unenrolled chat. Check the run summary for skipped chats. To run once without scheduling, ask for “one cleanup of my inactive chats.”

Cleanup never enrolls chats, sends text to DeepSeek or changes titles. It respects existing manual locks and PR bindings. Naming remains a separate opt-in per chat.

## Preview a name

Set `DEEPSEEK_API_KEY` in the environment that runs Codex. On Windows the plugin also checks the user environment variable if the process has no key. Keep keys out of chat and config files. Ask Housekeeper to check its status to verify that it can find the key without making a request.

In a chat you're comfortable sharing with DeepSeek, choose `$tidy-chats` and try this prompt.

> Preview titles for this chat with DeepSeek. Keep Parser as the project keyword. Don't change the chat.

Housekeeper uses the opening prompt to identify the task and recent exchanges to distinguish it from related work. From the [synthetic example](../plugins/housekeeper/skills/tidy-chats/example.json), the offline demo produces these titles.

| Mode | Example |
| --- | --- |
| `hybrid` (default) | Parser — Handle escaped quotes |
| `keywords` | Parser · CSV · Quotes |
| `latest` | Handle escaped quotes |

## Optional single-chat watch

Start a separate control chat. Choose `$tidy-chats` and replace the bracketed text below. For a PR, copy its full GitHub URL ending in `/pull/NUMBER`. Omit the last sentence if the chat has no PR.

> Enroll [chat link or ID]. I confirm its automatic title is “[exact title]”. Keep [project keyword] as its keyword. Bind it to [full PR URL].

The target must be idle and unpinned. Enrollment alone doesn't start a schedule. If the desktop scheduler and GitHub access are available, you can request an archive-only watch.

> Check [chat link or ID] every day at 9 am. Archive it once the PR has been merged for 24 hours and all safety checks pass. Leave its title alone.

For a naming watch, specify both the permission to send text and the permission to change titles. See [data and cost](#data-and-cost) before enabling it.

> Check [chat link or ID] every day at 9 am. You may send the selected exchanges to DeepSeek with minimal redaction and apply improved titles. Don't archive it.

Verify that the scheduler actually created the watch. Each run can apply at most one change. To stop, cancel the schedule. To remove the saved enrollment, also ask Housekeeper to forget that target.

## Configuration

All commands below run from the root of a [local checkout](https://github.com/kmiao03/codex-housekeeper). Defaults work without a file. To create a private editable copy, run the following command once.

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py init
```

The command prints the path and preserves any existing file. The default is `~/.config/codex-housekeeper/config.json`. Set `HOUSEKEEPER_HOME` to an absolute directory to relocate both config and state. Use the same directory in the terminal, desktop app and scheduler.

You can override just a few [defaults](../plugins/housekeeper/skills/tidy-chats/config.example.json). For example, to show the repo and PR number, wait for five new turns between evaluations and disable inactivity archiving, use this configuration.

```json
{
  "naming": {
    "mode": "template",
    "template": "{repo} #{pr} · {topic}",
    "min_new_turns": 5
  },
  "archive": {
    "merged": "3d",
    "inactive": "preserve"
  }
}
```

| Setting under `naming` | Default | What it controls |
| --- | --- | --- |
| `engine` | `deepseek` | `supplied` uses keywords, topic and an improvement decision from the caller. The Codex agent itself may still use a hosted model. |
| `model` | `deepseek-flash` | DeepSeek model ID. The client expects JSON output. |
| `redaction` | `minimal` | Choose `minimal`, `strict` or `off` for text sent to DeepSeek. See [data and cost](#data-and-cost). |
| `mode` | `hybrid` | Also `keywords`, `latest`, `first` (opening keywords once), `template` or `original` (leave titles alone). |
| `template`, `icon` | `{repo} · {topic}`, 🧹 | Mix `{topic}`, `{anchor}`, `{keywords}`, `{repo}`, `{pr}`, `{icon}`, `{date}` and `{time}`. Creation date and time use UTC. Missing metadata blocks the template. |
| `recent_turns` | 5 | Use 1–20 completed user and final assistant pairs. |
| `max_context_chars` | 48000 | Reject oversized context before sending. |
| `max_title_chars` | 56 | Limit the sidebar title to 16–100 characters. |
| `min_new_turns`, `cooldown_hours` | 3, 24 | After a rename or keep decision, both thresholds must pass before reevaluating. |
| `protect_recognizable` | `true` | Keep the current title if the engine sees no improvement. Disabling this leaves manual-title protection in place. |
| `timeout_seconds` | 20 | Network timeout. No automatic API retries. |

The archive timers accept whole hours or days such as `24h`, `7d`, `30d`, or `preserve` to disable either rule.

| Chat | Default behavior |
| --- | --- |
| Bound GitHub PR | Wait 24 hours after a verified merge. Preserve if work continued after the merge. |
| Confirmed no PR | Wait 7 days after the last completed turn. |
| Open, unverified, unrelated or closed without merge | Preserve. Never substitute the inactivity timer. |
| Unread | Skip by default. Set `archive.protect_unread` to `false` to include unread chats. |
| Pinned | Skip by default. `archive.protect_pinned` controls this separately from unread protection. |
| Busy, scheduled or pending follow-up | Skip archiving. Missing evidence for these checks also blocks archiving. |
| Managed worktree or spawned chats | Apply `archive.dependency_policy` to both checks at planning and again before archiving. |

**Worktrees and subagent chats.** Codex can [remove an associated managed worktree after saving a snapshot](https://learn.chatgpt.com/docs/environments/git-worktrees) and [attempt to archive spawned descendants](https://learn.chatgpt.com/docs/app-server#archive-a-thread). The following policy controls how Housekeeper handles these two effects.

| `archive.dependency_policy` | Known risk | Missing evidence | Both verified safe |
| --- | --- | --- | --- |
| `balanced` (default) | Skip | Continue | Continue |
| `strict` | Skip | Skip | Continue |
| `off` | Continue | Continue | Continue |

If one check shows a risk and the other is unknown, use the known-risk column. Continue means all other checks must still pass. Time limits, PR verification, idle status, pins, unread preferences, schedules, follow-ups and title locks apply in all modes. Housekeeper uses the native archive action and never removes a worktree itself.

For the pre-0.7.0 behavior, merge `{"archive":{"dependency_policy":"strict"}}` into your private config. Scheduled and one-time scans use the same setting. Update older schedule prompts that explicitly require complete dependency metadata. Changes between plan and check invalidate a proposal.

To include unread chats in one-time cleanup, daily scans and individual archive watches, ask `$tidy-chats` to turn off unread protection or merge `{"archive":{"protect_unread":false}}` into your private config. This can archive a reply before you see it. Housekeeper never marks a chat read. Unknown read state still blocks archiving. Set the option back to `true` to restore protection. If an older automation explicitly says to skip unread chats, ask Housekeeper to update its prompt to follow your config.

To keep pinned chats while including unread ones, use `{"archive":{"protect_pinned":true,"protect_unread":false}}`. Only an explicit `false` for `protect_pinned` allows pinned chats to qualify for archiving. An unknown or changed pin state blocks the action. Housekeeper never unpins chats. Enrollment and renaming always require an unpinned chat.

Timers establish eligibility. Changes happen only on invocation or at the next authorized scheduled check. Archive checks require the relevant desktop metadata and, for a PR, GitHub access. A host that cannot establish safety may keep skipping a chat.

**Finding archived work.** In Codex for Windows 26.1218.6710.0, ordinary Search chats excludes archived local sessions. Use `$search` to search archived titles. If the desktop won't open an archived link, use [Settings → Archived chats](https://learn.chatgpt.com/docs/app/settings) to restore it. To keep every chat available to normal search, set both archive timers to `preserve` or request a rename-only watch.

## What protects a manual title?

The desktop interface doesn't reliably identify who set a title. Housekeeper therefore requires explicit confirmation of the current automatic title before enrollment. It saves a hash of that title and updates the hash only after a verified rename. A manual flag or observed title mismatch pauses management, even if a later check sees the old name again. There is no override in config.

The skill rechecks the target just before writing. A simultaneous edit between that check and the desktop write is still possible because those are separate operations. The planner itself never edits a chat. See the [desktop workflow](../plugins/housekeeper/skills/tidy-chats/SKILL.md) for the full procedure.

## Data and cost

Authorize a particular watch once and the skill applies your chosen policy on each run. There is no need to edit each prompt. Installation and a key alone don't start a watch. Use `supplied` to avoid the extra transfer to DeepSeek.

| `naming.redaction` | What happens before the request |
| --- | --- |
| `minimal` (default) | Masks recognized credentials, including common API keys, authorization headers, passwords, private key blocks and URLs with embedded credentials. Preserves ordinary URLs, email addresses, project paths and identifiers. |
| `strict` | Adds masking for URLs, email addresses, common absolute paths and long identifiers. Use it when these details should stay out of the request. |
| `off` | Sends the selected text unchanged, **including any credentials or personal data in it**. |

For example, save `{"naming":{"redaction":"strict"}}` in your private config. Redaction uses patterns and may miss secrets. No setting guarantees anonymity. All modes keep the same limits on which messages are included, and generated sidebar titles still go through separate checks.

DeepSeek requests may incur API charges. A normal naming request includes the opening prompt, recent pairs, current title, optional keyword and mode. First mode sends only the opening prompt and mode. The planner requires `--allow-deepseek` for a request. CLI `preview` without that flag shows the outgoing context locally. Keep this output private. Run `python plugins/housekeeper/skills/tidy-chats/scripts/plan.py status` from a checkout to check the mode and key availability without reading any chats.

The plugin keeps per-chat state under `managed/` in its private directory. Records can contain title hashes, the chosen keyword, PR binding, timing, turn counts and a pending title. The planner does not store the conversation or key. Proposals expire after ten minutes and require a fresh check. The desktop and scheduler have their own history. Keep private state outside this checkout.

## Planner and verification

The [planner](../plugins/housekeeper/skills/tidy-chats/scripts/plan.py) takes one UTF-8 JSON snapshot on stdin. One-time and scheduled scans use `plan --scan` → `check --scan` → desktop archive → `confirm --scan` for each target. Each call requires `operation: archive`, `boundHostId` and `boundThreadId` from history, and matching `hostId` and `threadId` from the target. For unenrolled chats a temporary `.scan` proposal is removed on confirmation, failed safety check or the next visit after expiry. No naming permissions are created.

Supply `worktreeSafe` and `childrenSafe` independently as true (verified safe), false (known risk) or null/omitted (unknown). Strict and balanced reject malformed values.

For unenrolled chats, `--scan` treats an omitted, null, blank or ID-only `currentTitle` as untitled. The same host and thread must pass all checks, including an explicit archived state on readback. A title appearing, disappearing or changing during verification stops the run for that chat. Enrolled chats require a matching title throughout archive cleanup. This preserves the manual-edit check. Cleanup never generates a title, so an untitled archive has no keywords for `$search` to match.

For an individual watch, use `enroll` → `plan` → `check` → desktop change → `confirm`. Use `forget` to remove the local record. Neither a proposal nor a successful check changes Codex by itself.

For enrolled previews include both thread IDs to inspect the saved keyword and PR binding. Starting with 0.2.1, copy the `proposalId` from your own plan into both `check` and `confirm`. A failed safety check consumes that proposal. Never reuse another run's ID. Let older pending proposals expire before upgrading. The empty `.lock` files are intentional. Only an active operating system lock blocks another worker.

## Experiments

The [ten-round implementation review](review.md) records the synthetic cases, fixes and remaining limitations.

In the [14-chat owner comparison](../experiments/naming/full-five/OWNER.md), DeepSeek averaged 4.14/5 and the existing sidebar titles averaged 2.79. DeepSeek also scored worse on three of the five titles the owner already liked. This motivated the keep decision. The study measured title preference for one person. It did not test this plugin's exact prompt, the keep decision or how quickly people could find a chat.

See the [30-chat blinded comparison](../experiments/naming/full-five/RESULTS.md), [original short-context study](../experiments/naming/RESULTS.md) and [reproduction instructions](../experiments/naming/README.md). The plugin runs independently of those experiments.

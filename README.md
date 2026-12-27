# Housekeeper

A Codex desktop plugin for finding old chats and retiring finished tasks. **Preview first. Manage only the chats you choose.**

Suppose you remember the project name and that you set it up from scratch. Three chats in the same repo might look like this in your sidebar.

```text
Parser — Initial setup
Parser — Handle escaped quotes
Parser — Stream large files
```

The default title combines a recognizable keyword with the task that distinguishes this chat. You can fix the keyword yourself. Housekeeper uses the opening prompt and up to five recent exchanges so a final “thanks” has less chance of displacing the original task.

## Find an archived chat

In a new Codex desktop chat, type **`$search`** and select **Search** with the hint **Search titles of archived chats**. Add a few title words such as `parser setup` and send. If you send the skill without keywords, it shows a usage hint.

Codex registers the skill as `housekeeper:search`. The [desktop guide](https://learn.chatgpt.com/docs/app/slash-commands) also describes skills in the slash menu, but some builds show Housekeeper only in the `$` picker. The plugin doesn't register a standalone `/search` command.

Housekeeper searches archived titles, including chats archived before installation. You don't need an API key or an enrolled chat to search.

Both `Parser — Initial setup` and `Set up CSV parser` match a search for `parser`. Add `setup` to narrow the results to the first title. Words can appear in any order. Exact titles and matching phrases come first, with recent updates breaking ties.

The skill returns titles, dates and chat links. It leaves the chats archived. It never searches conversation text or calls DeepSeek. This is a separate skill, so the built-in Search chats box stays unchanged.

From a checkout with a current Codex CLI you can also run the [local helper](plugins/housekeeper/skills/search/scripts/search.py).

```sh
python plugins/housekeeper/skills/search/scripts/search.py "parser setup"
```

## Try the naming demo

From the repository root, run the offline demo with Python 3.10 or newer. The plugin uses the standard library.

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py --demo
```

This formats a [synthetic chat](plugins/housekeeper/skills/tidy-chats/example.json) three ways. It needs no key, writes no state and reads no Codex chats.

| Mode | Example |
| --- | --- |
| `hybrid` (default) | Parser — Handle escaped quotes |
| `keywords` | Parser · CSV · Quotes |
| `latest` | Handle escaped quotes |

## Install in Codex

Run these commands with the Codex CLI and Python 3.10 or newer available. If you're developing from a local checkout, replace `kmiao03/codex-housekeeper` with `.` in the first command.

```sh
codex plugin marketplace add kmiao03/codex-housekeeper
codex plugin add housekeeper@codex-housekeeper
```

Restart Codex desktop if the skill hasn't appeared. The desktop handles chat access and changes. Installing the plugin starts no monitor and enrolls no chats.

1. **Set your key once.** Provide `DEEPSEEK_API_KEY` in your environment. On Windows you can use the user environment variable even if Codex is already open. Ask Housekeeper to check its status. This checks key availability locally without showing the key or making a request. Keep credentials out of chats, files in this repo and plugin config.
2. **Preview a title.** For example, “Use $tidy-chats to preview this chat with DeepSeek. You may send screened text for this preview. Keep Parser as the project keyword. Don't change the chat.”
3. **Manage a specific chat.** From a separate control chat, identify an idle target by link or ID. For example, “Enroll this chat. I confirm its automatic title is ‘Build a CSV parser’. Keep Parser as the keyword. Bind it to github.com/example/parser/pull/42.” Use your own exact title and canonical PR URL.
4. **Optionally schedule checks.** For example, “Check that enrolled chat every morning at 9. You may use DeepSeek on screened exchanges and apply improved titles. Archive it after the bound PR has merged and the checks pass.” The desktop scheduler must be available. Verify the watch was created. To stop, cancel the watch and ask Housekeeper to forget the target.

Enrollment, sending text, changing titles, archiving and scheduling are separate permissions. You can request just a preview, or a watch that only checks for a merge. A watch handles one target and applies at most one change per run.

## Configuration

Defaults work without a file. To create a private editable copy, run the following command once.

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py init
```

The command prints the path and preserves any existing file. The default is `~/.config/codex-housekeeper/config.json`. Set `HOUSEKEEPER_HOME` to an absolute directory to relocate both config and state. Use the same directory in the terminal, desktop app and scheduler.

You can override just a few [defaults](plugins/housekeeper/skills/tidy-chats/config.example.json). For example, to show the repo and PR number, wait for five new turns between evaluations and disable inactivity archiving, use this configuration.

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
| Pinned, busy, unread, scheduled, pending follow-up, or at risk of losing worktrees or dependent chats | Skip archiving. Missing safety evidence also blocks archiving. |

Timers establish eligibility. Changes happen only on invocation or at the next authorized scheduled check. Archive checks require the relevant desktop metadata and, for a PR, GitHub access. A host that cannot establish safety may keep skipping a chat.

**Finding archived work.** In Codex for Windows 26.1218.6710.0, ordinary Search chats excludes archived local sessions. Use `$search` to search archived titles. If the desktop won't open an archived link, use [Settings → Archived chats](https://learn.chatgpt.com/docs/app/settings) to restore it. To keep every chat available to normal search, set both archive timers to `preserve` or request a rename-only watch.

## What protects a manual title?

The desktop interface doesn't reliably identify who set a title. Housekeeper therefore requires explicit confirmation of the current automatic title before enrollment. It saves a hash of that title and updates the hash only after a verified rename. A manual flag or observed title mismatch pauses management, even if a later check sees the old name again. There is no override in config.

The skill rechecks the target just before writing. A simultaneous edit between that check and the desktop write is still possible because those are separate operations. The planner itself never edits a chat. See the [desktop workflow](plugins/housekeeper/skills/tidy-chats/SKILL.md) for the full procedure.

## Data and cost

Authorize a particular watch once and the skill applies your chosen policy on each run. There is no need to edit each prompt. Installation and a key alone don't start a watch. Use `supplied` to avoid the extra transfer to DeepSeek.

| `naming.redaction` | What happens before the request |
| --- | --- |
| `minimal` (default) | Masks recognized credentials, including common API keys, authorization headers, passwords, private key blocks and URLs with embedded credentials. Preserves ordinary URLs, email addresses, project paths and identifiers. |
| `strict` | Adds masking for URLs, email addresses, common absolute paths and long identifiers. Choose this to retain the earlier, more restrictive behavior. |
| `off` | Sends the selected text unchanged, **including any credentials or personal data in it**. |

For example, save `{"naming":{"redaction":"strict"}}` in your private config. Redaction uses patterns and may miss secrets. No setting guarantees anonymity. All modes keep the same limits on which messages are included, and generated sidebar titles still go through separate checks.

DeepSeek requests may incur API charges. A normal naming request includes the opening prompt, recent pairs, current title, optional keyword and mode. First mode sends only the opening prompt and mode. The planner requires `--allow-deepseek` for a request. CLI `preview` without that flag shows the outgoing context locally. Keep this output private. Run `python plugins/housekeeper/skills/tidy-chats/scripts/plan.py status` from a checkout to check the mode and key availability without reading any chats.

The plugin keeps per-chat state under `managed/` in its private directory. Records can contain title hashes, the chosen keyword, PR binding, timing, turn counts and a pending title. The planner does not store the conversation or key. Proposals expire after ten minutes and require a fresh check. The desktop and scheduler have their own history. Keep private state outside this checkout.

## Development and evidence

```sh
python -m unittest discover -s tests -v
```

Tests use temporary directories, synthetic chats and a simulated DeepSeek API. The [planner](plugins/housekeeper/skills/tidy-chats/scripts/plan.py) takes one UTF-8 JSON snapshot on stdin. Its lifecycle is `enroll` → `plan` → `check` → desktop change → `confirm`. Use `forget` to remove the local record. Neither a proposal nor a successful check changes Codex by itself.

For enrolled previews include both thread IDs to inspect the saved keyword and PR binding. Starting with 0.2.1, copy the `proposalId` from your own plan into both `check` and `confirm`. A failed safety check consumes that proposal. Never reuse another run's ID. Let older pending proposals expire before upgrading. The empty `.lock` files are intentional. Only an active operating system lock blocks another worker.

The [ten-round implementation review](docs/review.md) records the synthetic cases, fixes and remaining limitations.

In the [14-chat owner comparison](experiments/naming/full-five/OWNER.md), DeepSeek averaged 4.14/5 and the existing sidebar titles averaged 2.79. DeepSeek also scored worse on three of the five titles the owner already liked. This motivated the keep decision. The study measured title preference for one person. It did not test this plugin's exact prompt, the keep decision or how quickly people could find a chat.

See the [30-chat blinded comparison](experiments/naming/full-five/RESULTS.md), [original short-context study](experiments/naming/RESULTS.md) and [reproduction instructions](experiments/naming/README.md). The plugin runs independently of those experiments.

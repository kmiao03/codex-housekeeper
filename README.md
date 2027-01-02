# ![Codex Housekeeper — a cat sweeps old chats into an archive as a programmer struggles under the pile](assets/housekeeper.png)

<p align="center"><strong>English</strong> · <a href="README_ZH.md">简体中文</a></p>

## About

Housekeeper keeps your Codex sidebar tidy. **Enable daily cleanup once** and it checks existing and future chats across your available Codex hosts. No per-chat enrollment or API key is needed for archiving. You can also search archived titles and preview better names.

## Installation

Run these commands with the Codex CLI. The bundled scripts use Python 3.10+ and its standard library.

```sh
codex plugin marketplace add kmiao03/codex-housekeeper
codex plugin add housekeeper@codex-housekeeper
```

## Quick start

**Try a read-only preview first.** In a new Codex desktop chat, select `$tidy-chats` and send this request.

> Preview cleanup. Show counts and reasons only. Don't archive, rename or schedule anything.

Here’s an example using synthetic chats.

```text
12 chats checked · 5 eligible · 7 skipped
3 pinned · 2 unread · 2 busy
No changes made.
```

A preview checks available hosts and may read recent activity and PR status. It never sends text to DeepSeek. [What the scan checks](docs/guide.md#preview-cleanup)

**To turn on daily cleanup**, send a separate request with `$tidy-chats`.

> Enable daily auto-archive for all my Codex chats at 9 am local time. Keep current rules and leave titles alone.

Check that Codex confirms the local schedule is active. Installation alone doesn't start it. Keep the setup chat available. To stop, pause or delete the automation in Codex. For a single pass, ask `$tidy-chats` to “clean up my inactive chats once” instead.

**Find an archived chat**

1. Type `$search` and select **Search** with the hint **Search titles of archived chats**.
2. Send the skill on its own for a usage hint, even if your archive is empty. To search, add words from a title in any order. For example, `parser setup` matches **Parser — Initial setup**.
3. Open a result using its chat link. If the link won't open, look up the title in **Settings → Archived chats**.

Search works on chats archived before installation. It matches titles only, leaves chats archived and needs no DeepSeek key.

Select `$tidy-chats` and ask for the offline demo to try naming without a key. Compare **Parser — Handle escaped quotes** with **Parser · CSV · Quotes**.

[Set up naming, configure a watch, or change defaults](docs/guide.md)

## FAQ

**Why doesn't `/search` work?** Type `$` and choose **Search** (registered as `housekeeper:search`). Ctrl+K stays unchanged. If the skill is missing, restart Codex and open a new chat.

**What goes to DeepSeek?** DeepSeek previews and renames require `DEEPSEEK_API_KEY` in your environment and may incur charges. By default they send the opening prompt, up to five recent exchanges, the title, an optional keyword and the naming mode. An authorized watch can repeat this without asking again. Default masking leaves emails, paths and ordinary URLs visible and can miss secrets. [Privacy options](docs/guide.md#data-and-cost)

**Will it replace a title I wrote?** Cleanup never renames chats. To enable renaming, you first confirm the current automatic title for that chat. If it detects a manual edit later, it pauses management.

**Can it archive untitled chats?** Yes. Cleanup identifies chats by host and thread ID. Enrolled chats still need a matching title to protect manual edits. Untitled chats won't match a keyword search in `$search`.

**When does it archive a chat?** At the next scan after 7 days without activity for chats with no PR, or 24 hours after a verified pull request (PR) merge if work hasn't continued. Busy and scheduled chats stay put. Pinned and unread chats are protected by default. You can ask `$tidy-chats` to include unread chats while keeping pinned chats safe. **Balanced** skips known risks to managed worktrees and subagent chats. If Codex doesn't report those details, cleanup can still proceed. Codex may remove a managed worktree after taking a snapshot and archive spawned chats. Use `{"archive":{"dependency_policy":"strict"}}` to require verification, or `"off"` to skip these two checks. [All archive rules](docs/guide.md#configuration)

## Development

Run the demo and tests offline from the repository root.

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py --demo
python -m unittest discover -s tests -v
```

To test local changes in a fresh Codex profile, use `codex plugin marketplace add .` as the first installation command. Then run the second command as written.

[How the planner works](docs/guide.md#planner-and-verification) · [Naming experiment](experiments/naming/full-five/OWNER.md)

## Contributing

[Contribution guide](CONTRIBUTING.md) · [Report a security issue privately](SECURITY.md)

[Report an issue](https://github.com/kmiao03/codex-housekeeper/issues) with a synthetic example, expected result and actual result. For code changes, add or update tests and documentation. Run the suite before opening a pull request. Keep personal chat exports and keys out of reports and commits.

## License

Housekeeper is licensed under the [MIT License](LICENSE).

# ![Housekeeper](assets/housekeeper.svg)

<p align="center"><strong>English</strong> · <a href="README_ZH.md">简体中文</a></p>

## About

Housekeeper is a Codex desktop plugin for searching archived chat titles, previewing better names and archiving chats after a pull request (PR) merges.

**Installing Housekeeper doesn't change any chats or start a schedule.**

## Installation

Run these commands with the Codex CLI. The bundled scripts use Python 3.10+ and its standard library.

```sh
codex plugin marketplace add kmiao03/codex-housekeeper
codex plugin add housekeeper@codex-housekeeper
```

## Quick start

1. Open a new Codex desktop chat. Type `$search` and select **Search** with the hint **Search titles of archived chats**.
2. Send the skill on its own for a usage hint, even if your archive is empty. To search, add words from a title in any order. For example, `parser setup` matches **Parser — Initial setup**.
3. Open a result using its chat link. If the link won't open, look up the title in **Settings → Archived chats**.

Search works on chats archived before installation. It matches titles only, leaves chats archived and needs no DeepSeek key.

Select `$tidy-chats` and ask for the offline demo to try naming without a key. Compare **Parser — Handle escaped quotes** with **Parser · CSV · Quotes**.

[Set up naming, configure a watch, or change defaults](docs/guide.md)

## FAQ

**Why doesn't `/search` work?** Type `$` and choose **Search** (registered as `housekeeper:search`). Ctrl+K stays unchanged. If the skill is missing, restart Codex and open a new chat.

**What goes to DeepSeek?** DeepSeek previews and renames require `DEEPSEEK_API_KEY` in your environment and may incur charges. By default they send the opening prompt, up to five recent exchanges, the title, an optional keyword and the naming mode. An authorized watch can repeat this without asking again. Default masking leaves emails, paths and ordinary URLs visible and can miss secrets. [Privacy options](docs/guide.md#data-and-cost)

**Will it replace a title I wrote?** Housekeeper asks you to confirm that the current title was generated automatically before it manages a chat. If it detects a manual edit later, it pauses management.

**When does it archive a chat?** Only on request or during an authorized watch. The defaults are 24 hours after a verified PR merge or 7 days of inactivity for chats with no PR. An unmerged PR, an unread reply or a failed safety check blocks archiving.

## Development

Run the demo and tests offline from the repository root.

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py --demo
python -m unittest discover -s tests -v
```

To test local changes in a fresh Codex profile, use `codex plugin marketplace add .` as the first installation command. Then run the second command as written.

[How the planner works](docs/guide.md#planner-and-verification) · [Naming experiment](experiments/naming/full-five/OWNER.md)

## Contributing

[Report an issue](https://github.com/kmiao03/codex-housekeeper/issues) with a synthetic example, expected result and actual result. For a fix, include a regression test and run the suite before opening a pull request. Keep personal chat exports and keys out of reports and commits.

## License

Housekeeper is licensed under the [MIT License](LICENSE).

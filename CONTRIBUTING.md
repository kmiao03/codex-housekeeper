# Contributing to Housekeeper

Describe the behavior someone should see. For a bug, include the smallest synthetic example that reproduces it. For anything sensitive, see [SECURITY.md](SECURITY.md).

## Local checks

Use Python 3.10 or newer. From the repository root, run these offline checks with the standard library.

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py --demo
python -m unittest discover -s tests -v
```

The demo exercises naming with a bundled example. To check archive preview specifically, run `python -m unittest discover -s tests -k archive_preview -v`. The tests use temporary directories. Never point them at real conversations or copy personal chat exports into a fixture.

## Changes

- Add a regression test that shows the previous failure. For a policy change, check both an eligible chat and a protected chat. Confirm preview leaves existing state untouched.
- Update the relevant [skill](plugins/housekeeper/skills), [guide](docs/guide.md) and both READMEs when behavior changes. See the [planner contract](docs/planner.md) for snapshot fields.
- In your PR, describe any change to permissions or data leaving the machine. Mention untested behavior. The [workflow](.github/workflows/checks.yml) runs the offline suite on Windows and Linux.

For a desktop check, use a separate Codex profile with synthetic chats. From the repository root run `codex plugin marketplace add .`, then `codex plugin add housekeeper@codex-housekeeper`. Try a cleanup preview first.

# Housekeeper development

- Keep cleanup, naming and search permissions separate. A cleanup preview must never create state, issue a proposal or call a naming provider.
- Use [the contributor guide](CONTRIBUTING.md) for local checks and [the planner contract](docs/planner.md) for archive changes. Keep private user data out of fixtures, logs and screenshots.

- For every code change, add or update automated tests covering the affected behavior. Include regression cases for bug fixes and use synthetic chats.
- Update the relevant documentation in the same change. Keep the English and Simplified Chinese READMEs, guide and skill instructions consistent when behavior changes.
- Run `python -m unittest discover -s tests -v` from the repository root and report any tests you could not verify.

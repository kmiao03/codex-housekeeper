# Housekeeper development

- For every code change, add or update automated tests covering the affected behavior. Include regression cases for bug fixes and use synthetic chats.
- Update the relevant documentation in the same change. Keep the English and Simplified Chinese READMEs, guide and skill instructions consistent when behavior changes.
- Run `python -m unittest discover -s tests -v` from the repository root and report any tests you could not verify.

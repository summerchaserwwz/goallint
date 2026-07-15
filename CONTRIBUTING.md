# Contributing

GoalLint keeps its public interface small and its output deterministic.

Before opening a pull request:

1. Add or update tests for observable behavior.
2. Run `PYTHONPATH=src python3 -m unittest discover -s tests -v`.
3. Run OpenAI's `quick_validate.py` from the Codex `skill-creator` skill when the bundled Skill
   changes.
4. Update both `README.md` and `README.zh-CN.md` for user-visible changes.
5. Do not add a runtime dependency without explaining why the standard library is insufficient.

Bug reports should include the command, sanitized input, actual output, expected output, Python
version, and Codex version when relevant.

# Codex goal compatibility

Use this note only when command behavior, budgets, limits, or lifecycle controls matter.

## Current contract

- `/goal <objective>` creates a persisted thread objective in supported Codex sessions.
- `/goal`, `/goal edit`, `/goal pause`, `/goal resume`, and `/goal clear` inspect or control it.
- Goal objectives are limited to 4,000 characters at the protocol seam.
- Current TUI builds can materialize oversized pasted objectives into an attachment file, but
  callers of the goal tool should still submit a bounded objective.
- A runtime token budget is a separate integer on `create_goal`. Objective prose cannot set it.
- The tool contract says to omit `token_budget` unless the user explicitly requests one.
- Completion requires `update_goal(status="complete")`; blocking has a repeated-blocker audit.

## Source anchors

- Goal lifecycle prompt:
  https://github.com/openai/codex/blob/main/codex-rs/prompts/templates/goals/continuation.md
- Goal tool schema:
  https://github.com/openai/codex/blob/main/codex-rs/ext/goal/src/spec.rs
- TUI commands and status display:
  https://github.com/openai/codex/blob/main/codex-rs/tui/src/goal_display.rs
- Objective limit and attachment handling:
  https://github.com/openai/codex/blob/main/codex-rs/tui/src/goal_files.rs

Recheck these sources when supporting a materially newer Codex release.

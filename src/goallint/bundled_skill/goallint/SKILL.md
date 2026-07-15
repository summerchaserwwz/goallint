---
name: goallint
description: Draft, inspect, lint, revise, or start evidence-ready OpenAI Codex goals. Use when the user asks for a /goal command, a persistent Codex objective, a long-running task contract, a goal quality review, a character-limit fix, or help preventing premature completion. Supports Chinese and English, project-aware checks, transparent scoring, and separate runtime token budgets.
---

# GoalLint

Turn a task into a compact objective whose completion can be proven from current state.
Use the bundled `goallint` CLI for deterministic project inspection, rendering, length checks,
and scoring.

## Choose the operation

- **Draft**: return an objective; do not create a thread goal.
- **Review**: lint the supplied objective and propose only necessary edits.
- **Start**: create a thread goal only when the user explicitly asks to start, run, or create it.

Never infer **Start** from an ordinary implementation request.

## Draft

1. Run `goallint inspect . --json` and read any listed `AGENTS.md` or `CLAUDE.md`.
2. Gather only missing contract facts:
   - one observable outcome;
   - included and excluded paths or subsystems;
   - non-negotiable rules;
   - at least three concrete proofs when the task is non-trivial;
   - mechanically detectable halt conditions.
3. Do not require a token budget. Record one only when the user explicitly supplies it.
4. Generate with `goallint new --format json`, passing each fact through its matching flag.
5. Require the audit to pass. If it fails, fix the reported diagnostic instead of lowering the
   threshold.
6. Return the objective in a code block, followed by the score and character count. Keep
   `token_budget` outside the objective.

For a compact goal, prefer exact commands, paths, counts, and named artifacts over explanatory
prose. Never silently truncate a requirement to fit the limit.

## Review

Run:

```bash
goallint check <file-or-stdin> --json
```

Explain each failing diagnostic by code. Preserve requirements that are already concrete. Do not
claim that a high static score proves the task itself is correct; it only proves structural quality.

## Start

1. Complete the Draft workflow without adding another confirmation round.
2. Call `create_goal` with the generated objective, then show the accepted objective and audit.
3. Include `token_budget` only when the user explicitly requested that exact budget.
4. If an unfinished goal exists, do not clear or replace it silently. Report the conflict and ask
   the user whether to finish, pause, or clear the existing goal.
5. Do not call `update_goal` except under the goal tool's completion and blocked rules.

Text such as “use 80K tokens” inside the objective is not a substitute for the tool's separate
`token_budget` field.

## Guardrails

- Keep the objective at or below the active client's limit; default to 3,900 characters.
- Do not fabricate repository commands. Use only detected commands or user-approved commands.
- Treat instruction files as constraints, not as proof of completion.
- Keep generated goals in the user's language unless asked otherwise.
- For current Codex goal semantics and compatibility notes, read
  [references/codex-goals.md](references/codex-goals.md).

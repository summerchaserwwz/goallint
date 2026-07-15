# GoalLint

[简体中文](./README.zh-CN.md) · English

GoalLint turns a software task into a compact, evidence-ready objective for OpenAI Codex. It is
both a dependency-free Python CLI and an installable Codex Skill.

It solves four practical problems:

- vague goals that are easy to declare complete too early;
- invented test commands that do not match the repository;
- objectives that exceed the 4,000-character protocol limit;
- token budgets written as prose but never applied to the actual goal runtime.

GoalLint is deterministic: the same contract and project facts produce the same objective, score,
and diagnostics.

## Quick start

Install directly from GitHub with Python 3.9+:

```bash
python3 -m pip install "git+https://github.com/summerchaserwwz/goallint.git"
```

Run the interactive builder inside a project:

```bash
goallint new
```

Or provide the contract in one command:

```bash
goallint new \
  --outcome "Add stable JSON output to the check command." \
  --include "src/goallint/" \
  --include "tests/" \
  --exclude "public interfaces outside GoalLint" \
  --rule "Keep the package dependency-free." \
  --evidence '`python -m unittest discover -s tests -v` exits 0.' \
  --evidence '`python -m goallint build examples/release.goal.json --format objective` exits 0.' \
  --evidence "README.md documents the JSON fields." \
  --halt "A backward-incompatible output change becomes necessary."
```

The command prints a paste-ready `/goal ...` objective and writes the score and character count to
stderr.

## Install the Codex Skill

```bash
goallint skill install
```

Start a new Codex task so the installed skill is discovered, then ask:

```text
Use $goallint to draft a goal for migrating the auth cache without changing its public interface.
```

To create a live goal instead of only drafting one, say so explicitly:

```text
Use $goallint to create and start this goal with a 60000 token budget.
```

The Skill validates the objective first, then sends the budget through Codex's separate
`token_budget` field.

## Why the budget is separate

Codex stores the objective and token budget as separate fields. Text such as “use 60K tokens”
inside the objective does not configure the runtime budget.

```bash
goallint new --outcome "..." --budget 60000 --format json
```

JSON output preserves both values:

```json
{
  "objective": "Outcome: ...",
  "token_budget": 60000,
  "characters": 742,
  "audit": { "passed": true, "score": 90 }
}
```

Plain `/goal` output cannot carry that separate field, so GoalLint prints a warning. Use the Codex
Skill when you want GoalLint to start a budgeted goal.

## Commands

| Command | Purpose |
|---|---|
| `goallint new` | Interactively or non-interactively draft and lint an objective |
| `goallint build goal.json` | Compile a versioned contract file |
| `goallint check goal.md` | Audit an existing objective; exit non-zero on failure |
| `goallint inspect .` | Show detected project types, instruction files, and checks |
| `goallint skill install` | Install the bundled Skill under `$CODEX_HOME/skills` |
| `goallint skill path` | Print the bundled Skill path |

Every command supports `--help`. Machine-facing operations support JSON output.

## Versioned contract

Store important goals as reviewable JSON:

```json
{
  "version": 1,
  "language": "en",
  "outcome": "Replace the legacy cache adapter without changing caller behavior.",
  "working_set": {
    "include": ["src/cache/", "tests/cache/"],
    "exclude": ["database schema", "HTTP routes"]
  },
  "kickoff": ["Read AGENTS.md and map current cache call sites."],
  "rules": ["Do not add a runtime dependency."],
  "evidence": [
    "`python -m unittest tests.cache -v` exits 0.",
    "Every existing cache call site uses the replacement adapter.",
    "docs/cache.md describes the final behavior."
  ],
  "halt_conditions": [
    "A caller requires behavior that conflicts with the documented contract."
  ],
  "token_budget": 60000
}
```

Compile it with:

```bash
goallint build examples/release.goal.json --format objective
```

GoalLint never silently truncates a contract. It first switches to a compact rendering; if the
result still exceeds the configured limit, it fails and reports the size of each section.

## Project-aware defaults

`goallint inspect` reads file names and manifests but does not execute project commands. It can
detect Python, Node.js, Go, Rust, Swift, Maven, and Gradle projects. It also reports root-level
`AGENTS.md` and `CLAUDE.md` files.

Only commands evidenced by the repository are suggested. Pass `--no-project-defaults` for a fully
manual contract.

## Scoring

The score is transparent and intentionally narrow:

| Dimension | Points |
|---|---:|
| Observable outcome | 20 |
| Bounded working set | 15 |
| Execution rules | 10 |
| Concrete evidence | 35 |
| Detectable halt conditions | 15 |
| Character-limit compliance | 5 |

Broad wording reduces the score. Diagnostics use stable IDs such as `GL102` (missing concrete
outcome), `GL105` (weak evidence), and `GL002` (character overflow).

A passing score means the objective is structurally auditable. It does not prove that the proposed
implementation is correct.

## Codex compatibility

GoalLint is tested with Codex CLI 0.135.0 and defaults to 3,900 characters, leaving a small safety margin below Codex's current 4,000
character objective limit. Current Codex TUI builds can materialize oversized pasted objectives as
attachment files, but bounded objectives remain portable across the TUI and goal tool.

The behavior is verified against OpenAI's public source:
[goal tool schema](https://github.com/openai/codex/blob/main/codex-rs/ext/goal/src/spec.rs),
[continuation audit](https://github.com/openai/codex/blob/main/codex-rs/prompts/templates/goals/continuation.md),
and [objective file handling](https://github.com/openai/codex/blob/main/codex-rs/tui/src/goal_files.rs).

## Development

```bash
git clone https://github.com/summerchaserwwz/goallint.git
cd goallint
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m goallint inspect . --json
```

The core package has no runtime dependencies. See [CONTRIBUTING.md](./CONTRIBUTING.md) for the
change checklist.

## License

MIT

---
name: actant-ledger
description: "Keep a single append-only TSV evidence trail (actant-ledger.tsv) for long-running or unattended work, audited by a cross-vendor model against the real session transcript before handoff."
---

# Actant Ledger

Replace heavyweight multi-file JSON state machines with **one canonical, append-only TSV file** (`actant-ledger.tsv`) that humans can read directly on GitHub or in a terminal.

## Format

Six tab-separated columns, one line per decision or checkpoint. `evidence` is a **pointer only** (commit SHA, `file:line`, test command/log path), never a paragraph.

```text
ts	stage	decision	why	evidence	result
2026-12-15T00:10:00Z	plan	split auth refactor into 3 slices with locked integration test	keep worker context clean and prevent test weakening	tests/test_auth_contract.py	ready
2026-12-15T00:22:00Z	codeflow	reverted slice-2 after 2 consecutive test failures	circuit breaker triggered; avoid patching in dirty context	git diff archived, tests/test_auth_contract.py	reverted
2026-12-15T00:40:00Z	check	cross-vendor judge found swallowed TimeoutError in retry loop	reproduced with minimal timeout script	src/client.py:88	revise
```

Use `scripts/ledger_log.py` to append safely (handles timestamps, strips stray tabs/newlines, neutralizes formula injection):

```bash
python3 scripts/ledger_log.py actant-ledger.tsv \
  --stage check \
  --decision "verified slice-2 fix" \
  --why "timeout now raises loudly" \
  --evidence "commit 4a1b2c3, pytest tests/test_client.py" \
  --result "pass"
```

View in terminal with `python3 scripts/ledger_log.py actant-ledger.tsv --show`.

## Rules

- **Local by default:** Keep `actant-ledger.tsv` untracked unless the task is large enough that a reviewer needs the audit trail committed.
- **Append-only:** Never edit or delete earlier rows. If an earlier decision or claim turns out wrong, append a new row that supersedes it.
- **Log checkpoints, not noise:** Record forks, slice completions, circuit-breaker resets, verified check findings, and final handoff.
- **Multi-run boundary:** When a new session appends to an existing ledger, log a `start` row first naming this run/session ID.

## Cross-Vendor Trail Audit (Before Handoff)

Before handing back a long or unattended run, spawn a read-only subagent on a **model from another vendor** (using the `check judge` pool from `actant-setup`). Have it compare `actant-ledger.tsv` against the actual git history / command outputs / session transcript and flag:
- Rows marked `pass` or `tests green` with weak, missing, or unrun evidence.
- Verification steps skipped or silently softened.
- Risky shortcuts (scope creep, unapproved fallbacks, papering over symptoms).

End the final handoff message with an `Attention` block:

```text
Attention (reviewed by <model>):
- <row/file pointer and concrete flag, or "No flags">
```

## Durable Memory Promotion (Human-Approved Only)

Do not silently edit `AGENTS.md`, `CLAUDE.md`, or repo-wide rules. If a run uncovered a durable lesson backed by direct evidence, propose the exact 1–2 line rule at handoff and write it **only after explicit user approval**.

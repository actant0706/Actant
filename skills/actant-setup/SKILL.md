---
name: actant-setup
description: "Configure Actant's cross-model roles (battle reviewers and check judge) for Claude Code, Cursor, Codex, or any subagent-capable harness. Use for /actant-setup or changing Actant's model choices."
---

# Actant Setup

Write a lightweight 2-role model configuration file so `actant-battle`, `actant-check`, and `actant-ledger` can dispatch cross-vendor subagents without hardcoding any MCP server.

## Target File by Harness

- **Cursor:** `~/.cursor/rules/actant-models.mdc` (include `alwaysApply: true` frontmatter)
- **Claude Code:** `~/.claude/rules/actant-models.md`
- **Codex / OpenCode / other harnesses:** `~/.agents/actant-models.md`

## Steps

### 1. Detect Available Models

Enumerate the real model slugs your harness accepts when spawning a subagent (Cursor `Task`, Claude Code `Agent`, Codex `spawn_agent`, OpenCode `task`). Never write a slug you have not verified is available.

Classify each slug's **vendor family** to enforce cross-vendor independence:
- `claude-*` / `anthropic-*` -> `anthropic`
- `gpt-*` / `o1-*` / `o3-*` / `o4-*` / `codex-*` -> `openai`
- `gemini-*` -> `google`
- Other slugs -> text before the first hyphen.

### 2. Pick Defaults for the Two Roles

- **`battle reviewers` (2–3 entries):** Prefer at least two distinct vendor families so adversarial plan/design review does not share one model's blind spots.
- **`check judge` (ordered pool, 1–3 entries):** Used to pick **one** read-only judge from a vendor **different from the parent/executor model**. Order by preference.

If only one vendor is available in the current environment, allow `inherit-parent` and record `# mode: single-vendor-fallback` so `actant-battle` and `actant-check` explicitly warn `Single-vendor fallback (reduced independence)` instead of failing silently.

### 3. Confirm and Write

Show the proposed mapping to the user and confirm before writing. Write the file idempotently:

```text
# Actant cross-model configuration. Delete a line to use defaults.
# `inherit-parent` runs on the parent chat model (never qualifies as cross-vendor judge).
battle reviewers: <model-vendor-a>, <model-vendor-b>
check judge: <model-vendor-b>, <model-vendor-c>
```

For Cursor (`~/.cursor/rules/actant-models.mdc`), prepend:

```yaml
---
description: Actant cross-model reviewer and judge configuration
alwaysApply: true
---
```

### 4. Verify

Tell the user which file was written and whether true cross-vendor judging is active. Re-running `actant-setup` updates the file cleanly.

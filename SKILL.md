---
name: actant
description: "Skill-first anti-silent-failure and cross-model evidence gates for coding agents. Use any Actant skill standalone — no CLI init, no JSON state machine, no platform lock-in."
---

# Actant

Actant stops coding agents from silently faking success: hiding failures behind broad fallbacks, drifting during long-horizon edits, or self-approving unverified work.

Every skill below works **standalone**. Do not require `init`, state directories, or running all stages when the user only asked for one.

## Skills

| Skill | When to Use | Core Mechanism |
| --- | --- | --- |
| `actant-setup` | Configure cross-model roles once | Writes a 2-role model sheet (`battle reviewers`, `check judge`) using native subagents — no MCP lock-in |
| `actant-plan` | Frame a non-trivial task before coding | Falsifiable objective, 1 `Verification Strategy`, locked `Minimum Evidence For Done`, slice boundaries |
| `actant-battle` | Stress-test a plan or design before editing | Parallel multi-model adversaries in isolated read-only/worktree runs; only probe-proven blockers survive |
| `actant-codeflow` | Execute implementation without long-horizon drift | Fresh-context worker per slice, locked acceptance tests, `fallback_scan.py` diff gate, 2-strike circuit breaker |
| `actant-check` | Verify changes before claiming completion | Cross-vendor judge tries to break the diff; every finding must survive a rerun; executor never self-approves |
| `actant-ledger` | Keep a reviewable trail for long or unattended runs | Single append-only `actant-ledger.tsv` audited by a cross-vendor model against the real session transcript |

## Invariants

1. **No silent fallbacks.** Do not add bare `except:`, swallowed errors, compatibility shims, or best-effort defaults to make a failure disappear.
2. **No self-certified `pass`.** Strong completion claims require fresh runnable evidence and, whenever a second vendor is available, an independent cross-vendor `check judge`.
3. **No auto-chaining.** Recommend at most one explicit next skill after finishing a stage; wait for the human before crossing irreversible boundaries.
4. **Evidence over prose.** A review finding without a runnable command or probe output is dropped.

## Optional Helpers

- `scripts/fallback_scan.py` — zero-dependency Python scanner for silent fallbacks, locked-test edits, and slice scope violations (`--git-diff --diff-only --fail-on-findings`).
- `scripts/ledger_log.py` — cross-platform helper to append or display `actant-ledger.tsv`.
- **ML repositories:** When auditing PyTorch, HuggingFace, or benchmark code inside `actant-check`, optionally pair with Actant Lab's [`ml-pitfall-audit`](https://github.com/actant0706/ml-pitfall-audit).

---
name: actant-battle
description: "Cross-model empirical adversarial review for a plan, design, or diff before implementation. Spawns parallel adversaries; only findings proven by a real probe or command survive."
---

# Actant Battle

Adversaries try to break a plan, design, or proposed change **before** implementation locks in the wrong shape. A finding survives only when grounded in real repo inspection or a runnable probe. Do not apply fixes.

## Preconditions

Require a plan, design, or target diff in the conversation or workspace. If none exists, stop and recommend `actant-plan`.

## 1. Frame the Intent

Restate the objective, allowed scope, and `Minimum Evidence For Done` in 2–4 plain sentences. If the intent is ambiguous, clarify with the user before fanning out.

## 2. Fan Out to Cross-Model Adversaries

Read `battle reviewers` from the Actant model sheet (`~/.cursor/rules/actant-models.mdc`, `~/.claude/rules/actant-models.md`, or `~/.agents/actant-models.md`). If no sheet exists, use 2 distinct vendor models available in your harness; if only one vendor exists, run 2 independent subagents and mark `Single-vendor fallback (reduced independence)`.

- For a **code/diff target**, give each adversary its own isolated `git worktree` (copying uncommitted changes into it) so probes never pollute the main working tree.
- For a **plan/design target**, spawn each adversary as a read-only subagent with workspace access.

Spawn all adversaries in parallel with this brief:

> Break this plan/change before we invest in it. Focus on:
> 1. Unfalsifiable objectives or weak/missing baselines.
> 2. Hidden silent-fallback or swallowed-error risks.
> 3. Wrong assumptions about the current codebase, interfaces, or data shapes.
> 4. Whether `Minimum Evidence For Done` actually proves the claim or leaves a loophole.
>
> **Hard rule:** Every claim about existing code or behavior MUST be backed by a command you actually ran (e.g. `rg`, a probe script, or test output) with exact `file:line` and printed output. Leave out anything you did not run or verify. Do not comment on style, naming, or speculative future-only risks. `No blockers` is a valid result.

## 3. Verify and Filter (Parent Agent)

Do not trust adversary claims blindly. For every reported blocker:
1. Rerun its exact probe/command (or inspect the cited `file:line`).
2. Keep the finding only if the evidence holds and materially threatens the stated intent.
3. Drop unverified, style-only, or out-of-scope claims; merge duplicates that share a root cause.

## 4. Output Verdict

Return exactly one verdict: `proceed`, `revise-and-proceed`, or `block`.

```text
Reviewed by: <comma-separated adversary models>
Verdict: <proceed | revise-and-proceed | block>

Verified Blockers:
- [<model(s)>] <title> — Command: `<cmd>` | Observed: <output> | Impact: <why it breaks intent>

Required Plan Delta (if revise-and-proceed):
- <concrete change to plan, slices, or Minimum Evidence>

Dropped:
- <model>: <N> dropped (<brief reason: unverified / style / out-of-scope>)
```

Recommend at most one next explicit action (`actant-codeflow` for `proceed`, plan revision for `revise-and-proceed`/`block`). Do not auto-chain.

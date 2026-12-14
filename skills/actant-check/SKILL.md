---
name: actant-check
description: "Cross-vendor evidence gate before claiming completion. Spawns an independent judge from another model vendor to break the diff; every finding must survive a runnable reproduction."
---

# Actant Check

Verify an implementation or artifact target with fresh runnable evidence and an independent cross-vendor judge.

**Hard invariant:** The model that implemented the change **never self-certifies `pass`** when a second vendor is available.

## Preconditions

Require a concrete diff, changed files, or artifact target. If none exists, stop and recommend `actant-codeflow`.

## 1. Collect Fresh Direct Evidence & Scan for Silent Fallbacks

Run and capture fresh outputs (never cite stale runs from earlier turns):
1. Target verification commands from `Minimum Evidence For Done` (tests, CLI runs, evals, metrics).
2. Deterministic fallback & scope scan on the changed surface:
   ```bash
   python3 scripts/fallback_scan.py --git-diff --diff-only --format md
   ```
3. **ML repository extension (optional):** When auditing PyTorch, HuggingFace, training, or benchmark code, run Actant Lab's [`ml-pitfall-audit`](https://github.com/actant0706/ml-pitfall-audit) skills/scanner as an additional evidence input.

## 2. Dispatch Cross-Vendor Judge

Read `check judge` from the Actant model sheet (`~/.cursor/rules/actant-models.mdc`, `~/.claude/rules/actant-models.md`, or `~/.agents/actant-models.md`).
- Select the **first real model slug from a vendor different from the executor/parent model** (e.g. if Claude implemented, pick Gemini or OpenAI; `inherit-parent` never qualifies as cross-vendor).
- If no second vendor is available, spawn a fresh read-only subagent with zero implementation history and explicitly mark `Single-vendor fallback (reduced independence)`.

Give the judge an isolated `git worktree` (with uncommitted changes copied in) and this brief:

> You are an independent verifier. Try to break this change against the stated intent and `Minimum Evidence For Done`. Specifically hunt for:
> 1. **Silent failures / fallbacks:** swallowed exceptions, silent downgrades, ignored return values, or unlogged compatibility shims.
> 2. **Evidence gaps:** claims not actually exercised by the tests/commands that were run, or tests that mock away the real bug.
> 3. **Behavioral regressions:** edge cases or contract violations that break the stated intent.
>
> **Hard rule:** Prove every finding with a real run against the code (failing test, minimal repro script, or command output showing wrong behavior). Report title, exact command, observed output, and expected output. Omit anything you did not run (no style, naming, or speculative advice). `No verified findings` is a valid result.

## 3. Rerun and Filter Findings (Parent Agent)

For every finding returned by the judge:
1. Rerun the exact reproduction command against the real tree.
2. Keep the finding only when the failure reproduces and violates the stated intent.
3. Drop unverified or non-reproducing claims and list them under `Dropped`.

## 4. Verdict Output

Return exactly one result: `pass`, `revise`, or `fail`. If direct validation could not run, never output `pass` — state `Validation Not Run Reason`.

```text
Reviewed by: <judge model> (<cross-vendor | single-vendor-fallback>)
Verdict: <pass | revise | fail>
Fallback Scan: <CLEAR | N findings>
Evidence Sufficient For Claim: <yes | no>

Verified Findings:
- <title> — Command: `<cmd>` | Observed: <output> | Expected: <output>

Remaining Unverified:
- <explicit gap or "None">

Dropped:
- <N> dropped (<reason>)
```

Recommend at most one next explicit action (`actant-ledger` for handoff/memory if `pass`, or targeted fix in `actant-codeflow` if `revise`/`fail`). Do not auto-chain.

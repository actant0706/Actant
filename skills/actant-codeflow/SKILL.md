---
name: actant-codeflow
description: "Execute approved implementation slices without long-horizon degradation or silent fallbacks. Uses fresh-context workers per slice, locked acceptance tests, deterministic diff scanning, and a 2-strike circuit breaker."
---

# Actant Codeflow

Implement the approved slice(s) while mechanically preventing long-horizon context drift, silent fallbacks, and test weakening.

## Preconditions

Require a clear objective, allowed write scope, and `Verification Strategy` (from `actant-plan` or the user's prompt). If a prior `actant-battle` returned `block` or an unapplied `revise-and-proceed`, stop and fix the plan first.

## 4 Anti-Degradation Mechanisms

### 1. Fresh-Context Micro-Slices (Prevent Context Pollution)

For multi-slice or long-horizon tasks, **do not implement everything in one accumulating conversation**:
- Keep the parent session thin: it holds only the plan, slice boundaries, and `actant-ledger.tsv`.
- Dispatch **one fresh, short-lived worker subagent per slice** (when your harness supports subagents). Give each worker ONLY:
  - the single slice goal
  - exact files to read
  - exact allowed write scope
  - exact locked paths it must NOT edit
  - exact verification command to run
- Never run parallel writers with overlapping write scopes. Discard the worker context once its slice merges or fails.

### 2. Mechanical Hard Gates (Do Not Rely on Prompt Memory)

1. **Lock acceptance tests / probes first:** Under `test-first` or `tracer-first`, write and confirm the failing acceptance test or probe before implementing. Pass those test paths to `--forbid-path` so workers cannot weaken or delete assertions to make failures disappear.
2. **Run `fallback_scan.py` on every slice diff before accepting it:**
   ```bash
   python3 scripts/fallback_scan.py --git-diff --diff-only \
     --allow-scope <slice-prefix> \
     --forbid-path <locked-test-path> \
     --fail-on-findings
   ```
   If the scan exits non-zero (bare `except:`, swallowed `Exception`, silent `ImportError` shim, discarded `strict=False`, locked-test edit, or out-of-scope edit), **reject the slice** and fix or declare the exact reason with user-visible behavior and test coverage.

### 3. 2-Strike Circuit Breaker (Stop Tunnel-Vision Hacks)

Long-horizon degradation shows up as patching around the same failure repeatedly.
- If a slice's verification command fails **2 consecutive times**, **STOP immediately**.
- Do NOT keep patching in the same dirty context.
- Record a `blocked` or `reverted` row in `actant-ledger.tsv` (if active), preserve or reset the failed diff, and either:
  - spawn a **brand-new worker** with a clean context to re-diagnose the root cause from scratch, OR
  - stop and escalate to the human / `actant-battle` to re-examine the premise.

### 4. Mid-Flight Cross-Model Checkpoint

For tasks with 3+ slices, do not wait until the very end to run `actant-check`. After every major milestone (or every 2–3 slices), run a lightweight read-only cross-vendor diff check on the accumulated `git diff` + test output to catch drift early.

## Output Summary

```text
Slice: <goal>
Changed Files: <list>
Fallback & Scope Scan: <CLEAR | findings resolved>
Verification Command: `<exact cmd>` -> <exit code & key output>
Not Yet Verified Here: <what belongs to actant-check>
```

Recommend `actant-check` as the next explicit action. Do not auto-chain or self-certify `pass`.

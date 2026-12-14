---
name: actant-plan
description: "Frame a non-trivial engineering or research task into a falsifiable plan with a single Verification Strategy, locked Minimum Evidence For Done, and clean micro-slices. Use before coding."
---

# Actant Plan

Turn an open-ended request into a falsifiable, slice-bounded plan.

**Boundary:** Planning does not edit implementation code, configs, or tests. If the user asks to jump straight to code while key assumptions are unresolved, surface the gap first.

## Required Plan Sections

Keep the plan compact and concrete. Every plan must include:

1. **Objective (falsifiable):** What concrete behavior or metric changes, and how we would know it failed.
2. **Baseline:** Current state inspected from real files, tests, or metrics (name exact paths/commands, or state `missing`).
3. **Verification Strategy (pick exactly one primary family):**
   - `test-first`: Write failing acceptance test(s) first, lock them, then implement.
   - `test-alongside`: Build implementation and targeted tests together per slice.
   - `tracer-first`: Build a thin end-to-end smoke/tiny-run path before broadening.
   - `lighter-checks`: Static check, CLI run, or artifact inspection (for docs/config/non-code work).
4. **Minimum Evidence For Done:** Exact commands, assertions, or metrics that must pass fresh after the final edit.
5. **Locked Acceptance Paths (optional):** Test or contract files that implementation workers are forbidden to weaken or edit.
6. **Micro-Slices:** Break multi-file or long-horizon work into small, independently verifiable slices. For each slice, state:
   - goal (one sentence)
   - allowed write scope (exact directory/file prefixes)
   - slice verification command
7. **Non-Goals & Forbidden Fallbacks:** What this task will NOT touch, and which failure modes must raise loudly instead of falling back.

## Fixed Output Block

```text
Verification Strategy: <test-first | test-alongside | lighter-checks | tracer-first>
Minimum Evidence For Done:
- <exact command or measurable check>
Locked Paths: <none | comma-separated paths>
Slices:
1. <goal> | scope: <paths> | verify: <command>
```

## Context-Grounded Questioning (When Ambiguous)

Inspect the codebase first; never ask what you can read from files. If a real design fork remains that would change the first slice, ask **one question at a time** with your recommended `Best Current Answer` first and a brief tradeoff per option. Stop questioning once remaining uncertainty can safely be logged as a non-goal.

## Handoff

Recommend at most one next explicit action (usually `actant-battle` for risky/multi-slice work, or `actant-codeflow` for small local changes). Do not auto-chain.

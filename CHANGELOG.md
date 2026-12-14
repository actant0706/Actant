# Changelog

All notable changes to Actant are documented in this file.

## [v0.7.0] - 2026-12-15

### Breaking / Architecture Shift
- **Skill-First rewrite:** Removed the mandatory CLI initialization (`actant init` / `start-run` / `finish`) and 10-file `.actant/` JSON state machine from the default workflow. Every skill now works standalone as plain Markdown (`SKILL.md`).
- Archived the `v0.6` CLI, references, docs, and schema-v5 state machine under `legacy/v0.6/`.

### Added
- **`actant-setup`:** 2-role cross-vendor model configuration (`battle reviewers`, `check judge`) using native harness subagents (Claude Code, Cursor, Codex) with no MCP lock-in.
- **`actant-battle` (cross-model empirical upgrade):** Parallel multi-model adversarial review with isolated runs, mandatory runnable probe/command evidence, parent-agent rerun verification, and explicit `Dropped` accounting.
- **`actant-codeflow` (4 anti-degradation mechanisms):** Fresh-context micro-slice workers, locked acceptance tests (`--forbid-path`), deterministic `fallback_scan.py` diff gating, 2-strike circuit breaker, and mid-flight cross-model checkpoints.
- **`actant-check` (cross-vendor judge upgrade):** Prohibits executor self-certified `pass` when a second vendor is available; independent worktree verification with mandatory reproduction reruns and optional `ml-pitfall-audit` integration for ML repos.
- **`actant-ledger`:** Single append-only `actant-ledger.tsv` evidence trail with cross-vendor transcript auditing before handoff.
- **Cross-platform zero-dependency scripts:** `scripts/fallback_scan.py` (with `--git-diff`, `--diff-only`, `--allow-scope`, `--forbid-path`, `--fail-on-findings`) and `scripts/ledger_log.py`, backed by unit tests in `tests/test_v07_scripts.py`.

## [v0.6.0] - 2026-07-07

- Initial alpha release with human-gated workflow harness, Python CLI (`actantctl.py`), schema-v5 `.actant/` state files, and run-local fallback audit.

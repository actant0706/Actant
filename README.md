# Actant

[![CI](https://github.com/actant0706/Actant/actions/workflows/test.yml/badge.svg)](https://github.com/actant0706/Actant/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/actant0706/Actant)](https://github.com/actant0706/Actant/releases)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-green.svg)](LICENSE)

**Stop coding agents from silently faking success.**

Lightweight Markdown skills for **cross-model adversarial review**, **anti-degradation micro-slice execution**, and **runnable-evidence verification gates**. Zero framework lock-in, zero required CLI, zero JSON state machine — works out of the box with **Claude Code**, **Cursor**, **Codex CLI**, and any agent that reads `SKILL.md`.

---

## Why Actant Exists

Coding agents rarely fail loudly. In long-horizon engineering and research tasks, they fail quietly:

- **Context degradation:** After 20+ turns of noisy errors, the agent forgets early constraints and starts patching symptoms instead of root causes.
- **Silent fallbacks:** It hides broken paths behind `except Exception: pass`, broad compatibility shims, or `load_state_dict(strict=False)`.
- **Self-certified `pass`:** The same model that wrote the bug grades its own homework, weakens tests, or declares success without fresh runnable proof.

---

## How Actant Differs

| Dimension | Plain Coding Agent / Prompt Packs | Autonomous Loops (e.g. ARIS) | Heavy Workflow CLIs | **Actant (`v0.7`)** |
| --- | --- | --- | --- | --- |
| **Core Job** | Write code fast | Run end-to-end autonomously while you sleep | Enforce multi-file JSON state machines | **Stop silent failures, long-horizon drift, and fake verification** |
| **During Implementation** | Single accumulating context; drifts on long tasks | High autonomy; catches issues mostly post-hoc | Manual CLI ceremony before every turn | **Fresh-context worker per slice + locked tests + `diff` scan + 2-strike circuit breaker** |
| **Review Independence** | Same model self-reviews | Cross-model review (often coupled to specific MCP) | Single model checklist | **Cross-vendor judge via native subagents (no MCP lock-in); executor never self-approves** |
| **Signal-to-Noise** | Style nitpicks & speculative advice | Long prose critiques | Gate-file bookkeeping | **Probe-or-drop rule: every finding must survive a rerun; unverified claims go to `Dropped`** |
| **Setup Friction** | Low | Low (Markdown skills) | High (OS-specific CLI + init) | **1 minute: pure Markdown skills, any skill works standalone, Windows/macOS/Linux** |

> **Complementary to ARIS:** ARIS optimizes for letting agents run autonomously; Actant optimizes for keeping high-stakes engineering and research honest — before coding, mid-flight, and before handoff.

---

## The 6 Standalone Skills

Every skill works **on its own**. Want only cross-vendor verification on an existing branch? Run `actant-check` directly — no `init`, no state folder, no full pipeline required.

| Stage | Skill | What It Mechanically Enforces |
| --- | --- | --- |
| **Setup** | `actant-setup` | Maps `battle reviewers` and `check judge` to your harness's native subagents (no MCP lock-in) |
| **Before Coding** | `actant-plan` | Falsifiable objective, 1 `Verification Strategy`, locked `Minimum Evidence For Done`, micro-slices |
| **Before Coding** | `actant-battle` | Parallel multi-model adversaries in isolated runs; **only probe-proven blockers survive** |
| **During Coding** | `actant-codeflow` | Fresh-context worker per slice + locked acceptance tests + `fallback_scan.py` diff gate + **2-strike circuit breaker** |
| **Before Done** | `actant-check` | **Cross-vendor judge** tries to break the diff in an isolated worktree; every finding must survive a rerun; executor never self-approves |
| **Handoff** | `actant-ledger` | Single append-only `actant-ledger.tsv` audited by a cross-vendor model against the real session transcript |

---

## 1-Minute Quickstart

### 1. Install the Markdown skills

Clone this repo and point Claude Code, Cursor, or Codex CLI at `SKILL.md` / `skills/` (or copy `skills/actant-*` into your agent's skills directory):

```bash
git clone https://github.com/actant0706/Actant.git
```

Optional one-time model setup (configures cross-vendor `battle reviewers` and `check judge`):

> Run `actant-setup` to configure my available models for cross-vendor battle and check.

### 2. Use any skill standalone

- **Stress-test a plan before coding:** *"Run `actant-battle` on this plan."*
- **Verify a branch before claiming done:** *"Run `actant-check` on my current diff."*
- **Run a multi-slice task without long-horizon drift:** *"Plan with `actant-plan`, then execute slice by slice with `actant-codeflow`."*

### 3. Optional zero-dependency scripts (Windows / macOS / Linux)

Gate silent fallbacks, locked acceptance tests, and slice scope mechanically on any `git diff`:

```bash
python3 scripts/fallback_scan.py --git-diff --diff-only \
  --allow-scope src/ \
  --forbid-path tests/acceptance/ \
  --fail-on-findings
```

Append or view a single-file TSV evidence ledger:

```bash
python3 scripts/ledger_log.py actant-ledger.tsv \
  --stage check \
  --decision "verified retry timeout fix" \
  --why "TimeoutError now raises loudly instead of returning None" \
  --evidence "src/client.py:88, pytest tests/test_client.py" \
  --result "pass"

python3 scripts/ledger_log.py actant-ledger.tsv --show
```

---

## Actant Lab Ecosystem

Actant is the flagship repo of **Actant Lab** — engineering reliability and anti-silent-failure skills for AI engineering and ML research:

| Repository | Role |
| --- | --- |
| **[`actant0706/Actant`](https://github.com/actant0706/Actant)** | Flagship cross-model adversarial review, anti-degradation codeflow, and runnable-evidence gates (this repo) |
| **[`actant0706/ml-pitfall-audit`](https://github.com/actant0706/ml-pitfall-audit)** | Specialized ML auditing skills & AST pre-scanner for PyTorch, HuggingFace, and benchmark silent bugs (pluggable into `actant-check`) |

---

## Self-Check Tests

Run the cross-platform script test suite (Python 3.10+, stdlib only):

```bash
python3 -m unittest discover -s tests -v
```

---

## Changelog & Legacy v0.6

- See [CHANGELOG.md](CHANGELOG.md) for release history.
- The earlier `v0.6` Python CLI and schema-v5 `.actant/` state machine are archived under [`legacy/v0.6/`](legacy/v0.6/).

## License

Apache-2.0. See [LICENSE](LICENSE).

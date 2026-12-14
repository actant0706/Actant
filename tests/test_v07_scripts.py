from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALLBACK_SCAN = ROOT / "scripts" / "fallback_scan.py"
LEDGER_LOG = ROOT / "scripts" / "ledger_log.py"


class FallbackScanTests(unittest.TestCase):
    def _run_scan(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(FALLBACK_SCAN), *args],
            cwd=str(cwd or ROOT),
            capture_output=True,
            text=True,
            check=False,
        )

    def test_detects_silent_fallbacks_and_ignores_clean_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            buggy = tmp_path / "buggy.py"
            buggy.write_text(
                "\n".join(
                    [
                        "def a():",
                        "    try:",
                        "        return 1 / 0",
                        "    except:",
                        "        return 0",
                        "",
                        "def b(items):",
                        "    for x in items:",
                        "        try:",
                        "            work(x)",
                        "        except Exception:",
                        "            continue",
                        "",
                        "def c():",
                        "    try:",
                        "        import fast_op",
                        "    except ImportError:",
                        "        fast_op = None",
                        "",
                        "def d(model, state):",
                        "    model.load_state_dict(state, strict=False)",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            clean = tmp_path / "clean.py"
            clean.write_text(
                "\n".join(
                    [
                        "def ok(cfg, model, state):",
                        "    val = cfg.get('timeout', 30)",
                        "    try:",
                        "        return int(val)",
                        "    except ValueError:",
                        "        raise",
                        "    missing, unexpected = model.load_state_dict(state, strict=False)",
                        "    return missing, unexpected",
                        "",
                        "def ok_mkdir(p):",
                        "    try:",
                        "        p.mkdir()",
                        "    except FileExistsError:",
                        "        pass",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            res = self._run_scan(str(buggy), "--root", str(tmp_path), "--format", "json", "--fail-on-findings")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            kinds = {item["kind"] for item in payload["findings"]}
            self.assertIn("bare-except", kinds)
            self.assertIn("broad-except-swallow", kinds)
            self.assertIn("compat-import-shim", kinds)
            self.assertIn("silent-strict-false", kinds)

            res_clean = self._run_scan(str(clean), "--root", str(tmp_path), "--format", "json", "--fail-on-findings")
            self.assertEqual(res_clean.returncode, 0, res_clean.stdout)
            clean_payload = json.loads(res_clean.stdout)
            self.assertEqual(clean_payload["count"], 0)

    def test_git_diff_scope_and_locked_path_gating(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "src").mkdir()
            (repo / "tests").mkdir()
            (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "tests" / "test_contract.py").write_text("assert True\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)

            # Modify locked test file and add a bare except in src/app.py
            (repo / "src" / "app.py").write_text("x = 1\ntry:\n    y = 2\nexcept:\n    pass\n", encoding="utf-8")
            (repo / "tests" / "test_contract.py").write_text("assert 1 == 1\n", encoding="utf-8")

            res = self._run_scan(
                "--root",
                str(repo),
                "--git-diff",
                "--diff-only",
                "--allow-scope",
                "src",
                "--forbid-path",
                "tests/test_contract.py",
                "--format",
                "json",
                "--fail-on-findings",
            )
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            kinds = {item["kind"] for item in payload["findings"]}
            self.assertIn("bare-except", kinds)
            self.assertIn("locked-file-modified", kinds)
            self.assertIn("scope-violation", kinds)


class LedgerLogTests(unittest.TestCase):
    def test_append_sanitize_and_show(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "actant-ledger.tsv"
            res = subprocess.run(
                [
                    sys.executable,
                    str(LEDGER_LOG),
                    str(ledger),
                    "--stage",
                    "check",
                    "--decision",
                    "=HYPERLINK(\"bad\")\twith\nnewline",
                    "--why",
                    "-leading dash",
                    "--evidence",
                    "src/app.py:12",
                    "--result",
                    "pass",
                    "--ts",
                    "2026-12-15T00:00:00Z",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            lines = ledger.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(lines[0], "ts\tstage\tdecision\twhy\tevidence\tresult")
            cols = lines[1].split("\t")
            self.assertEqual(len(cols), 6)
            self.assertTrue(cols[2].startswith("'="))
            self.assertNotIn("\n", cols[2])
            self.assertTrue(cols[3].startswith("'-"))

            show = subprocess.run(
                [sys.executable, str(LEDGER_LOG), str(ledger), "--show"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(show.returncode, 0, show.stderr)
            self.assertIn("src/app.py:12", show.stdout)


if __name__ == "__main__":
    unittest.main()

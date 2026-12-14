#!/usr/bin/env python3
"""Zero-dependency silent-fallback and scope-boundary scanner for Actant v0.7."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


FALLBACK_LANGUAGE_RE = re.compile(
    r"\b(silent\s+fallback|compatibility\s+shim|legacy\s+shim|best[- ]effort|ignore\s+error|ignored\s+error)\b",
    re.IGNORECASE,
)

NARROW_PASS_EXCEPTIONS = frozenset(
    {
        "FileExistsError",
        "FileNotFoundError",
        "KeyError",
        "ProcessLookupError",
        "StopIteration",
    }
)

IGNORED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".mypy_cache",
        ".pytest_cache",
        "dist",
        "build",
    }
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    message: str


def normalize_rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _is_broad_exception(exc_type: ast.expr | None) -> bool:
    if exc_type is None:
        return True
    if isinstance(exc_type, ast.Name):
        return exc_type.id in {"Exception", "BaseException"}
    if isinstance(exc_type, ast.Tuple):
        return any(_is_broad_exception(elt) for elt in exc_type.elts)
    return False


def _is_narrow_pass_exception(exc_type: ast.expr | None) -> bool:
    if isinstance(exc_type, ast.Name):
        return exc_type.id in NARROW_PASS_EXCEPTIONS
    if isinstance(exc_type, ast.Tuple):
        return bool(exc_type.elts) and all(
            isinstance(elt, ast.Name) and elt.id in NARROW_PASS_EXCEPTIONS
            for elt in exc_type.elts
        )
    return False


def _is_import_error(exc_type: ast.expr | None) -> bool:
    if isinstance(exc_type, ast.Name):
        return exc_type.id in {"ImportError", "ModuleNotFoundError"}
    if isinstance(exc_type, ast.Tuple):
        return any(_is_import_error(elt) for elt in exc_type.elts)
    return False


def _handler_raises(node: ast.ExceptHandler) -> bool:
    return any(isinstance(sub, ast.Raise) for sub in ast.walk(node))


def _is_pass_only_body(body: list[ast.stmt]) -> bool:
    if not body:
        return True
    for stmt in body:
        if isinstance(stmt, ast.Pass):
            continue
        if (
            isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Constant)
            and stmt.value.value is Ellipsis
        ):
            continue
        return False
    return True


def _is_placeholder_expr(expr: ast.expr | None) -> bool:
    if expr is None:
        return True
    if isinstance(expr, ast.Constant):
        return expr.value in (None, False, 0, 0.0, "")
    if isinstance(expr, (ast.List, ast.Tuple, ast.Set)) and not expr.elts:
        return True
    if isinstance(expr, ast.Dict) and not expr.keys:
        return True
    return False


def _handler_swallows_broadly(node: ast.ExceptHandler) -> str | None:
    if _handler_raises(node):
        return None
    if _is_pass_only_body(node.body):
        return "broad exception handler swallows failure with pass"
    for stmt in node.body:
        if isinstance(stmt, ast.Continue):
            return "broad exception handler silently skips item with continue"
        if isinstance(stmt, ast.Return) and _is_placeholder_expr(stmt.value):
            return "broad exception handler returns a default placeholder"
    return "broad exception handler continues without re-raising"


def _scan_python_ast(text: str, rel: str) -> list[Finding]:
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError:
        return []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                findings.append(Finding(rel, node.lineno, "bare-except", "bare except handler hides failures"))
                continue

            if _is_import_error(node.type) and not _handler_raises(node):
                findings.append(
                    Finding(
                        rel,
                        node.lineno,
                        "compat-import-shim",
                        "ImportError handler silently falls back without raising",
                    )
                )
                continue

            if _is_broad_exception(node.type):
                reason = _handler_swallows_broadly(node)
                if reason:
                    findings.append(Finding(rel, node.lineno, "broad-except-swallow", reason))
                continue

            if _is_pass_only_body(node.body) and not _is_narrow_pass_exception(node.type):
                findings.append(
                    Finding(rel, node.lineno, "except-pass", "exception handler swallows error with pass")
                )

        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            func = call.func
            if isinstance(func, ast.Attribute) and func.attr == "load_state_dict":
                for kw in call.keywords:
                    if (
                        kw.arg == "strict"
                        and isinstance(kw.value, ast.Constant)
                        and kw.value.value is False
                    ):
                        findings.append(
                            Finding(
                                rel,
                                call.lineno,
                                "silent-strict-false",
                                "load_state_dict(strict=False) discards missing/unexpected keys",
                            )
                        )
    return findings


def _scan_text_lines(text: str, rel: str) -> list[Finding]:
    findings: list[Finding] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if FALLBACK_LANGUAGE_RE.search(line):
            findings.append(
                Finding(
                    rel,
                    lineno,
                    "fallback-language",
                    "explicit silent-fallback or compatibility-shim language",
                )
            )
    return findings


def scan_file(path: Path, root: Path, allowed_lines: set[int] | None = None) -> list[Finding]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="utf-8", errors="ignore")
    rel = normalize_rel(path, root)
    findings = _scan_text_lines(text, rel)
    if path.suffix == ".py":
        findings.extend(_scan_python_ast(text, rel))
    if allowed_lines is not None:
        findings = [f for f in findings if f.line in allowed_lines]
    return findings


def iter_files(paths: Iterable[Path]) -> list[Path]:
    result: list[Path] = []
    for p in paths:
        if p.is_file():
            result.append(p)
        elif p.is_dir():
            for child in sorted(p.rglob("*")):
                if any(part in IGNORED_DIRS for part in child.parts):
                    continue
                if child.is_file() and child.suffix in {".py", ".ts", ".tsx", ".js", ".jsx", ".sh", ".go", ".rs"}:
                    result.append(child)
    return result


def _parse_git_diff_added_lines(diff_text: str) -> dict[str, set[int]]:
    added: dict[str, set[int]] = {}
    current_file: str | None = None
    current_line = 0
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            added.setdefault(current_file, set())
        elif line.startswith("@@ "):
            match = re.search(r"\+(\d+)(?:,(\d+))?", line)
            if match:
                current_line = int(match.group(1))
        elif current_file is not None:
            if line.startswith("+") and not line.startswith("+++"):
                added[current_file].add(current_line)
                current_line += 1
            elif line.startswith("-") and not line.startswith("---"):
                continue
            else:
                current_line += 1
    return added


def collect_git_diff_targets(root: Path, base: str | None) -> tuple[list[Path], dict[str, set[int]]]:
    cmd = ["git", "-C", str(root), "diff", "--unified=0"]
    if base:
        cmd.append(base)
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "git diff failed")
    added_map = _parse_git_diff_added_lines(proc.stdout)
    files: list[Path] = []
    for rel in sorted(added_map):
        candidate = root / rel
        if candidate.is_file():
            files.append(candidate)
    return files, added_map


def check_scope_rules(
    rel_paths: Iterable[str],
    allow_scopes: list[str],
    forbid_paths: list[str],
) -> list[Finding]:
    findings: list[Finding] = []
    norm_allow = [s.rstrip("/") for s in allow_scopes]
    norm_forbid = [s.rstrip("/") for s in forbid_paths]
    for rel in sorted(set(rel_paths)):
        for forbidden in norm_forbid:
            if rel == forbidden or rel.startswith(forbidden + "/"):
                findings.append(
                    Finding(
                        rel,
                        1,
                        "locked-file-modified",
                        f"modified locked path '{forbidden}' (acceptance tests/contracts are read-only)",
                    )
                )
        if norm_allow and not any(rel == a or rel.startswith(a + "/") for a in norm_allow):
            findings.append(
                Finding(
                    rel,
                    1,
                    "scope-violation",
                    f"modified file outside approved slice scope ({', '.join(norm_allow)})",
                )
            )
    return findings


def format_markdown(findings: list[Finding]) -> str:
    if not findings:
        return "Actant Fallback & Scope Scan: CLEAR (0 findings)\n"
    lines = [
        f"Actant Fallback & Scope Scan: {len(findings)} finding(s)",
        "",
        "| File:Line | Kind | Detail |",
        "| --- | --- | --- |",
    ]
    for f in findings:
        lines.append(f"| `{f.path}:{f.line}` | `{f.kind}` | {f.message} |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan changed files or paths for silent fallbacks and slice scope violations."
    )
    parser.add_argument("paths", nargs="*", help="Files or directories to scan.")
    parser.add_argument(
        "--git-diff",
        nargs="?",
        const="",
        default=None,
        metavar="BASE",
        help="Scan modified files from git diff (working tree if BASE omitted, or diff against BASE).",
    )
    parser.add_argument(
        "--diff-only",
        action="store_true",
        help="With --git-diff, report findings only on added/modified lines.",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Repository root directory (default: current directory).",
    )
    parser.add_argument(
        "--allow-scope",
        action="append",
        default=[],
        help="Approved path prefix for the current slice (repeatable).",
    )
    parser.add_argument(
        "--forbid-path",
        action="append",
        default=[],
        help="Locked path prefix that must not be modified (repeatable, e.g. tests/acceptance).",
    )
    parser.add_argument(
        "--format",
        choices=("md", "json"),
        default="md",
        help="Output format (default: md).",
    )
    parser.add_argument(
        "--fail-on-findings",
        action="store_true",
        help="Exit with code 1 when any finding is reported.",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    findings: list[Finding] = []
    scanned_rels: list[str] = []

    if args.git_diff is not None:
        base = args.git_diff or None
        try:
            files, added_map = collect_git_diff_targets(root, base)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        for path in files:
            rel = normalize_rel(path, root)
            scanned_rels.append(rel)
            allowed_lines = added_map.get(rel) if args.diff_only else None
            findings.extend(scan_file(path, root, allowed_lines=allowed_lines))
    else:
        raw_paths = [Path(p) if Path(p).is_absolute() else root / p for p in (args.paths or ["."])]
        for path in iter_files(raw_paths):
            rel = normalize_rel(path, root)
            scanned_rels.append(rel)
            findings.extend(scan_file(path, root))

    findings.extend(check_scope_rules(scanned_rels, args.allow_scope, args.forbid_path))
    findings.sort(key=lambda f: (f.path, f.line, f.kind))

    if args.format == "json":
        print(
            json.dumps(
                {
                    "status": "findings" if findings else "clear",
                    "count": len(findings),
                    "findings": [asdict(f) for f in findings],
                },
                indent=2,
            )
        )
    else:
        print(format_markdown(findings), end="")

    if args.fail_on_findings and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Append-only TSV evidence ledger helper for Actant v0.7 (cross-platform, zero deps)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys


HEADER = ("ts", "stage", "decision", "why", "evidence", "result")
FORMULA_PREFIXES = ("=", "+", "-", "@")


def sanitize_cell(value: str) -> str:
    cleaned = " ".join(value.replace("\t", " ").splitlines()).strip()
    if cleaned and cleaned[0] in FORMULA_PREFIXES:
        cleaned = "'" + cleaned
    return cleaned


def append_row(
    logfile: Path,
    stage: str,
    decision: str,
    why: str,
    evidence: str,
    result: str,
    ts: str | None = None,
) -> str:
    logfile.parent.mkdir(parents=True, exist_ok=True)
    if not logfile.exists() or logfile.stat().st_size == 0:
        logfile.write_text("\t".join(HEADER) + "\n", encoding="utf-8")
    stamp = ts or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cells = [
        sanitize_cell(stamp),
        sanitize_cell(stage),
        sanitize_cell(decision),
        sanitize_cell(why),
        sanitize_cell(evidence),
        sanitize_cell(result),
    ]
    row = "\t".join(cells) + "\n"
    with logfile.open("a", encoding="utf-8") as fh:
        fh.write(row)
    return row


def format_table(logfile: Path) -> str:
    if not logfile.exists():
        return f"(no ledger at {logfile})\n"
    rows = [line.split("\t") for line in logfile.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        return f"(empty ledger at {logfile})\n"
    num_cols = max(len(r) for r in rows)
    widths = [0] * num_cols
    for r in rows:
        for idx, cell in enumerate(r):
            widths[idx] = max(widths[idx], len(cell))
    out: list[str] = []
    for idx, r in enumerate(rows):
        padded = [r[i].ljust(widths[i]) if i < len(r) else " " * widths[i] for i in range(num_cols)]
        out.append("  ".join(padded).rstrip())
        if idx == 0:
            out.append("  ".join("-" * w for w in widths))
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Append to or view an Actant TSV evidence ledger.")
    parser.add_argument("logfile", help="Path to ledger TSV (e.g. actant-ledger.tsv).")
    parser.add_argument("--show", action="store_true", help="Print the ledger as an aligned table.")
    parser.add_argument("--stage", help="Stage name (start, plan, battle, codeflow, check, ledger).")
    parser.add_argument("--decision", help="One-line summary of what was decided or done.")
    parser.add_argument("--why", help="Plain-spoken reason.")
    parser.add_argument("--evidence", help="Pointer only: commit SHA, file:line, command/artifact path.")
    parser.add_argument("--result", help="Outcome state (e.g. tests green, blocked, reverted, pass).")
    parser.add_argument("--ts", default=None, help="Optional ISO8601 UTC timestamp override.")
    args = parser.parse_args(argv)

    logfile = Path(args.logfile)
    if args.show:
        print(format_table(logfile), end="")
        return 0

    missing = [name for name in ("stage", "decision", "why", "evidence", "result") if not getattr(args, name)]
    if missing:
        print(f"error: missing required arguments: {', '.join('--' + m for m in missing)}", file=sys.stderr)
        return 2

    append_row(
        logfile=logfile,
        stage=args.stage,
        decision=args.decision,
        why=args.why,
        evidence=args.evidence,
        result=args.result,
        ts=args.ts,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

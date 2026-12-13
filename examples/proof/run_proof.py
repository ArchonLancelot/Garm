#!/usr/bin/env python3
"""Garm proof artifact: recall against a real failure bank.

Runs four checks against the 44 dossiers in ./bank — the actual bank
from a two-month, 70-pass attack on the Baillie-PSW pseudoprime
problem (unsolved; every dossier is a dead end that was filed so it
would not be retried). Nothing here is staged: the dossiers are
verbatim, the queries are paraphrases an agent might issue before
retrying an approach, and each check asserts the verdict recall
actually returns. If a check fails, this script says so and exits 1.

Usage:
    pip install garm-memory
    python3 run_proof.py

Stdlib only. No network, no model calls.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BANK = HERE / "bank"

# (label, query, bank, expected verdict, expected top dossier or None)
CHECKS = [
    (
        "Cold start: empty bank, solver idea",
        "feed the certified equations to an off-the-shelf integer "
        "programming solver and let it search",
        None,  # empty temp bank
        "UNCOVERED",
        None,
    ),
    (
        "Same idea, real bank (paraphrased query)",
        "feed the certified equations to an off-the-shelf integer "
        "programming solver and let it search",
        BANK,
        "COVERED",
        "2026-11-25-generic-ulam-solvers-dead",
    ),
    (
        "A different dead end: split-prime gcd filter",
        "split prime gcd filter usable primes Lucas Fermat",
        BANK,
        "COVERED",
        "2026-11-25-split-prime-gcd-one-two-filter",
    ),
    (
        "Genuinely novel idea: honesty check",
        "train neural network to predict pseudoprime factors",
        BANK,
        "THIN",  # served but flagged weak — never a fake COVERED
        None,
    ),
]


def garm_invocation() -> tuple[list[str], dict[str, str]] | None:
    """How to run garm, or None if it is not available at all."""
    exe = shutil.which("garm")
    if exe:
        return [exe], dict(os.environ)
    # Running from a repo clone without installing: the package lives
    # at the repo root, two levels up from examples/proof/.
    repo_root = HERE.parents[1]
    if (repo_root / "garm" / "cli.py").is_file():
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(
            p for p in (str(repo_root), env.get("PYTHONPATH", "")) if p)
        return [sys.executable, "-m", "garm.cli"], env
    return None


def recall(query: str, bank: Path,
           invocation: tuple[list[str], dict[str, str]]) -> str:
    cmd, env = invocation
    result = subprocess.run(
        [*cmd, "recall", "--task", query, "--dir", str(bank),
         "--top", "2", "--no-coverage-log"],
        capture_output=True, text=True, timeout=60, env=env,
    )
    return (result.stdout + result.stderr).strip()


def verdict_of(output: str) -> str:
    if "no dossiers found" in output:
        return "UNCOVERED"
    for line in output.splitlines():
        if line.startswith("verdict:"):
            return line.split()[1]
    return "UNKNOWN"


def main() -> int:
    invocation = garm_invocation()
    if invocation is None:
        print("garm is not installed, so there is nothing to check yet.\n"
              "Install it first, then re-run:\n\n"
              "    pip install garm-memory\n"
              "    python3 run_proof.py")
        return 2
    print(f"Bank: {BANK} ({len(list(BANK.glob('*.md')))} dossiers)\n")
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "empty-bank"
        empty.mkdir()
        for label, query, bank, expected, top in CHECKS:
            output = recall(query, bank or empty, invocation)
            verdict = verdict_of(output)
            ok = verdict == expected and (top is None or top in output)
            failures += 0 if ok else 1
            print(f"[{'PASS' if ok else 'FAIL'}] {label}")
            print(f"  query:    {query}")
            print(f"  expected: {expected}"
                  + (f", top: {top}" if top else ""))
            first = output.splitlines()[0] if output else "(no output)"
            print(f"  got:      {first}\n")
    if failures:
        print(f"{failures} check(s) FAILED — recall did not behave "
              "as this artifact claims. Please report it.")
        return 1
    print("All checks passed: covered dead ends surface before a "
          "retry, an empty bank says so, and a novel idea is flagged "
          "THIN instead of dressed up as covered.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

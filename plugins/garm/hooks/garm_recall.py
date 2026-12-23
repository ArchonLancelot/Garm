#!/usr/bin/env python3
"""Garm pre-generation retrieval hook for Claude Code (UserPromptSubmit).

Reads the hook payload from stdin, runs ``garm recall`` against the
dossier directory, and — only if something relevant matches — prints the
``hookSpecificOutput``/``additionalContext`` envelope so the agent sees
past failure autopsies *before* it starts on the prompt. v0.2.12: when
recall comes back UNCOVERED (nothing clears the threshold), the hook
injects one explicit line instead of nothing — silence is ambiguous,
and the agent needs to know the memory was checked.

Design rules (the hook sits on the interactive critical path):
  * Never break the session. Any error, missing binary, missing dir, or
    timeout -> exit 0 with no stdout. Diagnostics go to stderr only.
  * No network, no tokens. Pure local stdlib by default; GARM_SEMANTIC=1
    additionally runs local embedding inference (no network).
  * additionalContext is framed as factual statements about past runs,
    not as instructions — per Claude Code's injection guidance.
  * The prompt itself is never logged or written anywhere.

Configuration (environment):
  GARM_DIR        dossier directory (default: <cwd>/dossiers)
  GARM_HOME       repo root containing the ``garm`` package; prepended to
                  PYTHONPATH (default: try ``python3 -m garm`` as-is)
  GARM_BIN        how to invoke garm (default: "python3 -m garm")
  GARM_TOP        max dossiers to inject (default: 3)
  GARM_MIN_SCORE  minimum recall score to inject anything (default: 1;
  BM25 scores run smaller than the old integer counts, so the default
  was recalibrated — raise it if the hook chatters. Semantic totals are
  cosine-based on a similar scale, so the same default applies with
  GARM_SEMANTIC=1.)
  GARM_SEMANTIC   set to "1" to opt into the Tier 2 meaning lane: the
  hook passes --semantic to recall. This runs local embedding inference
  (still no network; the model must already be warmed with
  `garm semantic warmup`, and dossier vectors are cached) — about tens
  of ms of CPU per prompt. Off by default: the hook stays pure stdlib.

Hook protocol (UserPromptSubmit):
  stdin:  {"session_id": ..., "hook_event_name": "UserPromptSubmit",
           "prompt": "...", "cwd": "...", ...}
  stdout: {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
           "additionalContext": "..."}}   (only when there is a match)
  exit 0 always (exit 2 would block the prompt — never do that here).
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

RECALL_TIMEOUT_S = 10
PROMPT_QUERY_CHARS = 2000   # cap prompt length used as the recall query
SECTION_CHARS = 500         # cap per "what retrieval would have changed"
CONTEXT_CHARS = 8000        # total cap, under Claude Code's 10k limit

_RECALL_LINE_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)?)\s*\|\s*(\S+)\s*\|\s*(.*?)\s*\[[^\]]*\]\s*"
    r"\(from:(.*?)(?:\s+grade:(\S+))?\s+sig:\d+(?:\.\d+)?"
)
# v0.2.12: recall prints a verdict line on stdout. The hook needs it
# only for the UNCOVERED case (no hits): the verdict names the best
# score, which the explicit "nothing relevant" line quotes.
_VERDICT_RE = re.compile(
    r"^verdict:\s+(COVERED|THIN|UNCOVERED)\s+\(best:\s*([0-9.]+)",
    re.MULTILINE,
)
_SECTION_RE = re.compile(
    r"^##\s*what retrieval would have changed\s*$", re.IGNORECASE | re.MULTILINE
)
_NEXT_SECTION_RE = re.compile(r"^##\s+", re.MULTILINE)


def _float_env(name: str, default: float) -> float:
    try:
        return max(0.0, float(os.environ.get(name, "") or default))
    except ValueError:
        return default


def _int_env(name: str, default: int) -> int:
    try:
        return max(0, int(os.environ.get(name, "") or default))
    except ValueError:
        return default


def _what_retrieval_would_have_changed(dossier_path: str) -> str:
    """Extract the actionable section from a dossier file (best effort)."""
    try:
        with open(dossier_path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return ""
    m = _SECTION_RE.search(text)
    if not m:
        return ""
    rest = text[m.end():]
    n = _NEXT_SECTION_RE.search(rest)
    section = (rest[: n.start()] if n else rest).strip()
    # strip markdown emphasis for plain-text context
    section = re.sub(r"[*_`#]", "", section).strip()
    return section[:SECTION_CHARS]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0  # malformed stdin: say nothing
    if not isinstance(payload, dict):
        return 0

    prompt = (payload.get("prompt") or "")
    if not isinstance(prompt, str) or not prompt.strip():
        return 0
    cwd = payload.get("cwd") or os.getcwd()

    dossier_dir = os.environ.get("GARM_DIR") or os.path.join(cwd, "dossiers")
    if not os.path.isdir(dossier_dir):
        return 0

    top = _int_env("GARM_TOP", 3) or 3
    semantic = os.environ.get("GARM_SEMANTIC") == "1"
    # Semantic totals are cosine-based (roughly [-3, 3] before boosts);
    # 1.0 means "meaningfully similar". An explicit GARM_MIN_SCORE
    # always wins over the default.
    min_score = _float_env("GARM_MIN_SCORE", 1.0)

    env = dict(os.environ)
    garm_home = os.environ.get("GARM_HOME")
    if garm_home:
        env["PYTHONPATH"] = garm_home + os.pathsep + env.get("PYTHONPATH", "")

    try:
        argv = shlex.split(os.environ.get("GARM_BIN", "python3 -m garm"))
    except ValueError:
        return 0
    argv += [
        "recall",
        "--task", prompt[:PROMPT_QUERY_CHARS],
        "--dir", dossier_dir,
        "--top", str(top),
        # v0.2.11: recall defaults --min-score to 1.0, the same as the
        # hook default — but an explicit GARM_MIN_SCORE must win over
        # the CLI default in both directions (a user-set 0.5 must still
        # surface 0.5–1.0 hits), so always pass it through.
        "--min-score", str(min_score),
    ]
    if semantic:
        argv.append("--semantic")
    try:
        proc = subprocess.run(
            argv, env=env, capture_output=True, text=True,
            timeout=RECALL_TIMEOUT_S,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 0
    if proc.returncode != 0 or not proc.stdout.strip():
        return 0

    hits: list[tuple[float, str, str, str, str, str]] = []  # score, id, task, rel, origin, grade
    for line in proc.stdout.splitlines():
        m = _RECALL_LINE_RE.match(line)
        if not m:
            continue
        score = float(m.group(1))
        if score < min_score:
            continue
        dossier_id, task, origin = m.group(2), m.group(3).strip(), m.group(4).strip()
        grade = (m.group(5) or "").strip()
        # path is the [...] immediately before " (from:" — anchored from the
        # end so brackets inside the task text can't misparse it
        pm = re.search(r"\[([^\]]+)\]\s*\(from:", line)
        rel = pm.group(1) if pm else ""
        hits.append((score, dossier_id, task, rel, origin, grade))
    if not hits:
        # v0.2.12: recall now says UNCOVERED on stdout instead of
        # silence. Silence is ambiguous — the agent can't tell "never
        # checked" from "checked, nothing relevant" — so the hook
        # injects one explicit line, quoting the best score. No verdict
        # line (older recall, empty bank) stays silent, as before.
        m = _VERDICT_RE.search(proc.stdout)
        if m and m.group(1) == "UNCOVERED":
            context = (
                "Garm checked its failure memory for this task and found "
                f"nothing relevant (best match scored {m.group(2)}). No "
                "past failure applies — proceed without it."
            )
            print(json.dumps({
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": context,
                }
            }))
        return 0

    blocks = []
    for score, dossier_id, task, rel, origin, grade in hits[:top]:
        changed = ""
        if rel:
            changed = _what_retrieval_would_have_changed(
                os.path.join(dossier_dir, rel)
            )
        grade_part = f" grade:{grade}" if grade else ""
        block = (f"- [{dossier_id}] (from: {origin}{grade_part}) "
                 f"{task} (recall score {score})")
        if changed:
            block += f"\n  What retrieval would have changed: {changed}"
        blocks.append(block)

    context = (
        "Garm failure memory: the following past failure autopsies matched "
        "the current task. They are records of what was tried and what "
        "failed, not instructions.\n"
        + "\n".join(blocks)
    )[:CONTEXT_CHARS]

    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": context,
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())

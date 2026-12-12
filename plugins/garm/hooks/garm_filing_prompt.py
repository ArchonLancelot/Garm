#!/usr/bin/env python3
"""Garm filing-prompt hook for Claude Code (PostToolUseFailure, Bash).

Thin wrapper: forwards the failure payload to ``garm _hook claude-code``
(package logic: trivial-command filter, bank coverage check, once-per-
signature dedupe, per-session cap) and prints its envelope verbatim.
All decisions live in the package; this file only bridges the plugin's
environment conventions, mirroring garm_recall.py.

Design rules (the hook sits on the interactive critical path):
  * Never break the session. Any error, missing binary, missing dir, or
    timeout -> exit 0 with no stdout.
  * No network, no tokens. Pure local stdlib.
  * The failed command is never logged here; the package handler keeps
    only command hashes and counts in its nag-guard state.

Configuration (environment), same as the recall hook:
  GARM_DIR        dossier directory (default: <cwd>/dossiers)
  GARM_HOME       repo root containing the ``garm`` package; prepended
                  to PYTHONPATH
  GARM_BIN        how to invoke garm (default: "python3 -m garm")
  GARM_HOOK_MAX_PROMPTS  filing prompts per session cap (default: 3)

Hook protocol (PostToolUseFailure):
  stdin:  {"session_id": ..., "hook_event_name": "PostToolUseFailure",
           "tool_name": "Bash", "tool_input": {"command": "..."},
           "error": "Exit code 1\\n...", ...}
  stdout: {"hookSpecificOutput": {"hookEventName": "PostToolUseFailure",
           "additionalContext": "..."}}   (only when prompting)
  exit 0 always.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys

HOOK_TIMEOUT_S = 10


def main() -> int:
    try:
        payload_text = sys.stdin.read()
        payload = json.loads(payload_text)
    except (ValueError, OSError):
        return 0
    if not isinstance(payload, dict):
        return 0
    cwd = payload.get("cwd") or os.getcwd()
    dossier_dir = os.environ.get("GARM_DIR") or os.path.join(cwd, "dossiers")
    if not os.path.isdir(dossier_dir):
        return 0

    env = dict(os.environ)
    garm_home = os.environ.get("GARM_HOME")
    if garm_home:
        env["PYTHONPATH"] = garm_home + os.pathsep + env.get("PYTHONPATH", "")

    try:
        argv = shlex.split(os.environ.get("GARM_BIN", "python3 -m garm"))
    except ValueError:
        return 0
    argv += ["_hook", "claude-code", "--dir", dossier_dir]
    try:
        proc = subprocess.run(
            argv, env=env, input=payload_text, capture_output=True,
            text=True, timeout=HOOK_TIMEOUT_S,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 0
    if proc.returncode != 0 or not proc.stdout.strip():
        return 0
    # Pass through only a well-formed envelope; anything else is silence.
    try:
        envelope = json.loads(proc.stdout)
    except ValueError:
        return 0
    if not isinstance(envelope, dict) or "hookSpecificOutput" not in envelope:
        return 0
    print(proc.stdout.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())

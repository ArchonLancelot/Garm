"""``garm hook claude-code``: the filing-prompt hook (v0.2.17).

The autopsy tax is Garm's weak point: filing is deliberate work, and
nothing prompts the agent to do it after a failure, so a fresh bank
stays empty. This hook closes that loop for Claude Code:

- ``garm hook claude-code`` merges a ``PostToolUseFailure`` hook (matcher
  ``Bash|PowerShell`` — PowerShell is Claude Code's primary shell
  on Windows, where a Bash-only hook would never fire) into ``~/.claude/settings.json`` — same manners as
  ``garm connect``: backup before writing, atomic write, a different
  existing Garm hook is never replaced without ``--force``, an identical
  one is a no-op, ``--dry-run`` writes nothing. Other hooks in the file
  are left untouched.
- The hook handler itself is ``garm _hook claude-code --dir <bank>``
  (hidden subcommand). Claude Code pipes it the failure payload as JSON
  on stdin; it answers with a ``hookSpecificOutput.additionalContext``
  envelope — a factual note injected next to the failed tool result —
  or with silence. It never blocks, never errors visibly: exit 0 always.

When it prompts, and when it stays silent:

- Only Bash/PowerShell failures. Interrupts (the user cancelling) never prompt.
- Read-only/trivial commands (``ls``, ``grep``, ``git status``...) never
  prompt, and neither does ``garm`` itself.
- Before prompting, the hook checks the bank: if recall already reads
  COVERED for this failure's signature, the lesson is filed and the
  hook stays silent. It prompts only on THIN/UNCOVERED — the gaps.
- At most once per failure signature per session, capped per session
  (default 3, ``GARM_HOOK_MAX_PROMPTS``), so it cannot nag. State lives
  in ``hook-state.json`` beside the bank directory; it records command
  hashes and counts only, never command text or error output.

Stdlib only, no network, no tokens. The prompt text is phrased as a
factual statement about the bank, per Claude Code's additionalContext
guidance — imperative system-command phrasing trips its prompt-injection
defenses.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import dossier as D
from . import premise as PR
from . import retrieval as RU
from .connect import _atomic_write, _backup

HOOK_TOOLS = ("claude-code", "codex")
EVENT = "PostToolUseFailure"  # Claude Code
CODEX_EVENT = "PostToolUse"  # Codex has no failure event; the
# handler itself decides whether the Bash call failed.
DEFAULT_MAX_PROMPTS = 3
MIN_SCORE = 1.0  # matches recall's default and the recall hook
_STATE_SESSIONS_KEPT = 20
_COMMAND_CHARS = 200  # cap on the command quoted back in the prompt

# First-word commands whose failure is almost never a lesson worth
# filing: read-only inspection. Anything not listed here can prompt.
_TRIVIAL = frozenset({
    "ls", "cat", "head", "tail", "grep", "rg", "find", "echo", "printf",
    "pwd", "cd", "which", "type", "file", "stat", "wc", "du", "df",
    "env", "printenv", "date", "whoami", "hostname", "true", "false",
    "test", "[", "less", "more", "tree", "diff", "cmp", "md5sum",
    "sha256sum", "jq", "yq", "garm", "garm-mcp",
})
# PowerShell read-only cmdlets (matched case-insensitively — PowerShell
# is). Aliases like ls/cat/grep already sit in _TRIVIAL above.
_TRIVIAL_PS = frozenset({
    "get-childitem", "get-content", "select-string", "test-path",
    "get-location", "get-command", "get-help", "get-item",
    "get-itemproperty", "measure-object", "write-host", "write-output",
    "get-date", "get-host", "resolve-path", "get-filehash",
})
# git subcommands that only read.
_TRIVIAL_GIT = frozenset({
    "status", "log", "diff", "show", "branch", "remote", "rev-parse",
    "ls-files", "describe", "blame", "stash",  # stash list/show read;
    # a failed stash write prompting is harmless noise, accepted.
})

_EXIT_RE = re.compile(r"^Exit code (\d+)", re.MULTILINE)


class HookError(Exception):
    """A hook-install failure with a plain-language message."""


@dataclass
class HookResult:
    tool: str
    config_path: Path
    bank_dir: Path
    command: str
    status: str  # "installed" | "already-installed" | "dry-run"
    #              | "removed" | "not-installed"
    backup_path: Path | None = None
    warnings: list[str] = field(default_factory=list)

    def lines(self) -> list[str]:
        if self.status == "not-installed":
            out = [f"{self.tool}: no Garm filing-prompt hook in "
                   f"{self.config_path} — nothing to remove"]
        elif self.status == "removed":
            out = [f"{self.tool}: filing-prompt hook removed from "
                   f"{self.config_path}",
                   f"  was: {self.command}"]
            if self.backup_path is not None:
                out.append(f"  backup: {self.backup_path}")
            out.append("  Restart " + _tool_name(self.tool) +
                       " to pick it up. The dossier bank is untouched.")
        elif self.status == "already-installed":
            out = [f"{self.tool}: filing-prompt hook already installed "
                   f"in {self.config_path}",
                   f"  hook: {self.command}"]
        elif self.status == "dry-run":
            out = [f"{self.tool}: would write to {self.config_path}",
                   f"  hook: {self.command}",
                   f"  bank: {self.bank_dir} (created if missing)",
                   "  dry run: nothing written"]
        else:
            out = [f"{self.tool}: filing-prompt hook installed in "
                   f"{self.config_path}",
                   f"  hook: {self.command}",
                   f"  bank: {self.bank_dir}"]
            if self.backup_path is not None:
                out.append(f"  backup: {self.backup_path}")
            if self.tool == "codex":
                out.append(
                    "  One more step: open Codex, run /hooks, and trust "
                    "this hook — Codex skips new hooks until you review "
                    "them, so without that tap it silently never fires. "
                    "When a command fails and the bank has no covering "
                    "lesson, the agent gets one factual prompt to file "
                    "an autopsy — never a block, never a nag.")
            else:
                out.append(
                    "  Restart Claude Code to pick it up. When a "
                    "command fails and the bank has no covering "
                    "lesson, the agent gets one factual prompt to "
                    "file an autopsy — never a block, never a nag.")
        out.extend(f"  warning: {w}" for w in self.warnings)
        return out


def _tool_name(tool: str) -> str:
    return "Codex" if tool == "codex" else "Claude Code"


def _handler_command(bank_dir: Path, which, tool: str = "claude-code",
                     scripts_dir: Path | None = None
                     ) -> tuple[str, list[str], list[str]]:
    """The exec-form handler Claude Code runs on each shell failure.

    Returns ``(executable, args, warnings)``. Exec form (``command`` +
    ``args``) spawns the executable directly with no shell involved, so
    paths with spaces need no quoting on any OS — shell form would run
    through Git Bash or PowerShell on Windows, where POSIX quoting is
    not guaranteed. On Windows exec form requires a real ``.exe``;
    pip's ``garm.exe`` entry point is one.

    Resolution mirrors connect._entry: the ``garm`` beside the running
    interpreter first (version-matched, works off PATH), then PATH,
    then the bare name with a warning.
    """
    warnings = []
    scripts_dir = (Path(sys.executable).parent if scripts_dir is None
                   else Path(scripts_dir))
    sibling = scripts_dir / ("garm.exe" if os.name == "nt" else "garm")
    if sibling.exists():
        exe = str(sibling.resolve())
    elif which("garm"):
        exe = str(Path(which("garm")).resolve())
    else:
        exe = "garm"
        warnings.append(
            "garm is not installed next to this Python or on PATH yet; "
            "install it with pip install garm-memory or the hook will "
            "fail silently on every Bash failure")
    args = ["_hook", tool, "--dir", str(bank_dir)]
    return exe, args, warnings


def _is_garm_hook(handler: object, tool: str = "claude-code") -> bool:
    if not (isinstance(handler, dict)
            and handler.get("type") == "command"):
        return False
    args = handler.get("args")
    if isinstance(args, list) and args[:2] == ["_hook", tool]:
        return True
    # Shell-form entries (Codex always; Claude Code before exec form).
    command = handler.get("command")
    return isinstance(command, str) and f"_hook {tool}" in command


def _handler_display(handler: dict) -> str:
    args = handler.get("args")
    if isinstance(args, list):
        return " ".join([str(handler.get("command", "")),
                         *[str(a) for a in args]])
    return str(handler.get("command", ""))


def _config_path(tool: str, home: Path | None) -> tuple[Path, Path]:
    """(home, config path) for a tool. Codex honors $CODEX_HOME."""
    if home is None:
        home = Path.home()
        if tool == "codex" and os.environ.get("CODEX_HOME"):
            return home, Path(os.environ["CODEX_HOME"]).expanduser() / "hooks.json"
    if tool == "codex":
        return home, home / ".codex" / "hooks.json"
    return home, home / ".claude" / "settings.json"


def _bank_path(bank_dir, home: Path) -> Path:
    bank = (home / ".garm" / "dossiers" if bank_dir is None
            else Path(bank_dir).expanduser())
    if not bank.is_absolute():
        bank = (Path.cwd() / bank).resolve()
    return bank


def _win_quote(part: str) -> str:
    return f'"{part}"' if (" " in part or not part) else part


def _entry(tool: str, exe: str, args: list[str]) -> dict:
    if tool == "codex":
        # Codex command hooks are shell strings (no exec form in the
        # docs); commandWindows overrides on Windows, where POSIX
        # quoting does not apply.
        return {"matcher": "Bash",
                "hooks": [{"type": "command",
                           "command": shlex.join([exe, *args]),
                           "commandWindows": " ".join(
                               _win_quote(x) for x in [exe, *args]),
                           "timeout": 15,
                           "statusMessage":
                               "Checking failure against the Garm bank"}]}
    return {"matcher": "Bash|PowerShell",
            "hooks": [{"type": "command", "command": exe, "args": args,
                       "timeout": 15}]}


def _same_handler(tool: str, handler: dict, entry_handler: dict) -> bool:
    if tool == "codex":
        return handler.get("command") == entry_handler["command"]
    return (handler.get("command") == entry_handler["command"]
            and handler.get("args") == entry_handler["args"])


def _install(tool: str, bank_dir=None, dry_run: bool = False,
             force: bool = False, home: Path | None = None,
             which=shutil.which,
             scripts_dir: Path | None = None) -> HookResult:
    home, path = _config_path(tool, home)
    bank = _bank_path(bank_dir, home)
    event = CODEX_EVENT if tool == "codex" else EVENT
    exe, args, warnings = _handler_command(bank, which, tool=tool,
                                           scripts_dir=scripts_dir)
    entry = _entry(tool, exe, args)
    command = _handler_display(entry["hooks"][0])

    config: dict = {}
    if path.exists():
        raw = path.read_text(encoding="utf-8")
        if raw.strip():
            try:
                config = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise HookError(
                    f"{path} is not valid JSON ({exc}); fix it first, "
                    "nothing was changed") from exc
            if not isinstance(config, dict):
                raise HookError(
                    f"{path} does not contain a JSON object; "
                    "nothing was changed")
    hooks = config.get("hooks")
    if hooks is None:
        hooks = {}
        config["hooks"] = hooks
    elif not isinstance(hooks, dict):
        raise HookError(
            f"{path} has a non-object \"hooks\" value; "
            "nothing was changed")
    groups = hooks.get(event)
    if groups is None:
        groups = []
        hooks[event] = groups
    elif not isinstance(groups, list):
        raise HookError(
            f"{path} has a non-list \"hooks.{event}\" value; "
            "nothing was changed")

    existing_at: tuple[int, int] | None = None
    for gi, group in enumerate(groups):
        if not isinstance(group, dict):
            continue
        for hi, handler in enumerate(group.get("hooks") or []):
            if _is_garm_hook(handler, tool):
                if _same_handler(tool, handler, entry["hooks"][0]):
                    return HookResult(tool, path, bank, command,
                                      "already-installed",
                                      warnings=warnings)
                existing_at = (gi, hi)
    if existing_at is not None and not force:
        gi, hi = existing_at
        raise HookError(
            f"{path} already has a different Garm filing-prompt hook:\n"
            f"  existing: {_handler_display(groups[gi]['hooks'][hi])}\n"
            f"  new:      {command}\n"
            "Re-run with --force to replace it; nothing was changed")

    if dry_run:
        return HookResult(tool, path, bank, command, "dry-run",
                          warnings=warnings)
    backup = _backup(path) if path.exists() else None
    if existing_at is not None:
        gi, hi = existing_at
        groups[gi]["hooks"][hi] = entry["hooks"][0]
        groups[gi]["matcher"] = entry["matcher"]
    else:
        groups.append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(path, json.dumps(config, indent=2) + "\n")
    bank.mkdir(parents=True, exist_ok=True)
    return HookResult(tool, path, bank, command, "installed",
                      backup_path=backup, warnings=warnings)


def install_claude_code(bank_dir: str | Path | None = None,
                        dry_run: bool = False, force: bool = False,
                        home: Path | None = None,
                        which=shutil.which,
                        scripts_dir: Path | None = None) -> HookResult:
    """Merge the filing-prompt hook into ~/.claude/settings.json."""
    return _install("claude-code", bank_dir, dry_run, force, home,
                    which, scripts_dir)


def install_codex(bank_dir: str | Path | None = None,
                  dry_run: bool = False, force: bool = False,
                  home: Path | None = None,
                  which=shutil.which,
                  scripts_dir: Path | None = None) -> HookResult:
    """Merge the filing-prompt hook into ~/.codex/hooks.json.

    Codex runs a non-managed hook only after the user trusts its exact
    definition via /hooks; the install output says so, because without
    that step the hook silently never fires.
    """
    return _install("codex", bank_dir, dry_run, force, home,
                    which, scripts_dir)


def _remove(tool: str, bank_dir=None, dry_run: bool = False,
            home: Path | None = None) -> HookResult:
    home, path = _config_path(tool, home)
    bank = _bank_path(bank_dir, home)
    event = CODEX_EVENT if tool == "codex" else EVENT
    if not path.exists():
        return HookResult(tool, path, bank, "", "not-installed")
    raw = path.read_text(encoding="utf-8")
    if not raw.strip():
        return HookResult(tool, path, bank, "", "not-installed")
    try:
        config = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HookError(
            f"{path} is not valid JSON ({exc}); fix it first, "
            "nothing was changed") from exc
    if not isinstance(config, dict):
        raise HookError(
            f"{path} does not contain a JSON object; "
            "nothing was changed")
    hooks = config.get("hooks")
    groups = hooks.get(event) if isinstance(hooks, dict) else None
    if not isinstance(groups, list):
        return HookResult(tool, path, bank, "", "not-installed")

    removed_display = ""
    kept_groups = []
    for group in groups:
        if not isinstance(group, dict) or not isinstance(
                group.get("hooks"), list):
            kept_groups.append(group)
            continue
        kept = []
        for handler in group["hooks"]:
            if _is_garm_hook(handler, tool):
                removed_display = _handler_display(handler)
            else:
                kept.append(handler)
        if kept:
            group = dict(group, hooks=kept)
            kept_groups.append(group)
    if not removed_display:
        return HookResult(tool, path, bank, "", "not-installed")
    if dry_run:
        return HookResult(tool, path, bank, removed_display, "dry-run")
    backup = _backup(path)
    if kept_groups:
        hooks[event] = kept_groups
    else:
        del hooks[event]
        if not hooks:
            del config["hooks"]
    _atomic_write(path, json.dumps(config, indent=2) + "\n")
    return HookResult(tool, path, bank, removed_display, "removed",
                      backup_path=backup)


def remove_claude_code(bank_dir: str | Path | None = None,
                       dry_run: bool = False,
                       home: Path | None = None) -> HookResult:
    """Remove Garm's hook from ~/.claude/settings.json (only ours)."""
    return _remove("claude-code", bank_dir, dry_run, home)


def remove_codex(bank_dir: str | Path | None = None,
                 dry_run: bool = False,
                 home: Path | None = None) -> HookResult:
    """Remove Garm's hook from ~/.codex/hooks.json (only ours)."""
    return _remove("codex", bank_dir, dry_run, home)


# ---------------------------------------------------------------- handler

def _first_word(command: str) -> str:
    try:
        parts = shlex.split(command)
    except ValueError:
        parts = command.split()
    # Skip leading env assignments (FOO=bar cmd ...) and wrappers.
    for part in parts:
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", part):
            continue
        if part in ("sudo", "env", "time", "nice", "xargs"):
            continue
        return Path(part).name
    return ""


def _is_trivial(command: str) -> bool:
    word = _first_word(command)
    if word in _TRIVIAL or word.lower() in _TRIVIAL_PS:
        return True
    if word == "git":
        try:
            parts = shlex.split(command)
        except ValueError:
            parts = command.split()
        rest = [p for p in parts[1:] if not p.startswith("-")]
        return bool(rest) and rest[0] in _TRIVIAL_GIT
    return False


def _signature(command: str) -> str:
    """Stable hash of the command shape: digits and paths normalized
    away so `pytest tests/test_a.py` and `pytest tests/test_b.py`
    count as the same failure signature within a session."""
    normalized = re.sub(r"\d+", "#", command)
    normalized = re.sub(r"(/[^\s'\"]+)+", "/PATH", normalized)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def _state_path(bank_dir: Path) -> Path:
    return bank_dir.parent / "hook-state.json"


def _load_state(bank_dir: Path) -> dict:
    try:
        data = json.loads(_state_path(bank_dir).read_text(
            encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_state(bank_dir: Path, state: dict) -> None:
    # Keep only the most recent sessions; state is a nag guard, not a log.
    if len(state) > _STATE_SESSIONS_KEPT:
        for key in list(state)[:len(state) - _STATE_SESSIONS_KEPT]:
            del state[key]
    try:
        _atomic_write(_state_path(bank_dir),
                      json.dumps(state, indent=2) + "\n")
    except OSError:
        pass  # state is best-effort; never break the session over it


def _coverage_verdict(bank_dir: Path, query_text: str) -> str:
    """Recall verdict for the failure, in-process. Empty/missing bank
    is UNCOVERED — exactly the gap the prompt exists for."""
    if not bank_dir.is_dir():
        return "UNCOVERED"
    query_keys = D.extract_keywords(query_text)
    if not query_keys:
        return "UNCOVERED"
    try:
        registry = PR.load_registry(bank_dir)
    except ValueError:
        registry = {"premises": {}}
    live = []
    for md in sorted(bank_dir.rglob("*.md")):
        if D.validate_dossier(md):
            continue
        entry = D.build_index_entry(md, bank_dir, registry)
        if entry.get("premise_dead"):
            continue
        live.append(entry)
    if not live:
        return "UNCOVERED"
    scores = RU.score_corpus(query_keys, live)
    ranked = sorted(((scores[e["id"]][0], e) for e in live),
                    key=lambda s: -s[0])
    verdict, *_ = RU.coverage_verdict(query_keys, ranked, MIN_SCORE)
    return verdict


def filing_prompt(payload: object, bank_dir: Path,
                  max_prompts: int = DEFAULT_MAX_PROMPTS) -> str | None:
    """The additionalContext text for one PostToolUseFailure payload,
    or None for silence. Pure decision logic; state is read/written
    here so a prompt is recorded exactly when it is emitted."""
    if not isinstance(payload, dict):
        return None
    if payload.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    if payload.get("is_interrupt"):
        return None
    tool_input = payload.get("tool_input")
    command = (tool_input.get("command")
               if isinstance(tool_input, dict) else None)
    if not isinstance(command, str) or not command.strip():
        return None
    command = command.strip()
    error = payload.get("error")
    exit_code = None
    if isinstance(error, str):
        m = _EXIT_RE.search(error)
        if m:
            exit_code = int(m.group(1))
    if exit_code == 0:
        return None
    return _prompt_for_failure(
        command, error if isinstance(error, str) else "",
        exit_code, payload.get("session_id"), bank_dir, max_prompts)


# Codex PostToolUse fires after every Bash call, success or failure,
# and the docs do not pin down tool_response's exact shape ("the
# model-facing output"). Failure detection is therefore defensive:
# structured exit fields if present, else an exit-code marker near the
# start of the output text. Anything unrecognized is silence — a
# missed prompt is recoverable, a prompt after every success is not.
_CODEX_EXIT_RES = (
    re.compile(r"Exit code:?\s+(\d+)"),
    re.compile(r"[Pp]rocess exited with code (\d+)"),
    re.compile(r"exit status (\d+)"),
)


def _codex_failure(tool_response: object) -> tuple[int | None, str] | None:
    """(exit_code, output_text) if the Bash call failed, else None."""
    if isinstance(tool_response, dict):
        for key in ("exit_code", "exitCode", "exit_status"):
            value = tool_response.get(key)
            if isinstance(value, int):
                if value == 0:
                    return None
                text = tool_response.get("output") or \
                    tool_response.get("stderr") or ""
                return value, text if isinstance(text, str) else ""
        if tool_response.get("success") is False:
            text = tool_response.get("output") or \
                tool_response.get("error") or ""
            return None, text if isinstance(text, str) else ""
        return None
    if isinstance(tool_response, str):
        head = tool_response[:500]
        for pattern in _CODEX_EXIT_RES:
            m = pattern.search(head)
            if m:
                code = int(m.group(1))
                return (code, tool_response) if code != 0 else None
    return None


def filing_prompt_codex(payload: object, bank_dir: Path,
                        max_prompts: int = DEFAULT_MAX_PROMPTS
                        ) -> str | None:
    """The additionalContext text for one Codex PostToolUse payload,
    or None for silence (including every successful command)."""
    if not isinstance(payload, dict):
        return None
    if payload.get("tool_name") != "Bash":
        return None
    tool_input = payload.get("tool_input")
    command = (tool_input.get("command")
               if isinstance(tool_input, dict) else None)
    if not isinstance(command, str) or not command.strip():
        return None
    failure = _codex_failure(payload.get("tool_response"))
    if failure is None:
        return None
    exit_code, output = failure
    return _prompt_for_failure(command.strip(), output, exit_code,
                               payload.get("session_id"), bank_dir,
                               max_prompts)


def _prompt_for_failure(command: str, error_text: str,
                        exit_code: int | None, session_id: object,
                        bank_dir: Path, max_prompts: int) -> str | None:
    """Shared decision: trivial filter, session dedupe/cap, bank
    coverage check, prompt text. Records state exactly when a prompt
    is emitted."""
    if _is_trivial(command):
        return None
    session = session_id
    session = session if isinstance(session, str) and session else "unknown"
    sig = _signature(command)
    state = _load_state(bank_dir)
    record = state.get(session)
    if not isinstance(record, dict):
        record = {"count": 0, "sigs": []}
    if sig in record.get("sigs", []):
        return None
    if record.get("count", 0) >= max_prompts:
        return None

    # Query from the command plus the error's first lines: the error
    # text carries the signature terms a dossier would be filed under.
    query = command
    if error_text:
        query += "\n" + "\n".join(error_text.splitlines()[:5])
    verdict = _coverage_verdict(bank_dir, query)
    if verdict == "COVERED":
        return None

    record["count"] = record.get("count", 0) + 1
    record["sigs"] = list(record.get("sigs", [])) + [sig]
    state[session] = record
    _save_state(bank_dir, state)

    shown = command if len(command) <= _COMMAND_CHARS else (
        command[:_COMMAND_CHARS] + "…")
    exit_part = f" (exit code {exit_code})" if exit_code else ""
    return (
        f"Garm filing prompt: the command `{shown}` just failed"
        f"{exit_part}, and the dossier bank at {bank_dir} has no "
        f"covering lesson for this failure (recall verdict: {verdict}). "
        "Failures that cost real time or expose a wrong assumption are "
        "the ones worth an autopsy before moving on — the garm MCP "
        "autopsy tool or `garm autopsy` files one in a couple of "
        "minutes, and the next session recalls it instead of repeating "
        "the attempt. Trivial or expected failures need no dossier; "
        "this prompt fires at most once per failure signature per "
        "session."
    )


def run_handler(bank_dir: Path, stdin_text: str,
                tool: str = "claude-code") -> str:
    """stdin payload -> stdout text (envelope JSON or empty).

    Never raises: the hook sits on the interactive critical path, and
    any failure here degrades to silence.
    """
    try:
        payload = json.loads(stdin_text)
    except ValueError:
        return ""
    try:
        max_prompts = int(os.environ.get("GARM_HOOK_MAX_PROMPTS", "")
                          or DEFAULT_MAX_PROMPTS)
    except ValueError:
        max_prompts = DEFAULT_MAX_PROMPTS
    try:
        decide = (filing_prompt_codex if tool == "codex"
                  else filing_prompt)
        context = decide(payload, bank_dir,
                         max_prompts=max(0, max_prompts))
    except Exception:  # noqa: BLE001 - silence over breakage, by design
        return ""
    if not context:
        return ""
    return json.dumps({
        "hookSpecificOutput": {
            "hookEventName": CODEX_EVENT if tool == "codex" else EVENT,
            "additionalContext": context,
        }
    })

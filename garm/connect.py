"""``garm connect <tool>``: wire the Garm MCP server into an AI tool.

v0.2.16. One command instead of hand-editing MCP config JSON/TOML:

    pip install "garm-memory[mcp]"
    garm connect claude-code

What it does, and only this:
- finds the tool's MCP config file (creating parent dirs if needed),
- merges a ``garm`` server entry pointing at the installed ``garm-mcp``
  entry point and a dossier bank directory (default ``~/.garm/dossiers``,
  created if missing),
- backs the config up before writing and writes atomically,
- refuses to overwrite a *different* existing ``garm`` entry unless
  ``--force``; an identical entry is a no-op ("already connected"),
- ``--dry-run`` prints the planned change and writes nothing.

Stdlib only. The ``mcp`` package is needed by the server itself, not by
this command; if ``garm-mcp`` is not on PATH we still write the entry
(bare command name) and say so, because the fix is one pip install.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

try:  # Python 3.11+; only used to verify Codex TOML before writing.
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - 3.10 fallback
    tomllib = None  # type: ignore[assignment]

TOOLS = ("claude-code", "claude-desktop", "cursor", "codex")

_RESTART_HINT = {
    "claude-code": "Restart Claude Code (or run /mcp) to pick it up.",
    "claude-desktop": "Restart Claude Desktop to pick it up.",
    "cursor": "Restart Cursor (or toggle the server in Settings > MCP).",
    "codex": "Restart Codex to pick it up.",
}


class ConnectError(Exception):
    """A connect failure with a plain-language message for the user."""


@dataclass
class ConnectResult:
    tool: str
    config_path: Path
    bank_dir: Path
    entry: dict
    status: str  # "connected" | "already-connected" | "dry-run"
    backup_path: Path | None = None
    warnings: list[str] = field(default_factory=list)

    def lines(self) -> list[str]:
        cmd = " ".join([self.entry["command"], *self.entry["args"]])
        if self.status == "already-connected":
            out = [f"{self.tool}: already connected in {self.config_path}",
                   f"  server: {cmd}"]
        elif self.status == "dry-run":
            out = [f"{self.tool}: would write to {self.config_path}",
                   f"  server: {cmd}",
                   f"  bank:   {self.bank_dir} (created if missing)",
                   "  dry run: nothing written"]
        else:
            out = [f"{self.tool}: connected in {self.config_path}",
                   f"  server: {cmd}",
                   f"  bank:   {self.bank_dir}"]
            if self.backup_path is not None:
                out.append(f"  backup: {self.backup_path}")
            out.append(f"  {_RESTART_HINT[self.tool]}")
            out.append("  Then ask your AI to recall before it retries a "
                       "failed approach, and to autopsy painful failures.")
        out.extend(f"  warning: {w}" for w in self.warnings)
        return out


def config_path(tool: str, home: Path, platform: str,
                environ: dict | None = None) -> Path:
    """Where each tool keeps its MCP config, per OS."""
    environ = os.environ if environ is None else environ
    if tool == "claude-code":
        return home / ".claude.json"
    if tool == "cursor":
        return home / ".cursor" / "mcp.json"
    if tool == "codex":
        return home / ".codex" / "config.toml"
    if tool == "claude-desktop":
        if platform == "darwin":
            return (home / "Library" / "Application Support" / "Claude"
                    / "claude_desktop_config.json")
        if platform.startswith("win"):
            appdata = environ.get("APPDATA")
            base = Path(appdata) if appdata else home / "AppData" / "Roaming"
            return base / "Claude" / "claude_desktop_config.json"
        return home / ".config" / "Claude" / "claude_desktop_config.json"
    raise ConnectError(
        f"unknown tool {tool!r}; choose one of: {', '.join(TOOLS)}")


def _entry(bank_dir: Path, which,
           scripts_dir: Path | None = None) -> tuple[dict, list[str]]:
    warnings = []
    # Resolution order: (1) beside the running interpreter — `garm` and
    # `garm-mcp` install into the same bin dir, so this matches versions
    # and works even when that dir is not on PATH (pip --user, venvs);
    # (2) PATH; (3) bare name + warning.
    scripts_dir = (Path(sys.executable).parent if scripts_dir is None
                   else Path(scripts_dir))
    sibling = scripts_dir / ("garm-mcp.exe" if os.name == "nt"
                             else "garm-mcp")
    if sibling.exists():
        # Absolute path: GUI tools (Claude Desktop, Cursor) often launch
        # with a minimal PATH that would not find a bare command name.
        command = str(sibling.resolve())
    elif which("garm-mcp"):
        command = str(Path(which("garm-mcp")).resolve())
    else:
        command = "garm-mcp"
        warnings.append(
            "garm-mcp is not installed next to garm or on PATH yet; "
            "install the server with pip install \"garm-memory[mcp]\" "
            "or the tool will fail to start it")
    return {"command": command, "args": ["--dir", str(bank_dir)]}, warnings


def _backup(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.name}.bak-{stamp}")
    n = 1
    while backup.exists():
        n += 1
        backup = path.with_name(f"{path.name}.bak-{stamp}-{n}")
    shutil.copy2(path, backup)
    return backup


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent),
                               prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _connect_json(tool: str, path: Path, entry: dict, bank_dir: Path,
                  dry_run: bool, force: bool,
                  warnings: list[str]) -> ConnectResult:
    config: dict = {}
    if path.exists():
        raw = path.read_text(encoding="utf-8")
        if raw.strip():
            try:
                config = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ConnectError(
                    f"{path} is not valid JSON ({exc}); fix it first, "
                    "nothing was changed") from exc
            if not isinstance(config, dict):
                raise ConnectError(
                    f"{path} does not contain a JSON object; "
                    "nothing was changed")
    servers = config.get("mcpServers")
    if servers is None:
        servers = {}
        config["mcpServers"] = servers
    elif not isinstance(servers, dict):
        raise ConnectError(
            f"{path} has a non-object \"mcpServers\" value; "
            "nothing was changed")

    existing = servers.get("garm")
    if existing == entry:
        return ConnectResult(tool, path, bank_dir, entry,
                             "already-connected", warnings=warnings)
    if existing is not None and not force:
        raise ConnectError(
            f"{path} already has a different \"garm\" server entry:\n"
            f"  existing: {json.dumps(existing)}\n"
            f"  new:      {json.dumps(entry)}\n"
            "Re-run with --force to replace it; nothing was changed")

    if dry_run:
        return ConnectResult(tool, path, bank_dir, entry, "dry-run",
                             warnings=warnings)
    backup = _backup(path) if path.exists() else None
    servers["garm"] = entry
    _atomic_write(path, json.dumps(config, indent=2) + "\n")
    return ConnectResult(tool, path, bank_dir, entry, "connected",
                         backup_path=backup, warnings=warnings)


def _toml_section(entry: dict) -> str:
    args = ", ".join(json.dumps(a) for a in entry["args"])
    return ("[mcp_servers.garm]\n"
            f"command = {json.dumps(entry['command'])}\n"
            f"args = [{args}]\n")


def _toml_existing(text: str) -> dict | None:
    """The current [mcp_servers.garm] entry, parsed; None if absent.

    Returns {"_unparsed": True} when a section exists but cannot be
    parsed/compared (no tomllib, or malformed TOML) — treated as a
    conflict rather than silently replaced.
    """
    if "[mcp_servers.garm]" not in text:
        return None
    if tomllib is None:
        return {"_unparsed": True}
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return {"_unparsed": True}
    entry = data.get("mcp_servers", {}).get("garm")
    return entry if isinstance(entry, dict) else {"_unparsed": True}


def _toml_replace_section(text: str, section: str) -> str:
    lines = text.splitlines(keepends=True)
    start = next(i for i, ln in enumerate(lines)
                 if ln.strip() == "[mcp_servers.garm]")
    end = start + 1
    while end < len(lines) and not lines[end].lstrip().startswith("["):
        end += 1
    return "".join(lines[:start]) + section + "".join(lines[end:])


def _connect_toml(tool: str, path: Path, entry: dict, bank_dir: Path,
                  dry_run: bool, force: bool,
                  warnings: list[str]) -> ConnectResult:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    existing = _toml_existing(text)
    if existing == entry:
        return ConnectResult(tool, path, bank_dir, entry,
                             "already-connected", warnings=warnings)
    if existing is not None and not force:
        raise ConnectError(
            f"{path} already has a different [mcp_servers.garm] section; "
            "re-run with --force to replace it; nothing was changed")

    section = _toml_section(entry)
    if existing is not None:
        new_text = _toml_replace_section(text, section)
    elif text.strip():
        new_text = text.rstrip("\n") + "\n\n" + section
    else:
        new_text = section
    if tomllib is not None:
        try:
            tomllib.loads(new_text)
        except tomllib.TOMLDecodeError as exc:
            raise ConnectError(
                f"refusing to write {path}: the result would not be "
                f"valid TOML ({exc}); nothing was changed") from exc

    if dry_run:
        return ConnectResult(tool, path, bank_dir, entry, "dry-run",
                             warnings=warnings)
    backup = _backup(path) if path.exists() else None
    _atomic_write(path, new_text)
    return ConnectResult(tool, path, bank_dir, entry, "connected",
                         backup_path=backup, warnings=warnings)


def connect(tool: str, bank_dir: str | Path | None = None,
            dry_run: bool = False, force: bool = False,
            home: Path | None = None, platform: str | None = None,
            which=shutil.which,
            scripts_dir: Path | None = None) -> ConnectResult:
    """Wire Garm into ``tool``'s MCP config. See module docstring."""
    if tool not in TOOLS:
        raise ConnectError(
            f"unknown tool {tool!r}; choose one of: {', '.join(TOOLS)}")
    home = Path.home() if home is None else Path(home)
    platform = sys.platform if platform is None else platform
    bank = (home / ".garm" / "dossiers" if bank_dir is None
            else Path(bank_dir).expanduser())
    if not bank.is_absolute():
        bank = (Path.cwd() / bank).resolve()
    path = config_path(tool, home, platform)
    entry, warnings = _entry(bank, which, scripts_dir)

    if tool == "codex":
        result = _connect_toml(tool, path, entry, bank, dry_run, force,
                               warnings)
    else:
        result = _connect_json(tool, path, entry, bank, dry_run, force,
                               warnings)
    if not dry_run:
        bank.mkdir(parents=True, exist_ok=True)
    return result

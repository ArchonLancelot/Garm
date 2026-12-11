"""Tests for ``garm connect`` (v0.2.16): one-command MCP wiring.

Every test runs against a temp home directory; no real config is touched.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from garm import connect as CN

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

FAKE_MCP = "/opt/fake/bin/garm-mcp"


def which_found(name):
    return FAKE_MCP if name == "garm-mcp" else None


def which_missing(name):
    return None


class ConnectTestBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def connect(self, tool="cursor", **kw):
        kw.setdefault("home", self.home)
        kw.setdefault("platform", "linux")
        kw.setdefault("which", which_found)
        # Pin the scripts dir to an empty folder so results never depend
        # on whether the test runner's own environment has garm-mcp
        # installed beside its interpreter.
        kw.setdefault("scripts_dir", self.home / "no-bin")
        return CN.connect(tool, **kw)


class JsonToolsTest(ConnectTestBase):
    def test_fresh_cursor_config_created(self):
        result = self.connect("cursor")
        self.assertEqual(result.status, "connected")
        cfg = self.home / ".cursor" / "mcp.json"
        self.assertEqual(result.config_path, cfg)
        data = json.loads(cfg.read_text())
        entry = data["mcpServers"]["garm"]
        self.assertEqual(entry["command"], str(Path(FAKE_MCP).resolve()))
        self.assertEqual(entry["args"],
                         ["--dir", str(self.home / ".garm" / "dossiers")])
        self.assertTrue((self.home / ".garm" / "dossiers").is_dir())
        self.assertIsNone(result.backup_path)  # nothing existed to back up

    def test_existing_config_preserved_and_backed_up(self):
        cfg = self.home / ".claude.json"
        original = {"theme": "dark",
                    "mcpServers": {"other": {"command": "other-mcp"}}}
        cfg.write_text(json.dumps(original))
        result = self.connect("claude-code")
        data = json.loads(cfg.read_text())
        self.assertEqual(data["theme"], "dark")
        self.assertEqual(data["mcpServers"]["other"],
                         {"command": "other-mcp"})
        self.assertIn("garm", data["mcpServers"])
        self.assertIsNotNone(result.backup_path)
        self.assertEqual(json.loads(result.backup_path.read_text()),
                         original)

    def test_second_run_is_noop(self):
        self.connect("cursor")
        cfg = self.home / ".cursor" / "mcp.json"
        before = cfg.read_text()
        result = self.connect("cursor")
        self.assertEqual(result.status, "already-connected")
        self.assertEqual(cfg.read_text(), before)
        self.assertEqual(list(cfg.parent.glob("*.bak-*")), [])

    def test_conflict_refused_then_forced(self):
        cfg = self.home / ".cursor" / "mcp.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(json.dumps(
            {"mcpServers": {"garm": {"command": "old", "args": []}}}))
        before = cfg.read_text()
        with self.assertRaises(CN.ConnectError):
            self.connect("cursor")
        self.assertEqual(cfg.read_text(), before)
        result = self.connect("cursor", force=True)
        self.assertEqual(result.status, "connected")
        entry = json.loads(cfg.read_text())["mcpServers"]["garm"]
        self.assertNotEqual(entry["command"], "old")

    def test_dry_run_writes_nothing(self):
        result = self.connect("cursor", dry_run=True)
        self.assertEqual(result.status, "dry-run")
        self.assertFalse((self.home / ".cursor").exists())
        self.assertFalse((self.home / ".garm").exists())

    def test_invalid_json_refused_unchanged(self):
        cfg = self.home / ".claude.json"
        cfg.write_text("{not json")
        with self.assertRaises(CN.ConnectError):
            self.connect("claude-code")
        self.assertEqual(cfg.read_text(), "{not json")

    def test_custom_bank_dir(self):
        bank = self.home / "my-bank"
        result = self.connect("cursor", bank_dir=bank)
        self.assertEqual(result.entry["args"], ["--dir", str(bank)])
        self.assertTrue(bank.is_dir())

    def test_missing_server_binary_warns_but_writes(self):
        result = self.connect("cursor", which=which_missing,
                              scripts_dir=self.home / "no-bin")
        self.assertEqual(result.entry["command"], "garm-mcp")
        self.assertTrue(any("garm-memory[mcp]" in w
                            for w in result.warnings))

    def test_sibling_binary_preferred_over_path(self):
        # garm and garm-mcp install into the same bin dir; that copy wins
        # even when PATH has another (or none) — version match guaranteed.
        bindir = self.home / "bin"
        bindir.mkdir()
        (bindir / "garm-mcp").write_text("#!/bin/sh\n")
        result = self.connect("cursor", which=which_missing,
                              scripts_dir=bindir)
        self.assertEqual(result.entry["command"],
                         str((bindir / "garm-mcp").resolve()))
        self.assertEqual(result.warnings, [])


@unittest.skipIf(tomllib is None, "tomllib needs Python 3.11+")
class CodexTomlTest(ConnectTestBase):
    def _cfg(self):
        return self.home / ".codex" / "config.toml"

    def test_fresh_codex_config(self):
        result = self.connect("codex")
        self.assertEqual(result.status, "connected")
        data = tomllib.loads(self._cfg().read_text())
        entry = data["mcp_servers"]["garm"]
        self.assertEqual(entry["command"], str(Path(FAKE_MCP).resolve()))
        self.assertEqual(entry["args"][0], "--dir")

    def test_append_preserves_existing_sections(self):
        cfg = self._cfg()
        cfg.parent.mkdir(parents=True)
        cfg.write_text('model = "gpt-x"\n\n[mcp_servers.other]\n'
                       'command = "other"\n')
        self.connect("codex")
        data = tomllib.loads(cfg.read_text())
        self.assertEqual(data["model"], "gpt-x")
        self.assertEqual(data["mcp_servers"]["other"]["command"], "other")
        self.assertIn("garm", data["mcp_servers"])

    def test_codex_second_run_noop(self):
        self.connect("codex")
        before = self._cfg().read_text()
        result = self.connect("codex")
        self.assertEqual(result.status, "already-connected")
        self.assertEqual(self._cfg().read_text(), before)

    def test_codex_conflict_then_force_replaces_only_garm(self):
        cfg = self._cfg()
        cfg.parent.mkdir(parents=True)
        cfg.write_text('[mcp_servers.garm]\ncommand = "old"\nargs = []\n\n'
                       '[mcp_servers.other]\ncommand = "other"\n')
        with self.assertRaises(CN.ConnectError):
            self.connect("codex")
        self.connect("codex", force=True)
        data = tomllib.loads(cfg.read_text())
        self.assertNotEqual(data["mcp_servers"]["garm"]["command"], "old")
        self.assertEqual(data["mcp_servers"]["other"]["command"], "other")


class ConfigPathTest(ConnectTestBase):
    def test_paths_per_tool_and_platform(self):
        h = self.home
        self.assertEqual(CN.config_path("claude-code", h, "linux"),
                         h / ".claude.json")
        self.assertEqual(CN.config_path("cursor", h, "darwin"),
                         h / ".cursor" / "mcp.json")
        self.assertEqual(CN.config_path("codex", h, "linux"),
                         h / ".codex" / "config.toml")
        self.assertEqual(
            CN.config_path("claude-desktop", h, "darwin"),
            h / "Library" / "Application Support" / "Claude"
            / "claude_desktop_config.json")
        self.assertEqual(
            CN.config_path("claude-desktop", h, "linux"),
            h / ".config" / "Claude" / "claude_desktop_config.json")
        self.assertEqual(
            CN.config_path("claude-desktop", h, "win32",
                           environ={"APPDATA": "C:/Users/x/AppData/Roaming"}),
            Path("C:/Users/x/AppData/Roaming") / "Claude"
            / "claude_desktop_config.json")

    def test_unknown_tool_rejected(self):
        with self.assertRaises(CN.ConnectError):
            self.connect("emacs")


class CliSmokeTest(ConnectTestBase):
    def test_cli_connect_dry_run(self):
        from garm.cli import main
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            rc = main(["connect", "cursor", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertFalse((self.home / ".cursor").exists())

    def test_cli_connect_conflict_exit_code(self):
        from garm.cli import main
        cfg = self.home / ".cursor" / "mcp.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(json.dumps(
            {"mcpServers": {"garm": {"command": "old", "args": []}}}))
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            rc = main(["connect", "cursor"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()

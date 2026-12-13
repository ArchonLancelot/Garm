"""Tests for ``garm hook claude-code`` + the filing-prompt handler (v0.2.17).

Install tests run against a temp home; handler tests against a temp bank.
The handler must never break a session: every malformed input degrades
to silence.
"""

import json
import tempfile
import textwrap
import unittest
from pathlib import Path

from garm import hook as HK

FAKE_GARM = "/opt/fake/bin/garm"


def which_found(name):
    return FAKE_GARM if name == "garm" else None


def which_missing(name):
    return None


def make_dossier(d, name, task, signature):
    body = textwrap.dedent(f"""\
        ---
        dossier_version: "0.2"
        id: {name}
        created: 2026-10-08
        agent: test
        task: "{task}"
        outcome: failed
        failure_class: reasoning-error
        confirmed_fixes: 0
        confirmed_insights: 0
        ---

        # Failure dossier: {task}

        ## What was tried
        Tried the thing.

        ## Root cause
        The cause.

        ## Failure signature
        Name: {signature}

        ## Blocking constraint
        The constraint.

        ## What retrieval would have changed
        Would have checked first.

        ## Confidence
        High.
        """)
    p = Path(d) / f"{name}.md"
    p.write_text(body, encoding="utf-8")
    return p


def failure_payload(command="pytest tests/test_api.py -x",
                    error="Exit code 1\nFAILED tests/test_api.py::test_login",
                    session="sess-1", **extra):
    payload = {
        "session_id": session,
        "hook_event_name": "PostToolUseFailure",
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "error": error,
    }
    payload.update(extra)
    return payload


class InstallTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def install(self, **kw):
        kw.setdefault("home", self.home)
        kw.setdefault("which", which_found)
        kw.setdefault("scripts_dir", self.home / "no-bin")
        return HK.install_claude_code(**kw)

    @property
    def settings(self):
        return self.home / ".claude" / "settings.json"

    def test_fresh_install(self):
        result = self.install()
        self.assertEqual(result.status, "installed")
        data = json.loads(self.settings.read_text())
        groups = data["hooks"]["PostToolUseFailure"]
        self.assertEqual(len(groups), 1)
        # Bash|PowerShell: PowerShell is Claude Code's primary shell
        # on Windows; a Bash-only hook would never fire there.
        self.assertEqual(groups[0]["matcher"], "Bash|PowerShell")
        handler = groups[0]["hooks"][0]
        # Exec form: command + args, no shell, no quoting — paths with
        # spaces survive on Windows PowerShell/Git Bash alike.
        self.assertEqual(handler["command"], FAKE_GARM)
        self.assertEqual(handler["args"],
                         ["_hook", "claude-code", "--dir",
                          str(self.home / ".garm" / "dossiers")])
        self.assertTrue((self.home / ".garm" / "dossiers").is_dir())
        self.assertIsNone(result.backup_path)

    def test_existing_settings_preserved_and_backed_up(self):
        self.settings.parent.mkdir(parents=True)
        original = {"theme": "dark",
                    "hooks": {"Stop": [{"hooks": [
                        {"type": "command", "command": "echo done"}]}]}}
        self.settings.write_text(json.dumps(original))
        result = self.install()
        data = json.loads(self.settings.read_text())
        self.assertEqual(data["theme"], "dark")
        self.assertEqual(data["hooks"]["Stop"], original["hooks"]["Stop"])
        self.assertIn("PostToolUseFailure", data["hooks"])
        self.assertIsNotNone(result.backup_path)
        self.assertEqual(json.loads(result.backup_path.read_text()),
                         original)

    def test_second_run_is_noop(self):
        self.install()
        before = self.settings.read_text()
        result = self.install()
        self.assertEqual(result.status, "already-installed")
        self.assertEqual(self.settings.read_text(), before)

    def test_different_existing_hook_refused_then_forced(self):
        self.settings.parent.mkdir(parents=True)
        old = {"hooks": {"PostToolUseFailure": [
            {"matcher": "Bash", "hooks": [
                {"type": "command",
                 "command": "/old/garm _hook claude-code --dir /old/bank"}]},
            {"matcher": "Bash", "hooks": [
                {"type": "command", "command": "echo other"}]},
        ]}}
        self.settings.write_text(json.dumps(old))
        with self.assertRaises(HK.HookError):
            self.install()
        self.assertEqual(json.loads(self.settings.read_text()), old)
        result = self.install(force=True)
        self.assertEqual(result.status, "installed")
        groups = json.loads(self.settings.read_text())["hooks"][
            "PostToolUseFailure"]
        self.assertIn(str(self.home / ".garm" / "dossiers"),
                      groups[0]["hooks"][0]["args"])
        # The unrelated hook in the other group is untouched.
        self.assertEqual(groups[1]["hooks"][0]["command"], "echo other")

    def test_dry_run_writes_nothing(self):
        result = self.install(dry_run=True)
        self.assertEqual(result.status, "dry-run")
        self.assertFalse(self.settings.exists())
        self.assertFalse((self.home / ".garm").exists())

    def test_invalid_json_refused(self):
        self.settings.parent.mkdir(parents=True)
        self.settings.write_text("{not json")
        with self.assertRaises(HK.HookError):
            self.install()
        self.assertEqual(self.settings.read_text(), "{not json")

    def remove(self, **kw):
        kw.setdefault("home", self.home)
        return HK.remove_claude_code(**kw)

    def test_remove_roundtrip(self):
        self.install()
        result = self.remove()
        self.assertEqual(result.status, "removed")
        data = json.loads(self.settings.read_text())
        self.assertNotIn("hooks", data)  # empty sections pruned
        self.assertIsNotNone(result.backup_path)
        # Bank untouched.
        self.assertTrue((self.home / ".garm" / "dossiers").is_dir())
        # Second remove is a clean no-op.
        self.assertEqual(self.remove().status, "not-installed")

    def test_remove_keeps_other_hooks(self):
        self.settings.parent.mkdir(parents=True)
        original = {"theme": "dark",
                    "hooks": {"Stop": [{"hooks": [
                        {"type": "command", "command": "echo done"}]}],
                        "PostToolUseFailure": [
                            {"matcher": "Bash", "hooks": [
                                {"type": "command",
                                 "command": "echo other"}]}]}}
        self.settings.write_text(json.dumps(original))
        self.install()
        self.remove()
        data = json.loads(self.settings.read_text())
        self.assertEqual(data, original)

    def test_remove_shell_form_entry(self):
        self.settings.parent.mkdir(parents=True)
        old = {"hooks": {"PostToolUseFailure": [
            {"matcher": "Bash", "hooks": [
                {"type": "command",
                 "command": "/old/garm _hook claude-code --dir /old"}]}]}}
        self.settings.write_text(json.dumps(old))
        self.assertEqual(self.remove().status, "removed")
        self.assertNotIn("hooks",
                         json.loads(self.settings.read_text()))

    def test_remove_not_installed_and_dry_run(self):
        self.assertEqual(self.remove().status, "not-installed")
        self.install()
        before = self.settings.read_text()
        result = self.remove(dry_run=True)
        self.assertEqual(result.status, "dry-run")
        self.assertEqual(self.settings.read_text(), before)

    def test_missing_binary_warns_but_installs(self):
        result = self.install(which=which_missing)
        self.assertEqual(result.status, "installed")
        self.assertTrue(any("pip install" in w for w in result.warnings))
        self.assertTrue(result.command.startswith("garm _hook"))


class HandlerTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.bank = Path(self._tmp.name) / "dossiers"
        self.bank.mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def prompt(self, payload, **kw):
        return HK.filing_prompt(payload, self.bank, **kw)

    def test_uncovered_failure_prompts(self):
        text = self.prompt(failure_payload())
        self.assertIsNotNone(text)
        self.assertIn("pytest tests/test_api.py -x", text)
        self.assertIn("exit code 1", text)
        self.assertIn("UNCOVERED", text)

    def test_envelope_shape(self):
        out = HK.run_handler(self.bank, json.dumps(failure_payload()))
        envelope = json.loads(out)
        specific = envelope["hookSpecificOutput"]
        self.assertEqual(specific["hookEventName"], "PostToolUseFailure")
        self.assertIn("Garm filing prompt", specific["additionalContext"])

    def test_covered_failure_is_silent(self):
        make_dossier(self.bank, "pytest-login-fixture",
                     "pytest login fixture teardown ordering failure",
                     "pytest login fixture teardown")
        text = self.prompt(failure_payload(
            command="pytest tests/test_login.py",
            error="Exit code 1\npytest login fixture teardown error"))
        self.assertIsNone(text)

    def test_trivial_commands_silent(self):
        for cmd in ("ls -la /nope", "grep -r foo .", "git status",
                    "git log --oneline -5", "cat missing.txt",
                    "garm recall --task x", "FOO=1 ls"):
            self.assertIsNone(
                self.prompt(failure_payload(command=cmd)), cmd)

    def test_powershell_failure_prompts(self):
        text = self.prompt(failure_payload(
            command="dotnet test MyApp.Tests",
            error="Exit code 1\nFailed: 1",
            tool_name="PowerShell"))
        self.assertIsNotNone(text)
        self.assertIn("dotnet test", text)

    def test_powershell_trivial_silent(self):
        for cmd in ("Get-ChildItem C:\\nope", "get-content missing.txt",
                    "Select-String -Pattern foo *.log",
                    "Test-Path C:\\nope"):
            self.assertIsNone(self.prompt(failure_payload(
                command=cmd, tool_name="PowerShell")), cmd)

    def test_non_bash_and_interrupt_silent(self):
        self.assertIsNone(self.prompt(
            failure_payload(tool_name="Edit")))
        self.assertIsNone(self.prompt(
            failure_payload(is_interrupt=True)))

    def test_exit_zero_silent(self):
        self.assertIsNone(self.prompt(
            failure_payload(error="Exit code 0\nall good")))

    def test_once_per_signature_per_session(self):
        self.assertIsNotNone(self.prompt(failure_payload()))
        # Same shape, different file/numbers: same signature, silent.
        self.assertIsNone(self.prompt(failure_payload(
            command="pytest tests/test_api2.py -x",
            error="Exit code 1\nFAILED tests/test_api2.py::test_login")))
        # A different session prompts again.
        self.assertIsNotNone(self.prompt(
            failure_payload(session="sess-2")))

    def test_session_cap(self):
        cmds = ["pytest a.py", "npm test", "cargo test", "make build"]
        results = [self.prompt(failure_payload(command=c,
                                               error="Exit code 1\nboom"))
                   for c in cmds]
        self.assertEqual([r is not None for r in results],
                         [True, True, True, False])

    def test_state_records_no_command_text(self):
        self.prompt(failure_payload())
        state = (self.bank.parent / "hook-state.json").read_text()
        self.assertNotIn("pytest", state)
        self.assertNotIn("test_api", state)

    def test_malformed_payloads_silent(self):
        for payload in (None, "x", 42, {}, {"tool_name": "Bash"},
                        {"tool_name": "Bash", "tool_input": "nope"},
                        {"tool_name": "Bash",
                         "tool_input": {"command": ""}}):
            self.assertIsNone(self.prompt(payload), repr(payload))
        self.assertEqual(HK.run_handler(self.bank, "not json"), "")
        self.assertEqual(HK.run_handler(self.bank, "[1,2]"), "")

    def test_missing_bank_still_prompts(self):
        missing = Path(self._tmp.name) / "nope" / "dossiers"
        text = HK.filing_prompt(failure_payload(), missing)
        self.assertIsNotNone(text)


def codex_payload(command="pytest tests/test_api.py -x",
                  tool_response="Exit code: 1\nWall time: 2.1 seconds\n"
                                "Output:\nFAILED tests/test_api.py",
                  session="sess-1", **extra):
    payload = {
        "session_id": session,
        "hook_event_name": "PostToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": tool_response,
    }
    payload.update(extra)
    return payload


class CodexInstallTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.hooks_file = self.home / ".codex" / "hooks.json"

    def tearDown(self):
        self._tmp.cleanup()

    def install(self, **kw):
        kw.setdefault("home", self.home)
        kw.setdefault("which", which_found)
        kw.setdefault("scripts_dir", Path("/nonexistent"))
        return HK.install_codex(**kw)

    def test_install_writes_post_tool_use_and_trust_step(self):
        result = self.install()
        self.assertEqual(result.status, "installed")
        data = json.loads(self.hooks_file.read_text())
        group = data["hooks"]["PostToolUse"][0]
        self.assertEqual(group["matcher"], "Bash")
        handler = group["hooks"][0]
        self.assertIn("_hook codex", handler["command"])
        self.assertIn("_hook codex", handler["commandWindows"])
        self.assertIn("/hooks", "\n".join(result.lines()))

    def test_idempotent_conflict_force_remove(self):
        self.install()
        self.assertEqual(self.install().status, "already-installed")
        with self.assertRaises(HK.HookError):
            self.install(bank_dir=self.home / "other-bank")
        self.assertEqual(
            self.install(bank_dir=self.home / "other-bank",
                         force=True).status, "installed")
        removed = HK.remove_codex(home=self.home)
        self.assertEqual(removed.status, "removed")
        self.assertNotIn("hooks",
                         json.loads(self.hooks_file.read_text()))
        self.assertEqual(HK.remove_codex(home=self.home).status,
                         "not-installed")

    def test_remove_keeps_other_hooks(self):
        self.hooks_file.parent.mkdir(parents=True)
        original = {"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "echo done"}]}]}}
        self.hooks_file.write_text(json.dumps(original))
        self.install()
        HK.remove_codex(home=self.home)
        self.assertEqual(json.loads(self.hooks_file.read_text()),
                         original)


class CodexHandlerTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.bank = Path(self._tmp.name) / "dossiers"
        self.bank.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def prompt(self, payload, **kw):
        return HK.filing_prompt_codex(payload, self.bank, **kw)

    def test_failure_prompts_success_silent(self):
        self.assertIsNotNone(self.prompt(codex_payload()))
        ok = codex_payload(
            tool_response="Exit code: 0\nOutput:\n12 passed",
            session="sess-2")
        self.assertIsNone(self.prompt(ok))

    def test_structured_response_forms(self):
        self.assertIsNotNone(self.prompt(codex_payload(
            tool_response={"exit_code": 2, "output": "boom"})))
        self.assertIsNone(self.prompt(codex_payload(
            tool_response={"exit_code": 0, "output": "fine"},
            session="sess-2")))
        self.assertIsNotNone(self.prompt(codex_payload(
            tool_response={"success": False, "output": "nope"},
            session="sess-3")))

    def test_unknown_response_shape_silent(self):
        for response in ("some output with no marker", "", None, 42,
                         {"output": "no exit info"}):
            self.assertIsNone(
                self.prompt(codex_payload(tool_response=response)),
                repr(response))

    def test_exit_marker_deep_in_output_ignored(self):
        # A successful command whose output merely mentions an exit
        # code far in must not prompt.
        response = "x" * 600 + "\nExit code: 1"
        self.assertIsNone(self.prompt(
            codex_payload(tool_response=response)))

    def test_trivial_and_non_bash_silent(self):
        self.assertIsNone(self.prompt(codex_payload(command="ls -la")))
        self.assertIsNone(self.prompt(
            codex_payload(tool_name="apply_patch")))

    def test_dedupe_and_envelope(self):
        out = HK.run_handler(self.bank, json.dumps(codex_payload()),
                             tool="codex")
        envelope = json.loads(out)
        self.assertEqual(
            envelope["hookSpecificOutput"]["hookEventName"],
            "PostToolUse")
        self.assertIn("Garm filing prompt",
                      envelope["hookSpecificOutput"]
                      ["additionalContext"])
        self.assertEqual(
            HK.run_handler(self.bank, json.dumps(codex_payload()),
                           tool="codex"), "")


if __name__ == "__main__":
    unittest.main()

"""v0.2.15: autopsy drafts the machine-checkable layer + --record mode.

Covers: claims via --answers (structured dicts, strict-format strings,
auto-numbering, explicit ids), trigger via --answers (dict, lines),
malformed claims/trigger rejected before anything is written (bad kind,
bad status, verified+evidence none, duplicate ids, trigger missing
then), --record full flow (attempts objects -> what_was_tried, claims +
trigger -> layer, indexed, recall surfaces the draft), --record errors
(unknown key, empty attempts, --answers + --record together), interview
claims/trigger (pipe format, re-ask on a bad line, skip on blank),
claims/trigger stripped when absent, MCP autopsy_impl with claims, and
CLI help listing the new keys and --record.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from garm import autopsy as AU  # noqa: E402
from garm import dossier as D  # noqa: E402


def garm(*args, cwd, stdin_data=None):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-m", "garm", *args],
        cwd=cwd, capture_output=True, text=True, env=env,
        input=stdin_data,
    )


BASE_ANSWERS = {
    "task": "Fix flaky checkout race",
    "agent": "claude-code",
    "failure_class": "reasoning-error",
    "outcome": "failed",
    "what_was_tried": [
        "Reproduced with --seed 42",
        "Added retry loop around checkout",
    ],
    "root_cause": "The queue drained before the worker acked; the retry masked it.",
    "failure_signature": "flaky-checkout-race: if checkout flakes only under "
                         "parallel runs, stop and pull this dossier.",
    "blocking_constraint": "The harness runs suites in parallel on a shared queue.",
    "what_retrieval_would_have_changed": "Skip the retry loop at turn 2; "
                                         "bisect the queue module first.",
    "confidence": "High; a failing parallel run with queue logs would "
                  "change my mind.",
}

CLAIMS_DICTS = [
    {"kind": "rule",
     "statement": "Retry delays must grow with the attempt number",
     "status": "verified", "evidence": "checkout race, run 42"},
    {"kind": "constraint",
     "statement": "A retry must not mask the underlying failure",
     "status": "open", "evidence": "none"},
]

TRIGGER_DICT = {
    "when": ["you are adding retry logic to a flaky checkout",
             "your retry delay is the same on every attempt"],
    "then": ["bisect the queue module first; do not add a retry loop"],
}


def write_json(tmp, payload, name="input.json"):
    p = Path(tmp) / name
    p.write_text(json.dumps(payload), encoding="utf-8")
    return p


class ClaimsViaAnswersTest(unittest.TestCase):
    def test_claims_dicts_become_strict_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            raw = dict(BASE_ANSWERS, claims=CLAIMS_DICTS,
                       trigger=TRIGGER_DICT)
            answers = write_json(tmp, raw)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            md = sorted(bank.glob("*.md"))
            self.assertEqual(len(md), 1)
            self.assertEqual(D.validate_dossier(md[0]), [])
            sections = D.read_dossier(md[0])["sections"]
            claims = sections["machine-checkable claims"]
            self.assertIn("- [C1] (rule) Retry delays must grow with the "
                          "attempt number — status: verified — evidence: "
                          "checkout race, run 42", claims)
            self.assertIn("- [C2] (constraint) A retry must not mask the "
                          "underlying failure — status: open — evidence: "
                          "none", claims)
            trigger = sections["trigger"]
            self.assertIn("when: you are adding retry logic to a flaky "
                          "checkout", trigger)
            self.assertIn("then: bisect the queue module first; do not "
                          "add a retry loop", trigger)
            # the layer is indexed, so recall can surface it
            entries = D.load_index_entries(bank / "index.jsonl")
            self.assertEqual(len(entries[0]["claims"]), 2)
            self.assertEqual(entries[0]["trigger"]["when"], [
                "you are adding retry logic to a flaky checkout",
                "your retry delay is the same on every attempt"])
            self.assertEqual(entries[0]["trigger"]["then"], [
                "bisect the queue module first; do not add a retry loop"])

    def test_claims_strict_format_strings(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            raw = dict(BASE_ANSWERS, claims=[
                "- [C1] (rule) Retry delays must grow — status: verified "
                "— evidence: run 42",
                "- [C2] (fact) Fixed sleep passes unit tests — status: "
                "verified — evidence: run 42",
            ])
            answers = write_json(tmp, raw)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            md = sorted(bank.glob("*.md"))[0]
            self.assertEqual(D.validate_dossier(md), [])
            claims = D.read_dossier(md)["sections"]["machine-checkable claims"]
            self.assertIn("- [C1] (rule) Retry delays must grow", claims)
            self.assertIn("- [C2] (fact) Fixed sleep passes unit tests", claims)

    def test_claims_multiline_string(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            raw = dict(BASE_ANSWERS, claims=(
                "- [C1] (rule) Retry delays must grow — status: verified "
                "— evidence: run 42\n"
                "- [C2] (fact) Fixed sleep passes unit tests — status: "
                "verified — evidence: run 42"))
            answers = write_json(tmp, raw)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(D.validate_dossier(
                sorted(bank.glob("*.md"))[0]), [])

    def test_claims_explicit_ids_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            raw = dict(BASE_ANSWERS, claims=[
                {"kind": "rule", "statement": "First claim",
                 "status": "verified", "evidence": "run 1", "id": "C7"},
                {"kind": "fact", "statement": "Second claim",
                 "status": "open", "evidence": "none"},
            ])
            answers = write_json(tmp, raw)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            claims = D.read_dossier(sorted(bank.glob("*.md"))[0])["sections"][
                "machine-checkable claims"]
            self.assertIn("- [C7] (rule) First claim", claims)
            # the auto-numbered one skips C7 (already taken)
            self.assertIn("- [C1] (fact) Second claim", claims)

    def test_trigger_lines_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            raw = dict(BASE_ANSWERS, trigger=[
                "when: you are adding retry logic",
                "then: bisect first",
            ])
            answers = write_json(tmp, raw)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            trigger = D.read_dossier(sorted(bank.glob("*.md"))[0])["sections"]["trigger"]
            self.assertIn("when: you are adding retry logic", trigger)
            self.assertIn("then: bisect first", trigger)

    def test_no_claims_no_trigger_sections_stripped(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            answers = write_json(tmp, BASE_ANSWERS)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            sections = D.read_dossier(sorted(bank.glob("*.md"))[0])["sections"]
            self.assertNotIn("machine-checkable claims", sections)
            self.assertNotIn("trigger", sections)


class ClaimsValidationTest(unittest.TestCase):
    def _expect_reject(self, raw, needle):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            answers = write_json(tmp, raw)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn(needle, r.stderr)
            self.assertEqual(list(bank.rglob("*.md")), [],
                             "nothing written on bad claims")

    def test_bad_kind_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, claims=[{
                "kind": "vibe", "statement": "x",
                "status": "verified", "evidence": "run"}]),
            "kind")

    def test_bad_status_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, claims=[{
                "kind": "rule", "statement": "x",
                "status": "maybe", "evidence": "run"}]),
            "status")

    def test_verified_with_evidence_none_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, claims=[{
                "kind": "rule", "statement": "x",
                "status": "verified", "evidence": "none"}]),
            "verified")

    def test_duplicate_ids_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, claims=[
                {"kind": "rule", "statement": "one", "status": "open",
                 "evidence": "none", "id": "C1"},
                {"kind": "fact", "statement": "two", "status": "open",
                 "evidence": "none", "id": "C1"}]),
            "duplicate")

    def test_malformed_claim_line_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, claims=["this is not a claim line"]),
            "claim line")

    def test_trigger_missing_then_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, trigger={"when": ["you retry"], "then": []}),
            "then")

    def test_trigger_missing_when_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, trigger={"when": [], "then": ["do x"]}),
            "when")

    def test_trigger_bad_line_rejected(self):
        self._expect_reject(
            dict(BASE_ANSWERS, trigger=["do something"]),
            "when:")


class RecordModeTest(unittest.TestCase):
    def test_full_record_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            record = {
                "task": "Fix flaky checkout race",
                "agent": "claude-code",
                "outcome": "failed",
                "failure_class": "reasoning-error",
                "attempts": [
                    {"what": "Reproduced with --seed 42",
                     "result": "flaked 3/10 runs"},
                    {"what": "Added retry loop around checkout",
                     "result": "flake masked, root cause hidden"},
                    "Bisected the queue module",
                ],
                "root_cause": "The queue drained before the worker acked.",
                "failure_signature": "flaky-checkout-race: if checkout "
                                     "flakes only under parallel runs, stop "
                                     "and pull this dossier.",
                "blocking_constraint": "The harness runs suites in parallel.",
                "what_retrieval_would_have_changed": "Skip the retry loop; "
                                                     "bisect first.",
                "confidence": "High.",
                "claims": CLAIMS_DICTS,
                "trigger": TRIGGER_DICT,
            }
            rec = write_json(tmp, record, name="record.json")
            r = garm("autopsy", "--record", str(rec),
                     "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            md = sorted(bank.glob("*.md"))
            self.assertEqual(len(md), 1)
            self.assertEqual(D.validate_dossier(md[0]), [])
            sections = D.read_dossier(md[0])["sections"]
            tried = sections["what was tried"]
            self.assertIn("- Reproduced with --seed 42 — flaked 3/10 runs",
                          tried)
            self.assertIn("- Added retry loop around checkout — flake "
                          "masked, root cause hidden", tried)
            self.assertIn("- Bisected the queue module", tried)
            self.assertIn("- [C1] (rule) Retry delays must grow",
                          sections["machine-checkable claims"])
            self.assertIn("when: you are adding retry logic",
                          sections["trigger"])
            self.assertTrue((bank / "index.jsonl").exists())
            # recall surfaces the drafted dossier with its layer
            rr = garm("recall", "--task",
                      "flaky checkout race retry loop",
                      "--dir", str(bank), cwd=tmp)
            self.assertEqual(rr.returncode, 0, rr.stderr)
            self.assertIn("flaky-checkout-race", rr.stdout)
            self.assertIn("Machine-checkable claims", rr.stdout)
            self.assertIn("Retry delays must grow", rr.stdout)

    def test_record_unknown_key_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = dict(BASE_ANSWERS, attempts=["a"], bogus="x")
            rec = write_json(tmp, record, name="record.json")
            r = garm("autopsy", "--record", str(rec),
                     "--dir", str(Path(tmp) / "dossiers"), cwd=tmp)
            self.assertEqual(r.returncode, 1)
            self.assertIn("unknown record key", r.stderr)
            self.assertEqual(list(Path(tmp).rglob("*.md")), [])

    def test_record_empty_attempts_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = dict(BASE_ANSWERS, attempts=[])
            rec = write_json(tmp, record, name="record.json")
            r = garm("autopsy", "--record", str(rec),
                     "--dir", str(Path(tmp) / "dossiers"), cwd=tmp)
            self.assertEqual(r.returncode, 1)
            self.assertIn("attempts", r.stderr)

    def test_record_attempt_without_what_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = dict(BASE_ANSWERS, attempts=[{"result": "x"}])
            rec = write_json(tmp, record, name="record.json")
            r = garm("autopsy", "--record", str(rec),
                     "--dir", str(Path(tmp) / "dossiers"), cwd=tmp)
            self.assertEqual(r.returncode, 1)
            self.assertIn("what", r.stderr)

    def test_answers_and_record_together_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            answers = write_json(tmp, BASE_ANSWERS)
            record = write_json(tmp, dict(BASE_ANSWERS, attempts=["a"]),
                                name="record.json")
            r = garm("autopsy", "--answers", str(answers),
                     "--record", str(record),
                     "--dir", str(Path(tmp) / "dossiers"), cwd=tmp)
            self.assertEqual(r.returncode, 1)
            self.assertIn("--answers and --record", r.stderr)

    def test_record_cli_flags_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            record = dict(BASE_ANSWERS, attempts=["a"])
            rec = write_json(tmp, record, name="record.json")
            r = garm("autopsy", "--record", str(rec),
                     "--task", "Override task", "--dir", str(bank), cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(
                D.read_dossier(sorted(bank.glob("*.md"))[0])
                ["frontmatter"]["task"], "Override task")


class InteractiveLayerTest(unittest.TestCase):
    # Scripted answers in question order: task, agent, failure_class
    # (choice), outcome (choice), what_was_tried (multiline), root_cause,
    # failure_signature, blocking_constraint, challengeable_premises,
    # what_retrieval_would_have_changed, open_questions, tokens, premises,
    # confidence, claims (pipe lines), trigger (when:/then: lines), then
    # the save confirmation.
    SCRIPT = [
        "Flaky checkout race",            # task
        "test-agent",                     # agent
        "2",                              # failure_class -> reasoning-error
        "",                               # outcome -> default failed
        "Reproduced with --seed 42",      # what_was_tried...
        "Added retry loop",
        "",                               # ...blank line ends list
        "Queue drained before ack.",      # root_cause
        "flaky-checkout: parallel-only flakes -> pull this.",  # signature
        "Shared queue under parallel harness.",  # blocking_constraint
        "",                               # challengeable_premises (skip)
        "Skip retry loop; bisect queue first.",  # retrieval
        "",                               # open_questions (skip)
        "",                               # tokens (skip)
        "",                               # premises (skip)
        "High.",                          # confidence
        "rule | Retry delays must grow | verified | run 42",  # claims
        "constraint | A retry must not mask failure | open | none",
        "",
        "when: you are adding retry logic",  # trigger
        "then: bisect the queue module first",
        "",
    ]

    def test_interactive_claims_and_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            with mock.patch("builtins.input",
                            side_effect=self.SCRIPT + ["y"]):
                rc = AU.run_autopsy(AU.collect_interactive({}), bank,
                                    interactive=True)
            self.assertEqual(rc, 0)
            md = sorted(bank.glob("*.md"))
            self.assertEqual(len(md), 1)
            self.assertEqual(D.validate_dossier(md[0]), [])
            sections = D.read_dossier(md[0])["sections"]
            self.assertIn("- [C1] (rule) Retry delays must grow — "
                          "status: verified — evidence: run 42",
                          sections["machine-checkable claims"])
            self.assertIn("- [C2] (constraint) A retry must not mask "
                          "failure — status: open — evidence: none",
                          sections["machine-checkable claims"])
            self.assertIn("when: you are adding retry logic",
                          sections["trigger"])
            self.assertIn("then: bisect the queue module first",
                          sections["trigger"])

    def test_interactive_bad_claim_line_reasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            bad_then_good = [
                "not a claim at all",     # bad line -> re-ask
                "",
                "rule | Retry delays must grow | verified | run 42",
                "",
            ]
            script = self.SCRIPT[:16] + bad_then_good + \
                self.SCRIPT[19:] + ["y"]
            with mock.patch("builtins.input", side_effect=script):
                rc = AU.run_autopsy(AU.collect_interactive({}), bank,
                                    interactive=True)
            self.assertEqual(rc, 0)
            md = sorted(bank.glob("*.md"))
            self.assertEqual(len(md), 1)
            self.assertEqual(D.validate_dossier(md[0]), [])
            self.assertIn("- [C1] (rule) Retry delays must grow",
                          D.read_dossier(md[0])["sections"]
                          ["machine-checkable claims"])

    def test_interactive_skip_claims_and_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            script = self.SCRIPT[:16] + ["", ""] + ["y"]
            with mock.patch("builtins.input", side_effect=script):
                rc = AU.run_autopsy(AU.collect_interactive({}), bank,
                                    interactive=True)
            self.assertEqual(rc, 0)
            sections = D.read_dossier(sorted(bank.glob("*.md"))[0])["sections"]
            self.assertNotIn("machine-checkable claims", sections)
            self.assertNotIn("trigger", sections)


class NormalizeLayerTest(unittest.TestCase):
    def test_normalize_claims_mixed_ids(self):
        text = AU.normalize_claims([
            {"kind": "rule", "statement": "A", "status": "verified",
             "evidence": "run"},
            "- [C5] (fact) B — status: open — evidence: none",
            {"kind": "constraint", "statement": "C", "status": "refuted",
             "evidence": "run 2"},
        ])
        self.assertIn("- [C1] (rule) A — status: verified — evidence: run",
                      text)
        self.assertIn("- [C5] (fact) B — status: open — evidence: none",
                      text)
        self.assertIn("- [C2] (constraint) C — status: refuted — "
                      "evidence: run 2", text)

    def test_normalize_trigger_dict_and_lines(self):
        self.assertEqual(
            AU.normalize_trigger({"when": ["a"], "then": ["b"]}),
            "when: a\nthen: b")
        self.assertEqual(
            AU.normalize_trigger("when: a\nthen: b"),
            "when: a\nthen: b")
        self.assertEqual(
            AU.normalize_trigger(["when: a", "then: b"]),
            "when: a\nthen: b")

    def test_load_record_maps_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_json(tmp, {
                "task": "T", "agent": "A", "outcome": "failed",
                "failure_class": "reasoning-error",
                "attempts": [{"what": "Did X", "result": "failed"},
                             "Did Y"],
                "root_cause": "cause",
            }, name="rec.json")
            answers = AU.load_record_file(p)
            self.assertEqual(answers["what_was_tried"],
                             ["Did X — failed", "Did Y"])
            self.assertEqual(answers["root_cause"], "cause")


class McpLayerTest(unittest.TestCase):
    def test_mcp_autopsy_with_claims(self):
        try:
            from mcp_server import server as SRV
        except ImportError:
            self.skipTest("mcp package not installed")
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "dossiers"
            result = SRV.autopsy_impl(
                task="Fix flaky checkout race", agent="claude-code",
                failure_class="reasoning-error", outcome="failed",
                answers={k: BASE_ANSWERS[k] for k in
                         ("what_was_tried", "root_cause",
                          "failure_signature", "blocking_constraint",
                          "what_retrieval_would_have_changed",
                          "confidence")},
                dir=str(bank))
            # add claims via a second call path: answers dict with claims
            self.assertTrue(result["valid"], result["errors"])
            # claims through the answers dict
            result2 = SRV.autopsy_impl(
                task="Retry storm in checkout", agent="claude-code",
                failure_class="reasoning-error", outcome="failed",
                answers={
                    "what_was_tried": ["Added retry loop"],
                    "root_cause": "Retry masked the queue race.",
                    "failure_signature": "retry-storm: retries mask flakes.",
                    "blocking_constraint": "Shared queue.",
                    "what_retrieval_would_have_changed": "Bisect first.",
                    "confidence": "High.",
                    "claims": CLAIMS_DICTS,
                    "trigger": TRIGGER_DICT,
                },
                dir=str(bank))
            self.assertTrue(result2["valid"], result2["errors"])
            sections = D.read_dossier(result2["path"])["sections"]
            self.assertIn("- [C1] (rule) Retry delays must grow",
                          sections["machine-checkable claims"])
            self.assertIn("when: you are adding retry logic",
                          sections["trigger"])


class AnswersFlagsFillFrontmatterTest(unittest.TestCase):
    """Regression (2026-12-11 fresh-eyes walkthrough): --task/--agent/
    --class/--outcome flags must satisfy required frontmatter keys an
    --answers file omits. Validation used to run inside the loader,
    before the CLI merged the flags, so the natural agent invocation
    errored with 'missing required answer key(s)'."""

    def test_flags_supply_missing_frontmatter(self):
        section_only = {k: v for k, v in BASE_ANSWERS.items()
                        if k not in ("task", "agent", "failure_class",
                                     "outcome")}
        with tempfile.TemporaryDirectory() as tmp:
            answers = write_json(tmp, section_only)
            r = garm("autopsy", "--task", "Fix flaky checkout race",
                     "--agent", "claude-code", "--class", "reasoning-error",
                     "--outcome", "failed",
                     "--answers", str(answers), "--dir", tmp, "--yes",
                     cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("OK:", r.stdout)

    def test_missing_frontmatter_without_flags_still_errors(self):
        section_only = {k: v for k, v in BASE_ANSWERS.items()
                        if k not in ("task", "agent", "failure_class",
                                     "outcome")}
        with tempfile.TemporaryDirectory() as tmp:
            answers = write_json(tmp, section_only)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", tmp, "--yes", cwd=tmp)
            self.assertEqual(r.returncode, 1)
            self.assertIn("missing required answer key(s)", r.stderr)
            self.assertIn("task", r.stderr)
            self.assertEqual(list(Path(tmp).glob("*.md")), [])

    def test_outcome_defaults_to_failed(self):
        # Neither file nor flags give outcome: the interview default
        # ("failed") applies instead of a missing-key error.
        section_only = {k: v for k, v in BASE_ANSWERS.items()
                        if k != "outcome"}
        with tempfile.TemporaryDirectory() as tmp:
            answers = write_json(tmp, section_only)
            r = garm("autopsy", "--answers", str(answers),
                     "--dir", tmp, "--yes", cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            draft = next(Path(tmp).glob("*.md"))
            self.assertIn("outcome: failed",
                          draft.read_text(encoding="utf-8"))

    def test_flags_override_answers_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            answers = write_json(tmp, BASE_ANSWERS)
            r = garm("autopsy", "--outcome", "recovered",
                     "--answers", str(answers), "--dir", tmp, "--yes",
                     cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            draft = next(Path(tmp).glob("*.md"))
            self.assertIn("outcome: recovered",
                          draft.read_text(encoding="utf-8"))


class HelpTest(unittest.TestCase):
    def test_help_lists_record_and_layer_keys(self):
        r = garm("autopsy", "--help", cwd=tempfile.gettempdir())
        self.assertEqual(r.returncode, 0)
        self.assertIn("--record", r.stdout)
        self.assertIn("claims", r.stdout)
        self.assertIn("trigger", r.stdout)


if __name__ == "__main__":
    unittest.main()

"""Evidence grades: Proven is earned, Observed is the default,
Claimed is the author's explicit untested-guess marker.

The grade is derived at read time and never declared (except the
honest downgrade), so typing ``evidence_grade: proven`` cannot mint
trust. A refuted claim caps the grade below Proven.

unittest style like the rest of the suite: CI runs
``python -m unittest discover`` with only the mcp extra installed,
so this file must not import pytest.
"""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from garm import autopsy as AU
from garm import dossier as D
from garm.cli import main
from garm.mcp_server import autopsy_impl, list_impl, recall_impl

SECTIONS = {
    "what was tried": "Retried the request with a fixed delay.",
    "root cause": "The fixed delay synchronized every client.",
    "failure signature": "sig-key: retry backoff jitter thundering herd.",
    "blocking constraint": "Retry delays must grow and include jitter.",
    "what retrieval would have changed": "Use exponential backoff with jitter.",
    "confidence": "High.",
}

VERIFIED_CLAIM = (
    "- [C1] (rule) Retry delays must grow with the attempt number. "
    "— status: verified — evidence: ratelimit.py test suite"
)
REFUTED_CLAIM = (
    "- [C2] (fact) A fixed delay is safe under load. "
    "— status: refuted — evidence: load test 2026-12-01"
)


def write_dossier(bank: Path, name="d.md", *, grade=None, fixes=0,
                  insights=0, claims=None, task="retry backoff jitter failure"):
    bank.mkdir(parents=True, exist_ok=True)
    sections = dict(SECTIONS)
    if claims:
        sections["machine-checkable claims"] = claims
    text = D.render_template(
        task=task, agent="hsin", failure_class="reasoning-error",
        sections=sections, evidence_grade=grade,
    )
    text = text.replace("confirmed_fixes: 0", f"confirmed_fixes: {fixes}")
    text = text.replace("confirmed_insights: 0",
                        f"confirmed_insights: {insights}")
    path = bank / name
    path.write_text(text, encoding="utf-8")
    return path


def grade_of(path: Path) -> str:
    parsed = D.read_dossier(path)
    return D.evidence_grade(
        parsed["frontmatter"],
        D.machine_layer(parsed["sections"])["claims"],
    )


class EvidenceGradeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    # --- derivation ---------------------------------------------------

    def test_old_dossier_defaults_to_observed(self):
        path = write_dossier(self.tmp / "bank")
        self.assertEqual(D.validate_dossier(path), [])
        self.assertEqual(grade_of(path), "Observed")

    def test_verified_claim_earns_proven(self):
        path = write_dossier(self.tmp / "bank", claims=VERIFIED_CLAIM)
        self.assertEqual(D.validate_dossier(path), [])
        self.assertEqual(grade_of(path), "Proven")

    def test_confirmed_fix_earns_proven_but_insight_does_not(self):
        self.assertEqual(
            grade_of(write_dossier(self.tmp / "a", fixes=1)), "Proven")
        self.assertEqual(
            grade_of(write_dossier(self.tmp / "b", insights=3)), "Observed")

    def test_verified_claim_without_evidence_does_not_earn_proven(self):
        for claims in (
            [{"status": "verified", "evidence": "none"}],
            [{"status": "verified", "evidence": ""}],
            [{"status": "open", "evidence": "some pointer"}],
        ):
            self.assertEqual(D.evidence_grade({}, claims), "Observed")

    def test_refuted_claim_caps_below_proven(self):
        both = VERIFIED_CLAIM + "\n" + REFUTED_CLAIM
        path = write_dossier(self.tmp / "bank", claims=both, fixes=2)
        self.assertEqual(D.validate_dossier(path), [])
        self.assertEqual(grade_of(path), "Observed")

    def test_claimed_marker_and_earned_supersession(self):
        path = write_dossier(self.tmp / "a", grade="claimed")
        self.assertEqual(D.validate_dossier(path), [])
        self.assertIn("evidence_grade: claimed",
                      path.read_text(encoding="utf-8"))
        self.assertEqual(grade_of(path), "Claimed")
        # A guess that later prevented a repeat is Proven now; the stale
        # marker must not keep it labelled a guess.
        path = write_dossier(self.tmp / "b", grade="claimed", fixes=1)
        self.assertEqual(grade_of(path), "Proven")
        # Refuted + claimed stays Claimed (cap applies, marker stands).
        path = write_dossier(self.tmp / "c", grade="claimed",
                             claims=REFUTED_CLAIM, fixes=1)
        self.assertEqual(grade_of(path), "Claimed")

    def test_declared_proven_is_rejected_and_ignored(self):
        path = write_dossier(self.tmp / "bank")
        text = path.read_text(encoding="utf-8").replace(
            "confirmed_insights: 0",
            "confirmed_insights: 0\nevidence_grade: proven")
        path.write_text(text, encoding="utf-8")
        errors = D.validate_dossier(path)
        self.assertTrue(any("evidence_grade" in e for e in errors))
        # Even read leniently (index path), the typed label mints nothing.
        self.assertEqual(grade_of(path), "Observed")
        for bad in ("observed", "bogus"):
            path.write_text(text.replace("proven", bad), encoding="utf-8")
            self.assertTrue(any("evidence_grade" in e
                                for e in D.validate_dossier(path)))

    def test_render_template_refuses_declared_proven(self):
        with self.assertRaises(ValueError):
            D.render_template(task="t", agent="a", evidence_grade="proven")

    # --- surfaces -----------------------------------------------------

    def test_index_entry_carries_grade(self):
        bank = self.tmp / "bank"
        path = write_dossier(bank, claims=VERIFIED_CLAIM)
        entry = D.build_index_entry(path, bank)
        self.assertEqual(entry["evidence_grade"], "Proven")

    def test_cli_recall_verdict_hit_and_list_show_grade(self):
        bank = self.tmp / "bank"
        write_dossier(bank, claims=VERIFIED_CLAIM)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["recall", "--task",
                       "retry backoff jitter thundering herd",
                       "--dir", str(bank)])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("grade: Proven", out.splitlines()[0])  # verdict line
        self.assertIn("grade:Proven", out)                   # hit line
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["list", "--dir", str(bank)])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("GRADE", out)
        self.assertIn("Proven", out)

    def test_check_approach_blocked_names_grade_and_still_blocks(self):
        bank = self.tmp / "bank"
        write_dossier(bank, grade="claimed")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["check", "--approach",
                       "retry backoff jitter thundering herd fixed delay",
                       "--dir", str(bank)])
        out = buf.getvalue()
        # Gate unchanged in v1: a Claimed COVERED still blocks.
        self.assertEqual(rc, 1)
        self.assertIn("BLOCKED", out)
        self.assertIn("grade: Claimed", out)

    def test_mcp_recall_and_list_carry_grade(self):
        bank = self.tmp / "bank"
        write_dossier(bank, fixes=1)
        hits = json.loads(recall_impl("retry backoff jitter", dir=str(bank)))
        self.assertTrue(hits)
        self.assertEqual(hits[0]["evidence_grade"], "Proven")
        rows = json.loads(list_impl(dir=str(bank)))
        self.assertTrue(rows)
        self.assertEqual(rows[0]["evidence_grade"], "Proven")

    def test_autopsy_answers_claimed_marker_round_trips(self):
        bank = self.tmp / "bank"
        answers = {
            "evidence_grade": "claimed",
            "what_was_tried": SECTIONS["what was tried"],
            "root_cause": SECTIONS["root cause"],
            "failure_signature": SECTIONS["failure signature"],
            "blocking_constraint": SECTIONS["blocking constraint"],
            "what_retrieval_would_have_changed":
                SECTIONS["what retrieval would have changed"],
            "confidence": SECTIONS["confidence"],
        }
        result = autopsy_impl(
            task="retry backoff jitter failure", agent="hsin",
            failure_class="reasoning-error", outcome="failed",
            answers=answers, dir=str(bank),
        )
        self.assertTrue(result["valid"], result)
        text = Path(result["path"]).read_text(encoding="utf-8")
        self.assertIn("evidence_grade: claimed", text)
        self.assertEqual(grade_of(Path(result["path"])), "Claimed")

    def test_autopsy_answers_reject_declared_proven(self):
        raw = {
            "task": "t", "agent": "a", "failure_class": "reasoning-error",
            "outcome": "failed", "evidence_grade": "proven",
        }
        with self.assertRaises(ValueError):
            AU.validate_raw_answers(raw)


if __name__ == "__main__":
    unittest.main()

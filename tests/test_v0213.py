"""v0.2.13: machine-checkable dossier layer (2026-12-10).

Covers: `## Machine-checkable claims` strict line format (kind, statement,
status, evidence), duplicate claim ids, `verified` claims needing a real
evidence pointer, and `## Trigger` requiring at least one `when:` and one
`then:` line. Old dossiers without the new sections validate unchanged.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from garm import dossier as D  # noqa: E402


def garm(*args, cwd):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-m", "garm", *args],
        cwd=cwd, capture_output=True, text=True, env=env,
    )


SECTIONS = {
    "what was tried": "Did A, then B.",
    "root cause": "C.",
    "failure signature": "sig-key: split prime gcd filter.",
    "blocking constraint": "D.",
    "what retrieval would have changed": "Check gcd first; skip the search.",
    "confidence": "High.",
}

GOOD_CLAIMS = """- [C1] (constraint) A split prime p dividing a BPSW pseudoprime needs gcd(ord_p(2), rank_p) in {1, 2}. — status: verified — evidence: Pass 28 lemma, proved
- [C2] (fact) Below 10^7, 0 of 332,136 split primes have gcd = 1. — status: verified — evidence: Pass 28 census"""

GOOD_TRIGGER = """when: your construction needs a split prime dividing a BPSW pseudoprime
then: check gcd(ord_p(2), rank_p) first; do not start the search"""


def write_dossier(tmpdir, extra_sections=None):
    sections = dict(SECTIONS)
    if extra_sections:
        sections.update(extra_sections)
    d = Path(tmpdir) / "dossiers"
    d.mkdir(exist_ok=True)
    text = D.render_template(task="Split prime search", agent="hsin",
                             failure_class="reasoning-error",
                             sections=sections)
    p = d / "2026-12-10-split-prime-search.md"
    p.write_text(text, encoding="utf-8")
    return p


class MachineCheckableClaimsTest(unittest.TestCase):
    def test_valid_claims_and_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "machine-checkable claims": GOOD_CLAIMS,
                "trigger": GOOD_TRIGGER,
            })
            self.assertEqual(D.validate_dossier(p), [])

    def test_claims_only_no_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "machine-checkable claims": GOOD_CLAIMS,
            })
            self.assertEqual(D.validate_dossier(p), [])

    def test_no_new_sections_still_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp)
            self.assertEqual(D.validate_dossier(p), [])

    def test_malformed_claim_line_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "machine-checkable claims": "- this line is not a claim",
            })
            errors = D.validate_dossier(p)
            self.assertTrue(any("does not match the claim format" in e for e in errors),
                            errors)

    def test_duplicate_claim_id_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "machine-checkable claims":
                    "- [C1] (fact) One thing. — status: verified — evidence: Pass 1\n"
                    "- [C1] (fact) Another thing. — status: open — evidence: none",
            })
            errors = D.validate_dossier(p)
            self.assertTrue(any("duplicate claim id" in e for e in errors), errors)

    def test_verified_claim_with_evidence_none_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "machine-checkable claims":
                    "- [C1] (fact) A claim. — status: verified — evidence: none",
            })
            errors = D.validate_dossier(p)
            self.assertTrue(any("verified" in e and "none" in e for e in errors),
                            errors)

    def test_open_claim_with_evidence_none_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "machine-checkable claims":
                    "- [C1] (premise) A guess. — status: open — evidence: none",
            })
            self.assertEqual(D.validate_dossier(p), [])

    def test_trigger_missing_then_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "trigger": "when: something happens",
            })
            errors = D.validate_dossier(p)
            self.assertTrue(any("needs at least one 'then:'" in e for e in errors),
                            errors)

    def test_trigger_missing_when_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = write_dossier(tmp, {
                "trigger": "then: do something else",
            })
            errors = D.validate_dossier(p)
            self.assertTrue(any("needs at least one 'when:'" in e for e in errors),
                            errors)

    def test_cli_validate_accepts_prototype_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_dossier(tmp, {
                "machine-checkable claims": GOOD_CLAIMS,
                "trigger": GOOD_TRIGGER,
            })
            r = garm("validate", "dossiers/2026-12-10-split-prime-search.md",
                     cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("OK", r.stdout)


if __name__ == "__main__":
    unittest.main()

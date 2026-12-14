"""Regression tests from the 2026-12-13 bug hunt.

A binary/corrupt .md file in the bank crashed `garm index` and
`garm validate` with a UnicodeDecodeError traceback instead of being
skipped/reported like any other invalid dossier.
"""
import tempfile
import unittest
from pathlib import Path

from garm import dossier as D


class TestCorruptDossier(unittest.TestCase):
    def test_validate_binary_file_reports_not_crashes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "binary.md"
            p.write_bytes(b"\xff\xfe\x00 binary garbage")
            errors = D.validate_dossier(p)
            self.assertTrue(errors)
            self.assertIn("cannot read file", errors[0])

    def test_read_dossier_binary_raises_valueerror(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "binary.md"
            p.write_bytes(b"\xff\xfe\x00 binary garbage")
            with self.assertRaises(ValueError):
                D.read_dossier(p)

    def test_rebuild_index_skips_binary_file(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "binary.md").write_bytes(b"\xff\xfe\x00 garbage")
            indexed, skipped = D.rebuild_index(base)
            self.assertEqual(indexed, 0)
            self.assertEqual(skipped, 1)


if __name__ == "__main__":
    unittest.main()


class TestCorruptRegistryCli(unittest.TestCase):
    def test_premise_list_corrupt_registry_clean_error(self):
        from garm.cli import main
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "premises.json").write_text("{{{ corrupt")
            self.assertEqual(main(["premise", "list", "--dir", td]), 1)


class TestSecondPass(unittest.TestCase):
    def test_newline_task_does_not_break_frontmatter(self):
        text = D.render_template(task="evil\n---\ninjected: yes", agent="a\nb",
                                 sections={})
        fm, _ = D.split_frontmatter(text)
        self.assertEqual(fm["task"], "evil --- injected: yes")
        self.assertEqual(fm["agent"], "a b")

    def test_bom_dossier_reads(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bom.md"
            p.write_bytes(b"\xef\xbb\xbf" + D.render_template(
                task="t", agent="a", sections={}).encode())
            self.assertEqual(D.read_dossier(p)["frontmatter"]["task"], "t")

    def test_min_score_nan_rejected(self):
        from garm.cli import main
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(
                main(["recall", "--task", "x", "--dir", td,
                      "--min-score", "nan"]), 1)

import hashlib
from pathlib import Path
from garm.check import check_premise, parse_premises
from garm.cli import main

def test_premise_types(tmp_path):
    (tmp_path / "a.py").write_text('x = "hello"')
    assert check_premise("path-exists", "a.py", tmp_path, False)[0] == "hold"
    assert check_premise("path-exists", "no.py", tmp_path, False)[0] == "broke"
    assert check_premise("path-absent", "no.py", tmp_path, False)[0] == "hold"
    assert check_premise("file-contains", 'a.py "hello"', tmp_path, False)[0] == "hold"
    assert check_premise("file-contains", 'a.py "bye"', tmp_path, False)[0] == "broke"
    assert check_premise("version-at-least", "pytest 1.0", tmp_path, False)[0] == "hold"
    assert check_premise("version-at-least", "pytest 9999.0", tmp_path, False)[0] == "broke"
    assert check_premise("bogus-type", "x", tmp_path, False)[0] == "warn"
    # command gate: never executes by default
    assert check_premise("command-succeeds", "false", tmp_path, False)[0] == "warn"
    assert check_premise("command-succeeds", "true", tmp_path, True)[0] == "hold"
    assert check_premise("command-succeeds", "false", tmp_path, True)[0] == "broke"

def _bank(tmp_path, premise_line):
    bank = tmp_path / "dossiers"; bank.mkdir()
    (bank / "d.md").write_text(
        "---\nid: d1\n---\n\n## Premises (checkable)\n- " + premise_line + "\n")
    return bank

def test_check_exit_codes_and_readonly(tmp_path, capsys):
    bank = _bank(tmp_path, "path-exists: missing.py")
    before = hashlib.sha256((bank / "d.md").read_bytes()).hexdigest()
    assert main(["check", "--dir", str(bank), "--root", str(tmp_path)]) == 1
    assert "REOPENED" in capsys.readouterr().out
    assert hashlib.sha256((bank / "d.md").read_bytes()).hexdigest() == before
    bank2 = tmp_path / "b2"; bank2.mkdir()
    (bank2 / "d.md").write_text("---\nid: d1\n---\n\n## Premises (checkable)\n- path-absent: missing.py\n")
    assert main(["check", "--dir", str(bank2), "--root", str(tmp_path)]) == 0
    assert main(["check", "--dir", str(tmp_path / "nope")]) == 2

def test_parse_premises():
    secs = {"premises (checkable)": "- path-exists: a.py\nnot a premise\n- version-at-least: requests 2.32"}
    assert parse_premises(secs) == [("path-exists", "a.py"), ("version-at-least", "requests 2.32")]

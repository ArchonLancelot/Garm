"""garm check: re-verify checkable premises; CI gate for known dead ends.

Read-only. Never executes dossier content unless --run-commands.
Exit 0 pass, 1 premise broke / approach COVERED, 2 unreadable bank.
"""
from __future__ import annotations
import re, shlex, subprocess, sys
from importlib import metadata
from pathlib import Path
from . import dossier as D
from . import premise as PR
from . import retrieval as RU

def parse_premises(sections: dict) -> list[tuple[str, str]]:
    text = ""
    for name, sec in sections.items():
        if name.lower().startswith("premises (checkable)"):
            text = sec; break
    out = []
    for line in text.splitlines():
        line = line.strip().lstrip("-* ").strip()
        m = re.match(r"^([a-z][a-z-]*):\s*(.+)$", line)
        if m:
            out.append((m.group(1), m.group(2).strip()))
    return out

def _ver_tuple(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v))

def check_premise(kind: str, arg: str, root: Path, run_commands: bool):
    """Return (status, detail): status hold|broke|warn"""
    try:
        if kind == "path-exists":
            return ("hold", "") if (root / arg).exists() else ("broke", f"missing: {arg}")
        if kind == "path-absent":
            return ("hold", "") if not (root / arg).exists() else ("broke", f"now exists: {arg}")
        if kind == "version-at-least":
            parts = arg.split()
            if len(parts) != 2: return ("warn", f"bad version premise: {arg}")
            try: installed = metadata.version(parts[0])
            except metadata.PackageNotFoundError:
                return ("broke", f"{parts[0]} not installed")
            ok = _ver_tuple(installed) >= _ver_tuple(parts[1])
            return ("hold", "") if ok else ("broke", f"{parts[0]} {installed} < {parts[1]}")
        if kind == "file-contains":
            m = re.match(r'^(\S+)\s+"(.*)"$', arg)
            if not m: return ("warn", f"bad file-contains premise: {arg}")
            p = root / m.group(1)
            if not p.is_file(): return ("broke", f"missing file: {m.group(1)}")
            text = p.read_text(encoding="utf-8-sig", errors="replace")
            return ("hold", "") if m.group(2) in text else ("broke", f"{m.group(1)} no longer contains {m.group(2)!r}")
        if kind == "command-succeeds":
            if not run_commands:
                return ("warn", "command premise skipped (use --run-commands)")
            r = subprocess.run(shlex.split(arg), cwd=root, capture_output=True, timeout=120)
            return ("hold", "") if r.returncode == 0 else ("broke", f"command exited {r.returncode}: {arg}")
        return ("warn", f"unknown premise type: {kind}")
    except Exception as exc:
        return ("warn", f"{kind}: {exc}")

def cmd_check(args) -> int:
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr); return 2
    root = Path(args.root) if args.root else base.parent
    if args.approach:
        return _check_approach(args, base)
    broke = warned = checked = dossiers = 0
    for md in sorted(base.rglob("*.md")):
        try:
            d = D.read_dossier(md)
        except Exception as exc:
            print(f"error: unreadable dossier {md}: {exc}", file=sys.stderr); return 2
        premises = parse_premises(d.get("sections", {}))
        if not premises: continue
        dossiers += 1
        for kind, arg in premises:
            checked += 1
            status, detail = check_premise(kind, arg, root, args.run_commands)
            if status == "broke":
                broke += 1
                print(f"REOPENED {md}: premise broke ({kind}: {arg}) — {detail}")
            elif status == "warn":
                warned += 1
                print(f"warning {md}: {detail}")
    print(f"garm check: {checked} premises in {dossiers} dossiers, {broke} broken, {warned} warnings")
    return 1 if broke else 0

def _check_approach(args, base: Path) -> int:
    query = D.extract_keywords(args.approach)
    try: registry = PR.load_registry(base)
    except ValueError: registry = {"premises": {}}
    live = []
    for md in sorted(base.rglob("*.md")):
        if D.validate_dossier(md): continue
        entry = D.build_index_entry(md, base, registry)
        if not entry.get("premise_dead"): live.append(entry)
    scores = RU.score_corpus(query, live)
    ranked = sorted(((scores[e["id"]][0], e) for e in live), key=lambda s: -s[0])
    verdict, top, best, margin, terms = RU.coverage_verdict(query, ranked, args.min_score)
    if verdict == "COVERED" and top:
        print(f"BLOCKED: approach is COVERED by dossier {top['id']} "
              f"(grade: {top.get('evidence_grade', 'Observed')}, "
              f"{top.get('path','')}) — known dead end, read it before retrying")
        return 1
    if verdict == "THIN" and top:
        print(f"warning: approach is THIN, closest dossier {top['id']} "
              f"(grade: {top.get('evidence_grade', 'Observed')}, "
              f"{top.get('path','')})")
    else:
        print("garm check: approach UNCOVERED, no known dead end")
    return 0

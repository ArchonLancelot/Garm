"""Command-line interface for Garm, the failure-memory framework. Stdlib only.

v0.2: ``init`` takes a failure class, ``confirm`` records dossiers that
earned their keep, and ``recall`` ranks by weighted overlap (signature
terms count double) plus a small boost for confirmed dossiers and a
concept bonus when the query names a dossier's concept.
v0.2.1: ``confirm --insight`` records dossiers whose analysis generated a
new approach — the signal for open-ended work with no verifiable "fix".
v1.1: ``import``/``export`` share dossier banks between agents; ``origin``
tracks provenance.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import __version__ as _VERSION
from . import autopsy as AU
from . import check as CK
from . import connect as CN
from . import dossier as D
from . import hook as HK
from . import premise as PR
from . import retrieval as RU

# Recall scoring is BM25 over the bank (see garm/retrieval.py): signature
# terms are the retrieval key (their BM25 subscore counts double), task
# terms single, and each confirmed fix or insight adds 1 point up to a
# cap of 5 each, so one veteran dossier can't swamp new ones. Scores are
# floats; the corpus is scored in one pass because BM25 needs document
# frequencies. The MCP server uses RU.score_corpus directly.


def cmd_autopsy(args: argparse.Namespace) -> int:
    """Closing-ceremony interview: answers become a pre-filled draft.

    Flags pre-answer the frontmatter questions; --answers runs the whole
    thing non-interactively from a JSON file (keys documented in
    ``garm/autopsy.py``). The draft is printed for review before saving
    (interactive mode asks to confirm; the --answers path prints it
    without blocking on a prompt, so agents never hang), validated, and
    indexed when valid. A draft with empty required sections is still
    written — but it fails validation by design, and the command says
    exactly which sections need writing.
    """
    prefill = {
        "task": args.task or "",
        "agent": args.agent or "",
        "failure_class": args.failure_class or "",
        "outcome": args.outcome or "",
    }
    if args.answers and args.record:
        print("error: --answers and --record are two input modes — "
              "use one", file=sys.stderr)
        return 1
    if args.record:
        try:
            raw = AU.load_record_file(args.record)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        # CLI flags override the record on conflict.
        raw = {**raw, **{k: v for k, v in prefill.items() if v}}
        return AU.run_autopsy(raw, args.dir, interactive=False,
                              show_draft=True)
    if args.answers:
        try:
            raw = AU.load_answers_file(args.answers)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        # CLI flags override the answers file on conflict.
        raw = {**raw, **{k: v for k, v in prefill.items() if v}}
        return AU.run_autopsy(raw, args.dir, interactive=False,
                              show_draft=True)
    if not sys.stdin.isatty():
        # v0.2.11: the interview needs a terminal, whatever is
        # pre-answered. The old guard only covered the no---task case,
        # so --task + closed stdin printed every question, saved a bare
        # scaffold (the save prompt defaults to yes on EOF), and left an
        # invalid file behind with no warning. Refuse instead, before
        # anything is written.
        print("error: stdin is not a terminal; interactive autopsy "
              "needs a TTY — use --answers for non-interactive "
              "drafting", file=sys.stderr)
        return 1
    raw = AU.collect_interactive(prefill)
    return AU.run_autopsy(raw, args.dir, interactive=True,
                          confirm_save=not args.yes)


def cmd_premise_add(args: argparse.Namespace) -> int:
    """Register a load-bearing claim the bank's approaches rest on."""
    base = Path(args.dir)
    base.mkdir(parents=True, exist_ok=True)
    deps = [d.strip() for d in (args.depends_on or "").split(",") if d.strip()]
    try:
        pid = PR.add_premise(base, args.statement, depends_on=deps)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"registered: {pid}")
    if deps:
        print(f"  depends on: {', '.join(deps)}")
    print(f"  {args.statement.strip()}")
    return 0


def _dossiers_declaring(base: Path, premise_ids: set[str]) -> list[str]:
    """Ids of dossiers whose ## Premises section names any of the given
    premises. Used to report what a kill actually touches."""
    declared: list[str] = []
    for md in sorted(base.rglob("*.md")):
        try:
            parsed = D.read_dossier(md)
        except ValueError:
            continue
        refs = PR.parse_premise_refs(
            parsed["sections"].get("premises", ""))
        if refs and set(refs) & premise_ids:
            declared.append(parsed["frontmatter"].get("id", md.name))
    return declared


def _newly_dead_dossiers(base: Path, registry: dict) -> list[str]:
    """Ids of dossiers that are dead routes under the given registry
    (mirrors recall's dead-route logic, including the killer exemption).
    """
    dead: list[str] = []
    for md in sorted(base.rglob("*.md")):
        try:
            parsed = D.read_dossier(md)
        except ValueError:
            continue
        refs = PR.parse_premise_refs(
            parsed["sections"].get("premises", ""))
        if not refs:
            continue
        if PR.dossier_dead_premises(
                registry, refs,
                dossier_id=parsed["frontmatter"].get("id")):
            dead.append(parsed["frontmatter"].get("id", md.name))
    return dead


def cmd_premise_attach(args: argparse.Namespace) -> int:
    """Link a dossier to a premise: add the id to its ## Premises section."""
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr)
        return 1
    try:
        result = PR.attach_premise(base, args.id, args.dossier)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if result["already"]:
        print(f"already attached: {args.id} on {args.dossier}")
        return 0
    print(f"attached: {args.id} to {args.dossier} [{result['path']}]")
    n, skipped = D.rebuild_index(base)
    print(f"indexed {n} dossiers -> {base / 'index.jsonl'}"
          + (f" ({skipped} invalid skipped)" if skipped else ""))
    return 0


def cmd_premise_kill(args: argparse.Namespace) -> int:
    """Kill a premise: every approach resting on it (transitively) dies."""
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr)
        return 1
    try:
        registry = PR.load_registry(base)
        killed_set = {args.id} | PR.descendants(registry, args.id)
        declared = _dossiers_declaring(base, killed_set)
        result = PR.kill_premise(base, args.id, args.by,
                                 evidence=args.evidence)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if result["already_killed"]:
        print(f"already killed: {args.id}")
        return 0
    killed = result["killed"]
    ev = f" [evidence: {args.evidence}]" if args.evidence else ""
    print(f"killed: {args.id} (by {args.by}){ev}")
    for pid in killed:
        if pid != args.id:
            print(f"  inherited kill: {pid}")
    print(f"closed {len(killed)} premise(s) — re-indexing to mark dead routes")
    n, skipped = D.rebuild_index(base)
    print(f"indexed {n} dossiers -> {base / 'index.jsonl'}"
          + (f" ({skipped} invalid skipped)" if skipped else ""))
    # v0.2.11: a kill used to report success no matter what it touched.
    # Say plainly what it touched: dossiers declaring the killed
    # premise(s), and how many of them are dead routes now.
    try:
        new_registry = PR.load_registry(base)
        dead_now = _newly_dead_dossiers(base, new_registry)
    except ValueError:
        dead_now = []
    print(f"declares this premise: {len(declared)} dossier(s)")
    for did in declared:
        print(f"  - {did}")
    print(f"dead routes now: {len(dead_now)} dossier(s)")
    if not declared:
        print(f"warning: no dossier declares {args.id} — this kill "
              f"affects no dossiers; link dossiers first with "
              f"`garm premise attach {args.id} --dossier <dossier-id>`",
              file=sys.stderr)
    return 0


def cmd_premise_reopen(args: argparse.Namespace) -> int:
    """Reopen a killed premise: it and its inherited kills come back."""
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr)
        return 1
    try:
        result = PR.reopen_premise(base, args.id, args.by)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if result["already_open"]:
        print(f"already open: {args.id}")
        return 0
    reopened = result["reopened"]
    print(f"reopened: {args.id} (by {args.by})")
    for pid in reopened:
        if pid != args.id:
            print(f"  revived: {pid}")
    print(f"reopened {len(reopened)} premise(s) — re-indexing to restore routes")
    n, skipped = D.rebuild_index(base)
    print(f"indexed {n} dossiers -> {base / 'index.jsonl'}"
          + (f" ({skipped} invalid skipped)" if skipped else ""))
    return 0


def cmd_premise_list(args: argparse.Namespace) -> int:
    base = Path(args.dir)
    rows = PR.list_premises(base)
    if not rows:
        print(f"no premises registered in {base}")
        return 0
    print(f"{'ID':16} {'STATUS':7} {'DEPS':22} STATEMENT")
    for row in rows:
        status = "KILLED" if row["dead"] else "open"
        deps = ",".join(row["depends_on"]) if row["depends_on"] else "-"
        killed_by = f" (by {row['killed_by']})" if row["killed_by"] else ""
        ev = f" [evidence: {row['evidence']}]" if row["evidence"] else ""
        reop = (f" [reopened by {row['reopened_by']}]"
                if row.get("reopened_by") else "")
        stmt = row["statement"]
        stmt = stmt if len(stmt) <= 60 else stmt[:57] + "..."
        print(f"{row['id']:16} {status:7} {deps[:22]:22} {stmt}{killed_by}{ev}{reop}")
    return 0


def cmd_version(args: argparse.Namespace) -> int:
    """Print the package version."""
    print(f"garm {_VERSION}")
    return 0


def cmd_connect(args: argparse.Namespace) -> int:
    """Wire the Garm MCP server into an AI tool's config (v0.2.16)."""
    try:
        result = CN.connect(args.tool, bank_dir=args.dir,
                            dry_run=args.dry_run, force=args.force)
    except CN.ConnectError as exc:
        print(f"garm connect: {exc}", file=sys.stderr)
        return 1
    for line in result.lines():
        print(line)
    return 0


def cmd_hook(args: argparse.Namespace) -> int:
    """Install the filing-prompt hook into an AI tool (v0.2.17)."""
    install = (HK.install_codex if args.tool == "codex"
               else HK.install_claude_code)
    remove = (HK.remove_codex if args.tool == "codex"
              else HK.remove_claude_code)
    try:
        if args.remove:
            result = remove(bank_dir=args.dir, dry_run=args.dry_run)
        else:
            result = install(bank_dir=args.dir, dry_run=args.dry_run,
                             force=args.force)
    except HK.HookError as exc:
        print(f"garm hook: {exc}", file=sys.stderr)
        return 1
    for line in result.lines():
        print(line)
    return 0


def cmd_hook_run(args: argparse.Namespace) -> int:
    """Hidden: the PostToolUseFailure handler Claude Code invokes.

    Reads the failure payload on stdin, prints the additionalContext
    envelope or nothing. Exit 0 always — never break the session.
    """
    bank = Path(args.dir).expanduser() if args.dir else (
        Path.home() / ".garm" / "dossiers")
    out = HK.run_handler(bank, sys.stdin.read(), tool=args.tool)
    if out:
        print(out)
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    path = D.init_dossier(
        task=args.task, agent=args.agent, outcome=args.outcome,
        failure_class=args.failure_class, out_dir=args.out_dir,
    )
    print(str(path))
    return 0


def cmd_confirm(args: argparse.Namespace) -> int:
    """Record that dossier <id> earned its keep in a later run.

    Default: the dossier prevented a specific repeat / fixed a verifiable
    failure (increments confirmed_fixes). With --insight: the dossier's
    analysis generated a new approach — its blocking constraint, inverted,
    became the next idea (increments confirmed_insights). Use --insight for
    open-ended work where there is no verifiable "fix" to count.
    """
    field = "confirmed_insights" if args.insight else "confirmed_fixes"
    if args.amend and not args.note:
        print("error: --amend needs --note (nothing to replace it with)",
              file=sys.stderr)
        return 1
    try:
        path, new_count = D.confirm_dossier(args.dir, args.id, field=field,
                                            note=args.note, amend=args.amend)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    label = "confirmed insights" if args.insight else "confirmed fixes"
    note_str = f" note: {args.note.strip()}" if args.note else ""
    verb = "amended note on" if args.amend else "confirmed"
    print(f"{verb}: {args.id} ({label}: {new_count}){note_str} [{path}]")
    base = Path(args.dir)
    n, skipped = D.rebuild_index(base)
    print(f"indexed {n} dossiers -> {base / 'index.jsonl'}"
          + (f" ({skipped} invalid skipped)" if skipped else ""))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    errors = D.validate_dossier(args.file)
    if errors:
        print(f"INVALID: {args.file}")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"OK: {args.file}")
    try:
        fm = D.read_dossier(args.file)["frontmatter"]
    except ValueError:
        return 0  # validated above; unreachable
    if fm.get("dossier_version") == "0.1":
        print("note: legacy v0.1 dossier (no failure_class); "
              "still usable, ranks without class filtering", file=sys.stderr)
    return 0


def cmd_index(args: argparse.Namespace) -> int:
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr)
        return 1
    n, skipped = D.rebuild_index(base)
    print(f"indexed {n} dossiers -> {base / 'index.jsonl'}"
          + (f" ({skipped} invalid skipped)" if skipped else ""))
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    """Import dossiers from another bank. Shared negative results are the
    network effect: your bank learns from other agents' failures."""
    base = Path(args.dir)
    try:
        result = D.import_dossiers(args.source, base)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for old_id, new_id, _ in result["imported"]:
        if old_id == new_id:
            print(f"imported: {new_id}")
        else:
            print(f"imported: {old_id} -> {new_id} (id collision, renamed)")
    for name, reason in result["skipped"]:
        print(f"skipped: {name} ({reason})", file=sys.stderr)
    premises = result.get("premises", {}) or {}
    for pid in premises.get("added", []):
        print(f"premise imported: {pid}")
    for old_pid, new_pid in (premises.get("renamed", {}) or {}).items():
        print(f"premise imported: {old_pid} -> {new_pid} (id collision, renamed)")
    for pid, reason in premises.get("skipped", []):
        print(f"premise skipped: {pid} ({reason})", file=sys.stderr)
    n, _ = D.rebuild_index(base)
    print(f"indexed {n} dossiers -> {base / 'index.jsonl'}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    """Copy validated dossiers (not the derived index) to a directory for
    sharing. The format is already portable; this is just hygiene."""
    try:
        result = D.export_bank(args.dir, args.out)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for name, reason in result["skipped"]:
        print(f"skipped: {name} ({reason})", file=sys.stderr)
    # v0.2.11: the registry file is not a dossier — never fold it into
    # the dossier count (a bank of 2 dossiers + premises.json used to
    # report "exported 3 dossiers").
    dossiers = [c for c in result["copied"] if c != "premises.json"]
    premises = len(result["copied"]) - len(dossiers)
    plural = "" if len(dossiers) == 1 else "s"
    print(f"exported {len(dossiers)} dossier{plural}, {premises} "
          f"premises file(s) -> {args.out}")
    return 0


# v0.2.12: the uncovered-query log. One JSON line per UNCOVERED
# recall, in the bank directory next to index.jsonl: the query's
# extracted keywords (never the full prompt text), the best score, and
# the closest miss. It is the filing backlog — `garm coverage` ranks
# "file next" from it. Opt out per-run with --no-coverage-log or
# GARM_NO_COVERAGE_LOG=1.
COVERAGE_LOG_NAME = "coverage-log.jsonl"


def _log_uncovered(base: Path, query_keys: list[str], best: float,
                   closest_id: str, matched: list[str],
                   disabled: bool = False) -> None:
    """Append one terms-only line to the uncovered-query log.

    Best effort and silent: the log is a backlog aid, and recall must
    never fail (or chatter) because the bank directory is read-only.
    """
    if disabled or os.environ.get("GARM_NO_COVERAGE_LOG") == "1":
        return
    try:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "terms": list(query_keys),
            "best": round(best, 2),
            "closest": closest_id,
            "matched": list(matched),
        }
        with open(base / COVERAGE_LOG_NAME, "a",
                  encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except OSError:
        pass


def cmd_recall(args: argparse.Namespace) -> int:
    if not math.isfinite(args.min_score):
        print("error: --min-score must be a finite number", file=sys.stderr)
        return 1
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr)
        return 1
    query_keys = D.extract_keywords(args.task)
    try:
        registry = PR.load_registry(base)
    except ValueError as exc:
        print(f"warning: {exc}", file=sys.stderr)
        registry = {"premises": {}}
    scored = []
    dead = []
    live = []
    for md in sorted(base.rglob("*.md")):
        if D.validate_dossier(md):
            continue
        entry = D.build_index_entry(md, base, registry)
        if args.failure_class and entry.get("failure_class") != args.failure_class:
            continue
        if entry.get("premise_dead") and not args.include_dead:
            dead.append(entry)
            continue
        live.append(entry)
    # BM25 needs whole-corpus document frequencies: score in one pass.
    semantic = None
    ranks: dict[str, tuple[int, int]] = {}
    if args.semantic:
        from . import semantic as SEM
        try:
            semantic = SEM.SemanticIndex(base)
            semantic.ensure_ready()
        except SEM.SemanticError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        scores, ranks = RU.score_corpus(
            query_keys, live, semantic=semantic,
            query_text=args.task, return_ranks=True)
    else:
        scores = RU.score_corpus(query_keys, live)
    for entry in live:
        total, sig_n, task_n, body_n, sem_n, fix_b, ins_b, concept_b = (
            scores[entry["id"]])
        overlap = RU.matched_terms(query_keys, entry)
        tag = ""
        if args.semantic:
            rb, rs = ranks[entry["id"]]
            if rs < rb:
                tag = " [semantic]"
        scored.append((total, sig_n, task_n, body_n, sem_n, fix_b, ins_b,
                       concept_b, overlap, tag, entry))
    scored.sort(key=lambda s: (-s[0], -(s[5] + s[6]), s[10]["id"]))
    shown = [s for s in scored if s[0] >= args.min_score]
    # v0.2.12: the coverage verdict — display + log only, ranking
    # untouched. Printed first on stdout so a reader (and the hook)
    # sees the judgment before the table.
    ranked = [(s[0], s[10]) for s in scored]
    verdict, verdict_top, verdict_best, verdict_margin, verdict_terms = (
        RU.coverage_verdict(query_keys, ranked, args.min_score,
                            semantic=args.semantic))
    verdict_terms_s = ",".join(verdict_terms) if verdict_terms else "-"
    verdict_line = (
        f"verdict: {verdict} (best: {verdict_best:.2f}, "
        f"top: {verdict_top['id'] if verdict_top else '-'}, "
        f"grade: {verdict_top.get('evidence_grade', '-') if verdict_top else '-'}, "
        f"margin: {verdict_margin:.2f}, matched: {verdict_terms_s})")
    if scored and not shown:
        # v0.2.12: below threshold is no longer silence on stdout —
        # the UNCOVERED verdict names the best score and the closest
        # miss, and the query is logged (terms only) as the filing
        # backlog. (Genuine absence — empty bank, everything dead or
        # class-filtered out — still reports below, since that is not
        # a below-threshold hit.)
        print(verdict_line)
        _log_uncovered(base, query_keys, verdict_best,
                       verdict_top["id"], verdict_terms,
                       disabled=args.no_coverage_log)
        print(f"no dossiers at or above --min-score {args.min_score} "
              f"(best: {scored[0][0]:.2f})", file=sys.stderr)
        return 0

    def _print_dead_block() -> None:
        print(f"dead routes (premise killed), skipped: {len(dead)}")
        for entry in dead:
            dead_p = PR.dossier_dead_premises(
                registry, entry.get("premises", []),
                dossier_id=entry.get("id"))
            shown_p = ", ".join(dead_p[:2]) + ("…" if len(dead_p) > 2 else "")
            print(f"  - {entry['id']} | {entry['task']} "
                  f"(premise {shown_p} dead)")

    if not shown:
        if dead:
            _print_dead_block()
            # v0.2.10: empty result is not an error (was exit 1).
            print("no live dossiers for this task")
            return 0
        # v0.2.10: empty bank is not an error (was exit 1).
        print(f"no dossiers found in {base}")
        return 0
    print(verdict_line)
    if dead:
        _print_dead_block()
        print()
    top = max(1, args.top)
    for (total, sig_n, task_n, body_n, sem_n, fix_b, ins_b, concept_b,
         overlap, tag, entry) in shown[:top]:
        matched = ",".join(overlap) if overlap else "-"
        fixes = entry.get("confirmed_fixes", 0)
        insights = entry.get("confirmed_insights", 0)
        origin = entry.get("origin") or "?"
        dead_mark = " [premise-dead]" if entry.get("premise_dead") else ""
        sem_col = f" sem:{sem_n:.2f}" if args.semantic else ""
        # Concept label is display-only: recompute it here rather than
        # carrying a string through the scored tuple.
        _, cpair = RU.concept_match(query_keys, entry)
        concept_col = f" concept:{cpair}" if concept_b > 0 else ""
        print(f"{total:6.2f} | {entry['id']} | {entry['task']} "
              f"[{entry['path']}] (from:{origin} "
              f"grade:{entry.get('evidence_grade', 'Observed')} "
              f"sig:{sig_n:.2f} task:{task_n:.2f}"
              f" body:{body_n:.2f}{sem_col} "
              f"fix:{fixes} insight:{insights}{concept_col} matched: {matched}){dead_mark}{tag}")
    # v0.2.11: append the top hit's actionable section — the CLI reader
    # should not have to open the file and sed it out. The hook ignores
    # these lines (its table regex doesn't match them).
    top_entry = shown[0][10]
    try:
        top_sections = D.read_dossier(
            base / top_entry["path"])["sections"]
        changed = top_sections.get(
            "what retrieval would have changed", "").strip()
    except (ValueError, OSError):
        top_sections = {}
        changed = ""
    if changed:
        print()
        print(f"--- What retrieval would have changed "
              f"(top hit: {top_entry['id']}) ---")
        print(changed)
    # v0.2.14: append the top hit's machine-checkable layer — the claims
    # and trigger, so the agent gets the checkable part without opening
    # the file. Same --- header format as the actionable section, so the
    # hook ignores these lines too. Absent or guidance-only sections
    # print nothing.
    layer = D.machine_layer(top_sections)
    if layer["claims"]:
        print()
        print(f"--- Machine-checkable claims "
              f"(top hit: {top_entry['id']}) ---")
        for c in layer["claims"]:
            print(f"- [{c['id']}] ({c['kind']}) {c['statement']} "
                  f"— status: {c['status']} — evidence: {c['evidence']}")
    trig = layer["trigger"]
    if trig["when"] or trig["then"]:
        print()
        print(f"--- Trigger (top hit: {top_entry['id']}) ---")
        for w in trig["when"]:
            print(f"when: {w}")
        for t in trig["then"]:
            print(f"then: {t}")
    return 0


def cmd_coverage(args: argparse.Namespace) -> int:
    """The bank-level view (v0.2.12): what the bank covers, where it is
    thin, and what to file next.

    Per-failure-class counts include the zeros — a class with no
    dossiers is a fact about the bank, not an absence of data.
    Signature-term clusters show which failure signatures the bank
    actually backs and how many dossiers back each term. Thin spots
    are classes with 0–1 dossiers and signature terms appearing in
    exactly one dossier. "File next" ranks those thin spots by how
    often recent UNCOVERED queries rhymed with them (same-term or
    alias match against the coverage log); it is a suggestion, never
    an auto-file.
    """
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr)
        return 1
    log_path = base / COVERAGE_LOG_NAME
    if args.clear:
        n = 0
        if log_path.is_file():
            try:
                with open(log_path, encoding="utf-8") as fh:
                    n = sum(1 for _ in fh)
                log_path.unlink()
            except OSError as exc:
                print(f"error: cannot clear {log_path}: {exc}",
                      file=sys.stderr)
                return 1
        print(f"cleared {n} logged uncovered "
              f"quer{'y' if n == 1 else 'ies'}")
        return 0
    try:
        registry = PR.load_registry(base)
    except ValueError as exc:
        print(f"warning: {exc}", file=sys.stderr)
        registry = {"premises": {}}
    entries = []
    for md in sorted(base.rglob("*.md")):
        if D.validate_dossier(md):
            continue
        entries.append(D.build_index_entry(md, base, registry))
    class_counts = {cls: 0 for cls in D.VALID_FAILURE_CLASSES}
    unclassified = 0
    dead = 0
    sig_counter: Counter = Counter()
    for entry in entries:
        cls = entry.get("failure_class")
        if cls in class_counts:
            class_counts[cls] += 1
        else:
            unclassified += 1
        if entry.get("premise_dead"):
            dead += 1
        sig_counter.update(entry.get("sig_keywords") or [])
    print(f"Coverage for {base} ({len(entries)} dossiers"
          + (f", {dead} dead routes" if dead else "") + "):")
    print("By failure class:")
    for cls in D.VALID_FAILURE_CLASSES:
        print(f"  {cls}: {class_counts[cls]}")
    if unclassified:
        print(f"  (unclassified: {unclassified})")
    print("Signature-term clusters (top 10):")
    # Display filter: a term in nearly every dossier is boilerplate
    # (the "Name:" header, prose glue like "if"), not a cluster; a
    # token with fewer than 2 letters is a number or fragment
    # ("5777", "10m"), not a signature term. Both filters are display
    # only — the counts underneath are unchanged.
    n_entries = len(entries)

    def _display_term(term: str, count: int) -> bool:
        letters = sum(c.isalpha() for c in term)
        return letters >= 2 and count <= 0.75 * n_entries

    shown_clusters = [(t, c) for t, c in sig_counter.most_common()
                      if _display_term(t, c)]
    if shown_clusters:
        for term, count in shown_clusters[:10]:
            print(f"  {term}: {count}")
        if len(shown_clusters) > 10:
            print(f"  (+{len(shown_clusters) - 10} more terms)")
    else:
        print("  (none)")
    thin_classes = [cls for cls in D.VALID_FAILURE_CLASSES
                    if class_counts[cls] <= 1]
    singleton_terms = sorted(t for t, c in sig_counter.items()
                             if c == 1 and _display_term(t, c))
    print("Thin spots (0-1 dossiers):")
    if not thin_classes and not singleton_terms:
        print("  (none)")
    for cls in thin_classes:
        print(f"  {cls}: {class_counts[cls]} dossier"
              f"{'' if class_counts[cls] == 1 else 's'}")
    for term in singleton_terms[:10]:
        print(f'  signature term "{term}" appears in 1 dossier')
    if len(singleton_terms) > 10:
        print(f"  (+{len(singleton_terms) - 10} more singleton terms)")
    # "File next": rank the thin spots by how often recent UNCOVERED
    # queries rhymed with them.
    logged_terms: list[list[str]] = []
    if log_path.is_file():
        try:
            with open(log_path, encoding="utf-8") as fh:
                for line in fh:
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(rec.get("terms"), list):
                        logged_terms.append([str(t) for t in rec["terms"]])
        except OSError:
            logged_terms = []
    print(f"File next (from {len(logged_terms)} uncovered "
          f"quer{'y' if len(logged_terms) == 1 else 'ies'}):")
    if not logged_terms:
        print("  (no uncovered queries logged yet — file next is "
              "unranked; thin spots above are the candidates)")
        return 0
    ranked_terms: list[tuple[int, str]] = []
    for term in singleton_terms:
        hits = 0
        for terms in logged_terms:
            if any(RU.find_match(t, [term]) is not None for t in terms):
                hits += 1
        if hits:
            ranked_terms.append((hits, term))
    ranked_terms.sort(key=lambda t: (-t[0], t[1]))
    for hits, term in ranked_terms[:5]:
        print(f'  "{term}": {hits} uncovered quer'
              f"{'y' if hits == 1 else 'ies'} rhymed with it — "
              f"file a dossier on it")
    if not ranked_terms:
        print("  (no logged query rhymed with a thin spot)")
    empty_classes = [cls for cls in D.VALID_FAILURE_CLASSES
                     if class_counts[cls] == 0]
    if empty_classes:
        print("  classes with no dossiers at all: "
              + ", ".join(empty_classes)
              + " — file here when a query rhymes")
    return 0


def cmd_semantic_warmup(args: argparse.Namespace) -> int:
    """Download and cache the Tier 2 embedding model. The only command
    that ever downloads the model."""
    from . import semantic as SEM
    try:
        print(SEM.warmup())
    except SEM.SemanticError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    base = Path(args.dir)
    if not base.is_dir():
        print(f"error: directory not found: {base}", file=sys.stderr)
        return 1
    rows = []
    for md in sorted(base.rglob("*.md")):
        if D.validate_dossier(md):
            continue
        parsed = D.read_dossier(md)  # validated above; cannot fail
        fm = parsed["frontmatter"]
        rows.append((
            fm["id"],
            D._origin_of(fm),
            fm.get("failure_class") or "-",
            D._confirmed_fixes_of(fm),
            D._confirmed_insights_of(fm),
            D.evidence_grade(fm, D.machine_layer(parsed["sections"])["claims"]),
            fm["outcome"],
            fm["task"],
        ))
    if not rows:
        print(f"no dossiers found in {base}")
        return 0
    rows.sort(key=lambda r: r[0])
    # v0.2.11: the task column was 40 chars, which truncated dossiers
    # into indistinguishability; ids run to 61 chars (date + 50-char
    # slug), so both columns get room.
    print(f"{'ID':64} {'ORIGIN':18} {'CLASS':15} {'FIX':4} {'INS':4} "
          f"{'GRADE':9} {'OUTCOME':9} TASK")
    for (dossier_id, origin, failure_class, fixes, insights, grade,
         outcome, task) in rows:
        task_short = task if len(task) <= 80 else task[:77] + "..."
        print(f"{dossier_id[:64]:64} {origin[:18]:18} "
              f"{failure_class[:15]:15} {fixes:<4} {insights:<4} "
              f"{grade:9} {outcome:9} {task_short}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="garm",
        description=(
            f"Garm failure-memory CLI (dossier spec v{D.SPEC_VERSION}). "
            "Hand-operated: the agent writes "
            "the analysis; this tool handles structure, storage, validation, "
            "and retrieval."
        ),
    )
    parser.add_argument("--version", action="version",
                        version=f"garm {_VERSION}",
                        help="print the package version and exit")
    sub = parser.add_subparsers(dest="command", required=True, metavar="command")

    p_version = sub.add_parser("version", help="print the package version")
    p_version.set_defaults(func=cmd_version)

    p_connect = sub.add_parser(
        "connect",
        help="wire the Garm MCP server into your AI tool (one command)",
        description=(
            "Merge a `garm` MCP server entry into the tool's config so "
            "your AI can recall and autopsy without hand-edited JSON. "
            "Needs the server installed: pip install \"garm-memory[mcp]\". "
            "The config is backed up before writing; a different existing "
            "`garm` entry is never overwritten without --force."
        ),
    )
    p_connect.add_argument("tool", choices=CN.TOOLS,
                           help="which AI tool to wire up")
    p_connect.add_argument("--dir", default=None,
                           help="dossier bank directory "
                                "(default: ~/.garm/dossiers, created if "
                                "missing)")
    p_connect.add_argument("--dry-run", action="store_true",
                           help="print the planned change, write nothing")
    p_connect.add_argument("--force", action="store_true",
                           help="replace a different existing `garm` entry")
    p_connect.set_defaults(func=cmd_connect)

    p_hook = sub.add_parser(
        "hook",
        help="install the filing-prompt hook (prompt an autopsy after "
             "a failure the bank doesn't cover)",
        description=(
            "Merge the filing-prompt hook into Claude Code's settings "
            "(~/.claude/settings.json) or Codex's hooks file "
            "(~/.codex/hooks.json; Codex then needs one /hooks trust "
            "tap). When a Bash command "
            "fails and recall finds no covering dossier, the agent "
            "gets one factual prompt to file an autopsy — at most once "
            "per failure signature per session, never blocking. "
            "The settings file is backed up before writing; a "
            "different existing Garm hook is never replaced without "
            "--force."
        ),
    )
    p_hook.add_argument("tool", choices=HK.HOOK_TOOLS,
                        help="which AI tool to wire up")
    p_hook.add_argument("--dir", default=None,
                        help="dossier bank directory "
                             "(default: ~/.garm/dossiers, created if "
                             "missing)")
    p_hook.add_argument("--dry-run", action="store_true",
                        help="print the planned change, write nothing")
    p_hook.add_argument("--force", action="store_true",
                        help="replace a different existing Garm hook")
    p_hook.add_argument("--remove", action="store_true",
                        help="remove the Garm filing-prompt hook "
                             "(other hooks and the bank are untouched)")
    p_hook.set_defaults(func=cmd_hook)

    # Hidden handler the installed hook invokes; not user-facing.
    p_hook_run = sub.add_parser("_hook")
    p_hook_run.add_argument("tool", choices=HK.HOOK_TOOLS)
    p_hook_run.add_argument("--dir", default=None)
    p_hook_run.set_defaults(func=cmd_hook_run)

    p_init = sub.add_parser(
        "init",
        help="scaffold a new dossier from the template",
        description=(
            "Scaffold a new dossier from the template. The id is derived "
            "from the date and task slug (capped at 50 characters, "
            "broken at a word boundary); "
            "`created` is the machine's local date. A scaffold is not a "
            "dossier: fill in every section honestly, then validate — "
            "`validate` rejects sections left as the template's placeholder "
            "text."
        ),
    )
    p_init.add_argument("--task", required=True, help="one-line description of the failed task")
    p_init.add_argument("--agent", required=True, help="which agent/scaffold ran it, e.g. claude-code")
    p_init.add_argument("--outcome", default="failed", choices=["failed", "recovered"],
                        help="failed (default) or recovered")
    p_init.add_argument("--class", dest="failure_class", required=True,
                        choices=D.VALID_FAILURE_CLASSES,
                        help="what kind of failure this was "
                             f"({', '.join(D.VALID_FAILURE_CLASSES)})")
    p_init.add_argument("-o", "--out-dir", "--dir", dest="out_dir",
                        default="dossiers",
                        help="directory to write into (created if missing)")
    p_init.set_defaults(func=cmd_init)

    p_autopsy = sub.add_parser(
        "autopsy",
        help="assisted drafting: answer questions, get a dossier draft",
        description=(
            "Closing-ceremony interview. Asks a short series of sharp "
            "questions (what broke, what took too long, what assumption "
            "failed, what retrieval would have changed) and writes the "
            "answers into a pre-filled dossier draft — no more blank page. "
            "Nothing is invented: unanswered sections keep the scaffold's "
            "guidance, and a draft with empty required sections fails "
            "`validate` by design, naming what still needs writing. The "
            "draft is printed for review before saving (interactive mode "
            "asks to confirm; --answers prints it without blocking on a "
            "prompt, so agents never hang), and indexed when "
            "valid. --answers runs non-interactively from a JSON file; "
            "--record runs non-interactively from a JSON run record "
            "(attempts with results, mapped onto the answers); "
            "answer keys: task, agent, failure_class, outcome, "
            "what_was_tried, root_cause, failure_signature, "
            "blocking_constraint, challengeable_premises, "
            "what_retrieval_would_have_changed, open_questions, tokens, "
            "premises, confidence, claims, trigger."
        ),
    )
    p_autopsy.add_argument("--task", default="",
                           help="pre-answer: what was being attempted")
    p_autopsy.add_argument("--agent", default="",
                           help="pre-answer: which agent ran it")
    p_autopsy.add_argument("--class", dest="failure_class", default="",
                           choices=D.VALID_FAILURE_CLASSES,
                           help="pre-answer: the failure class")
    p_autopsy.add_argument("--outcome", default="",
                           choices=["failed", "recovered"],
                           help="pre-answer: outcome (default: failed)")
    p_autopsy.add_argument("--answers", default="",
                           help="JSON file of answers for non-interactive "
                                "drafting (keys listed in --help description)")
    p_autopsy.add_argument("--record", default="",
                           help="JSON run record for non-interactive "
                                "drafting: task, agent, outcome, "
                                "failure_class, attempts (list of "
                                "{\"what\": ..., \"result\": ...} or "
                                "strings), plus any answer key. Attempts "
                                "map to what_was_tried; claims and trigger "
                                "go to the machine-checkable layer.")
    p_autopsy.add_argument("--yes", action="store_true",
                           help="skip the save confirmation in "
                                "interactive mode")
    p_autopsy.add_argument("--dir", default="dossiers",
                           help="dossier directory (created if missing)")
    p_autopsy.set_defaults(func=cmd_autopsy)

    p_validate = sub.add_parser("validate", help="check a dossier against the spec")
    p_validate.add_argument("file", help="dossier markdown file to check")
    p_validate.set_defaults(func=cmd_validate)

    p_confirm = sub.add_parser(
        "confirm",
        help="record that a dossier earned its keep in a later run",
        description=(
            "Increment a dossier's confirm counter. By default this is "
            "confirmed_fixes: use it when a retrieved dossier prevented a "
            "specific repeat or fixed a verifiable failure. With --insight, "
            "it increments confirmed_insights instead: use it when a "
            "dossier's analysis generated a new approach — its blocking "
            "constraint, inverted, became the next idea. That's the signal "
            "for open-ended work where there is no verifiable 'fix' to "
            "count. Confirmed dossiers rank higher in recall — this is how "
            "the dossier bank learns which autopsies earn their keep. "
            "The index is rebuilt automatically."
        ),
    )
    p_confirm.add_argument("id", help="dossier id (frontmatter `id:` value)")
    p_confirm.add_argument("--dir", default="dossiers", help="dossier directory")
    p_confirm.add_argument("--insight", action="store_true",
                           help="count a generated approach, not a fixed failure")
    p_confirm.add_argument("--note", default=None,
                           help="one-line description of what the fix was "
                                f"(max {D.CONFIRM_NOTE_MAX_LEN} chars), stored "
                                "on the dossier so the track record is "
                                "auditable")
    p_confirm.add_argument("--amend", action="store_true",
                           help="replace the note on the most recent confirm "
                                "without incrementing the counter (v0.2.10: "
                                "for when you confirmed and then realized the "
                                "note was missing or wrong)")
    p_confirm.set_defaults(func=cmd_confirm)

    p_check = sub.add_parser("check", help="re-verify checkable premises; --approach gates known dead ends")
    p_check.add_argument("--dir", default="dossiers", help="dossier directory")
    p_check.add_argument("--root", default=None, help="project root for premise paths")
    p_check.add_argument("--approach", default=None, help="fail if approach is COVERED")
    p_check.add_argument("--min-score", type=float, default=1.0)
    p_check.add_argument("--run-commands", action="store_true",
                         help="allow command-succeeds premises to execute")
    p_check.set_defaults(func=CK.cmd_check)

    p_index = sub.add_parser("index", help="rebuild dossiers/index.jsonl")
    p_index.add_argument("--dir", default="dossiers", help="dossier directory")
    p_index.set_defaults(func=cmd_index)

    p_recall = sub.add_parser(
        "recall",
        help="rank dossiers for a task description",
        description=(
            "Rank dossiers by BM25 lexical score: signature-term matches "
            "count DOUBLE (the failure signature is the retrieval "
            "key), task-term and body-section matches single, and each "
            "confirmed fix or confirmed insight adds 1 point up to a cap of "
            "5 each — but only when the base score is positive, so boosts "
            "amplify evidence instead of manufacturing it. Below "
            "--min-score (default 1.0, matching the Claude Code hook), "
            "recall prints only the verdict line (UNCOVERED, with the "
            "best score and the closest miss) on stdout and logs the "
            "query terms to coverage-log.jsonl — a 0.00 \"hit\" is still "
            "never served as a hit. Above the threshold the verdict "
            "reads COVERED (top hit matches a signature term and "
            "clearly beats the runner-up) or THIN (served, but flagged "
            "weak). "
            "The top hit's \"What retrieval would have changed\" section "
            "is appended, so the CLI reader gets the actionable part "
            "without opening the file. "
            "Ties break by total confirms, then "
            "dossier id. Before matching, Unicode math "
            "symbols are canonicalized to words (χ → chi, x² → x 2) and "
            "query terms expand through a curated synonym map (flaky ~ "
            "intermittent, primes ~ prime), so paraphrases match. BM25 "
            "weights terms by rarity: a word in every dossier barely "
            "counts, a distinctive term counts a lot. This is "
            "still keyword matching, NOT semantic similarity: no embeddings, "
            "no model calls, no magic — just smarter weighting, and the "
            "`matched:` column shows alias matches as `query~dossier-term` "
            "so you can see exactly what matched. It finds "
            "dossiers that talk about the same things, weighted toward the "
            "parts of a dossier written to be matched on and toward dossiers "
            "with a track record. "
            "With --semantic, an opt-in Tier 2 meaning lane takes the "
            "lead: embedding cosine similarity (local model, one `garm semantic "
            "warmup` needed) ranks by meaning, with the BM25 subscores still "
            "shown; hits the meaning lane ranked above the BM25 lane are "
            "tagged [semantic], and a sem: subscore column appears. "
            "Output columns per hit: TOTAL | id | task [path] "
            "(from:origin grade:<Proven|Observed|Claimed> sig:<n> task:<n> "
            "body:<n> fix:<n> insight:<n> "
            "[concept:<a>+<b>] matched: <terms>). sig: counts matched signature terms (each "
            "worth 2 points); task: counts matched task terms (1 point "
            "each); body: counts matched body-section terms (1 point "
            "each); fix:/insight: show the dossier's confirmed counters "
            "(each adds up to 5 points, already included in TOTAL); "
            "concept: appears only when two query terms sit adjacently "
            "in the dossier's signature name (a flat +3.00 on TOTAL) — "
            "the query naming the concept, not just sharing its words."
        ),
    )
    p_recall.add_argument("--task", required=True, help="describe the current task")
    p_recall.add_argument("--dir", default="dossiers", help="dossier directory")
    p_recall.add_argument("--top", type=int, default=3, help="how many to show (default 3)")
    p_recall.add_argument("--min-score", type=float, default=1.0,
                          help="minimum total score to print (default 1.0, "
                               "matching the Claude Code hook's "
                               "GARM_MIN_SCORE default). Below threshold, "
                               "recall prints only the verdict line "
                               "(UNCOVERED) on stdout — a 0.00 \"hit\" is "
                               "noise. Use 0 to see everything, "
                               "as older versions did.")
    p_recall.add_argument("--class", dest="failure_class",
                          choices=D.VALID_FAILURE_CLASSES, default=None,
                          help="only consider dossiers of this failure class")
    p_recall.add_argument("--include-dead", action="store_true",
                          help="also rank dead routes (premise killed), "
                               "marked [premise-dead]; by default they are "
                               "listed separately and excluded from ranking")
    p_recall.add_argument("--semantic", action="store_true",
                          help="EXPERIMENTAL opt-in meaning lane (Tier 2): rank by "
                               "embedding cosine similarity (meaning) instead "
                               "of BM25 keywords. Needs the fastembed package "
                               "(pip install garm-memory[semantic]) and one "
                               "`garm semantic warmup` run. Field tests show it "
                               "does not reliably beat BM25 and may surface "
                               "topically-similar but irrelevant dossiers.")
    p_recall.add_argument("--no-coverage-log", action="store_true",
                          help="do not log this query if it comes back "
                               "UNCOVERED (v0.2.12: UNCOVERED recalls are "
                               "otherwise appended, terms only, to "
                               "coverage-log.jsonl in the bank directory). "
                               "GARM_NO_COVERAGE_LOG=1 does the same.")
    p_recall.set_defaults(func=cmd_recall)

    p_coverage = sub.add_parser(
        "coverage",
        help="show what the bank covers, where it is thin, what to file next",
        description=(
            "The bank-level view (v0.2.12): per-failure-class counts "
            "including the zeros, signature-term clusters with how many "
            "dossiers back each term, thin spots (classes with 0-1 "
            "dossiers, signature terms appearing in exactly one "
            "dossier), and a ranked 'file next' list drawn from the "
            "uncovered-query log (coverage-log.jsonl, written by "
            "UNCOVERED recalls). Read-only except --clear, which empties "
            "the log. This never files anything itself."
        ),
    )
    p_coverage.add_argument("--dir", default="dossiers",
                            help="dossier directory")
    p_coverage.add_argument("--clear", action="store_true",
                            help="empty the uncovered-query log")
    p_coverage.set_defaults(func=cmd_coverage)

    p_list = sub.add_parser("list", help="compact table of dossiers")
    p_list.add_argument("--dir", default="dossiers", help="dossier directory")
    p_list.set_defaults(func=cmd_list)

    p_import = sub.add_parser(
        "import",
        help="import dossiers from another bank (shared failures)",
        description=(
            "Copy dossiers from another bank (a directory or a single .md "
            "file) into this one. Each incoming dossier is validated "
            "first; invalid ones are skipped with reasons. Id collisions "
            "are renamed to <id>--from-<agent> — never overwritten — "
            "unless the incoming file is byte-identical to the one "
            "already banked, in which case it is skipped as already in "
            "bank. The index is rebuilt automatically. This is the network "
            "effect: your bank learns from other agents' failures."
        ),
    )
    p_import.add_argument("source", help="dossier bank directory or .md file")
    p_import.add_argument("--dir", default="dossiers",
                          help="dossier directory to import into")
    p_import.set_defaults(func=cmd_import)

    p_export = sub.add_parser(
        "export",
        help="copy validated dossiers to a directory for sharing",
        description=(
            "Copy validated dossier .md files (not the derived index.jsonl) "
            "to a directory for sharing. The format is already portable; "
            "this is just hygiene."
        ),
    )
    p_export.add_argument("-o", "--out", required=True,
                          help="output directory (created if missing)")
    p_export.add_argument("--dir", default="dossiers", help="dossier directory")
    p_export.set_defaults(func=cmd_export)

    # v0.2.4: premise registry — close big routes. A premise is a load-bearing
    # claim a whole family of approaches assumes. Register it once, declare
    # it in dossiers' ## Premises sections, and kill it when the evidence
    # says it's false: every approach resting on it (transitively) dies.
    p_premise = sub.add_parser(
        "premise",
        help="register, kill, or list load-bearing premises",
        description=(
            "Close big routes. `garm premise add` registers a "
            "load-bearing claim a family of approaches assumes "
            "(--depends-on names the big routes it rests on). Dossiers "
            "declare their premises in an optional ## Premises section — "
            "at birth via `garm autopsy` (it asks, optionally), or after "
            "the fact via `garm premise attach <id> --dossier <dossier>`. "
            "`garm premise kill <id> --by <dossier>` marks the claim "
            "false: the premise and everything under it dies transitively, "
            "the index is rebuilt, and recall stops suggesting dead "
            "routes. One closed big route closes a thousand small routes."
        ),
    )
    p_sub = p_premise.add_subparsers(dest="premise_command", required=True,
                                     metavar="premise-command")

    p_add = p_sub.add_parser("add", help="register a premise")
    p_add.add_argument("--statement", required=True,
                       help="the load-bearing claim, e.g. 'C7[K4] is biplanar'")
    p_add.add_argument("--depends-on", default="",
                       help="comma-separated parent premise ids this "
                            "premise assumes hold (the big routes it rests on)")
    p_add.add_argument("--dir", default="dossiers", help="dossier directory")
    p_add.set_defaults(func=cmd_premise_add)

    p_kill = p_sub.add_parser(
        "kill", help="kill a premise (close the big route)",
        description=(
            "Close the big route: mark a premise false. The premise and "
            "everything under it dies transitively; the index is rebuilt "
            "and recall stops suggesting the dead routes. --by names the "
            "dossier (or note) that killed it; --evidence records how "
            "strong the evidence was (proof, our-tests, outside-work)."
        ))
    p_kill.add_argument("id", help="premise id, e.g. P-20261011-001")
    p_kill.add_argument("--by", required=True,
                        help="dossier id (or short note) that killed it")
    p_kill.add_argument("--evidence", default=None,
                        choices=["proof", "our-tests", "outside-work"],
                        help="how strong the evidence was: proof (we proved "
                             "it false), our-tests (our experiments ruled it "
                             "out), outside-work (someone else's result)")
    p_kill.add_argument("--dir", default="dossiers", help="dossier directory")
    p_kill.set_defaults(func=cmd_premise_kill)

    p_attach = p_sub.add_parser(
        "attach", help="link a dossier to a premise",
        description=(
            "Retro-link a dossier to a premise: add the premise id to "
            "the dossier's ## Premises section (creating it if absent) "
            "and rebuild the index, so a later kill actually touches "
            "the dossier. Attaching an already-linked premise is a "
            "no-op that says so."
        ))
    p_attach.add_argument("id", help="premise id, e.g. P-20261011-001")
    p_attach.add_argument("--dossier", required=True,
                          help="dossier id to link the premise to")
    p_attach.add_argument("--dir", default="dossiers", help="dossier directory")
    p_attach.set_defaults(func=cmd_premise_attach)

    p_reopen = p_sub.add_parser(
        "reopen", help="reopen a killed premise",
        description=(
            "Reopen a killed premise: it goes back to open, along with "
            "every premise that died only because of its kill (marked "
            "'inherited from <id>'). Premises killed independently keep "
            "their own killer and stay dead. The index is rebuilt and "
            "recall suggests the revived routes again. --by names who is "
            "reopening it."
        ))
    p_reopen.add_argument("id", help="premise id, e.g. P-20261011-001")
    p_reopen.add_argument("--by", required=True,
                         help="who is reopening it (name or short note)")
    p_reopen.add_argument("--dir", default="dossiers", help="dossier directory")
    p_reopen.set_defaults(func=cmd_premise_reopen)

    p_plist = p_sub.add_parser("list", help="list registered premises")
    p_plist.add_argument("--dir", default="dossiers", help="dossier directory")
    p_plist.set_defaults(func=cmd_premise_list)

    p_semantic = sub.add_parser(
        "semantic", help="opt-in meaning lane (Tier 2) utilities")
    sem_sub = p_semantic.add_subparsers(dest="semantic_cmd", required=True)
    p_warmup = sem_sub.add_parser(
        "warmup",
        help="download the embedding model once and cache it",
        description=(
            "Download the Tier 2 embedding model (BAAI/bge-small-en-v1.5, "
            "a few hundred MB) once and cache it locally. This is the "
            "ONLY command that downloads the model — `garm recall "
            "--semantic` never downloads mid-turn, it only reads the "
            "cache. Needs the fastembed package: "
            "pip install garm-memory[semantic]."
        ))
    p_warmup.set_defaults(func=cmd_semantic_warmup)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        # Expected user-facing errors (corrupt registry, unreadable
        # files, bad records) print cleanly, never as a traceback.
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

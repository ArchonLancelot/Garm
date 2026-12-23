"""Assisted autopsy drafting: a closing-ceremony interview that turns
answers into a pre-filled dossier draft.

v0.2.5. The blank page is the friction: ``garm init`` scaffolds the
structure, but the agent still has to write every section from nothing.
``garm autopsy`` instead asks a short series of sharp questions — what
broke, what took too long, what assumption failed, what retrieval would
have changed — and writes the answers into the dossier sections.

The CLI never invents analysis. Answers go into the sections verbatim
(light formatting only: multi-line attempt lists become bullets). Any
section left unanswered keeps the scaffold's guidance text; a draft with
empty *required* sections fails ``validate`` by design, and the command
says exactly which sections still need writing. Optional sections left
blank are stripped from the draft entirely, so the file only ever
contains real content. The draft is printed for review before it is
saved, and it is only indexed when it validates.

v0.2.15: the machine-checkable layer is a first-class autopsy answer.
``claims`` and ``trigger`` are answer keys like any other section: the
interview asks for them (optional), ``--answers`` and ``--record``
accept them, and the draft carries them as real sections — so a dossier
filed through autopsy now has the same checkable layer as one written
by hand. Claims are normalized to the strict ``- [C1] (kind) statement
— status: <status> — evidence: <pointer>`` lines; a malformed claim is
a hard input error (nothing is written). ``--record`` drafts from a
run record instead of an interview: a JSON file describing what a run
did (attempts with results) and what it found, so a runner can file a
dossier mechanically without answering 14 questions.

Three ways to drive it:
  interactive   answer the questions at the prompts (flags pre-answer)
  --answers     non-interactive: a JSON file mapping answer keys to text
  --record      non-interactive: a JSON run record (see load_record_file)
  MCP           ``garm_autopsy`` takes the same answers as a dict

Answer keys for --answers / MCP (values are strings, or lists of strings
for ``what_was_tried`` and ``premises``):
  task, agent, failure_class, outcome, evidence_grade,
  what_was_tried, root_cause, failure_signature, blocking_constraint,
  challengeable_premises, what_retrieval_would_have_changed,
  open_questions, tokens, premises, confidence,
  claims, trigger

``evidence_grade`` accepts only ``claimed`` — the honest downgrade for
an untested guess. Proven is derived (verified claim or a confirmed
fix) and Observed is the default; neither can be declared.

``claims`` accepts: a list of dicts (``kind``, ``statement``, ``status``,
``evidence``, optional ``id``), a list of strings in the strict claim
format, or a multiline string in the strict format. The interview takes
one claim per line as ``kind | statement | status | evidence`` and
auto-numbers them C1, C2, ...
``trigger`` accepts: a dict (``when`` and ``then`` lists), a list of
``when:``/``then:`` strings, or a multiline string of ``when:``/``then:``
lines. The interview takes one ``when:`` or ``then:`` line each.

Run-record keys for --record (see load_record_file for the full spec):
  task, agent, outcome, failure_class (required, as in answers),
  attempts (required: list of {"what": ..., "result": ...} or strings),
  plus any answer key above (root_cause, failure_signature,
  blocking_constraint, what_retrieval_would_have_changed, confidence,
  claims, trigger, challengeable_premises, open_questions, tokens,
  premises). Attempts map to ``what_was_tried``; everything else maps
  by key.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

from . import dossier as D
from . import premise as PR

# v0.2.15: the machine-checkable layer as autopsy answers. Kinds and
# statuses mirror dossier.py's claim format; the normalizers below turn
# every accepted input shape into the strict section text, and raise
# ValueError on anything malformed — before anything is written.
_CLAIM_KINDS = ("constraint", "premise", "rule", "fact")
_CLAIM_ID_RE = re.compile(r"^C\d+$")


def _validate_claim_dict(claim: dict) -> dict:
    """Check one structured claim dict; return a clean copy.

    Required: kind, statement, status, evidence. ``id`` is optional
    (auto-numbered when absent). A verified claim needs a real evidence
    pointer — 'none' is only for open/refuted claims.
    """
    if not isinstance(claim, dict):
        raise ValueError(f"claim must be an object, got {claim!r}")
    unknown = [k for k in claim if k not in
               ("kind", "statement", "status", "evidence", "id")]
    if unknown:
        raise ValueError(
            f"claim has unknown field(s): {', '.join(sorted(unknown))}; "
            f"known fields: kind, statement, status, evidence, id")
    kind = str(claim.get("kind", "")).strip()
    if kind not in _CLAIM_KINDS:
        raise ValueError(
            f"claim kind {kind!r} must be one of {list(_CLAIM_KINDS)}")
    statement = str(claim.get("statement", "")).strip()
    if not statement:
        raise ValueError("claim statement must not be empty")
    status = str(claim.get("status", "")).strip()
    if status not in D._CLAIM_STATUSES:
        raise ValueError(
            f"claim status {status!r} must be one of "
            f"{list(D._CLAIM_STATUSES)}")
    evidence = str(claim.get("evidence", "")).strip()
    if not evidence:
        raise ValueError("claim evidence must not be empty (use 'none' "
                         "for an open/refuted claim with no source)")
    if status == "verified" and evidence.lower() == "none":
        raise ValueError(
            "claim is 'verified' but has evidence 'none' — a verified "
            "claim needs a source")
    cid = claim.get("id")
    if cid is not None:
        cid = str(cid).strip()
        if not _CLAIM_ID_RE.match(cid):
            raise ValueError(
                f"claim id {cid!r} must look like 'C1', 'C2', ...")
    return {"id": cid, "kind": kind, "statement": statement,
            "status": status, "evidence": evidence}


def _parse_claim_line(line: str) -> dict:
    """Parse one claim line into a dict.

    Two forms: the strict dossier format
    ``- [C1] (rule) statement — status: verified — evidence: pointer``
    (the id is optional in input; auto-numbered when absent), and the
    interview shorthand ``kind | statement | status | evidence``.
    """
    stripped = line.strip()
    if not stripped:
        raise ValueError("claim line must not be empty")
    m = D._CLAIM_RE.match(stripped)
    if m:
        cid, kind, stmt, status, evidence = m.groups()
        return _validate_claim_dict({
            "id": cid, "kind": kind, "statement": stmt,
            "status": status, "evidence": evidence})
    parts = [p.strip() for p in stripped.split("|")]
    if len(parts) == 4:
        kind, statement, status, evidence = parts
        return _validate_claim_dict({
            "kind": kind, "statement": statement,
            "status": status, "evidence": evidence})
    raise ValueError(
        f"claim line does not match either form — use the strict "
        f"'- [C1] (kind) statement — status: <status> — evidence: "
        f"<pointer>' or the shorthand 'kind | statement | status | "
        f"evidence': {line!r}")


def normalize_claims(value) -> str:
    """Normalize any accepted claims input to strict claim-line text.

    Accepts a list of dicts, a list of strict-format strings, or a
    multiline string in the strict format. Claims without an explicit
    id are auto-numbered C1, C2, ... in order; duplicate ids are an
    error. Returns the section text (one strict line per claim).
    """
    if isinstance(value, str):
        lines = [l for l in value.splitlines() if l.strip()]
        parsed = [_parse_claim_line(l) for l in lines]
    elif isinstance(value, list):
        parsed = []
        for item in value:
            if isinstance(item, dict):
                parsed.append(_validate_claim_dict(item))
            elif isinstance(item, str):
                parsed.append(_parse_claim_line(item))
            else:
                raise ValueError(
                    f"claim must be an object or a string, got {item!r}")
    else:
        raise ValueError(
            f"claims must be a list or a string, got {type(value).__name__}")
    if not parsed:
        raise ValueError("claims must not be empty (omit the key to "
                         "skip the section)")
    seen: set[str] = set()
    next_n = 1
    out: list[str] = []
    for claim in parsed:
        cid = claim["id"]
        if cid is None:
            while f"C{next_n}" in seen:
                next_n += 1
            cid = f"C{next_n}"
            next_n += 1
        if cid in seen:
            raise ValueError(f"duplicate claim id {cid!r}")
        seen.add(cid)
        out.append(f"- [{cid}] ({claim['kind']}) {claim['statement']} "
                   f"— status: {claim['status']} — evidence: "
                   f"{claim['evidence']}")
    return "\n".join(out)


def normalize_trigger(value) -> str:
    """Normalize any accepted trigger input to when:/then: line text.

    Accepts a dict (``when`` and ``then`` lists), a list of ``when:`` /
    ``then:`` strings, or a multiline string of ``when:`` / ``then:``
    lines. At least one non-empty ``when:`` and one non-empty ``then:``
    are required; anything else is an error.
    """
    if isinstance(value, dict):
        unknown = [k for k in value if k not in ("when", "then")]
        if unknown:
            raise ValueError(
                f"trigger has unknown field(s): {', '.join(sorted(unknown))}; "
                f"known fields: when, then")
        whens = value.get("when") or []
        thens = value.get("then") or []
        if not isinstance(whens, list) or not all(isinstance(w, str) for w in whens):
            raise ValueError("trigger 'when' must be a list of strings")
        if not isinstance(thens, list) or not all(isinstance(t, str) for t in thens):
            raise ValueError("trigger 'then' must be a list of strings")
        whens = [w.strip() for w in whens if w.strip()]
        thens = [t.strip() for t in thens if t.strip()]
    elif isinstance(value, (str, list)):
        lines = (value.splitlines() if isinstance(value, str) else value)
        whens, thens = [], []
        for line in lines:
            if not isinstance(line, str):
                raise ValueError(
                    f"trigger line must be a string, got {line!r}")
            stripped = line.strip()
            if not stripped:
                continue
            low = stripped.lower()
            if low.startswith("when:"):
                val = stripped.split(":", 1)[1].strip()
                if val:
                    whens.append(val)
            elif low.startswith("then:"):
                val = stripped.split(":", 1)[1].strip()
                if val:
                    thens.append(val)
            else:
                raise ValueError(
                    f"trigger line must start with 'when:' or 'then:': "
                    f"{line!r}")
    else:
        raise ValueError(
            f"trigger must be a dict, list, or string, got "
            f"{type(value).__name__}")
    if not whens:
        raise ValueError("trigger needs at least one 'when:' line")
    if not thens:
        raise ValueError("trigger needs at least one 'then:' line")
    return "\n".join([f"when: {w}" for w in whens]
                     + [f"then: {t}" for t in thens])


def load_record_file(path: str | Path) -> dict:
    """Read a run-record JSON file and convert it to autopsy answers.

    A run record is a run log, not an answers file: it describes what a
    run did and what it found, and the converter maps it onto the
    autopsy answer keys. ``attempts`` is required (a record with no
    attempts is not a run record); each attempt is an object with
    ``what`` and an optional ``result``, or a plain string. Attempts
    become ``what_was_tried`` bullets (``what — result`` when a result
    is given). ``claims`` and ``trigger`` pass through to the
    machine-checkable layer. Every other key maps by name onto an
    answer key. Unknown keys are a hard error — a record with a typo'd
    key should fail loudly, not silently drop content.

    Returns the answers dict (ready for ``validate_raw_answers`` /
    ``run_autopsy``). Structural problems in claims/trigger are caught
    by the normalizers when the answers are validated.
    """
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read record file: {exc}") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"record file is not valid JSON: {exc}") from None
    if not isinstance(raw, dict):
        raise ValueError("record file must be a JSON object")
    known = {q["key"] for q in QUESTIONS} | {"evidence_grade"} | {"attempts"}
    unknown = [k for k in raw if k not in known]
    if unknown:
        raise ValueError(
            f"unknown record key(s): {', '.join(sorted(unknown))}; "
            f"known keys: {', '.join(sorted(known))}")
    attempts = raw.get("attempts")
    if not isinstance(attempts, list) or not attempts:
        raise ValueError(
            "record needs a non-empty 'attempts' list (each attempt an "
            "object with 'what' and optional 'result', or a string)")
    tried: list[str] = []
    for attempt in attempts:
        if isinstance(attempt, str):
            if attempt.strip():
                tried.append(attempt.strip())
        elif isinstance(attempt, dict):
            what = str(attempt.get("what", "")).strip()
            if not what:
                raise ValueError(
                    "record attempt object needs a non-empty 'what'")
            result = str(attempt.get("result", "")).strip()
            tried.append(f"{what} — {result}" if result else what)
        else:
            raise ValueError(
                f"record attempt must be an object or a string, got "
                f"{attempt!r}")
    if not tried:
        raise ValueError("record 'attempts' must not be empty")
    answers = {k: v for k, v in raw.items() if k != "attempts"}
    answers["what_was_tried"] = tried
    return answers

# Sections asked about, in dossier order. "key" is the --answers/MCP answer
# key; "section" is the dossier section title it fills. Frontmatter fields
# come first (kind "text"/"choice"); the rest are section questions.
QUESTIONS: list[dict] = [
    {
        "key": "task",
        "frontmatter": True,
        "prompt": "What were you trying to do? (one line)",
        "required": True,
    },
    {
        "key": "agent",
        "frontmatter": True,
        "prompt": "Which agent ran this? (e.g. claude-code)",
        "required": True,
    },
    {
        "key": "failure_class",
        "frontmatter": True,
        "kind": "choice",
        "choices": D.VALID_FAILURE_CLASSES,
        "prompt": "What kind of failure was this?",
        "required": True,
    },
    {
        "key": "outcome",
        "frontmatter": True,
        "kind": "choice",
        "choices": D.VALID_OUTCOMES,
        "default": "failed",
        "prompt": "Outcome?",
        "required": True,
    },
    {
        "key": "what_was_tried",
        "section": "What was tried",
        "multiline": True,
        "required": True,
        "prompt": "Walk me through what you tried, in order — "
                  "one attempt per line, blank line when done.",
    },
    {
        "key": "root_cause",
        "section": "Root cause",
        "required": True,
        "prompt": "What was the actual reason it failed — not the surface "
                  "error, the real cause?",
    },
    {
        "key": "failure_signature",
        "section": "Failure signature",
        "required": True,
        "prompt": "Name the reusable pattern and give a match rule: "
                  "'if you see X in the first few turns, stop and pull "
                  "this dossier.'",
    },
    {
        "key": "blocking_constraint",
        "section": "Blocking constraint",
        "required": True,
        "prompt": "What fact about the repo, environment, or task made the "
                  "approaches fail?",
    },
    {
        "key": "challengeable_premises",
        "section": "Challengeable premises",
        "required": False,
        "prompt": "What assumptions did the attempts rest on? Phrase each so "
                  "a reader can ask 'what if this is false?' "
                  "(Enter to skip)",
    },
    {
        "key": "what_retrieval_would_have_changed",
        "section": "What retrieval would have changed",
        "required": True,
        "prompt": "Concretely: which early turn would a second run skip, "
                  "and what would it do instead?",
    },
    {
        "key": "open_questions",
        "section": "Open questions",
        "required": False,
        "prompt": "What precise questions did this failure leave open for a "
                  "future run? (Enter to skip)",
    },
    {
        "key": "tokens",
        "section": "Tokens",
        "required": False,
        "prompt": "What took the longest, and roughly how many tokens did "
                  "the failed approaches burn? (Enter to skip)",
    },
    {
        "key": "premises",
        "section": "Premises",
        "required": False,
        "prompt": "Any premise ids this approach rested on? "
                  "Comma-separated, from `garm premise list`. "
                  "(Enter to skip)",
    },
    {
        "key": "confidence",
        "section": "Confidence",
        "required": True,
        "prompt": "How confident are you in this autopsy, and what would "
                  "change your mind?",
    },
    {
        "key": "claims",
        "section": "Machine-checkable claims",
        "kind": "claims",
        "multiline": True,
        "required": False,
        "prompt": "Machine-checkable claims (optional) — one per line, "
                  "'kind | statement | status | evidence', e.g. 'rule | "
                  "Retry delays must grow with the attempt number | "
                  "verified | hardq ratelimit.py'. Kinds: constraint, "
                  "premise, rule, fact. Statuses: verified, open, "
                  "refuted. (Enter to skip)",
    },
    {
        "key": "trigger",
        "section": "Trigger",
        "kind": "trigger",
        "multiline": True,
        "required": False,
        "prompt": "Trigger (optional) — one 'when:' line per condition "
                  "and a 'then:' line for the action, e.g. 'when: you are "
                  "adding retry logic' then 'then: use exponential "
                  "backoff with jitter'. (Enter to skip)",
    },
]

# Answer keys that must be present and non-empty (frontmatter only — a
# missing task means there is no dossier to name; a missing section just
# means the draft won't validate yet).
REQUIRED_FRONTMATTER_KEYS = ("task", "agent", "failure_class", "outcome")


def _read_line(prompt: str) -> str:
    """One answer line; EOF (piped stdin closed) reads as empty."""
    try:
        return input(prompt + "\n> ").strip()
    except EOFError:
        print()
        return ""


def _read_multiline(prompt: str) -> list[str]:
    """Attempt list: one per line, blank line (or EOF) finishes."""
    print(prompt)
    print("(one attempt per line, blank line when done)")
    lines: list[str] = []
    try:
        while True:
            line = input("> ").rstrip()
            if not line:
                break
            lines.append(line.strip())
    except EOFError:
        print()
    return lines


def _ask_choice(question: dict) -> str:
    """Numbered menu; accepts a number or the exact name."""
    choices = list(question["choices"])
    default = question.get("default")
    print(question["prompt"])
    for i, choice in enumerate(choices, 1):
        mark = " (default)" if choice == default else ""
        print(f"  {i}. {choice}{mark}")
    while True:
        try:
            raw = input("> ").strip()
        except EOFError:
            print()
            raw = ""
        if not raw and default:
            return default
        if raw.isdigit() and 1 <= int(raw) <= len(choices):
            return choices[int(raw) - 1]
        if raw in choices:
            return raw
        if not raw:
            return ""  # EOF with no default: caller decides
        print(f"  pick 1-{len(choices)} or one of: {', '.join(choices)}")


def _ask_claims(question: dict) -> list[dict]:
    """Read claim lines (pipe shorthand), parsing each at input time.

    A bad line prints the error and re-asks the whole block — the
    interview validates claims when they are typed, so a draft never
    reaches ``run_autopsy`` with a malformed claim. Blank input (just
    Enter) skips the section.
    """
    while True:
        lines = _read_multiline(question["prompt"])
        if not lines:
            return []
        try:
            return [_parse_claim_line(line) for line in lines]
        except ValueError as exc:
            print(f"  {exc}")


def _ask_trigger(question: dict) -> dict:
    """Read when:/then: lines, parsing them at input time.

    A line that is neither prints the error and re-asks the whole
    block. Blank input skips the section.
    """
    while True:
        lines = _read_multiline(question["prompt"])
        if not lines:
            return {}
        try:
            text = normalize_trigger(lines)
        except ValueError as exc:
            print(f"  {exc}")
            continue
        whens, thens = [], []
        for line in text.splitlines():
            if line.startswith("when:"):
                whens.append(line.split(":", 1)[1].strip())
            else:
                thens.append(line.split(":", 1)[1].strip())
        return {"when": whens, "then": thens}


def _ask_question(question: dict) -> str | list[str] | list[dict] | dict:
    """Ask one question; returns the answer (list for multiline)."""
    if question.get("kind") == "choice":
        return _ask_choice(question)
    if question.get("kind") == "claims":
        return _ask_claims(question)
    if question.get("kind") == "trigger":
        return _ask_trigger(question)
    if question.get("multiline"):
        return _read_multiline(question["prompt"])
    answer = _read_line(question["prompt"])
    if not answer and question.get("required"):
        # One nudge, then accept the blank: the draft will fail validate
        # and say exactly what still needs writing. The interview guides;
        # it doesn't interrogate.
        retry = _read_line(
            "This section is required for a valid dossier — answer now, "
            "or press Enter again to leave it for later."
        )
        return retry
    return answer


def collect_interactive(prefill: dict) -> dict:
    """Ask for every question not already answered in ``prefill``."""
    answers = dict(prefill)
    for question in QUESTIONS:
        key = question["key"]
        if answers.get(key):
            continue
        answers[key] = _ask_question(question)
    return answers


def validate_raw_answers(raw: dict) -> dict:
    """Check a raw answers mapping (from --answers JSON or MCP).

    Unknown keys, non-string values, missing required frontmatter, and bad
    failure_class/outcome values are all hard errors — a draft built from
    garbage answers is worse than no draft. Returns ``raw`` unchanged.

    v0.2.15: ``claims`` may be a list of dicts (structured claims), a
    list of strict-format strings, or a multiline string; ``trigger``
    may be a dict (``when``/``then`` lists), a list of ``when:``/``then:``
    strings, or a multiline string. Both are structurally validated
    here, so a malformed claim or trigger is an input error before
    anything is written.
    """
    if not isinstance(raw, dict):
        raise ValueError("answers must be an object of answer keys")
    known = {q["key"] for q in QUESTIONS} | {"evidence_grade"}
    unknown = [k for k in raw if k not in known]
    if unknown:
        raise ValueError(
            f"unknown answer key(s): {', '.join(sorted(unknown))}; "
            f"known keys: {', '.join(sorted(known))}"
        )
    for key, value in raw.items():
        if key == "claims":
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        _validate_claim_dict(item)
                    elif not isinstance(item, str):
                        raise ValueError(
                            f"answer 'claims': list items must be objects "
                            f"or strings, got {item!r}")
                if value:
                    normalize_claims(value)
            elif isinstance(value, str):
                if value.strip():
                    normalize_claims(value)
            else:
                raise ValueError(
                    "answer 'claims' must be a list or a string")
        elif key == "trigger":
            if isinstance(value, dict):
                normalize_trigger(value)
            elif isinstance(value, list):
                if value:
                    normalize_trigger(value)
            elif isinstance(value, str):
                if value.strip():
                    normalize_trigger(value)
            else:
                raise ValueError(
                    "answer 'trigger' must be a dict, list, or string")
        elif isinstance(value, list):
            if not all(isinstance(v, str) for v in value):
                raise ValueError(
                    f"answer {key!r}: list values must all be strings"
                )
        elif not isinstance(value, str):
            raise ValueError(
                f"answer {key!r} must be a string or list of strings"
            )
    missing = [k for k in REQUIRED_FRONTMATTER_KEYS if not raw.get(k)]
    if missing:
        raise ValueError(
            f"missing required answer key(s): {', '.join(missing)}"
        )
    failure_class = raw.get("failure_class", "")
    if failure_class not in D.VALID_FAILURE_CLASSES:
        raise ValueError(
            f"failure_class {failure_class!r} must be one of "
            f"{D.VALID_FAILURE_CLASSES}"
        )
    outcome = raw.get("outcome", "")
    if outcome not in D.VALID_OUTCOMES:
        raise ValueError(
            f"outcome {outcome!r} must be one of {D.VALID_OUTCOMES}"
        )
    grade = raw.get("evidence_grade", "")
    if grade and str(grade).strip().lower() != "claimed":
        raise ValueError(
            f"evidence_grade {grade!r} cannot be declared — the only "
            f"declarable value is 'claimed' for an untested guess; "
            f"Proven is earned and Observed is the default"
        )
    return raw


def load_answers_file(path: str | Path) -> dict:
    """Read --answers JSON and return the raw answers dict.

    Like ``load_record_file``, this does not validate the answers:
    validation runs in ``run_autopsy``, after the CLI has merged any
    --task/--agent/--class/--outcome flags into the dict, so flags can
    supply frontmatter keys the file omits (and override on conflict).
    Raises ValueError if the file is unreadable, not JSON, or not an
    object."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read answers file: {exc}") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"answers file is not valid JSON: {exc}") from None
    if not isinstance(raw, dict):
        raise ValueError("answers must be an object of answer keys")
    return raw


def _bullets(lines: list[str]) -> str:
    return "\n".join(f"- {line}" for line in lines if line)


def normalize_answers(raw: dict) -> tuple[dict, dict]:
    """Split raw answers into (frontmatter, sections).

    ``sections`` maps lowercase section titles to content. List values
    become newline-joined text (bullets for "what was tried", one id per
    line for "premises"). Empty/blank answers are dropped — the section
    keeps the scaffold guidance (required) or is stripped (optional).
    """
    by_key = {q["key"]: q for q in QUESTIONS}
    frontmatter: dict[str, str] = {}
    sections: dict[str, str] = {}
    for key, value in raw.items():
        if key == "evidence_grade":
            # Not an interview question: an optional answers/record key.
            # Only 'claimed' survives validation; blank means skip.
            if isinstance(value, str) and value.strip():
                if value.strip().lower() != "claimed":
                    raise ValueError(
                        f"evidence_grade {value!r} cannot be declared — "
                        f"the only declarable value is 'claimed'")
                frontmatter["evidence_grade"] = "claimed"
            continue
        question = by_key.get(key)
        if question is None:
            continue
        if key == "claims":
            # v0.2.15: structured claims become strict claim lines.
            # An empty list / blank string means "skip the section".
            if isinstance(value, list) and not value:
                continue
            if isinstance(value, str) and not value.strip():
                continue
            sections["machine-checkable claims"] = normalize_claims(value)
            continue
        if key == "trigger":
            # v0.2.15: structured trigger becomes when:/then: lines.
            if isinstance(value, list) and not value:
                continue
            if isinstance(value, str) and not value.strip():
                continue
            if isinstance(value, dict) and not value:
                continue
            sections["trigger"] = normalize_trigger(value)
            continue
        if isinstance(value, list):
            items = [v.strip() for v in value if v.strip()]
            if not items:
                continue
            if key == "what_was_tried":
                text = _bullets(items)
            elif key == "premises":
                # list items may themselves be comma-joined ("a, b")
                ids: list[str] = []
                for item in items:
                    ids.extend(p.strip() for p in item.split(","))
                text = "\n".join(i for i in ids if i)
            else:
                text = "\n".join(items)
        else:
            text = value.strip()
            if not text:
                continue
            if key == "premises":
                ids = [p.strip() for p in text.split(",")]
                text = "\n".join(i for i in ids if i)
                if not text:
                    continue
        if question.get("frontmatter"):
            frontmatter[key] = text
        else:
            sections[question["section"].lower()] = text
    return frontmatter, sections


def _strip_unfilled_optionals(text: str, filled: set[str]) -> str:
    """Remove optional sections that were left blank.

    render_template fills every section with guidance text when no content
    is given; for optional sections that guidance is a cosmetic wart in a
    finished draft, so drop the whole block (header + guidance + blank).
    Required sections keep their guidance — validate() flags them by name.
    """
    required_titles = {
        q["section"].lower() for q in QUESTIONS
        if q.get("section") and q.get("required")
    }
    out: list[str] = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        if (lines[i].startswith("## ")
                and lines[i][3:].strip().lower() not in required_titles
                and lines[i][3:].strip().lower() not in filled
                and i + 1 < len(lines)
                and lines[i + 1].strip()
                == D._GUIDANCE_BY_TITLE.get(
                    lines[i][3:].strip().lower(), "\0")):
            i += 2  # skip header + guidance line
            if i < len(lines) and not lines[i].strip():
                i += 1  # skip the blank line after the block
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def _check_premise_refs(premises_text: str, base_dir: Path) -> list[str]:
    """Warn about premise ids that aren't in the registry, or don't look
    like premise ids at all. Unknown refs are kept (the index treats them
    as live) — but a typo'd id silently means the dead-route machinery
    won't see it, so say so loudly."""
    warnings: list[str] = []
    if not premises_text.strip():
        return warnings
    try:
        registry = PR.load_registry(base_dir)
    except ValueError as exc:
        return [f"warning: {exc} (premise refs kept, treated as live)"]
    known = set(registry.get("premises", {}))
    refs = PR.parse_premise_refs(premises_text)
    unknown = [r for r in refs if r not in known]
    if unknown:
        warnings.append(
            f"warning: unknown premise id(s) {', '.join(unknown)} — "
            f"not in the registry (see `garm premise list`); kept as live"
        )
    malformed = [
        line.strip().lstrip("-*•").strip()
        for line in premises_text.splitlines()
        if line.strip()
    ]
    malformed = [m for m in malformed if not PR.PREMISE_ID_RE.match(m)]
    if malformed:
        warnings.append(
            f"warning: premise ref(s) don't look like premise ids "
            f"(expected P-YYYYMMDD-NNN): {', '.join(malformed)} — kept as "
            f"text, ignored by the registry"
        )
    return warnings


def draft_path_and_text(task: str, agent: str, outcome: str,
                        failure_class: str, sections: dict[str, str],
                        out_dir: str | Path,
                        created: str | None = None,
                        evidence_grade: str | None = None) -> tuple[Path, str]:
    """Render a draft and pick its collision-safe path, without writing.

    v0.2.11: split out of ``write_draft`` so the non-interactive path
    can print the draft for review *before* saving it (agents must see
    what will be written, without blocking on a confirmation prompt).
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    created = created or date.today().isoformat()
    dossier_id = f"{created}-{D.slugify(task)}"
    path = out / f"{dossier_id}.md"
    n = 2
    while path.exists():
        path = out / f"{dossier_id}-{n}.md"
        n += 1
    text = D.render_template(
        task=task, agent=agent, outcome=outcome,
        failure_class=failure_class, created=created, id_=path.stem,
        sections=sections, evidence_grade=evidence_grade,
    )
    filled = {k.lower() for k in sections}
    text = _strip_unfilled_optionals(text, filled)
    return path, text


def write_draft(task: str, agent: str, outcome: str, failure_class: str,
                sections: dict[str, str], out_dir: str | Path,
                created: str | None = None,
                evidence_grade: str | None = None) -> tuple[Path, str]:
    """Render the draft, strip blank optional sections, and write it with
    collision-safe naming (same ``<date>-<slug>`` scheme as ``init``).
    Returns (path, text)."""
    path, text = draft_path_and_text(
        task=task, agent=agent, outcome=outcome,
        failure_class=failure_class, sections=sections,
        out_dir=out_dir, created=created, evidence_grade=evidence_grade,
    )
    path.write_text(text, encoding="utf-8")
    return path, text


def run_autopsy(raw_answers: dict, base_dir: str | Path,
                interactive: bool = False,
                confirm_save: bool = True,
                show_draft: bool = False) -> int:
    """Full assisted-draft flow. Returns a process exit code.

    0: draft written, valid, indexed. 1: draft written but not yet valid
    (says which sections need writing), or a fatal input problem.

    ``show_draft`` (v0.2.11, non-interactive path only): print the
    rendered draft for review *before* saving it. Non-blocking — no
    confirmation prompt, so agents never hang on it. The CLI passes this
    for ``--answers``; the MCP path leaves it off (its transport is not
    a terminal, and stdout is protocol).
    """
    if not interactive:
        # Outcome defaults to "failed" (the interview default, and what
        # --outcome's help promises) so an --answers/--record file that
        # omits it still files; task/agent/failure_class have no sane
        # default and stay required.
        if not raw_answers.get("outcome"):
            raw_answers = {**raw_answers, "outcome": "failed"}
        try:
            raw_answers = validate_raw_answers(raw_answers)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    base = Path(base_dir)
    try:
        frontmatter, sections = normalize_answers(raw_answers)
    except ValueError as exc:
        # v0.2.15: the interactive path skips validate_raw_answers, and
        # direct callers may too — a malformed claim/trigger is an input
        # error, not a crash, and nothing has been written yet.
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for key in REQUIRED_FRONTMATTER_KEYS:
        if not frontmatter.get(key):
            print(f"error: no {key} given — aborting, nothing written",
                  file=sys.stderr)
            return 1
    task = frontmatter["task"]
    agent = frontmatter["agent"]
    premises_text = sections.get("premises", "")
    for warning in _check_premise_refs(premises_text, base):
        print(warning, file=sys.stderr)

    if interactive and confirm_save:
        path, text = write_draft(
            task=task, agent=agent, outcome=frontmatter["outcome"],
            failure_class=frontmatter["failure_class"], sections=sections,
            out_dir=base, evidence_grade=frontmatter.get("evidence_grade"),
        )
        print()
        print("--- draft ---")
        print(text)
        print("--- end draft ---")
        try:
            ok = input(f"Save this dossier to {path}? [Y/n] ").strip().lower()
        except EOFError:
            ok = "y"
        if ok not in ("", "y", "yes"):
            path.unlink()
            print("discarded — nothing written.")
            return 1
    else:
        if show_draft and not interactive:
            # Render first, print for review, then save — the draft is
            # never written unseen on the agent path.
            path, text = draft_path_and_text(
                task=task, agent=agent, outcome=frontmatter["outcome"],
                failure_class=frontmatter["failure_class"],
                sections=sections, out_dir=base,
                evidence_grade=frontmatter.get("evidence_grade"),
            )
            print()
            print("--- draft ---")
            print(text)
            print("--- end draft ---")
            path.write_text(text, encoding="utf-8")
        else:
            path, text = write_draft(
                task=task, agent=agent, outcome=frontmatter["outcome"],
                failure_class=frontmatter["failure_class"], sections=sections,
                out_dir=base, evidence_grade=frontmatter.get("evidence_grade"),
            )
        print(f"draft: {path}")

    errors = D.validate_dossier(path)
    if errors:
        print(f"draft needs work: {path}")
        for error in errors:
            print(f"  - {error}")
        print("Fill in the sections above, then run:")
        print(f"  python3 -m garm validate {path}")
        print(f"  python3 -m garm index --dir {base}")
        return 1
    print(f"OK: {path}")
    n, skipped = D.rebuild_index(base)
    print(f"indexed {n} dossiers -> {base / 'index.jsonl'}"
          + (f" ({skipped} invalid skipped)" if skipped else ""))
    return 0

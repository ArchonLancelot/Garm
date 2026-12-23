---
name: garm
description: Use Garm, the failure memory for coding agents. Recall before retrying a failed approach, file an autopsy after a real failure, and gate retries with garm check. Use on long tasks, repeated failures, and before re-deriving a lesson.
license: MIT
---

# Using Garm

Garm is a local bank of failure dossiers: structured autopsies of approaches
that already failed, so a retry is a new idea, not a repeat. Files on disk,
no account, no telemetry.

Install once: `pip install "garm-memory[mcp]"`. Dossiers live in
`./dossiers` by default; `--dir` points elsewhere. On a fresh project the
directory does not exist yet and recall errors — that means an empty bank,
not a broken install. Your first autopsy creates it.

## The loop

1. **Before retrying anything that failed, recall.**
   `garm recall --task "describe the current task"`
   Read the verdict first:
   - `COVERED` — this dead end is known. Do not retry it as-is. The top
     dossier's claims and trigger say why it failed and what would have to
     change.
   - `THIN` — partial match. Read the dossier; the difference between your
     situation and theirs is the work.
   - `UNCOVERED` — no record. Proceed, and file the outcome either way if
     it teaches something.
   The verdict line and each hit also carry an evidence grade:
   `Proven` (earned — a verified claim, or the dossier already prevented
   a repeat), `Observed` (a real autopsy, not yet re-verified), or
   `Claimed` (the author marked it an untested guess). Weigh a Claimed
   dossier as a hypothesis, not a lesson. The gate does not soften for
   it: a Claimed COVERED still blocks.
2. **After a real failure, file the autopsy while the evidence is fresh.**
   `garm autopsy` walks the questions; `--answers FILE.json --yes` is the
   non-interactive form. Answer keys include `task`, `agent`,
   `failure_class`, `outcome`, `what_was_tried`, `root_cause`, `claims`,
   `trigger`. Formats are strict, copy them exactly:
   - trigger lines start `when:` and `then:` (at least one of each)
   - claims are `kind | statement | status | evidence`, kind one of
     `constraint`, `premise`, `rule`, `fact`; status one of `verified`,
     `open`, `refuted`
   - filing a guess you have not tested? Add `"evidence_grade": "claimed"`
     to the answers. That is the only grade you may declare — Proven is
     earned by a verified claim or a confirmed fix, Observed is the
     default. Never try to declare Proven; validation rejects it.
   The draft still has placeholder sections (failure signature, blocking
   constraint, what retrieval would have changed, confidence). Fill every
   one honestly, then `garm validate FILE` and `garm index --dir dossiers`.
   A template is not a dossier, and recall ignores unvalidated drafts.
3. **Declare checkable premises** in the dossier (`## Premises (checkable)`):
   a path exists, a path is absent, a version is at least X, a file contains
   Y. Premises are what let a dossier reopen itself when the world changes,
   instead of going stale quietly.
4. **Gate the retry.**
   `garm check --approach "the approach you are about to try"`
   `COVERED` fails with the dossier attached. `THIN` warns. `UNCOVERED`
   passes. Plain `garm check` re-verifies every premise in the bank; a
   broken premise reopens its dossier loudly.
5. **When a dossier saves you, confirm it.**
   `garm confirm DOSSIER_ID --note "what the fix was"`
   That is how the bank learns which lessons earn their keep.

## Rules

- Never weaken a dossier to get past the gate. If a premise broke, the
  dossier reopened for a reason: re-derive, then update it.
- A warning you ignore is a failure you will file later. If recall says
  COVERED and you retry anyway, say why in the new autopsy.
- File failures, not trivia. A dossier is for an approach that cost real
  time and could plausibly be retried by a future agent who does not know.
- Copy dossier IDs and paths from output; never guess them.
- `garm check` is read-only and never executes dossier content unless you
  pass `--run-commands`. Leave that flag off unless you wrote the premises.

## Honest limits

Recall warns inside a session; it does not block or auto-file. The block is
`garm check`, a command/CI gate you opt into. On fresh standard tasks recall
ties no-recall; it compounds on long tasks where the bank grows. An
unrelated approach can return THIN instead of UNCOVERED — read the dossier
before treating THIN as a stop sign.

# Dossier format spec — v0.2.6 (Garm)

A **dossier** is one hand-written failure autopsy: a Markdown file with a
small frontmatter block and fixed `##` sections. The analysis inside is
written by the agent (or human) using the tool. The tool only enforces
*structure* — it cannot check whether the analysis is true.

v0.2 adds two frontmatter fields: `failure_class` (what *kind* of failure
this was — required) and `confirmed_fixes` (how many later runs a retrieved
dossier demonstrably helped — starts at 0, bumped with `garm confirm`).
v0.2.1 adds `confirmed_insights` (how many times a dossier's analysis
generated a new approach — starts at 0, bumped with `garm confirm
--insight`; the signal for open-ended work with no verifiable "fix").
v0.2.2 adds two *optional* sections, `## Challengeable premises` and
`## Open questions` (see below) — motivated by the first foreign-agent
field test (2026-10-11), where negating a stated premise produced the
genuinely new idea. Nothing already written needs to change: v0.2/0.2.1
dossiers validate as before, with or without the new sections.
v0.2.3 hardens the loop based on the same field test's machinery run
(Hark operating the CLI from docs alone): `validate` now rejects any
section left as the scaffold's placeholder guidance text — a template is
not a dossier; `import` skips byte-identical duplicates instead of
renaming them; `confirm` rebuilds the index automatically (like `import`
already did).
v0.2.4 adds the premise registry and big-route closing: a bank keeps
`premises.json` — the load-bearing claims whole families of approaches
assume. Dossiers declare the premises they rest on in an optional
`## Premises` section (one id per line); `garm premise kill <id> --by
<dossier>` proves a claim false, killing the premise and everything under
it transitively. `--by` takes a dossier id or a short free-text note; a
`--by` shaped like a dossier id (date-prefixed, as generated ids always
are) must name a dossier actually in the bank — anything else is rejected
as a likely typo instead of being stored silently. A bad kill is
recoverable: `garm premise reopen <id>
--by <who>` revives the premise and everything that died only because of
its kill (independently killed premises stay dead). The index records each dossier's premises and a
`premise_dead` flag; `recall` excludes dead routes by default (listed
separately) and `--include-dead` brings them back marked. Import/export
carry the registry along; import merges it without overwriting.
`dossier_version` stays `"0.2"` — the new section is additive.
v0.1 dossiers remain valid; they are treated as legacy and simply lack the
new fields.

## File layout

```markdown
---
dossier_version: "0.2"
id: 2026-10-07-flaky-checkout-race
created: 2026-10-07
agent: claude-code
task: "Fix flaky test_checkout_total in the storefront test suite"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Fix flaky test_checkout_total in the storefront test suite

## What was tried
...

## Root cause
...
```

## Frontmatter fields

| Field | Required | Format |
|---|---|---|
| `dossier_version` | yes | `"0.2"` (v0.1 also accepted as legacy — see below) |
| `id` | yes | slug: `[a-z0-9][a-z0-9-]*`, unique within the directory |
| `created` | yes | ISO date `YYYY-MM-DD` |
| `agent` | yes | free text, e.g. `claude-code` |
| `task` | yes | one-line description of the failed task |
| `outcome` | yes | `failed` or `recovered` |
| `failure_class` | yes for v0.2 | one of the five classes below |
| `confirmed_fixes` | no | non-negative integer, default 0 |
| `confirmed_insights` | no | non-negative integer, default 0 |
| `confirm_note_N` | no | one-line description (max 140 chars) of what the Nth confirm was for — makes the track record auditable, not just countable |
| `origin` | no | free text, default = `agent` (provenance for imported banks) |
| `evidence_grade` | no | only `claimed` may be declared (untested guess); Proven is derived, Observed is the default — see below |

`outcome: recovered` is for sessions that hit the wall and got past it — the
autopsy is still worth keeping.

## Failure classes

Pick the closest one. Different classes fail differently and get fixed
differently, so retrieval (`recall --class`) and review can treat them
differently:

| Class | Meaning |
|---|---|
| `knowledge-gap` | the agent lacked a fact it needed (a formula, an API behavior, a domain rule) |
| `reasoning-error` | the facts were there; the reasoning step went wrong |
| `execution-slip` | knew better; fumbled the execution (typo, wrong command, misclick) |
| `tool-misuse` | wrong tool for the job, or a tool used wrongly |
| `misread-task` | solved the wrong problem / misread the requirements |

When torn between `knowledge-gap` and `reasoning-error`, ask: would handing
the agent a textbook page have fixed it? Yes → `knowledge-gap`. No, it had
the page and still went wrong → `reasoning-error`.

## confirmed_fixes / confirmed_insights

Two counters track whether dossiers earn their keep. Written as `0` on new
dossiers; bumped with:

```bash
python3 -m garm confirm <dossier-id> --dir dossiers            # a fix
python3 -m garm confirm <dossier-id> --insight --dir dossiers   # an insight
python3 -m garm index --dir dossiers   # refresh the index afterwards
```

- `confirmed_fixes`: the dossier prevented a specific repeat / fixed a
  verifiable failure. Use `confirm` when a retrieved dossier changed what a
  run did and the run then succeeded (or avoided the documented failure).
- `confirmed_insights`: the dossier's analysis *generated a new approach* —
  its blocking constraint, inverted, became the next idea. Use `confirm
  --insight` for open-ended work where there is no verifiable "fix" to
  count, but the dossier still moved the work forward.

Don't confirm on vibes — the counters are the dossier bank's track record,
and `recall` boosts confirmed dossiers (each counter adds up to 5 points,
capped separately). A dossier with confirmed fixes or insights has earned
more trust than one with 0; the caps keep one veteran from swamping new
dossiers forever.

## Evidence grades

Every dossier carries a grade saying how much trust it has earned. The
grade is **derived at read time, never declared** — an author typing
`evidence_grade: proven` cannot mint trust (`validate` rejects it, and
derivation ignores it):

- **Proven** — earned only: the dossier has a machine-checkable claim
  marked `verified` with a real evidence pointer, or
  `confirmed_fixes >= 1` (it already prevented a repeat in a later run).
- **Observed** — the default for a valid dossier. It records a failure
  that happened; that is what an autopsy is. Old dossiers read as
  Observed with no format change.
- **Claimed** — only when the author explicitly marks it an untested
  guess: `evidence_grade: claimed` in frontmatter (or the
  `evidence_grade` autopsy answer). The one honest downgrade, opt-in.

A `refuted` claim caps the grade below Proven — part of the autopsy is
known wrong, so it cannot read as proven even if another claim verified
or it once helped. Earned evidence supersedes a stale `claimed` marker:
a hypothesis that later prevented a repeat reads Proven.

The grade shows in recall's verdict line and on each hit, in MCP recall
and list results, in `garm list`, and in `garm check --approach` output
naming the blocking dossier. The gate itself is unchanged: a Claimed
COVERED still blocks.

## origin

Where the dossier came from. Optional free text; absent resolves to the
`agent` field — a dossier you wrote is yours. It exists for imported
banks (`garm import`): when you pull in someone else's dossiers, `origin`
records whose they were, and `recall`/`list` show it, so the reader knows
whose failure they're learning from. No format is enforced — it's a
provenance label, not a key.

## Sharing banks: import / export

A dossier bank is just markdown files — already portable. Two commands
make sharing deliberate:

```bash
# pull another bank (dir or single .md) into yours:
python3 -m garm import /path/to/their-bank --dir dossiers
# copy your validated dossiers out for sharing (not the derived index):
python3 -m garm export --dir dossiers -o bank/
```

Import rules: each incoming dossier is validated first (invalid ones are
skipped with reasons); `id` collisions are renamed to
`<id>--from-<agent>` — never silently overwritten; the index rebuilds
automatically. Export copies only validated `.md` files.

Why this exists: a negative result's value is saving the *next* person
from trying it. A local-only bank caps that at one mind. Sharing is the
network effect — your agent stops making the same mistake twice, and so
does everyone else's.

## Version policy

- v0.2 dossiers: `dossier_version: "0.2"`, `failure_class` required.
- v0.2.2 dossiers: same as v0.2, plus the optional `## Challengeable
  premises` and `## Open questions` sections. `dossier_version` stays
  `"0.2"` — the new sections are additive, so nothing already written
  needs to change and old dossiers validate untouched.
- v0.2.3: same format as v0.2.2, stricter tooling. `validate` rejects
  sections left as scaffold placeholder text; `import` skips
  byte-identical duplicates; `confirm` auto-rebuilds the index.
  `dossier_version` stays `"0.2"`.
- v0.2.4: same format as v0.2.3, plus the optional `## Premises` section
  and the premise registry (`premises.json`) with big-route closing —
  `garm premise add|kill|list`. `dossier_version` stays `"0.2"`.
- v0.2.5: same format as v0.2.4. New tooling only: `garm autopsy`
  (assisted drafting — a closing-ceremony interview that writes answers
  into a pre-filled dossier draft) and the matching `garm_autopsy` MCP
  tool. `dossier_version` stays `"0.2"`.
- v0.2.6: same format as v0.2.5. Retrieval only: hybrid matching —
  Unicode math symbols are canonicalized to words before tokenizing
  (`χ` → `chi`, `x²` → `x2`) and query terms expand through a curated
  synonym map, so paraphrases match. Still lexical, no embeddings.
  `dossier_version` stays `"0.2"`.
- v0.2.13: same format as v0.2.6, plus two optional sections —
  `## Machine-checkable claims` and `## Trigger` (see "Required
  sections" items 11–12). Garm is a tool for AI to use for a task, so a
  dossier now carries a machine-checkable layer: structured claims an
  agent can check and apply without parsing prose, and a when/then
  trigger it can match and act on. Additive — old dossiers validate
  untouched. `dossier_version` stays `"0.2"`.
- v0.1 dossiers (no `failure_class`): still validate and index. `validate`
  prints a note that they're legacy. In `recall` they rank normally
  (signature weighting is derived, so it applies); they are simply skipped
  when `--class` filters by a class they don't declare. Nothing breaks;
  nothing is silently upgraded.

## Required sections

`##` headers, matched case-insensitively. Each must be present and non-empty.

1. **What was tried** — the attempts, in order. Name approaches, not every turn.
2. **Root cause** — the actual reason it failed, not the surface error.
3. **Failure signature** — the reusable pattern, named like a bug class, plus a
   plain-words match rule: "if you see X in the first few turns, stop and
   retrieve this dossier." This is the retrieval key.
4. **Blocking constraint** — the fact about the repo, environment, or task
   that made the approaches fail. One to three sentences.
5. **What retrieval would have changed** — concretely: which early turn a
   second run would skip, and what it would do instead.
6. **Confidence** — how confident the author is, and what would change their mind.

Optional:

7. **Challengeable premises** — the load-bearing assumptions the failed
   approaches rested on, each phrased so a future reader can ask "what if
   this is false?" Write them as short, falsifiable claims, not
   background. A premise list is a list of doors: each one negated is a
   candidate new approach. (In the 2026-10-11 field test, negating one
   such premise — "the two tests are nearly independent filters" — is
   what produced the genuinely new idea.)
8. **Open questions** — precise questions the failure left open for a
   future run to aim at. Dead ends often end on an exact unanswered
   question ("is there a two-sided condition weaker than Pomerance's?");
   capturing it turns the dossier from a warning into a target.
9. **Tokens** — estimated tokens spent repeating failed approaches, with a
   one-line method note. Optional because honest estimates aren't always
   available; never invent one.
10. **Premises** — premise ids this approach rested on, one per line (see
    `garm premise list`). A premise is a load-bearing claim a whole
    family of approaches assumes (registered once per bank with
    `garm premise add`). If any listed premise is killed
    (`garm premise kill`), this dossier becomes a *dead route*: `recall`
    skips it (listing it separately instead), so one closed big route closes
    a thousand small routes without running them.

11. **Machine-checkable claims** — the dossier's claims as structured,
    machine-readable lines, so an AI can check and apply them without
    parsing prose. One claim per line:
    `- [C1] (constraint) <statement> — status: verified — evidence: <pointer>`
    Kind is one of `constraint` (a blocking condition), `premise` (a
    load-bearing assumption), `rule` (a match/action rule), or `fact` (a
    verified measurement). Status is `verified` (established by proof,
    measurement, or independent check — needs a non-`none` evidence
    pointer), `open` (stated but not yet established), or `refuted`
    (disproven, kept so the agent does not re-derive it). Evidence points
    to where the claim was established (a file, a pass, a measurement).
    Claim ids (`C1`, `C2`, …) are unique within the dossier. `validate`
    rejects a malformed claim line, a duplicate id, or a `verified` claim
    with evidence `none`.
12. **Trigger** — the structured match rule: one or more `when:` lines
    (concrete, checkable conditions under which this dossier applies) and
    a `then:` line (the concrete action to take instead). `validate`
    requires at least one `when:` and one `then:`, each non-empty.

Validation (`garm validate`) checks the table and list above, plus one
honesty check: a *required* section whose content is still exactly the
scaffold's placeholder guidance text fails validation — a template is not
a dossier. (Optional sections are exempt: they can simply be deleted.)
A dossier that passes validation is *structurally* sound; the truth of
its analysis is the author's responsibility.

## index.jsonl

Derived file, rebuilt any time with `garm index --dir <dir>`. One JSON
object per line, sorted by `id`:

```json
{"id": "2026-10-07-flaky-checkout-race", "version": "0.2", "task": "Fix flaky test_checkout_total in the storefront test suite", "signature": "Name: flaky-test-chased-as-code-bug", "keywords": ["fix", "flaky", "test", "checkout", "total", "storefront", "suite", "name", "chased", "code", "bug", "match", "rule", "..."], "sig_keywords": ["name", "flaky", "test", "chased", "code", "bug", "match", "rule", "..."], "failure_class": "reasoning-error", "confirmed_fixes": 2, "outcome": "failed", "path": "examples/flaky-checkout-race.md", "created": "2026-10-07"}
```
(real output from `garm index`; `"..."` abbreviates the full keyword list)

Fields:

| Field | Meaning |
|---|---|
| `id` | dossier id |
| `version` | dossier_version from frontmatter |
| `task` | task one-liner, copied from frontmatter |
| `signature` | first non-empty line of the Failure signature section (≤140 chars) |
| `keywords` | lexical keywords from task + signature text (stopwords removed) |
| `sig_keywords` | lexical keywords from the failure signature alone (the retrieval key) |
| `failure_class` | frontmatter class, or null for legacy v0.1 dossiers |
| `confirmed_fixes` | frontmatter counter (0 if absent) |
| `confirmed_insights` | frontmatter counter (0 if absent) |
| `evidence_grade` | derived grade: Proven (earned) / Observed (default) / Claimed (author-marked guess) |
| `origin` | provenance label (defaults to `agent`) |
| `outcome` | `failed` or `recovered` |
| `path` | dossier path relative to the indexed directory |
| `created` | ISO date from frontmatter |
| `premises` | premise ids from the optional `## Premises` section (v0.2.4) |
| `premise_dead` | true when any listed premise is dead (transitively) (v0.2.4) |

Because it is fully derived, `index.jsonl` can be deleted and rebuilt without
losing anything. Rebuilding is byte-identical for unchanged input.

## Retrieval ranking (v0.2.11)

`garm recall` scores each dossier with BM25:

```
score = 2 × BM25(query, sig_keywords) + 1 × BM25(query, task_keywords)
      + 1 × BM25(query, body_keywords)
      + min(confirmed_fixes, 5) + min(confirmed_insights, 5)
```

with two gates: confirm boosts apply only when the base lane score
(2×sig + task + body) is positive — boosts amplify evidence, never
manufacture it — and the CLI serves nothing below `--min-score`
(default 1.0, matching the Claude Code hook's `GARM_MIN_SCORE`
default): a 0.00 "hit" is noise, not a match.

(v0.2.12) The coverage verdict. Ranking is untouched, but every
recall now prints a verdict line first — `verdict: COVERED | THIN |
UNCOVERED (best: <score>, top: <id>, margin: <top − runner-up>,
matched: <terms>)` — so a 1.05 hit from generic words no longer looks
like a 30-point hit on the exact failure signature:

- **COVERED**: top score ≥ `--min-score`, the top hit matches at
  least one signature term, and it beats the runner-up by ≥ 5.0.
- **THIN**: top score ≥ `--min-score` but no signature term matched,
  or the margin is under 5.0 — served, but flagged as weak.
- **UNCOVERED**: nothing clears `--min-score`; the closest miss is
  named, and the query's terms (never the full prompt text) are
  appended to `coverage-log.jsonl` in the bank directory as the filing
  backlog. Opt out with `--no-coverage-log` or
  `GARM_NO_COVERAGE_LOG=1`.

The 5.0 margin is calibrated, not guessed: measured 2026-11-10 on the
three shipped banks (bpsw, earth-moon, imo), in-bank queries had
margins 4.50–32.11 while off-topic/generic queries that still cleared
1.0 topped out at 4.74 — 5.0 gives zero false COVERED on the measured
set, at the cost of 4/29 genuine queries flagged THIN instead of
COVERED (still served). The margin gate is BM25-scale: in `--semantic`
mode the verdict uses the threshold + signature gates only. `garm
coverage` is the bank-level view — per-class counts including zeros,
signature-term clusters, thin spots, and a "file next" list ranked
from the uncovered-query log. The hook injects an explicit "checked,
nothing relevant (best match scored X)" line on UNCOVERED instead of
silence.

BM25 weights each query term by inverse document frequency: a term
appearing in every dossier (like "one") barely counts, while a rare,
distinctive term counts a lot. Term frequency saturates and scores are
normalized by dossier length, so long dossiers don't win just for being
long. The whole bank is scored in one pass because IDF needs
corpus-wide document frequencies.

Signature terms count double because the failure signature is the retrieval
key — it's the part of the dossier written to be matched on. Task terms
count single, and body-section terms (everything except the signature
and the premises list — root cause, blocking constraint, and the rest)
count single too, since v0.2.10: a term appearing only in Root cause
used to be unmatchable. Each confirmed fix adds a point up to a cap of 5, so dossiers
with a track record rank higher without swamping new ones forever. Ties
break by confirmed fixes, then dossier id. Scores are floats; the
`matched:` column still shows exactly which terms (or aliases) matched.
The top hit's "What retrieval would have changed" section is appended
to `recall` output, since v0.2.11, so the reader gets the actionable
part without opening the file.

(v0.2.14) The top hit's machine-checkable layer is appended the same
way: its `## Machine-checkable claims` (each claim as one line, with
kind, statement, status, and evidence) and its `## Trigger` (the
`when:` conditions and the `then:` action), under `--- Machine-checkable
claims (top hit: <id>) ---` and `--- Trigger (top hit: <id>) ---`. A
dossier without the layer prints nothing extra. The same fields are
carried in `index.jsonl` (`claims` as parsed objects, `trigger` as
when/then lists) and in the MCP `garm_recall` response, so an MCP agent
gets the checkable part without opening the file either. Scaffold
guidance text is never surfaced as claims.

This is still lexical, not semantic. It finds dossiers that *talk about the
same things*, weighted toward the matchable parts and toward dossiers that
have earned trust. It does not understand meaning.

(v0.2.6) Hybrid matching, still lexical: before tokenizing, Unicode math
symbols are canonicalized to words (`χ(G)` → `chi`, `x²` → `x2`,
`C₇` → `c7`), and each query term expands through a curated synonym map
(`garm/retrieval.py` — fully visible, hand-maintained), so *paraphrases*
match: a query for "flaky" finds a dossier about "intermittent"
failures, "primes" finds "prime". Alias matches show in the output as
`query~dossier-term`, so the matching stays inspectable.

(v0.2.7) BM25 term weighting, still lexical and stdlib-only: the BM25
formula (Robertson et al.; implementation written fresh for Garm,
informed by the pure-Python rank_bm25 package, MIT) replaces raw overlap
counting. This answers the 2026-10-14 transfer test's measured failure:
generic-word noise outranking the relevant dossier. The honest limit is
unchanged: related ideas with different vocabularies still need semantic
search, which remains a future opt-in, not the default.

(v0.2.4) Before ranking, `recall` removes dead routes: dossiers whose
`## Premises` section lists a premise that is dead (killed directly or via
a closed big route). They are printed in a separate "dead routes" block with
the killing premise, so the agent sees what was closed — but they don't
compete for rank. `recall --include-dead` ranks them anyway, marked
`[premise-dead]`, for auditing what the big-route close shut down.
Exception: the dossier that recorded the kill is never a dead route via
that premise — its `killed_by` names the dossier itself (directly, or via
the `inherited from` marker). The autopsy that proved a claim false holds
the proof of falsity, so it stays live; everything else resting on the
false claim stays buried.

## Writing dossiers that earn their keep

Five lessons — the first four from a 20-question GPQA Diamond self-test
run by the framework's own author (16/20 without recall, 20/20 with it; every
fix traced to a dossier, zero regressions), the fifth from the first
foreign-agent field test (Hark, 2026-10-11, on the 10-dossier Baillie–PSW
bank: the agent avoided all 8 documented dead ends and produced one
genuinely new idea):

1. **Verify the corrected reasoning independently.** The best dossier in the
   test wasn't derived from the answer key — its author re-checked the
   chemistry against external references. A dossier that says "the answer
   was X" teaches nothing; a dossier that re-derives *why* teaches
   everything. Never write the correct option/answer into the dossier to
   "help" — that turns retrieval into answer lookup and the whole loop
   into theater.
2. **Quote your wrong conclusion verbatim in the failure signature.** The
   signature is a match rule for future runs: "if you find yourself
   concluding <exact wrong thing>, stop." Future-you matches on specifics,
   not vibes.
3. **Tag the failure class honestly.** In the test, 3 of 4 misses were
   `knowledge-gap` and 1 was `reasoning-error` — and they needed different
   fixes. A mislabeled dossier retrieves in the wrong context and teaches
   the wrong lesson.
4. **Confirm the ones that work.** When a retrieved dossier changes a run
   for the better, run `garm confirm`. An unconfirmed bank is a pile of
   claims; a confirmed bank is a track record.
5. **State your premises so they can be negated, and leave your open
   questions on the page.** In the field test, the new idea (the D = −7
   merge) came from negating a premise two dossiers had stated crisply —
   "the two tests are nearly independent filters" — and the attack was
   aimed at an open question a third dossier had left behind ("is there
   a two-sided condition weaker than Pomerance's?"). A dossier that only
   says what failed teaches avoidance; a dossier whose premises are crisp
   enough to challenge teaches invention. The `## Challengeable
   premises` and `## Open questions` sections exist for exactly this.
   They are optional — one field test is not proof — but they are where
   the next idea hides.

## Assisted drafting (v0.2.5)

`garm autopsy` is a closing-ceremony interview: it asks a short series of
sharp questions (what broke, what took too long, what assumption failed,
what retrieval would have changed) and writes the answers into a
pre-filled dossier draft. The flags `--task`, `--agent`, `--class`, and
`--outcome` pre-answer the frontmatter questions; `--answers <file.json>`
runs the whole thing non-interactively (answer keys: `task`, `agent`,
`failure_class`, `outcome`, `what_was_tried`, `root_cause`,
`failure_signature`, `blocking_constraint`, `challengeable_premises`,
`what_retrieval_would_have_changed`, `open_questions`, `tokens`,
`premises`, `confidence`, `claims`, `trigger`); `--record <file.json>`
runs non-interactively from a run record instead of an interview (see
below); `--yes` skips the save confirmation in interactive mode. The
matching MCP tool is `garm_autopsy`.

(v0.2.15) The machine-checkable layer is a first-class autopsy answer.
`claims` and `trigger` are answer keys like any other section: the
interview asks for them (optional), `--answers` and `--record` accept
them, and the draft carries them as real sections — so a dossier filed
through autopsy has the same checkable layer as one written by hand.
`claims` accepts a list of dicts (`kind`, `statement`, `status`,
`evidence`, optional `id`), a list of strict-format strings, or a
multiline string in the strict format; the interview takes one claim per
line as `kind | statement | status | evidence` and auto-numbers them.
`trigger` accepts a dict (`when` and `then` lists), a list of `when:` /
`then:` strings, or a multiline string of `when:` / `then:` lines. A
malformed claim or trigger is a hard input error — nothing is written.

(v0.2.15) `--record` drafts from a run record: a JSON file describing
what a run did and what it found, so a runner can file a dossier
mechanically without answering the interview. Required keys: `task`,
`agent`, `outcome`, `failure_class`, and `attempts` (a list of
`{"what": ..., "result": ...}` objects or plain strings). Attempts map
to `what_was_tried` (`what — result` when a result is given); every
other key maps by name onto an answer key (`root_cause`,
`failure_signature`, `blocking_constraint`,
`what_retrieval_would_have_changed`, `confidence`, `claims`, `trigger`,
`challengeable_premises`, `open_questions`, `tokens`, `premises`).
Unknown keys are a hard error.

Honesty rules, enforced by construction:

- The tool never invents analysis. Answers go into the sections verbatim
  (multi-line attempt lists become bullets; premise ids are normalized to
  one per line). Anything unanswered keeps the scaffold's guidance text.
- A draft with empty *required* sections is still written — but it fails
  `validate` by design, and the command names exactly which sections
  still need writing. The draft is indexed only when it validates.
- Optional sections left blank are stripped from the draft entirely, so
  the file contains only real content.
- The draft is printed for review before saving (interactive mode), and
  premise ids are checked against the registry — unknown or malformed
  ids produce loud warnings, because a typo'd id silently opts out of
  the dead-route machinery.

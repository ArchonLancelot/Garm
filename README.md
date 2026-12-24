<p align="center"><img src="assets/garm-logo.png" alt="Garm — the hound eating the repeat arrow" width="180"></p>

# Garm — v0.2.22
<!-- mcp-name: io.github.ArchonLancelot/garm -->

[![M8ven Score](https://m8ven.ai/badge/mcp/archonlancelot-garm-1o1rhc?v=1c7644f93e4be2c62b05effc3ccd9dd7&variant=verified)](https://m8ven.ai/mcp/archonlancelot-garm-1o1rhc?s=readme) [![ArchonLancelot/Garm MCP server](https://glama.ai/mcp/servers/ArchonLancelot/Garm/badges/score.svg)](https://glama.ai/mcp/servers/ArchonLancelot/Garm) [![Garm MCP on mcprush](https://mcprush.com/badge/garm-mcp/score.svg)](https://mcprush.com/to/garm-mcp?ref=badge)

**A failure memory for AI agents — so the next attempt is a new idea, not a repeat.**

Garm is a tool for an AI agent to use while working a task. It is built
for AI, not for people to read. The agent is the user: the agent writes
the autopsies, the agent retrieves them, and the agent is the one whose
next attempt changes because of them.

Named for Garm, the hound at Hel's gate.

When an agent fails a certain way, the autopsy gets written down — root
cause, the reusable pattern, what would have avoided it — and the next
attempt reads it *before* generating. The point isn't just avoiding
repeats: each autopsy's blocking constraint, inverted, becomes the next
idea. Failure memory that generates insight.

## Who this is for

An AI agent working a task over many attempts. Not a human browsing
lessons. The dossier format, the retrieval, and the loop are all built
so an agent can use them directly: structured claims it can check,
a retrieval key it can match on, and a loop it can run without a
human in the middle.

The proof it works is a single problem attacked over many attempts
with a bank: Baillie–PSW, an open 1980 problem, worked across 70
passes with one bank. The agent using the bank never repeated a
documented dead end, and each dossier's blocking constraint, inverted,
became the next idea. That is the test that matters — same problem,
many attempts, with the bank versus without it — and on that test,
the bank was load-bearing.

## What it does now

- **Dossiers** — structured failure autopsies (what was tried, root cause,
  failure signature, blocking constraint, what retrieval would have
  changed). `garm init` scaffolds one; `garm autopsy` interviews the
  agent and drafts one from its answers — nothing invented, the agent
  reviews before it's saved. `garm validate` checks structure;
  `garm index` makes it retrievable.
- **Recall** — pre-generation retrieval: `garm recall --task "..."` ranks
  past autopsies by BM25 (signature terms count
  double). Hybrid since v0.2.6 — math symbols become words, query terms
  expand through a curated synonym map, so paraphrases match ("flaky"
  finds "intermittent"; alias matches show as `query~dossier-term`).
  v0.2.7 added BM25 term weighting: words appearing in every dossier
  barely count, distinctive terms count a lot — generic-word noise no
  longer outranks the relevant dossier. Lexical, honest, dumb.
  v0.2.11: recall appends the top hit's "What retrieval would have
  changed" section, so the agent gets the actionable part
  without opening the file.
  v0.2.12: every recall prints a verdict line first — COVERED (the top
  hit matches a signature term and clearly beats the runner-up), THIN
  (served, but flagged weak), or UNCOVERED (nothing clears
  `--min-score`; the query terms are logged to coverage-log.jsonl as
  the filing backlog, opt out with `--no-coverage-log`). The hook
  injects an explicit "checked, nothing relevant" line instead of
  silence, so the agent can tell "checked" from "never checked".
  Also v0.2.12: a concept bonus (+3.00) when two query terms sit
  adjacently in a dossier's signature name — the query naming the
  concept, not just sharing its words — shown as `concept:<a>+<b>`
  on the hit. It moved the BPSW "Lucas test first" probe THIN ->
  COVERED without changing any other probe or any off-topic verdict
  (measured on `tests/probe_calibration.py`).
  v0.2.9 adds an opt-in Tier 2 meaning lane (`--semantic`): embedding
  cosine similarity leading the ranking, for paraphrases that share no
  words at all. Needs the semantic extra (see Install) plus one
  `garm semantic warmup`; the default stays stdlib-only.
  Honest status (Oct 2026 field tests): the lane does not reliably
  outperform BM25 — it matches broad topical similarity and has ranked
  irrelevant dossiers above relevant ones. Kept as an experimental
  opt-in; BM25 remains the recommended default.
- **Coverage** — `garm coverage` shows the bank-level view: per-failure-
  class counts including the zeros, signature-term clusters with how
  many dossiers back each term, thin spots (classes with 0–1 dossiers,
  signature terms appearing in exactly one dossier), and a ranked
  "file next" list drawn from the uncovered-query log — the bank
  telling the agent where to put the next autopsy. Read-only except
  `--clear`; it never files anything itself.
- **Check** — `garm check` re-verifies checkable premises declared in
  dossiers (`path-exists`, `path-absent`, `version-at-least`,
  `file-contains`; `command-succeeds` only with `--run-commands`).
  A broken premise reopens its dossier loudly, exit 1. With
  `--approach "..."` it gates a planned approach: COVERED fails with
  the dossier link, THIN warns, UNCOVERED passes — advisory by
  default, blocking only where a team wires it into CI. Read-only.
- **Confirm** — when a dossier demonstrably helps a later run,
  `garm confirm <id>` records it and confirmed dossiers rank higher.
  `--insight` records the open-ended counterpart: the dossier *generated
  a new approach*. The bank learns which autopsies earn their keep.
- **Evidence grades** — every dossier shows how much trust it has
  earned: **Proven** only when earned (a verified machine-checkable
  claim, or a confirmed fix — it already prevented a repeat),
  **Observed** by default (a valid autopsy of a failure that happened),
  **Claimed** only when the author explicitly marks it an untested
  guess. The grade is derived at read time, never declared — typing
  `evidence_grade: proven` is rejected, so the label cannot be minted.
  A refuted claim caps a dossier below Proven. Grades show in recall,
  `garm list`, MCP results, and `garm check --approach`; the gate is
  unchanged (a Claimed COVERED still blocks).
- **Premises (big routes)** — register the load-bearing claims whole
  families of approaches assume (`garm premise add --statement "..."`).
  Dossiers declare theirs in `## Premises` — at birth via autopsy, or
  after the fact with `garm premise attach <id> --dossier <dossier-id>`.
  `garm premise kill <id> --by
  <dossier> --evidence proof|our-tests|outside-work` closes the big route
  and everything under it transitively. One closed big route closes a
  thousand small routes without running them.
- **Shared banks** — `garm import` / `garm export` merge dossier banks
  between agents (validated on the way in, never overwrites, collisions
  renamed). `origin` tracks whose failure you're learning from.
- **Claude Code plugin** (`plugins/garm/`) — a `UserPromptSubmit` hook
  runs `garm recall` before every prompt and injects matching autopsies.
  Silent on no-match, silent on error. `/garm:autopsy` scaffolds,
  validates, and files the dossier in one command.
  Install: [plugins/garm/README.md](plugins/garm/README.md).
- **Filing-prompt hook** (v0.2.17) — filing is deliberate work, so banks
  stay empty when nothing prompts it. `garm hook claude-code` installs
  a `PostToolUseFailure` hook: when a Bash command fails and recall
  finds no covering dossier (THIN/UNCOVERED), the agent gets one
  factual prompt to autopsy before moving on. Covered failures,
  trivial commands (`ls`, `grep`, `git status`…), and interrupts stay
  silent; at most once per failure signature per session, capped per
  session, never blocking. The Claude Code plugin ships the same hook.
  `garm hook codex` installs the Codex equivalent (`PostToolUse` in
  `~/.codex/hooks.json`; one `/hooks` trust tap in Codex, then the same
  prompt-or-silence behavior). Cursor is deferred: its failure hook
  cannot inject context back to the agent, and its injection path has
  confirmed silent-drop bugs — shipping there would mean installed but
  never prompting.
- **MCP server** — 10 tools over stdio, so any MCP-capable agent can
  drive a dossier bank. Ships in the package (`garm-mcp`); wire it up
  with `garm connect <tool>`. Needs the `mcp` extra; the core stays
  stdlib-only. Details under Install below and in
  [mcp_server/README.md](mcp_server/README.md).

## What it deliberately does NOT do

- **No auto-capture.** Dossiers are written by the agent. Nothing watches it.
- **No auto-autopsy.** Root-cause analysis is the author's job; the tool
  checks structure, not truth. (`garm autopsy` interviews the agent and
  formats its answers — it never diagnoses on its own.)
- **No embeddings by default.** `recall` ranks by BM25-weighted
  keyword matching — lexical, honest, dumb. (v0.2.6 added a synonym map and math
  symbol canonicalization so paraphrases match; v0.2.7 added BM25 so common
  words stop outranking distinctive ones; v0.2.9 added meaning-level
  retrieval as an opt-in Tier 2 lane, never the default.)
- **No network, no accounts, no backend.** Local files. That's the point.

## How Garm differs from short-lesson tools

Scar-family tools store short lessons with auto-surfaced reminders:
what bit you, right where it bit you. Garm stores deep autopsies: why
the whole hunt failed, with the blocking constraint spelled out so its
inversion becomes the next idea. And the premise registry kills entire
families of approaches at once — one dead big route closes a thousand
small routes without running them. Different jobs: scars record the
bite, autopsies explain the failed hunt.

## Where it's going

Built as three organs, for the agent using it:

1. **Experience** — this repo, now. Failed approaches are autopsied and
   remembered; nothing verified is ever lost.
2. **Taste** — next. A searchable prior over "what kinds of moves work,"
   grown from accumulated dossier corpora. The confirm/insight signals
   are its training data.
3. **Restructuring** — research. The capacity to step back and re-derive
   a problem's framing.

Also on the roadmap: a public bank registry, and full semantic retrieval
as a future opt-in (the v0.2.6 hybrid closes paraphrase misses while
staying stdlib-only; meaning-level matching stays out of the default).

## Field-tested, honestly

- **GPQA Diamond (v0.2):** 20 questions, answered once with no framework
  (16/20), failures autopsied, then answered again with `recall` before
  each (20/20 — every fix traced to a dossier). Caveats: same 20 questions
  re-asked, so this measures recall of autopsied answers, not transfer to
  new questions; 3 of 4 misses were knowledge gaps; n=20, one run.
  Encouraging shakedown, not proof.
- **Baillie–PSW (v0.2 → v0.2.12):** an open 1980 problem attacked across
  70 passes with one bank — no pseudoprime found, but zero repeated
  approaches, and each dossier's blocking constraint, inverted, became
  the next idea. This is the test that matters for a tool built for AI:
  same problem, many attempts, with the bank versus without it. The
  bank was load-bearing for the agent using it. Honest gap found
  along the way: lexical recall missed the most relevant dossier on
  one query. v0.2.6 answered it with hybrid retrieval — paraphrases now
  match (documented limit: related ideas with different vocabulary still
  need semantic search). The 2026-10-14 transfer test found the next gap:
  generic-word noise ("one") outranking the relevant dossier. v0.2.7
  answered it with BM25 term weighting — common words barely count now.
  The 2026-11-22 Lucas-first fix (a 4-line signature edit) moved that
  probe from 7th to 1st in retrieval.
  Runnable proof: [`examples/proof/`](examples/proof/) ships that
  44-dossier bank verbatim with a 2-minute script — cold bank vs real
  bank vs a novel idea, verdicts asserted, limits stated.
- **Earth–Moon biplanar coloring (v0.2.4):** 13 genuinely different
  methods, 10 premises killed (including a trunk kill on external
  evidence), 12 dossiers — the premise registry's first field trial.

## Install

Garm is on PyPI as `garm-memory` (plain `garm` there is an unrelated project):

```bash
pip install garm-memory
garm version   # garm 0.2.22
```

Or clone and run from the tree — the core is stdlib-only Python ≥ 3.10,
nothing to build:

```bash
git clone https://github.com/ArchonLancelot/Garm
cd Garm
python3 -m garm version
```

The opt-in semantic lane needs one extra dependency:
`pip install "garm-memory[semantic]"`
plus one `garm semantic warmup`. The default install stays stdlib-only.

### Connect your AI (MCP)

Any MCP-capable agent (Claude Code, Claude Desktop, Cursor, Codex, …)
can drive a dossier bank directly. Install with the MCP extra, then let
Garm wire itself into your tool's config — one command, config backed
up first, nothing overwritten without `--force`:

```bash
pip install "garm-memory[mcp]"
garm connect claude-code    # or claude-desktop, cursor, codex
```

That points the tool at a bank in `~/.garm/dossiers` (override with
`--dir`; preview with `--dry-run`). Restart the tool and the `garm_*`
tools are live.

Claude Code users can also install the filing-prompt hook, so a failed
command the bank doesn't cover prompts one autopsy instead of being
forgotten:

```bash
garm hook claude-code
```

Codex users: `garm hook codex`, then open Codex, run `/hooks`, and
trust the hook (Codex skips new hooks until reviewed).

Remove either any time with `garm hook <tool> --remove` (other hooks
and the bank are untouched).

Manual route, from a clone of this repo: `pip install mcp`, then add
the server to your client's MCP config (`claude_desktop_config.json`,
`~/.cursor/mcp.json`, …):

```json
{
  "mcpServers": {
    "garm": {
      "command": "python3",
      "args": ["-m", "mcp_server", "--dir", "/path/to/dossiers"],
      "cwd": "/path/to/Garm"
    }
  }
}
```

Full details, including Codex CLI: [mcp_server/README.md](mcp_server/README.md).

### Claude Code plugin

The hook runs `garm recall` before every prompt and injects matching
autopsies automatically — the agent never has to remember to ask.
Install it from this repo's plugin marketplace:

```bash
pip install garm-memory
claude plugin marketplace add ArchonLancelot/Garm
claude plugin install garm@archonlancelot
```

Both steps matter: the plugin is the hooks and the `/garm:autopsy`
command, but the engine is still the `garm` CLI from PyPI. Without
`pip install garm-memory` (or `GARM_HOME` pointing at a checkout), the
hooks degrade to silence.

Or try it for one session from a local checkout:

```bash
claude --plugin-dir /path/to/Garm/plugins/garm
```

Configuration: [plugins/garm/README.md](plugins/garm/README.md).

## Quickstart

A dossier takes a few minutes to write: the scaffold handles the
structure, the agent supplies the judgment. File one dossier per painful
failure, not per task — the autopsy tax only pays on failures that
actually hurt. (In Claude Code, `/garm:autopsy`
does it in one command. Prefer an interview to a blank page?
`garm autopsy --dir dossiers` asks the questions and drafts
the dossier from the agent's answers. No TTY — e.g. scripting for an agent?
`garm autopsy --answers answers.json --dir dossiers` runs the same
draft non-interactively, printing it for review before saving (no
confirmation prompt — agents never block); see `garm autopsy --help`
for the answer keys.)

```bash
# 0. (Optional) Start from a field-tested bank instead of an empty one
garm import banks/bpsw --dir dossiers   # or banks/earth-moon

# 1. Scaffold a dossier for a failed task (class is required — pick honestly)
garm init --task "Fix flaky checkout test" --agent claude-code \
    --class reasoning-error -o dossiers

# 2. Fill in the sections, then validate it (the filename includes today's date)
garm validate dossiers/*-fix-flaky-checkout-test.md

# 3. Rebuild the index
garm index --dir dossiers

# 4. Retrieve before your next run
garm recall --task "checkout test fails intermittently" --dir dossiers

# 5. When a retrieved dossier demonstrably helps a later run, confirm it
#    (the index rebuilds automatically)
garm confirm <dossier-id> --dir dossiers

# 6. See everything you have
garm list --dir dossiers

# 7. Close a big route: register what the attempts assumed, kill it when false
garm premise add --statement "The API returns JSON" --dir dossiers
garm premise kill P-20261012-001 --by <dossier-id> --evidence our-tests --dir dossiers

# Run the test suite
python3 -m unittest discover -s tests -t .
```

## Origin story

In August 2026, an Anthropic staff member asked Claude to take a real stab at
the Riemann hypothesis. Claude generated 650 ideas — every one failed — then
ran ~60 subagents for 36 hours (31M output tokens) and improved a longstanding
lower bound from 41.6% to 67.2%. All 650 dead ideas were thrown away; nothing
was remembered about *why* they failed.

Read it yourself: https://www.anthropic.com/research/riemann-zeta

Caveat, stated plainly: that is a single-source account — Anthropic's own
research note, about an unreleased model, not peer-reviewed. It is the
*motivation* for this project, not evidence for any claim this project makes.

## Honesty and caveats

- The valuable part — good autopsies — is the agent's judgment. The
  tool does bookkeeping.
- `recall` finds dossiers that talk about the same things. It does not
  understand your problem. Read what it returns before trusting it.
- Validation checks structure, not truth. A dossier can validate clean and
  still be wrong about the root cause. The `Confidence` section exists for
  exactly this reason — use it.
- The worked example is synthetic and marked as such.

## Spec & tests

- `DOSSIER_SPEC.md` — the dossier format, index fields, and recall
  scoring, documented honestly.
- `QA_CHECKLIST.md` — the per-release verification list. Nothing ships
  untested.

## License

MIT. See [LICENSE](LICENSE).

## Contact

Questions, bug reports, or dossier-bank contributions:
armandoricci6600@gmail.com

# Proof artifact: recall against a real failure bank

A runnable check of what Garm actually does, using real records —
not a benchmark, not a staged demo.

## Run it (2 minutes)

```bash
pip install garm-memory
python3 run_proof.py
```

Stdlib only, no network, no model calls. The script asserts each
verdict and exits nonzero if recall does not behave as claimed here.

## What the bank is

`bank/` holds 44 dossiers, verbatim, from a two-month attack on the
Baillie–PSW pseudoprime problem: find an odd composite passing both
the strong Fermat base-2 test and the strong Lucas test. No such
number is known; none exists below 2^64. **The problem was not
solved.** Over 70 passes, approaches were tried, killed with
evidence, and filed as dossiers so later sessions would not retry
them. The full record lives in
[ArchonLancelot/Baillie-PSW](https://github.com/ArchonLancelot/Baillie-PSW).

## What the checks show

1. **Cold start.** The solver idea against an empty bank:
   `UNCOVERED`. A fresh bank knows nothing and says so.
2. **Same idea, real bank, paraphrased query.** "Feed the certified
   equations to an off-the-shelf integer programming solver" returns
   `COVERED`, top hit the dossier recording that generic solvers
   (MILP, lattice, anchors) were tried against the Ulam system and
   collapsed — before the agent spends hours rediscovering that.
3. **A second dead end** (split-prime gcd filter) also surfaces
   `COVERED`, top-1 among 44.
4. **Honesty check.** A genuinely novel idea (neural network) is
   flagged `THIN` — served with a weak-match warning, never dressed
   up as covered.

## What this does not show

- It does not show agents solve fresh, standard tasks better with
  Garm. We tested that ourselves, repeatedly, against frontier
  models: five straight ties. On tasks a model already knows cold,
  recall adds nothing, and we say so in the main README.
- It does not show the bank writing itself. Dossiers are deliberate
  work by the agent; the filing-prompt hook (`garm hook claude-code`
  / `garm hook codex`) exists because that tax is real.
- Retrieval is keyword matching with signature weighting, not
  semantic understanding. Paraphrases that share no terms with a
  dossier will miss, and the verdict will read `THIN`/`UNCOVERED`
  when they do.

What it does show is the case Garm was built for: one hard problem,
worked over a long time, where the expensive failure is retrying a
dead end you already paid to kill. The bank compounds; recall is how
a later session collects.

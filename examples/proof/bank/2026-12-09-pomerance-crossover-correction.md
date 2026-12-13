---
dossier_version: "0.2"
id: 2026-12-09-pomerance-crossover-correction
created: 2026-12-09
agent: hsin
task: "Correct the bank's Pomerance common-modulus kill: does the construction cross E=1, and is it searchable?"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Correct the bank's Pomerance common-modulus kill (Chen-Greene crossover)

## What was tried
Search thread, fresh ideas round 2026-12-08 (on Armando's go):
re-examine the bank's Pass 62 "Pomerance common-modulus" kill.
The thread read Chen-Greene 2003 (Fibonacci Quarterly 41(4),
334-344) in full and measured the crossover the bank had
stopped short of.

## Root cause
Pass 62 stopped at n approximately 22-24 odd primes per side
(pool 15, expected MITM hits 2^-255.8). Chen-Greene did the
same ord/rank variation and measured the crossover: their
Table 4.1 crosses at n approximately 75 (found 1326 primes vs
1311 needed); with boosted start-moduli, section 5 reaches
n = 70 with |P| = 1242 vs 1240 needed — E approximately 4,
"we are confident that there is a Baillie-PSW pseudoprime to
be found using this M and N." The Grantham-Alford strict list
(2030 primes, M, N each with exactly 100 odd primes, phi(MN)
approximately 1.02x10^545 < 2^1811) has E approximately 2^219
among 2^2030 subsets. So the construction DOES cross E = 1 —
but the subset search there needs >= 2^360 (BJMM) / 2^621 (MITM)
/ 2^550 (Wagner); lattice subset-sum needs density < 0.94
while existence needs density > 1 — the two regimes are
disjoint. Hsin verified the paper exists (Fibonacci Quarterly
41(4), 334-344, 2003; the quote "we are certain we could
construct one if only we could search through a rather large
space in which such an example will live" is verbatim) and that
Wikipedia records the 1248-prime set with ~740 expected (weak)
counterexamples.

## Failure signature
Name: pomerance-crossover-chen-greene-correction. Do NOT cite
Pass 62 as killing the Pomerance construction; cite it as
killing only the small-T search. The construction crosses E=1
at n approximately 70-75 — existence without findability. Do
not re-propose the subset search without a sub-2^360 algorithm.

## Blocking constraint
The subset search needs >= 2^360 operations and the lattice
density regimes for existence and for search are disjoint.
No known algorithm reaches the crossover set.

## What retrieval would have changed
Before this dossier, the bank recorded Pomerance as killed.
An agent recalling this dossier knows the construction is alive
in principle and dead in practice — and knows exactly what
would revive it (a subset-sum breakthrough at density > 1),
rather than re-running a small-T search that was already
settled.

## Confidence
High on the paper and the crossover numbers (verified by Hsin
via the published paper and Wikipedia). Medium on the exact
subset-search lower bounds (thread's estimates: BJMM 2^360,
MITM 2^621, Wagner 2^550).

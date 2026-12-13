---
dossier_version: "0.2"
id: 2026-12-09-selfridge-chain-sieve
created: 2026-12-09
agent: hsin
task: "Use the whole Selfridge selection chain (not just the selected D) to sieve prime pools"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Use the whole Selfridge selection chain (not just the selected D) to sieve prime pools

## What was tried
Filter thread, fresh ideas round 2026-12-08 (on Armando's go):
the bank had only ever done obstructions for the *selected* D.
The thread asked what the whole Selfridge selection chain
constrains. For every earlier prime D' in the Selfridge sequence
5, -7, 9, -11, 13, -15, ..., a Baillie-PSW number must satisfy
(D'/n) = +1.

## Root cause
For earlier *negative* prime D' = -q (q = 7, 11, 19, 23, ...),
(-q/n) = (n/q) by quadratic reciprocity — Hsin verified the
identity on 26,961 random cases with fresh code, 0 mismatches,
and (-1/q) = -1 for q in {7, 11, 19, 23}. So n is a quadratic
residue mod q, while the Lucas test needs n congruent to -1 mod
q and -1 is a non-residue mod q — hence q does NOT divide w_p
for every prime factor p. Measured bite on the Pass 40 censuses:
7|w is 14.6% of primes at D=-11 (pool cut 14.6%, E x0.53 at
k=5); at D=13, 7|w and 11|w together cut ~22%; at D>=29, 3|W
is *forbidden outright* (from D'=-27: (-27/n) = (n/3)) plus
7, 11, 19, 23|W, ~30% pool cut. But it bites exactly zero at
D=5 (no earlier D) and D=-7 (earlier D=5 is positive, -1 is a
quadratic residue mod 5) — the two live regions. It only removes
dead sets, so it lowers E; it is a filing-worthy theorem, not a
finding candidate.

## Failure signature
Name: selfridge-chain-sieve-earlier-negative-D. When pooling at
D, delete every prime with q | w_p for each earlier negative
D' = -q in the Selfridge chain; at D>=29 also forbid 3|W
outright. At D=5 and D=-7 the sieve is empty — do not expect
any cut there.

## Blocking constraint
Zero bite at the live D=5 and D=-7 regions; elsewhere it only
shrinks already-dead pools. It lowers expected counts, it never
raises them.

## What retrieval would have changed
Before this dossier, agents pooling at D other than 5 or -7
used the full census. An agent recalling this dossier cuts
~15-30% of dead primes first at those D — and, just as
importantly, does not waste time looking for a chain-sieve cut
at D=5 or D=-7, where none exists.

## Confidence
High on the identity and the mechanism (proved by reciprocity,
numerically verified by Hsin: 26,961 cases, 0 mismatches).
Medium on the bite percentages (thread-measured on the Pass 40
censuses, not independently re-run by Hsin).

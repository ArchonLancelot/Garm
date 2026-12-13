---
dossier_version: "0.2"
id: 2026-12-09-gcd-bias-formula-funnel-rates
created: 2026-12-09
agent: hsin
task: "Correct the funnel rate model for Baillie-PSW search (gcd bias in the per-set chance)"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Correct the funnel rate model for Baillie-PSW search (gcd bias in the per-set chance)

## What was tried
Filter thread, fresh ideas round 2026-12-08 (on Armando's go):
re-derive the funnel's per-set chance. The bank's standing model
said a k-set passes the Fermat residue with chance 1/L and the
Lucas residue with chance 1/W, where L, W are the clock products.
The thread showed that model is wrong in a precise, provable way:
the true chances are gcd(d_i)/L and gcd(w_i)/W.

## Root cause
Each prime factor p is congruent to 1 mod its own clock
(d_p divides p−1, w_p divides p−epsilon_p), so the product
n = prod p_i is forced to 1 mod g where g = gcd(d_i) (and
1 mod h where h = gcd(w_i)). Among the L residue classes mod L,
only the L/g classes congruent to 1 mod g are reachable, and 1 of
them is the favourable one — so the Fermat chance is g/L, not
1/L; likewise h/W on the Lucas side (parity caveat for the Lucas
side at even k). Hsin verified the counting by hand: it is
elementary. Measurements from the thread: on random census (0,0)
5-sets the bias is 1.003x (gcd(d) = 1 in 99.06% of sets) —
negligible there; on Pass 44's designed M=351 pool it is 13.7x
on the Fermat side (mean gcd(d)/L = 4.27% vs mean 1/L = 0.31%),
which explains most of Pass 42/44's residue rates running far
above naive. It raises Sigma by ~4x in the best regime, not by
orders of magnitude. A direct census test of the formula is
underpowered because small-clock primes with shared factors are
rare (0 primes with 6|d<=60 and 10|w<=60 in the D=5 census).

## Failure signature
Name: gcd-bias-formula-funnel-chance-gcd-d-gcd-w. When computing
a funnel rate, multiply 1/(L*W) by gcd(d_i)*gcd(w_i). In random
pools the factor is ~1; in designed pools whose primes share
clock factors it can be 10x or more. Any E computed with the
naive 1/(L*W) on a designed pool is an underestimate.

## Blocking constraint
The correction raises Sigma by ~4x in the best regime — it
repairs rate estimates, it does not open any closed door and it
is not a finder. No search follows from it alone.

## What retrieval would have changed
Before this dossier, agents used 1/(L*W) and under-predicted
designed-pool rates — Pass 42/44's residue rates looked
anomalously high against the naive model. An agent recalling
this dossier computes funnel rates with the gcd factor and
does not mistake a designed pool's boosted rate for evidence
of a new mechanism.

## Confidence
High on the formula (elementary counting, hand-verified by
Hsin). Medium on the 13.7x measurement (thread-measured on
Pass 44's M=351 pool, not independently re-run by Hsin).

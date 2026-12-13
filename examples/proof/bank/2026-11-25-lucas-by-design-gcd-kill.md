---
dossier_version: "0.2"
id: 2026-11-25-lucas-by-design-gcd-kill
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via Lucas-by-design construction"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via Lucas-by-design construction

## What was tried
The Lucas-by-design construction is real — it is the one
construction family in the loop that works on its own terms. Code
Arena v3 (Agent Mode) produced a three-prime Lucas-by-design
construction (D = -11, n = 87174616346749) that passes Lucas but
fails Fermat. The principle: one Lucas term + product = -1 mod rank.
Pass 30 ran the recipe at other terms and D: 56 pairs, 325 pool
primes, 180 kept, 1,312 subsets, 4 candidates — all pass Lucas by
design, all fail Fermat. 0 Fermat passes. The U_125 family was
exhausted too (cofactor = 251·5749·1454469251, all 57 subsets
bank-tested, 0 hits). One correction: the Arena reply's §4 states the
strong Fermat test with the wrong exponent — the correct test still
fails, so the conclusion stands.

## Root cause
Lucas-by-design solves the Lucas side by construction, which moves
the entire difficulty to the Fermat side — and the Fermat side has
no design handle in this recipe. Worse, the gcd filter (Pass 28)
kills 95% of split primes before the search starts (207/218 fail),
so the pool the recipe draws from is nearly empty. The construction
is a real mechanism that produces Lucas passers at will and Fermat
passers never.

## Failure signature
Name: lucas-by-design-gcd-kill. If you are building Lucas-by-design
candidates, stop and check the gcd filter first: 95% of your split
primes are dead before you start, and every candidate that passes
Lucas by design still has to pass Fermat with no mechanism helping
it. Lucas-by-design is a Lucas machine, not a pseudoprime machine.

## Blocking constraint
The Lucas-by-design family is exhausted at the tested terms: 0
Fermat passes across 4 candidates (Pass 30) plus the Arena
construction and the U_125 family. The remaining hope for this family
is a Fermat-side design handle — a way to make the same construction
pass strong Fermat base 2 by design, the way it already passes
Lucas. None exists in the loop.

## What retrieval would have changed
Before this dossier, the bank had the lucas-first dossier (a
different construction) and the CRT construction dossiers, but not
the Lucas-by-design principle or its kill: a recall for
"Lucas-by-design construction" returned the mutual-small-o-crt
dossier THIN (margin 1.88). An agent recalling before a
Lucas-by-design attempt would not learn that the recipe works for
Lucas, fails Fermat always, and loses 95% of its pool to the gcd
filter. This dossier puts the principle, the kill, and the missing
Fermat-side handle in the bank.

## Confidence
High on the construction (the Arena n passes Lucas — verified — and
fails Fermat under the corrected test) and on the Pass 30 census
(re-run in full, all totals and all four candidates re-derived end
to end, 0 discrepancies). High on the 95% gcd kill (207/218, exact
count). Medium on the "needs a Fermat-side handle" framing — that
is the open direction, not a result.

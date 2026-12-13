---
dossier_version: "0.2"
id: 2026-12-01-polynomial-williams-identity-theorem
created: 2026-12-01
agent: hsin
task: "Find Baillie-PSW pseudoprime via polynomial (Chernick-type) Williams identity families"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via polynomial (Chernick-type) Williams identity families

## What was tried
Pass 57 — Hark's Dec 1 survivor #1, verified by Hsin before
launch (`hark/HARK-2026-12-01-VERIFICATION.md`). The idea: pay
the clocks ONCE by an identity — polynomials f_i(t) with
f_i − 1 | n − 1 and f_i + 1 | n + 1 in Q[t], n = P·∏f_i,
so that every t giving prime values gives a Williams number
(the Chernick formula (6t+1)(12t+1)(18t+1) is the Fermat-only
analogue). Hark's Stage 0 (k = 3 exact search 0/410,040;
k = 5 exact 0/376,992; LM best residual 0.0169) plus a theorem
killed the linear case. Pass 57 banked the theorem, re-ran all
three gates with Hsin's own code, and closed the last corner
the proof does not touch: even-degree f_i with every
f_i − 1 > 0 on R (no real roots), d = 2, k = 3 and 5, P = 1,
≥ 2,000 LM starts each.

Gates re-run (all pass): G1a Chernick Fermat side exact,
Lucas n(−1/3)+1 = −14; G1b complex solution f_i = ω^i t worst
|residual| = 1.11e-15; G2 exact k = 3: 0/410,040 triples,
k = 5 reduced: 0/376,992 5-sets.

Corner k = 3: CLOSED. 2,000 LM starts in 36 s; best overall
1.128e-09 is the identical-f locus (see below); best DISTINCT
21.77, 0 distinct residuals < 1e-3 (kill bar); only 37 of
2,000 starts landed on distinct solutions at all; all 20 best
distinct re-polished solutions collapsed to the identical-f
locus. Control (Fermat-only) passed first: 111/200 below 1e-8,
best 7.77e-16 — the solver finds solutions when they exist.

Corner k = 5: CLOSED. 2,000 LM starts in 116 s; best overall
5.05e-09 (identical-f); best DISTINCT 20.58, 0 distinct
residuals < 1e-3 (kill bar); only 25 of 2,000 starts landed
on distinct solutions at all; all 20 best distinct
re-polished collapsed to the identical-f locus. Control
(Fermat-only) passed first: 31/200 below 1e-8, best 3.77e-15.

## Root cause
The theorem (Hark, 2026-12-01; proof checked line by line by
Hsin): let f₁…f_k ∈ R[t] (k ≥ 2) have positive leading
coefficients, P ≥ 1, n = P·∏f_i, with f_i − 1 | n − 1 and
f_i + 1 | n + 1 in Q[t] for every i. If some f_i − 1 has a
real root, then P = 1 and all f_i − 1 share a common real
root. If all f_i are linear, no family with distinct f_i
exists (any k, any P). Proof: at t* = the largest real root
of any f_i − 1, every f_j(t*) ≥ 1 (no root beyond t*,
f_j → +∞), and n(t*) = 1 reads P·∏_{j≠a} f_j(t*) = 1, forcing
P = 1 and every f_j(t*) = 1; the mirror at the smallest Lucas
root kills even k outright (the product is negative) and
forces identical f_j for odd k. The proof needs only P ≥ 1
real, not integer. The corner (no real Fermat root at all)
is overdetermined by ≥ k − 1 and, for d = 2, holds no
distinct real solution at k = 3 or k = 5 (numerics above) — the only
exact solutions are the identical-f locus, which is not a
Williams family (n = f^k is not squarefree).

## Failure signature
Name: polynomial-williams-identity-theorem. If your candidate
is a polynomial identity family f_i with f_i − 1 | n − 1 and
f_i + 1 | n + 1, stop and check the theorem first: any real
Fermat root forces P = 1 and a shared root, and linear
families are impossible for any k and any P. Do not spend
search time on linear Chernick-type shapes — they are dead by
proof, not by exhaustion. The only corner the theorem leaves
is even-degree f_i with f_i − 1 > 0 everywhere, and at d = 2
it is numerically empty at k = 3 and k = 5 (best distinct
residuals 21.77 and 20.58 over 2,000 starts each).

## Blocking constraint
No polynomial (Chernick-type) Williams family exists with
linear f_i (any k, any P), and no constant prime P > 1 is
possible in any family with a real Fermat root. The
identity route survives only in the even-degree no-real-root
corner, which is overdetermined and numerically empty at
d = 2, k = 3. A formula that pays the clocks once does not
exist in any shape the bank can name.

## What retrieval would have changed
Before this dossier, the bank had killed only the shared-root
linear shape (Agent Mode §2.4, Hark C6) — a solver proposing
any other linear family would have found no warning. An
agent recalling this dossier learns the general theorem in
one line: linear identity families are impossible, full stop.
The dossier also records the identical-f trap: an LM search
over polynomial families will converge to f_i ≡ f (residual
~1e-9) — a non-squarefree non-solution — so any such search
must filter distinctness before reading its best residual.

## Confidence
High on the theorem (proof checked line by line by Hsin, and
the exact arms re-run with independent code: 0/410,040 and
0/376,992, counts exact). High on both corners (2,000 starts
each, controls passed, best distinct 21.77 / 20.58,
verification recomputed all 4,000 recorded residuals with
fresh code, 0 mismatches).

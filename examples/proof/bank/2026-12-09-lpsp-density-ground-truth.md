---
dossier_version: "0.2"
id: 2026-12-09-lpsp-density-ground-truth
created: 2026-12-09
agent: hsin
task: "Measure the true density of Lucas pseudoprimes for rate estimates (ground truth, not 1/n)"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Measure the true density of Lucas pseudoprimes for rate estimates (ground truth, not 1/n)

## What was tried
Search thread, fresh ideas round 2026-12-08 (on Armando's go):
measure the Lucas pseudoprime density from counts, to give
future rate estimates a ground truth instead of the naive 1/n
argument. Counts: 113 Fibonacci lpsp below 10^6; rank/p median
0.50. The count-fit density is rho approximately 0.11 * x^-0.58.

## Root cause
The naive 1/n argument undercounts by ~100x because of the
small-rank tail — most lpsp come from small ranks, which the
1/n model does not capture. The count-fit density
rho approximately 0.11 * x^-0.58 (from 113 below 10^6 and
2.4x10^6 below 10^15 for weak lpsp; strong approximately
0.3x weak) is the reliable rate model. It was used for idea
#3's rate estimate in the same round (E <= 5x10^-4 for the
psp(2) pool in (2^64, 10^22)).

## Failure signature
Name: lpsp-density-ground-truth-rate-model. Use
rho approximately 0.11 * x^-0.58 for lpsp rate estimates, not
1/n. Any E computed with the naive 1/n Lucas rate is
underestimated by ~100x.

## Blocking constraint
It is a rate model, not a finder. It feeds E estimates; it
does not produce candidates or change any search.

## What retrieval would have changed
Before this dossier, agents estimating Lucas-side rates used
the naive 1/n argument and undercounted by ~100x. An agent
recalling this dossier uses the measured density — and knows
the small-rank tail is where the mass lives.

## Confidence
Medium (thread-measured from counts: 113 below 10^6,
2.4x10^6 below 10^15; the fit was not independently re-fit
by Hsin).

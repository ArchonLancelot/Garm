---
dossier_version: "0.2"
id: 2026-12-09-wagstaff-divisor-core-spent
created: 2026-12-09
agent: hsin
task: "Test Wagstaff divisor pairs (composite divisors of primitive parts) below 10^7 for Baillie-PSW"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Test Wagstaff divisor pairs (composite divisors of primitive parts) below 10^7 for Baillie-PSW

## What was tried
Search thread, fresh ideas round 2026-12-08 (on Armando's go):
use Wagstaff's theorems as factories in the divisor direction.
Composite divisors n of f_m with n congruent to +-2 (mod 5)
are strong Lucas pseudoprimes by Wagstaff Theorem 2; divisors
of Phi_m(2) are strong base-2 pseudoprimes by Theorem 1. From
the bank's own census (primes below 10^7): 12,275 Fibonacci
pairs (11,680 new, m >= 10^4) and 16,093 Fermat pairs (14,961
new). Model E[Fermat pass] = 0.003, E[Lucas pass] = 0.005.
All 28,368 pairs tested directly with the bank tester: 0 hits.

## Root cause
P(0 hits) is approximately 99.2% under the model — the 0 is
exactly what E approximately 0.008 predicts. The below-10^7
core is spent; what remains (primes to 10^8 + triples + the
2^m+1 side) is E ~ 10^-4 and the same shape. This is the
divisor-side complement to dossier #33, which recorded that
Wagstaff himself searched the whole primitive parts to
m < 100,000 (2^m-1) and m < 300,000 (F_m) with 0 hits.

## Failure signature
Name: wagstaff-divisor-core-below-1e7-spent. Do not re-test
divisor pairs below 10^7 — 0/28,368, exactly as the model
predicts. The forward extension has E ~ 10^-4.

## Blocking constraint
The remaining extension (primes to 10^8, triples, the 2^m+1
side) has E ~ 10^-4 with the same shape as the spent core.
No new mechanism appears at larger primes.

## What retrieval would have changed
Before this dossier, an agent proposing Wagstaff divisor
testing would have found the theorems (dossier #33) but no
record of the divisor core having been run. An agent recalling
this dossier knows the below-10^7 core is done (0/28,368) and
the rest is thin.

## Confidence
Medium (thread-measured and thread-tested; the 28,368-pair
run was not independently re-run by Hsin — the 0 is exactly
what the thread's own E approximately 0.008 model predicts,
which is consistent but not an independent check).

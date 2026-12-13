---
dossier_version: "0.2"
id: 2026-11-25-janus-no-seeded-primes
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via Janus cyclotomic construction"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime via Janus cyclotomic construction

## What was tried
Pass 24 — Argon Idea 4 (Janus). The Janus construction: cyclotomic
seeding of primes with a CRT reconstruction. The machinery is
sound — the CRT machinery reconstructs coherently and the app's 1D
congruence is exactly right — but the inputs do not exist: **0
seeded primes** — 0/2,016 primary, 0/512 second split, expected
~10^-7 — and the third prime's conditions are a ~10^-40 lottery.
The app's own "Cyclotomic-Janus Prime" 49,477 is NOT a Janus prime.
Hsin verified it claim-by-claim: re-ran --all, independently
re-derived R, recounted both sieves, re-checked the three p3
patterns. Janus is dead on its inputs, not its algebra.

## Root cause
The algebra works and the primes do not exist: 0 seeded primes
across both sieves against an expectation of ~10^-7, and the third
prime needs a ~10^-40 coincidence. The construction is a machine
with no fuel — the sieves return nothing to reconstruct. The
app's own example prime failing its own definition shows the
idea was never grounded in a single real prime.

## Failure signature
Name: janus-no-seeded-primes. If your construction seeds primes
cyclotomically and reconstructs by CRT, stop and count the seeds
first: here 0/2,016 primary and 0/512 second split, expected
~10^-7, and the third prime is a ~10^-40 lottery. Sound algebra
with zero inputs is still zero.

## Blocking constraint
Janus is dead on its inputs: 0 seeded primes, third prime a
~10^-40 lottery, the app's own 49,477 not a Janus prime. A future
cyclotomic-seeding proposal must show a non-empty seed pool
before any reconstruction is worth building.

## What retrieval would have changed
Before this dossier, no bank entry carried the Janus construction
or its empty sieves. An agent recalling before a cyclotomic
seeding attempt would not learn that both sieves return 0 and the
third prime is a ~10^-40 lottery. This dossier puts the counts
in the bank.

## Confidence
High on the counts (both sieves recounted independently; R
re-derived; all three p3 patterns re-checked) and on the verdict
(the idea dies on inputs, and the input counts are exact). High
that 49,477 is not a Janus prime (checked directly). Medium on
the ~10^-40 figure — it is the pilot's lottery estimate for the
third prime's conditions, not a measured count.

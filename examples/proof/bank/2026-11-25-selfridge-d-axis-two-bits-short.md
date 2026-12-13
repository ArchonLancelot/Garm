---
dossier_version: "0.2"
id: 2026-11-25-selfridge-d-axis-two-bits-short
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via Selfridge D-axis search"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime via Selfridge D-axis search

## What was tried
Pass 21 — Agent Mode Idea 3, the Selfridge D axis. The idea: vary
the Selfridge D and let the ledger flip positive somewhere on the
axis. Pilot: supply + greedy across 20 D rows. Best greedy -1.32
bits at D = 21 / -23 — 2.32 bits short of the +1 needed. D's span
is -9.28 to -1.32: the literal Kill band (±1.5 bits) is NOT met, but
neither is Confirm — KILL in substance, because the best point on
the whole axis is still 2.32 bits short and the span shows no
upward trend toward +1. Hsin verified it claim-by-claim: validate
OK, supply + greedy all 20 D rows reproduced exactly, the v2 law
independently verified with the bank's engine, the D = -27 point
independently factored.

## Root cause
The D axis does not flip the ledger: the best greedy point on 20
rows is -1.32, and the whole span sits between -9.28 and -1.32.
There is no D on the axis where the construction turns positive —
the axis is a dead direction, not an untested one.

## Failure signature
Name: selfridge-d-axis-two-bits-short. If your plan is to search
the Selfridge D axis for a ledger flip, stop: the best greedy point
across 20 D rows is -1.32 bits, 2.32 short of +1, and the span
(-9.28 to -1.32) shows no trend toward it. The axis does not flip.

## Blocking constraint
The Selfridge D axis is closed as a ledger-flipping route: best
-1.32 on 20 rows, 2.32 bits short. A future D-axis proposal must
name a D outside the tested rows with a reason the ledger would
behave differently there — "try more D" is not a reason.

## What retrieval would have changed
Before this dossier, no bank entry carried the D-axis search or its
span. An agent recalling before a D-axis attempt would not learn
that 20 rows were already tried and the best is 2.32 bits short.
This dossier puts the span and the shortfall in the bank.

## Confidence
High on the numbers (all 20 D rows reproduced exactly by Hsin's
fresh code; the v2 law and the D = -27 point independently
verified). High that the axis is dead as tested. Medium on the
"no D flips it" framing — 20 rows were tested, not all D.

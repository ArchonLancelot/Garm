---
dossier_version: "0.2"
id: 2026-11-25-smooth-generator-capacity-flat
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via smooth-generator capacity crossing"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime via smooth-generator capacity crossing

## What was tried
Pass 20 — Agent Mode Idea 1, the first pick from the ideas hunt. The
idea: a heap-based smooth generator's capacity crosses +1 bit as the
smoothness bound y grows, opening a supply of candidates. Pilot:
heap-based smooth generator to 10^30 at y = 41, 43, 47, 53. The census
is NOT truncated to 10^30 — and the capacity is FLAT at -14.60 bits
over y in [41, 67], 0.0 bits per unit of y. The crossing the idea
needed does not exist; the capacity does not move at all as y grows.
Hsin verified it claim-by-claim, including re-running the y = 41
10^30 census himself (identical node count).

## Root cause
The capacity is flat, not rising: 0.0 bits/unit over the whole
measured range. The idea's mechanism — richer smooth supply buying a
crossing — fails because the capacity does not respond to y in the
first place. There is no bound at which the generator turns
profitable; the ledger is stuck at -14.60.

## Failure signature
Name: smooth-generator-capacity-flat. If your plan needs a smooth
generator's capacity to cross +1 as y grows, stop and measure the
slope first: here it is 0.0 bits/unit, flat at -14.60 over
y in [41, 67]. A flat capacity never crosses.

## Blocking constraint
The smooth-generator capacity-crossing route is dead: capacity flat
at -14.60, 0.0 bits/unit, census not truncated. Any future
capacity argument must show a positive slope, measured, before a
pilot is worth running.

## What retrieval would have changed
Before this dossier, the bank's nearest neighbor was the
three-prime-smooth-pq-1 dossier (a different search, not a capacity
argument) — nothing in the bank carried the capacity-crossing idea
or its flat measurement. An agent recalling before a
smooth-generator attempt would not learn the capacity is flat.
This dossier puts the measurement in the bank.

## Confidence
High on the measurement (the pilot's census reproduced exactly by
Hsin's own re-run, identical node count) and on the flatness (0.0
bits/unit across four y values and the extended [41, 67] range).
Medium on the "no crossing at any y" framing — the measurement
covers y to 67, not all y.

---
dossier_version: "0.2"
id: 2026-11-25-rate-model-empty-cells
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime by corner search in the (2,0)-anchor or (0,0) cell"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime by corner search in the (2,0)-anchor or (0,0) cell

## What was tried
Pass 34 — the (2,0)-anchor construction, the research round's top
pick: n = 363,101,449 × three inert (2,0) primes (pool 110,818
below 10^7). E = 3.675e-13. Corner search: 5,513 class-satisfying
triples vs 5,522.2 predicted; 0/16,539 slots; survivors 0. The rate
model itself validated (ratio 0.99997) — the search found exactly
the predicted number of class-satisfying triples and none of them
survived.

Pass 35 — the all-inert (0,0) cell, k = 5, the research round's
second pick: E = 7.199e-16 (phi model) / 1.461e-16 (1/L model).
Inert (0,0) pool below 10^7 = 13,881; min L = 333 (q = 73). Corner
search: 549,603 class-satisfying 4-tuples vs 550,648.2 predicted-phi;
0/549,603 slots; survivors 0.

## Root cause
Both cells are empty by rate, not by bound: the corner searches
find exactly the predicted counts (5,513 vs 5,522.2; 549,603 vs
550,648.2) and zero survivors. At E ~ 10^-13 and ~10^-16, a
survivor would be a miracle, not a matter of searching harder or
wider — the expectations are sixteen orders of magnitude below one.
The two best-ranked ideas from the deep research round both spent
themselves on cells whose own rate models said "expected 0".

## Failure signature
Name: rate-model-empty-cells. If your corner search has E << 1,
stop: finding exactly the predicted number of class-satisfying
tuples and 0 survivors is the rate model working, not a search that
needs more time. A cell with E ~ 10^-13 does not contain a
pseudoprime you have not searched hard enough for — it contains
none, by rate.

## Blocking constraint
The (2,0)-anchor cell (with 363,101,449) and the all-inert (0,0)
k = 5 cell are closed below 10^7: 0 survivors at E ~ 10^-13 and
~10^-16. The remaining corner-search hopes are other cells at k = 5
or higher k, each of which must first pass its own rate model —
E >= 1 — before a search is worth running. No cell with E << 1 is
worth a pilot.

## What retrieval would have changed
Before this dossier, the rate-model numbers lived only in the pilot
docs and the README — no bank entry carried the expectations or the
"found exactly the predicted count, 0 survivors" pattern. An agent
recalling before a corner search would not learn that the two
best-ranked cells were already spent at E ~ 10^-13 and ~10^-16.
This dossier puts both cells, both expectations, and the
"check E first" rule in the bank.

## Confidence
High on both pilots (each verified claim-by-claim with fresh code,
0 failures; the rate-model ratios reproduce). High that both cells
are empty below 10^7 (the searches are exhaustive corner searches,
not samples). Medium on the "check E first" rule as a general
gate — it is a methodological lesson from two cells, not a theorem.

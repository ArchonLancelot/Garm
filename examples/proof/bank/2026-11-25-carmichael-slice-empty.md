---
dossier_version: "0.2"
id: 2026-11-25-carmichael-slice-empty
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime among Carmichael numbers between 2^64 and 10^22"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime among Carmichael numbers between 2^64 and 10^22

## What was tried
Pass 37 — a full sweep of every Carmichael number in (2^64, 10^22)
through the verified tester. Source table: Claude Goutier's
carm10e22.gz (1,121,587,815 bytes; 49,679,870 lines; tallies below
10^k match the readme for every k). Slice: 45,400,514 Carmichael
numbers. Of those, 151,446 are S-flagged (0.33% — pass strong Fermat
base 2; the flag was validated both ways, 200/200 pass, 0/1,000
non-S pass). Strong Lucas (full Selfridge Method A) on all 151,446:
0 passers. Total BPSW passes in the slice: 0.

FL arm: (5/n) = -1, 363,079 tested, 0 with F_{n+1} = 0 — consistent
with Ishmukhametov's 10^21 claim on this slice (Carmichael-only).
Secondary diagnostic: (5/n) = +1, 15,110,255 tested, 1,466,391
(9.70%) with F_{n-1} = 0 — ordinary Lucas pseudoprimes with D = 5,
a known-common phenomenon, none of them BPSW candidates. An
independent verifier re-ran the whole sweep with its own full
Selfridge implementation (0 failures) and added the F_{n+1} = 0
check on the +1 subset (= 0), so the FL conclusion holds under both
readings of the claim.

## Root cause
Carmichael numbers are the natural hunting ground for a BPSW
pseudoprime — they already pass Fermat to every base — and the slice
contains 151,446 that pass strong Fermat base 2. But strong Lucas
kills every single one. The Lucas side, not the Fermat side, is the
wall in the Carmichael family: 0/151,446 is not a near miss, it is a
clean sweep.

## Failure signature
Name: carmichael-slice-empty. If you are hunting BPSW pseudoprimes
among Carmichael numbers, stop below 10^22: all 45,400,514 in
(2^64, 10^22) were swept and 0 pass both tests. The S-flagged
151,446 all fail strong Lucas. The next Carmichael hunt starts above
10^22, with no table behind it.

## Blocking constraint
"Carmichael BPSW pseudoprimes in (2^64, 10^22)" is closed: 0 of
45,400,514. Scope honesty, kept: a BPSW pseudoprime need not be
Carmichael, so this kill closes the Carmichael family in this range,
not all BPSW pseudoprimes there. The Ishmukhametov 10^21 claim is
consistent with this slice under both readings — and is still not
proven beyond the slice.

## What retrieval would have changed
Before this dossier, the only bank entry mentioning Carmichael was
the October skip-Lucas dossier (the Fibonacci-Carmichael filter), not
the sweep. An agent recalling before a Carmichael hunt would find the
filter and not the fact that the whole slice below 10^22 is empty.
This dossier puts the sweep, the counts, and the scope limit in the
bank.

## Confidence
High on the sweep (table verified line by line: sorted, tallies
match, factor products and Korselt check on 11,000 + a fresh random
2,000; the strong-Lucas run reproduced exactly by an independent
verifier with its own implementation). High on the 0 (two
independent implementations agree on all 151,446). Medium on the
FL-arm reading — the 10^21 claim's full text was never obtained, so
the consistency statement is scoped to this slice.

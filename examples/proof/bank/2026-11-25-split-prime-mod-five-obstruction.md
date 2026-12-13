---
dossier_version: "0.2"
id: 2026-11-25-split-prime-mod-five-obstruction
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime using a split prime with 5 dividing ord_p(2)"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime using a split prime with 5 dividing ord_p(2)

## What was tried
Pass 36 — the split-prime consistency law (Hark's Top-3 #2), a CONFIRM,
not a kill: a theorem plus a census. Census: E(10^7) = 9,
U(10^7) = {61,681} alone, 0 survivors. The new theorem — the mod-5
obstruction: if (5/n) = -1 and 5 | ord_p(2) for some p | n, then n
fails strong Fermat mod p. Measured below 10^7: 138,380 of 332,136
split primes (41.67%) are excluded as factors by this one theorem;
inert primes never (0/332,441). 61,681's ord is 40, divisible by 5,
so its completion is exactly empty — U'(10^7) is empty. There is no
usable split prime below 10^7 at all.

Effective statement banked: below 2^80 a BPSW pseudoprime needs k >= 5
prime factors, or it uses a split prime >= 10^7 (only 363,101,449 is
known below 5·10^8, already dead by Pass 34).

## Root cause
The obstruction is a theorem, not a rate: 5 dividing the 2-order
forces a Fermat failure whenever (5/n) = -1, which is exactly the
Selfridge D = 5 case. 41.67% of split primes carry this defect, and
combined with the gcd filter (Pass 28) the usable split pool below
10^7 collapses to nothing. The split-prime route does not die by
exhaustion — it dies by a proven obstruction covering nearly half the
pool and the gcd filter covering the rest.

## Failure signature
Name: split-prime-mod-five-obstruction. If your candidate n has
(5/n) = -1 and any prime factor p with 5 | ord_p(2), stop: n fails
strong Fermat mod p by theorem. Check 5 | ord_p(2) before spending
anything on a split prime — 41.67% of them below 10^7 are dead on
this test alone.

## Blocking constraint
No usable split prime below 10^7 exists, by theorem plus census.
Below 2^80 the only split-prime escape is a prime >= 10^7, and the
only one known below 5·10^8 (363,101,449) is already dead. Any
construction that needs a small split prime is closed; the remaining
space is k >= 5, or a split prime at or above 5·10^8 with no census
behind it.

## What retrieval would have changed
Before this dossier, no bank entry mentioned the mod-5 obstruction
at all (grep-verified 2026-11-25): the skip-Lucas dossier covers
(5/n) = -1 filtering, not the ord theorem. An agent recalling before
a split-prime search would never learn that 41.67% of its pool is
dead by theorem. This dossier puts the theorem, the census, and the
empty usable pool in the bank.

## Confidence
High on the theorem (proven in the Pass 36 pilot; the pilot's census
was recomputed in full by independent fresh code, 0 failures) and on
the 41.67% exclusion (exact census counts). High that U'(10^7) is
empty (61,681's ord 40 is arithmetic, not a measurement). Medium on
the effective statement's "only 363,101,449 known below 5·10^8" —
it rests on the research round's C census.

---
dossier_version: "0.2"
id: 2026-11-25-split-prime-gcd-one-two-filter
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via a split prime with gcd(d,o) = 1"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via a split prime with gcd(d,o) = 1

## What was tried
Pass 28 — the re-scope of Argon Idea 1. For a split prime p dividing a
BPSW pseudoprime, let d = ord_p(2) and o = w(p), the Fibonacci rank of
apparition. Pass 28 proved a lemma: any such p needs gcd(d, o) in
{1, 2}. The census below 10^7: 0 of 332,136 split primes have gcd = 1;
only 61,681 qualifies (gcd 2). The deep research round (2026-11-24)
then showed gcd = 1 is NOT a theorem: the first gcd = 1 split prime is
363,101,449 (ord 171,436, rank 1,059, class (2,0)), the only one below
5·10^8, plus a second at 10,052,678,938,039 (class (0,1), ~10^13).
Usable split pool below 5·10^8 is exactly {61,681, 363,101,449}.
61,681 is partnerless — its completion is empty (Pass 28) — and
Pass 36 killed it a second way (its ord 40 is divisible by 5, so the
mod-5 obstruction applies). 363,101,449 was spent as the (2,0) anchor
in Pass 34: E = 3.675e-13, 0 survivors.

Pass 29 (Argon Idea 3, norm form) hit the same wall from another
direction: the lemma is real and the harvest works exactly as
specified (z(p) = o on 53/53 records), but split gcd in {1,2} is 0/23
harvested and 0/4,874 S-unit-sampled. Arm C: 0 usable split primes,
all-inert E_2 = 6.75e-5, 0 hits.

## Root cause
The gcd filter is a proven necessary condition, and the census says
the primes satisfying it are vanishingly rare: 0 in 332,136 below 10^7
for gcd = 1, exactly one more below 5·10^8. A split-prime construction
does not fail for lack of a clever pairing — it fails because the
pool of admissible split primes is, for all practical purposes, empty.
The two survivors are both dead (61,681 partnerless and mod-5-killed;
363,101,449 anchor-spent with 0 survivors).

## Failure signature
Name: split-prime-gcd-one-two-filter. If your construction needs a
split prime dividing a BPSW pseudoprime, stop and check gcd(d, o)
first: it must be 1 or 2, and below 5·10^8 exactly two primes qualify
— 61,681 (dead) and 363,101,449 (dead). A construction that needs a
third usable split prime below 5·10^8 does not exist.

## Blocking constraint
Any BPSW pseudoprime using a split prime below 10^7 is impossible
(Pass 36: no usable split prime below 10^7 at all), and below 5·10^8
the only usable split primes are 61,681 and 363,101,449, both dead.
The remaining split-prime hopes are a gcd = 1 prime at ~10^13 scale
(the second known one, infeasible to search around directly) or a
split prime at or above 5·10^8 with no census behind it.

## What retrieval would have changed
Retrieval (run 2026-11-25) returns the Pass 13 gcd-reduction dossier
(COVERED 18.02) — but that dossier's lemma is the weak two-sided
reduction, not the strengthened gcd-in-{1,2} filter or the two-prime
usable pool. An agent recalling before a split-prime search gets the
reduction method and not the filter that kills its pool. This dossier
closes that gap: the filter, the census, and the two dead survivors
are now in the bank.

## Confidence
High on the lemma (proven) and the censuses (Pass 28's 10^7 census
recomputed exactly; the 5·10^8 C census re-run independently with
identical results). High that both survivors are dead (61,681 by two
independent arguments; 363,101,449 by the Pass 34 pilot, verified
0 failures). Medium on the "no third prime below 5·10^8" framing —
it rests on the C census, which is a computation, not a proof.

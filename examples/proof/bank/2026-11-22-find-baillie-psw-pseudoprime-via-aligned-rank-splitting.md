---
dossier_version: "0.2"
id: 2026-11-22-find-baillie-psw-pseudoprime-via-aligned-rank-splitting
created: 2026-11-22
agent: hsin
task: "Find Baillie-PSW pseudoprime via aligned-rank splitting bridge (weak-Lucas warm-up)"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via aligned-rank splitting bridge

## What was tried
Pass 15. The bank check came first: the weak-Lucas warm-up itself was
already piloted the same day (PASS15-PILOT.md) and found DEAD at pq
level in both directions — Arm A: 8 distinct strong-Fermat n, 0 pass
weak Lucas (Pass 2's 81-bit ticket also fails weak Lucas, 0/9); Arm
B: 27 weak-Lucas n, 0 pass strong Fermat. So Pass 15 did NOT re-run
the warm-up. Per the sharpened brief (solve, not file dossiers), it
analysed WHY the weak examples pass weak but fail strong — the
splitting pattern — and used it as the bridge to the strong version.

The splitting pattern: U_{n+1} = U_e * V_e * V_{2e} * ... * V_{2^{t-1}e}
(n+1 = e*2^t, e odd). Weak Lucas needs the PRODUCT to be 0 mod n: each
prime s|n must be killed by AT LEAST ONE factor. Strong Lucas needs
ONE factor to be 0 mod EVERY prime: all primes must agree on the SAME
factor. For a prime s, let w(s) be the rank of apparition,
a = v2(w(s)) the 2-adic valuation, o = w(s)/2^a the odd part. Then:
U_e kills s iff a == 0 and o|e; V_{e*2^r} kills s iff o|e and
a == r+1. So the killer-factor index IS a (when o|e): strong Lucas
iff all primes share the same a (and o|e); weak-only iff primes have
different a (splitting). Verified exactly on the pilot's tickets: the
4 strong-Lucas tickets have identical (a, o) for both primes (5777:
a=0,o=27; 10877: a=0,o=37; 75077: a=0,o=97; 100127: a=5,o=7 — the
last killed by factor 5, V_{16e}); the weak-only tickets differ in a
(323: a=1 vs 0; 377: a=1 vs 0; 18407: a=1 vs 0; 3827: a=0 vs 2;
23407: a=0 vs 3) — four of the five share o; the exception is 18407
(o=39 vs 13, both dividing e, so weak Lucas still holds and the
splitting conclusion stands). The lucas_first construction aligns o
but NOT a — that is the gap.

Aligned-rank construction: primes with the SAME rank w have the same
(a, o). Take p, q with w(p) == w(q) and (5/p) != (5/q) (so (5/pq) =
-1, both the D=5 selection and what makes o|e work). P_max=10,000,000
(41.8 s): 632,301 distinct ranks, 30,196 multi-prime ranks, 12,275
aligned pairs. Splitting check 12275/12275 (identical (a,o) and same
killer factor). Weak-Lucas 12275/12275, strong-Lucas 12275/12275, 0
fails. Weak-Fermat 0, strong-Fermat 0, BPSW 0.

Doubly-aligned construction: same w AND same ord (ord_p(2) ==
ord_q(2) == k implies weak Fermat automatic, since p = 1 mod k and
q = 1 mod k). P_max=1,000,000 (8.0 s): 78,441 distinct (ord, w),
55 multi-prime groups, 0 doubly-aligned pairs. All 55 groups have
sign pattern (1,) only — every prime (5/p) = +1. Structural reason:
if gcd(ord_p(2), w(p)) > 2 then (5/p) = +1 is FORCED (ord|p-1 gives
p = 1 mod gcd; w|p-(5/p) gives p = (5/p) mod gcd; if (5/p) = -1
then gcd|2). So the (ord,w) sharing that would align Fermat forces
the sign that kills the D=5 selection.

Relaxed alignment: strong Lucas needs only same a + o|e, NOT same w.
The o-conditions reduce, for a (+1,-1) pair, to o(p)|q+1 and
o(q)|p-1 (since o(p)|p-1 and o(q)|q+1). P_max=200,000 (4.2 s):
17,982 primes, 668 relaxed-aligned pairs. Weak-Lucas 668/668,
strong-Lucas 668/668, 0 fails. Weak-Fermat 0/668, strong-Fermat 0,
BPSW 0. Single-condition rates: ord_p|n-1 alone 0/668, ord_q|n-1
alone 1/668. ord_p*ord_q: min 1,332, median 262,761,072, max
27,316,999,120; only 4 pairs have product <= 10,000.

Fermat-first mirror: extended Arm A (p<1000, q<100000, 2.3 s):
59 strong-Fermat tickets, 0 aligned (w(p)==w(q)), 0/59 pass strong
Lucas. Fermat tickets have disparate prime sizes (small p, large q),
hence disparate ranks, so they essentially never align.

Scripts: pass15.py (aligned-rank), pass15_double.py
(doubly-aligned), pass15_relaxed.py (relaxed alignment + mirror).
All numbers re-run and reproduced exactly before filing.

## Root cause
Fermat is the sole bottleneck, at the WEAK level. The Lucas side is
fully solved by alignment: same-a + o|e gives strong Lucas 12275/12275
(exact-rank) and 668/668 (relaxed), 0 failures. But the Fermat
alignment (ord_p(2)|q-1 and ord_q(2)|p-1) is a separate, independent
condition with rate ~1/(ord_p*ord_q), and ord products grow with
prime size (median 2.6e8 at P_max=200,000). Scaling the aligned
population cannot help — the expected Fermat count stays ~0, and
scaling makes it worse (ord grows with p). The two natural ways to
also satisfy Fermat are both blocked: doubly-aligned (same ord) is
structurally impossible (sign forcing), and Fermat tickets never
align (disparate sizes). The premise that solving Lucas by alignment
would leave a Fermat side within reach was the wrong lever — the two
sides are independent axes and solving one does not move the other.

## Failure signature
Name: lucas-solved-fermat-empty. If a construction makes strong
Lucas automatic (12275/12275, 668/668) but weak Fermat is 0 across
every population and even single-condition rates are 0/668 and 1/668,
the Fermat alignment is a separate condition the Lucas construction
does not touch. Distinguish "Lucas hard" (align a) from "Fermat
hard" (align ord) — they are independent axes. A construction that
aligns one side must be checked against the other side's rate
(1/(ord_p*ord_q)) before scaling; if the ord products are huge,
scaling the population is futile.

## Blocking constraint
The Fermat alignment ord_p(2)|q-1 and ord_q(2)|p-1, with rate
~1/(ord_p*ord_q). ord products are huge for the aligned populations
(median 2.6e8), so the expected weak-Fermat count is ~0 at any
reachable bound, and scaling makes it worse. The next idea must
construct the Fermat alignment BY DESIGN, not hope for it by chance
in a Lucas-aligned population: a Fermat-aligned-first search — pick
p with small ord_p, find q = 1 mod ord_p with ord_q|p-1 (via
Mersenne-factor enumeration over divisors of p-1), then filter for
the Lucas alignment (same a + o-conditions). The feasibility question
is the Lucas-alignment rate among Fermat-aligned pairs.

## What retrieval would have changed
Retrieval surfaced the Pass 14 dossier correctly for the shrink-L
query (COVERED 23.33, margin 16.33). But for the warm-up query
("weak Lucas warm-up strong Fermat hybrid"), the most relevant
dossier (lucas-first, the weak-Lucas construction) ranked #2 at
6.75 behind the factoring-2-e-1 dossier (THIN 9.86) — a retrieval
miss; the lucas-first calibration gap persists (it also misses on
the "Lucas test first" probe, now topped by the skip-lucas dossier).
The pilot's findings were read directly (PASS15-PILOT.md), so the
pass did not repeat the dead warm-up.

Update 2026-11-22: the lucas-first gap is fixed — a 4-line signature edit
(renamed to `lucas-first-rank-construction-also-one-sided`, naming "Lucas-first
tickets (rank of apparition)") moved the "Lucas test first" probe from 7th at
5.67 to top at 13.82, margin 2.43, on the 17-dossier bank. The warm-up query
above was measured pre-fix; the gap it describes no longer holds.

## Confidence
High on the splitting pattern (verified exactly on pilot tickets +
0 strong-Lucas failures across 12,275 + 668 pairs). High on the
Fermat bottleneck (0 weak-Fermat across 12,275 + 668 + 59,
single-condition rates 0/668 and 1/668, ord-product distribution
measured). High on the doubly-aligned impossibility (the
gcd(ord,w)>2 -> (5/p)=+1 argument is a proof, and all 55 groups
confirm it). The next attack (Fermat-aligned-first) is untested —
its feasibility is the open question.

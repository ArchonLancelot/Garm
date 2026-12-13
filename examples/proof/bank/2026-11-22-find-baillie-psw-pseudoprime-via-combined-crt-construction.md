---
dossier_version: "0.2"
id: 2026-11-22-find-baillie-psw-pseudoprime-via-combined-crt-construction
created: 2026-11-22
agent: hsin
task: "Find Baillie-PSW pseudoprime via combined CRT construction"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via combined CRT construction

## What was tried
Pass 17. Inverts Pass 16's blocking constraint: the Fermat
construction leaves the Lucas o-congruences to chance (~1/o rare) ->
combine the Fermat p-side and Lucas p-side congruences via CRT into
ONE residue class mod L, so both p-side conditions hold BY DESIGN,
then filter by the q-side. The bank check came first (recall:
"combined CRT construction q congruent 1 mod ord_p and q congruent
minus Legendre mod o(p)" -> THIN 15.79, top is the three-prime
dossier, margin 1.91; no dossier has tried it — the Pass 16 dossier
names this direction as the next attack).

The construction. For n = pq with (5/n) = -1 (D = 5):
  Fermat p-side: ord_p(2)|pq-1  <=>  ord_p(2)|q-1
  Lucas p-side:  o(p)|pq+1  <=>  q == -(5/p) mod o(p)
                 (o(p)|p-(5/p), so p == (5/p) mod o(p))
  CRT: q == r_p mod L = lcm(ord_p(2), o(p)). Incompatible iff
       (5/p)=+1 and gcd(ord_p, o(p)) > 2 (then 1 == -1 mod g fails).
  Fermat q-side: ord_q(2)|p-1  <=>  2^(p-1) == 1 mod q
  Lucas q-side:  p == -(5/q) mod o(q)  (o(q)|pq+1), and a(q)==a(p).
Strong Lucas follows from same-a + o|e both (Pass 15); strong Fermat
is checked with the tester. A pair can pass weak and fail strong, so
both are checked.

Two stages. Stage A (measurement): by_ord enumeration + CRT filter
at Pass 16's scales. Stage B (targeted): for the best p's (smallest
L / most expected survivors), enumerate primes q in the CRT class up
to Q_max=1e8 via an odd-only sieve (verified against primes_upto
exactly at 1e2, 1e3, 1e5, 1e6) and test 2^(p-1)==1 mod q (one
powmod) — no ord/w table up to 1e8 needed; only powmod survivors get
w(q), a(q), o(q) computed. This reaches q's Pass 16's uniform scan
never saw (q < p, and q > 1e7).

Validation. Crosscheck vs brute-force pair checks: 0 mismatches at
bound 200 (vacuous, 0 pairs) and 500 (vacuous), and non-vacuous 0
mismatches at bound 5000 (2 pairs) and 20000 (3 pairs).
validate_basics OK (crt2; p=73 class q==1 mod 333; p=11 and p=31
incompatible, gcd>2; p=17 class q==1 mod 72; reduction). The
construction is exactly correct.

Exact numbers. Stage A main (P_max=1e5, Q_max=1e6, 8.3 s): 9,590
primes p, 4,774 CRT-incompatible (~50%), 2,341 Fermat candidates,
8 CRT pairs. L: min=2, median=143,738,791, max=4,987,707,564.
Expected CRT survivors: naive sum N_p/L = 0.31 (WRONG — it ignores
that Fermat candidates already satisfy q==1 mod ord_p); correct sum
N_p*gcd(ord_p,o_p)/o_p = 11.84, actual 8. Weak-Fermat 8/8 (verified),
o(p)|e 8/8 (verified), o(q)|e 0/8, same-a 0/8, Lucas-aligned 0/8,
weak-Lucas 0, strong-Lucas 0, strong-Fermat 5/8, BPSW 0. CRT pairs:
(47,178481), (127,5419), (223,321679), (1087,43441), (1087,3259),
(1103,2089), (2207,227219), (3167,189961).
Stage A scaled (P_max=1e6, Q_max=1e7, 84.9 s): 78,496 primes p,
39,203 CRT-incompatible (~50%), 16,728 Fermat candidates, 12 CRT
pairs. L: min=2, median=14,271,109,713, max=499,773,025,764.
Expected: naive 0.44, correct 16.98, actual 12. Weak-Fermat 12/12,
o(p)|e 12/12, o(q)|e 0/12, same-a 0/12, Lucas-aligned 0/12,
strong-Fermat 5/12, BPSW 0. The 12 are the same 8 plus (1103,
3033169), (4513,3853249), (524287,1465129), (524287,778051).
Stage B targeted (top 20 p's by expected survivors, Q_max=1e8,
89.2 s): 2,110,263 class primes tested, 18 powmod passes, 8
strong-Fermat (44%, matching Pass 16's ~45%), 0 q-side Lucas, 0
same-a, 0 strong-Lucas, 0 BPSW. Top target p's all have tiny o
(o=1 or 3): p=1087 (L=543), p=524287 (L=19), p=1103 (L=87), p=47
(L=23), p=127 (L=7). The 18 include 7 CRT pairs Stage A never saw
(6 with q<p, 1 with q>1e7): (524287,571), (524287,28729),
(524287,63841), (524287,83791), (524287,87211), (524287,199729),
(524287,30583351). Total distinct CRT pairs across both stages: 19;
all 19 fail the q-side (0 Lucas-aligned).

Note on asymmetry: the CRT construction fixes one prime as p. Stage A
uses the smaller prime as p (q>p), so it misses pairs that satisfy
the CRT class only with the larger prime fixed — the targeted search
found 6 such pairs (q<p). A Lucas-aligned pair would satisfy the CRT
class under EITHER orientation (o|e holds for both primes), so Stage A
is complete for Lucas-aligned pairs at its bounds; the 7 extra pairs
are p-side-only and change nothing about the 0.

Scripts: pass17.py (CRT construction + tester + targeted search).
All numbers re-run and reproduced exactly before filing (Stage A
main/scaled re-run with the corrected expected; targeted re-run after
fixing the strong-Fermat reporting to cover all powmod survivors).

## Root cause
The CRT construction solves the p-side by design — both the Fermat
and the Lucas p-side conditions hold automatically for CRT pairs
(weak-Fermat 8/8 and 12/12, o(p)|e 8/8 and 12/12, 0 construction
failures) — but it does not control the q-side. The q-side
conditions (o(q)|e and a(q)==a(p)) are congruences on q that are
independent of the CRT class mod L. o(q) is typically large (~q), so
o(q)|e is ~1/o(q) rare; and same-a requires a(q)==a(p), which is
rare for the best p's (they have large a — e.g. a=19 for p=524287,
a=13, a=7 — because small o forces large a for large primes, the
same o=1 trap as Pass 16). The construction moved the bottleneck
from the p-side to the q-side but did not eliminate it: the two sides
are independent axes, now at the level of p-side vs q-side within
the CRT construction itself. The L distribution (median 1.4e8 at
p<=1e5, 1.4e10 at p<=1e6, growing ~p^2) shows the CRT class is
extremely thin, but the survival rate matches the uniform
expectation (correct expected 11.84 vs actual 8; 16.98 vs 12), so
the CRT class behaves exactly as designed — the class is not
broken, it is just thin, and the q-side is 0/19 on top of it. Half
the primes are CRT-incompatible outright ((5/p)=+1 and
gcd(ord_p,o_p)>2), which halves the search before it starts.

## Failure signature
Name: crt-p-side-solved-q-side-empty. If a construction makes the
p-side of both tests automatic (weak Fermat and o(p)|e both 100%,
0 construction failures) but the q-side is 0 across all pairs found
(o(q)|e 0/8, 0/12, 0/18 targeted; same-a 0/8, 0/12, 0/18), the
q-side o-congruences are being left to chance at ~1/o(q) rate.
Distinguish "p-side CRT" (solved by design) from "q-side"
(uncontrolled, binding). A construction that controls one side must
be checked against the other side's component rates before scaling;
if the q-side is ~1/o(q) rare and uncontrolled, scaling the p-side
is futile. Also distinguish the naive expected rate (sum N_p/L,
which ignores that Fermat candidates already satisfy q==1 mod
ord_p) from the correct one (sum N_p*gcd(ord_p,o_p)/o_p) — the naive
one understates the rate by ~ord_p and makes the construction look
luckier than it is.

## Blocking constraint
The q-side Lucas conditions o(q)|e and a(q)==a(p), with rate ~0
across 19 CRT pairs (Stage A + targeted). The next idea must
control the q-side by design too: the mutual/small-o CRT — search
over primes with small o (divisors of small Fibonacci numbers F_m),
where both CRT classes are dense, and require the mutual CRT
conditions (q in p's class AND p in q's class). Caution: small-o
primes are sparse (divisors of F_m for small m), and the q-side may
still be rate-limited; small o does not force small primes (a large
prime can divide a small F_m), but the set is finite per m.
Alternative: three-prime combined CRT (fix p,q, find r via CRT) —
Pass 14's L-binding mechanism likely applies there too.

## What retrieval would have changed
Retrieval worked for the approach: the bank check ("combined CRT
construction q congruent 1 mod ord_p and q congruent minus Legendre
mod o(p)") returned THIN 15.79 with the three-prime dossier top and
the Pass 16 dossier 3rd (10.98) — no dossier had tried the combined
CRT construction, so the pass did not repeat a dead end. The
Lucas-first gap persists: "Lucas test first" -> THIN 10.84, top is
skip-lucas, margin 0.04 over the Pass 16 dossier (10.80) — a near-tie,
and the lucas-first dossier is still buried at 4th. The approach query
now tops the Pass 17 dossier (see confidence note); the Lucas-first gap
is the one retrieval miss that still stands.

## Confidence
High on the construction (crosscheck 0 mismatches at non-vacuous
bounds 5000 and 20000; weak-Fermat and o(p)|e 8/8 and 12/12
verified; sieve verified against primes_upto exactly at 1e2, 1e3,
1e5, 1e6; targeted search reproduced exactly on re-run). High on
the 0 q-side rate (0/8, 0/12, 0/18 targeted; strong-Fermat 8/18
consistent with Pass 16's 45%). High on the mechanism (L median
1.4e8/1.4e10; correct expected 11.84/16.98 vs actual 8/12;
~50% of primes CRT-incompatible). The mutual/small-o CRT is
untested — its feasibility is the open question.

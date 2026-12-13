---
dossier_version: "0.2"
id: 2026-11-22-find-baillie-psw-pseudoprime-via-mutual-small-o-crt
created: 2026-11-22
agent: hsin
task: "Find Baillie-PSW pseudoprime via mutual/small-o CRT construction"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via mutual/small-o CRT

## What was tried
Pass 18. Inverts Pass 17's blocking constraint: the combined CRT
construction solves the p-side by design but leaves the q-side to
chance (0/19 Lucas-aligned) -> require the MUTUAL CRT conditions —
q in p's CRT class AND p in q's CRT class — so all four conditions
(both Fermat sides + both Lucas o-sides) hold BY DESIGN. The
remaining filters are same-a (a(p)==a(q)) and the strong tests.
Search over primes with SMALL o (odd part of the rank), where both
CRT classes are dense. The bank check came first (recall: "mutual
small-o CRT both primes CRT class divisors of Fibonacci numbers" ->
COVERED 23.80, top is the three-prime dossier, Pass 17 dossier 2nd
at 16.16; no dossier has tried the mutual/small-o CRT — Pass 17
names it as the next attack but never ran it).

The construction. For n = pq with (5/n) = -1 (D = 5):
  p's class for q: q == 1 mod ord_p AND q == -(5/p) mod o(p)
  q's class for p: p == 1 mod ord_q AND p == -(5/q) mod o(q)
  Mutual: both hold. Then weak Fermat + both o|e hold by design.
  Strong Lucas follows from same-a + o|e both (Pass 15); strong
  Fermat is checked with the tester. The mutual check needs no ord:
  ord_p|q-1 <=> pow(2,q-1,p)==1, so it works for Fibonacci primes
  of any size (where factoring p-1 for ord is infeasible). The
  CRT-class version (needs ord) is used for Stage A and crosschecked
  against the powmod version.
Small-o primes: p|F_m => w(p)|m => o(p)|m and a(p)<=v2(m).
  Stage A: prime_data up to Q_max, filter o<=O_max, mutual pairs via
    by_ord + CRT classes.
  Stage B: factor F_m for m<=M_max (subprocess timeout per m, so a
    hard F_m cannot hang the run), collect prime divisors (any size),
    compute (w,a,o,leg) via the divisor method (w(p) = smallest d|m
    with F_d == 0 mod p), mutual pairs via powmod checks.

Validation. Crosscheck vs brute-force pair checks: 0 mismatches at
bounds 200, 500, 2000, 5000, 20000 — all vacuous (0 mutual pairs
below 20000). validate_basics OK (mutual check, crt2, rank;
rank_of_apparition(47)==16, not 48 — a wrong assertion in the
first draft, caught before running). The construction is validated
instead by two independent implementations agreeing exactly: the
CRT-class enumeration and the powmod direct check agree at every
O_max in Stage A, and an independent O(N^2) diagnostic (direct
condition counts, no CRT classes, no by_ord) reproduces the 0 and
gives the component rates. The 0 is a rate problem, not a bug.

Exact numbers. Stage A (Q_max=1e6): pools o<=1: 11, o<=3: 19,
o<=5: 28, o<=15: 76, o<=30: 140, o<=100: 383, o<=200: 692
primes. Mutual pairs: 0 at every O_max (1, 3, 5, 15, 30, 100).
CRT==powmod at every level. Stage A scaled (Q_max=1e7, 83.2 s):
pools o<=30: 165, o<=100: 490, o<=200: 921. Mutual pairs: 0 at
every O_max (1, 3, 5, 15, 30, 100, 200). Stage B fib (m<=100):
100 m factored, 0 skipped, 143 distinct primes; w validated vs
rank_of_apparition for 99 primes (p<=1e5). Fib-only mutual: 0.
Cross (fib x Stage A o<=30): 0. Stage B fib (m<=200, 90.2 s):
198 m factored, 2 skipped (m=158, m=178 — Pollard rho timed out
at 30 s on a hard F_m remainder; those primes are missed, a lower
bound like Pass 14's pilot), 338 distinct primes; w validated
for 167 primes. Fib-only mutual: 0. Cross: 0. Total: 0 mutual
pairs at every scale tested.

Diagnostic (independent O(N^2) condition counts, Q_max=1e6):
  o<=30: Fermat BOTH 10, Lucas o BOTH 652, p-side CRT 159,
    q-side CRT 159, mutual 0, expected if independent 0.67.
  o<=100: Fermat BOTH 40, Lucas o BOTH 1734, p-side CRT 515,
    q-side CRT 515, mutual 0, expected if independent 0.95.
  o<=200: Fermat BOTH 66, Lucas o BOTH 2878, p-side CRT 971,
    q-side CRT 971, mutual 0, expected if independent 0.79.
Diagnostic (Q_max=1e7):
  o<=100: Fermat BOTH 40, Lucas o BOTH 2854, mutual 0,
    expected if independent 0.96.
  o<=200: Fermat BOTH 66, Lucas o BOTH 5010, mutual 0,
    expected if independent 0.79.
The expected mutual count under independence is ~1 at every scale,
so 0 is consistent with chance (Poisson ~1, P(0) ~ 0.4) — not
evidence of a bug, and the diagnostic (independent code) agrees.

Mechanism. The Fermat BOTH count SATURATES at small primes: it is
40 for o<=100 and 66 for o<=200, IDENTICAL at Q_max=1e6 and 1e7.
Scaling the pool to larger primes adds members (o<=100 pool
383 -> 490, o<=200 pool 692 -> 921) but ZERO new Fermat-aligned
pairs, because ord grows with p — a large prime's ord is too large
to divide the other prime minus 1. The Lucas BOTH count grows with
the pool (1734 -> 2854, 2878 -> 5010), but the mutual count is the
product of the two rates, and the Fermat side does not grow, so the
expected mutual count stays ~1 at every scale. Small o improves
the Lucas side (Lucas BOTH 2.4% in the o<=100 pool, vs ~0.0002%
in the general population) but does NOT improve the Fermat side,
which is the binding constraint. The mutual rate is the product of
two small rates, and requiring both multiplies them.

## Root cause
The mutual/small-o CRT fixes the Lucas side by design (both
o-conditions hold for mutual pairs) but the Fermat side is still
left to the ord distribution, which small o does not control.
The Fermat-aligned pairs in the small-o pool are saturated at
small primes (40/66, identical at 1e6 and 1e7), so scaling the
pool adds members but no new Fermat pairs, and the expected mutual
count stays ~1. The two sides are independent axes (Passes 15-17);
the mutual CRT makes the Lucas side deterministic but the Fermat
side remains a ~1/(ord_p*ord_q) chance, and ord grows with p.
A construction that controls one side must also control the other;
small o controls o, not ord.

## Failure signature
Name: mutual-rate-product. If a construction requires two
independent conditions (Fermat BOTH and Lucas BOTH) and each is
rare, the yield is their product — and improving only one side
(small o improves Lucas) leaves the product bound by the other
(Fermat, ~1/(ord_p*ord_q), unimproved by small o). Distinguish
"the pool grew" (more primes with small o) from "the rate grew"
(the Fermat BOTH count is flat at 40/66 across a 10x bound
increase). If the binding condition's count is identical at two
bounds a decade apart, scaling is futile — the binding pairs are
saturated at small primes. Also distinguish a vacuous crosscheck
(0 pairs, 0 mismatches) from a validated construction: when the
target is absent at small bounds, validate by two independent
implementations agreeing (CRT vs powmod) plus an independent
diagnostic giving the component rates and the expected count.

## Blocking constraint
The Fermat side: ord_p|q-1 and ord_q|p-1, with rate ~1/(ord_p*
ord_q), unimproved by small o and degrading with prime size (ord
grows with p). The next idea must control ord by design too: the
small-ord AND small-o CRT — primes with BOTH ord_p(2) <= D_max
AND o(p) <= O_max (divisors of both 2^d-1 and F_m), where both
CRT classes are dense (L = lcm(ord, o) small on both sides).
Caution: the pool of such primes is the intersection of two
small sets (Mersenne-factor primes and Fibonacci-factor primes),
so it may be very small; the feasibility question is how many
such primes exist and what the mutual rate among them is.
Alternative: three-prime combined CRT (fix p,q, find r via CRT)
— Pass 14's L-binding mechanism likely applies there too.

## What retrieval would have changed
Retrieval worked for the approach: the bank check ("mutual
small-o CRT both primes CRT class divisors of Fibonacci
numbers") returned COVERED 23.80 pre-filing with the three-prime
dossier top and the Pass 17 dossier 2nd — no dossier had tried
the mutual/small-o CRT, so the pass did not repeat a dead end.
Post-filing the same query tops the Pass 18 dossier at THIN
27.69, margin 4.82 over the three-prime dossier (22.87) — the
top hit is right, but the verdict is THIN, not COVERED, because
the margin 4.82 falls just under the 5.0 COVERED threshold. The
Lucas-first gap persists and WORSENED: "Lucas test first" ->
THIN 11.05, top is skip-lucas, margin 1.10 over the Pass 16
dossier (9.95), and the lucas-first dossier is now 6th at 5.65
(down from 4th) — each new dossier that mentions "lucas"/"test"/
"first" pushes it further down. Its signature score is 0.00: the
query words are so common across the bank that none of them is a
signature term for the lucas-first dossier, and the BM25 task
score favours skip-lucas (task 5.43 vs 3.44) because its task
literally reads "Skip Lucas test when...". The dossier's own
concept is "Lucas-first" (hyphenated compound, "rank of
apparition"), but the query "Lucas test first" is a lexical
match, not a concept match. This is the one retrieval miss that
still stands, and it is the leading Garm polish candidate the
loop has produced: the signature lane needs a way to match a
dossier's own concept words (or the ranking needs a concept
boost) when the query is the natural-language phrasing of that
dossier's approach.

## Confidence
High on the construction (CRT==powmod agreement at every O_max
in Stage A; independent O(N^2) diagnostic reproduces the 0 and
gives component rates; crosscheck 0 mismatches at 200/500/2000/
5000/20000, all vacuous; w validated vs rank_of_apparition for
99 + 167 primes; sieve/factor subprocess timeouts handled, 2 m
skipped and recorded). High on the 0 (0 mutual pairs at every
scale: Q_max 1e6 and 1e7, o<=1..200, fib m<=100 and m<=200,
cross pairs; expected ~1 under independence, so 0 is consistent
with chance). High on the mechanism (Fermat BOTH identical at
1e6 and 1e7, 40/66; pool grows 1.3x while the Fermat count is
flat). The small-ord AND small-o CRT is untested — its
feasibility (pool size) is the open question.

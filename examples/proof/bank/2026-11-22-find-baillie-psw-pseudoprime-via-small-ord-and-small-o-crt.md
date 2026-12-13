---
dossier_version: "0.2"
id: 2026-11-22-find-baillie-psw-pseudoprime-via-small-ord-and-small-o-crt
created: 2026-11-22
agent: hsin
task: "Find Baillie-PSW pseudoprime via small-ord AND small-o CRT construction"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via small-ord AND small-o CRT

## What was tried
Pass 19. Inverts Pass 18's blocking constraint: the mutual/small-o
CRT fixes the Lucas side but not the Fermat side (Fermat BOTH
saturates at 40/66 because ord grows with p) -> require primes with
BOTH ord_p(2) <= D_max AND o(p) <= O_max (o = w/2^a, the odd part of
the rank of apparition), i.e. primes dividing both 2^d-1 (small d)
and F_m (small m), where both CRT classes are dense (L = lcm(ord, o)
small on both sides). Mutual CRT conditions (q in p's class AND p in
q's class) so all four conditions hold BY DESIGN. Remaining filters:
same-a (a(p)==a(q)) and the strong tests. The bank check came first
(recall: "small ord and small o CRT both primes small order small
rank divisors of Mersenne and Fibonacci numbers" -> COVERED 23.78,
top is the Pass 18 dossier, Pass 13 dossier 2nd at 16.45; no dossier
had tried the small-ord AND small-o CRT — Pass 18 names it as the
next attack but never ran it).

The construction. For n = pq with (5/n) = -1 (D = 5):
  p's class for q: q == 1 mod ord_p AND q == -(5/p) mod o(p)
  q's class for p: p == 1 mod ord_q AND p == -(5/q) mod o(q)
  Mutual: both hold. Then weak Fermat + both o|e hold by design.
  Strong Lucas follows from same-a + o|e both (Pass 15); strong
  Fermat is checked with the tester.
The o computation needs no factorisation of p-1 or p-leg: o(p) <= O
iff w(p) = o*2^a with o odd <= O, and w(p) is the smallest working
candidate d (every d with F_d == 0 mod p is a multiple of w(p)).
Walk each odd o <= O_cap up its doubling chain (d = o, 2o, 4o, ...),
checking F_d == 0 mod p via iterative fast doubling; the smallest
working d over all chains is w(p).
Pool enumeration, two independent routes (must agree):
  Stage A (Mersenne-first, COMPLETE for the D bound): factor 2^d-1
    for d<=D_max (subprocess, 30 s timeout each), collect prime
    divisors (every prime with ord<=D_max divides some 2^d-1),
    compute ord exactly (minimal d with pow(2,d,p)==1, crosschecked
    against the first d where p appears) and o via the candidate
    method; filter o<=O_max.
  Stage B (Fib-first, partial cross-check): reuse pass18.fib_primes
    (m<=M_max, w via divisor method), filter ord<=D_max via powmods.
    Every Stage A prime with w<=M_max must appear in Stage B.

Validation. Crosscheck vs brute-force pair checks (pass16.prime_data,
ord via factoring p-1, w via rank_of_apparition): 0 mismatches at
bound 200, D<=30, O<=30 (brute-force pool 16 = construction pool 16,
0 mutual pairs both ways). validate_basics OK (fib mod, candidate o
on 3/7/11/13/19/23/31/47/101, ord, mutual check, crt2; one wrong
assertion caught before running: w(7)=8, not 16 — F_8=21 is already
0 mod 7). The candidate o method is validated against
rank_of_apparition for every pool prime <= 1e5 (26 at D<=30, 43 at
D<=60, 0 mismatches). The construction is validated by two
independent implementations agreeing exactly: the CRT-class
enumeration and the powmod direct check agree at every O_max in
Stage A, and the two pool enumerations agree exactly (Stage B
missing 0, extra 0 at both D<=30 and D<=60). The 0 is a rate/pool
problem, not a bug.

Exact numbers. Pool grid (complete for each D, O):
  D<=10: O<=1:3 O<=3:3 O<=5:4 O<=15:6 O<=30:6 O<=100:7 O<=200:7
  D<=20: O<=1:4 O<=3:5 O<=5:7 O<=15:13 O<=30:14 O<=100:15 O<=200:16
  D<=30: O<=1:5 O<=3:7 O<=5:9 O<=15:18 O<=30:20 O<=100:23 O<=200:27
  D<=40: O<=1:6 O<=3:8 O<=5:10 O<=15:20 O<=30:24 O<=100:29 O<=200:33
  D<=50: O<=1:6 O<=3:8 O<=5:10 O<=15:20 O<=30:24 O<=100:31 O<=200:37
  D<=60: O<=1:6 O<=3:8 O<=5:10 O<=15:23 O<=30:29 O<=100:38 O<=200:45
Stage A (D<=30, table: 30 d factored, 0 skipped, 33 raw primes with
ord<=30, 27 with o<=200, w validated 26, mismatches 0):
  o<=1: pool=5, opp-sign pairs=0, mutual=0
  o<=3: pool=7, opp-sign pairs=0, mutual=0
  o<=5: pool=9, compat=7, opp=14, Fermat BOTH=0, Lucas BOTH=0,
    p-side CRT=2, q-side CRT=0, mutual=0
  o<=15: pool=18, compat=11, opp=77, Fermat BOTH=1, Lucas BOTH=3,
    p-side CRT=10, q-side CRT=1, mutual=0, expected=0.04
  o<=30: pool=20, compat=12, opp=96, Fermat BOTH=2, Lucas BOTH=3,
    p-side CRT=12, q-side CRT=1, mutual=0, expected=0.06
  o<=100: pool=23, compat=13, opp=130, Fermat BOTH=3, Lucas BOTH=3,
    p-side CRT=17, q-side CRT=1, mutual=0, expected=0.07
Stage A scaled (D<=60, table: 60 d factored, 0 skipped, 88 raw
primes with ord<=60, 45 with o<=200, w validated 43, mismatches 0):
  o<=1: pool=6, opp-sign pairs=0, mutual=0
  o<=3: pool=8, opp-sign pairs=0, mutual=0
  o<=5: pool=10, compat=8, opp=16, Fermat BOTH=0, Lucas BOTH=0,
    p-side CRT=2, q-side CRT=0, mutual=0
  o<=15: pool=23, compat=14, opp=126, Fermat BOTH=1, Lucas BOTH=5,
    p-side CRT=13, q-side CRT=1, mutual=0, expected=0.04
  o<=30: pool=29, compat=17, opp=204, Fermat BOTH=5, Lucas BOTH=6,
    p-side CRT=18, q-side CRT=1, mutual=0, expected=0.15
  o<=100: pool=38, compat=22, opp=352, Fermat BOTH=8, Lucas BOTH=7,
    p-side CRT=26, q-side CRT=2, mutual=0, expected=0.16
  o<=200: pool=45, compat=26, opp=494, Fermat BOTH=10, Lucas BOTH=7,
    p-side CRT=33, q-side CRT=2, mutual=0, expected=0.14
CRT==powmod at every O_max in both runs. No construction failures.
Stage B fib (m<=200, 198 m factored, 2 skipped [158, 178] — Pollard
rho timeout on hard F_m, same two as Pass 18; 338 distinct primes):
  D<=30: fib-filtered (ord<=30) = 23; Stage A primes with w<=200 =
    23, missing 0, extra 0. Fib-filtered mutual 0, cross 0.
  D<=60: fib-filtered (ord<=60) = 36; Stage A primes with w<=200 =
    36, missing 0, extra 0. Fib-filtered mutual 0, cross 0.
Total: 0 mutual pairs at every scale tested. BPSW passes: 0.
Largest pool primes: 2147483647 (ord 31, w 2^31, a 31, o 1, leg -1),
524287 (ord 19, w 2^19, a 19, o 1, leg -1), 4513 (ord 47, o 61,
leg -1), 2731 (ord 26, o 195, leg +1), 2143 (ord 51, o 67, leg -1).

Mechanism. Three walls, in order of how early they bite:
  (1) The pool is tiny and grows slowly. D 30->60 adds only 9
    primes at O<=30 (20->29); O 30->200 adds 16 (29->45). The
    intersection of two small sets is smaller than either (88
    ord<=60 primes, only 45 with o<=200). Growing D or O further
    adds primes one at a time, and at larger D/O the CRT classes
    stop being dense (L = lcm(ord, o) grows) — the construction
    defeats itself as it scales.
  (2) The same-sign wall at small o. At o<=1 and o<=3, ALL pool
    primes have leg -1 (o<=1: [3, 7, 47, 127, 524287, 2147483647],
    6 neg 0 pos; o<=3: those plus [23, 1103], 8 neg 0 pos), so
    opp-sign pairs = 0 and no mutual pair is even possible. The
    densest o levels — the ones where the CRT classes are densest —
    have no opposite-sign pair at all. (Empirical pattern in this
    data: primes with w a power of 2 are all (5/p) = -1; not
    claimed as a theorem.)
  (3) The q-side CRT asymmetry. p-side CRT counts dwarf q-side CRT
    counts at every level (D<=60, o<=200: p-side 33 vs q-side 2;
    o<=30: 18 vs 1). For p<q, q in p's class needs ord_p | q-1
    (easy: ord_p small, q-1 large) while p in q's class needs
    ord_q | p-1 (hard: ord_q is typically comparable to or larger
    than p-1, since p is the smaller prime). The q-side is the
    binding constraint — the same saturation mechanism as Pass 18,
    now visible as an asymmetry. Even at the largest pool (494
    opp-sign pairs), expected mutual is 0.14, observed 0 —
    consistent with chance, not a bug.
The CRT-alignment family is exhausted: Passes 14-19 each fixed one
side by construction and each died on the other side or on the pool
size. Controlling ord AND o by design still leaves (a) too few
primes satisfying both, (b) no opposite-sign pair at the densest
levels, and (c) the q-side asymmetry.

## Root cause
The small-ord AND small-o CRT controls both ord and o by design,
but the pool of primes satisfying both is the intersection of two
small sets (45 primes at D<=60, O<=200), and within that pool the
mutual rate is the product of a small Fermat BOTH rate (10/494)
and a small Lucas BOTH rate (7/494), with the q-side CRT count
(2) far below the p-side (33). The construction's premise — that
both CRT classes being dense would make mutual pairs common — fails
because density of the classes is not the binding constraint: the
pool size, the sign wall, and the q-side asymmetry are. Scaling D
or O grows the pool roughly logarithmically while L grows, so there
is no scale at which this construction yields a mutual pair at a
useful rate.

## Failure signature
Name: intersection-pool-exhaustion. If a construction requires
primes satisfying two independent smallness conditions (ord<=D and
o<=O), the pool is the intersection of two small sets and is smaller
than either — measure the full D x O grid before committing to the
pair search. Distinguish "the classes are dense" (L small) from
"mutual pairs are common" (the pool must also be large, mixed-sign,
and q-side compatible). If the densest levels have zero opposite-sign
pairs, the construction is dead at its best point, not at its bound.
If p-side CRT >> q-side CRT at every level, the q-side (ord_q | p-1
with p the smaller prime) is the binding constraint, and no
symmetric-sounding "mutual" requirement fixes it — the asymmetry
comes from p<q itself.

## Blocking constraint
The CRT-alignment family has no live member left: every variant
(gcd reduction, three-prime smooth-pq-1, aligned-rank splitting,
Fermat-aligned-first, combined CRT, mutual/small-o, small-ord AND
small-o) has been tried and each died on a measured mechanism
(gcd generically tiny; CRT class L binds; the two sides are
independent axes; the q-side is left to chance; small o does not
fix the Fermat side; the intersection pool is too small, same-sign
at its densest levels, and q-side asymmetric). The two remaining
CRT variants are predicted dead by mechanisms already measured:
three-prime combined CRT (fix p,q, find r via CRT) — Pass 14's
L-binding (|pool|/L ~1e-7) applies; D!=5 CRT constructions — the
pool-size and q-side-asymmetry mechanisms are D-independent, and
the Pass 14 pilot showed the D!=5 two-sided space is dead for
every D. A genuinely new construction family is needed — one that
does not route through CRT classes on (ord, o), e.g. a search that
starts from the Lucas side via Wieferich-type primes, a
multi-prime construction where the conditions distribute across
more than two primes, or a literature-based rethink of where
BPSW pseudoprimes could live.

## What retrieval would have changed
Retrieval worked for the approach: the bank check ("small ord and
small o CRT both primes small order small rank divisors of
Mersenne and Fibonacci numbers") returned COVERED 23.78 pre-filing
with the Pass 18 dossier top and the Pass 13 dossier 2nd — no
dossier had tried the small-ord AND small-o CRT, so the pass did
not repeat a dead end. Post-filing the same query tops the Pass 19
dossier at THIN 24.42, margin 2.53 over the Pass 18 dossier (21.89)
— the top hit is right, but the verdict is THIN, not COVERED, and
the margin shrank from the pre-filing 7.33 because the Pass 18
dossier is a close second. The Lucas-first gap persists and
WORSENED: "Lucas test first" -> THIN 11.24, top is skip-lucas,
margin 1.08 over the Pass 16 dossier (10.16), and the lucas-first
dossier is now 7th at 5.67 (down from 6th) — each new dossier that
mentions "lucas"/"test"/"first" pushes it further down. Its
signature score is 0.00: the query words are so common across the
bank that none of them is a signature term for the lucas-first
dossier, and the BM25 task score favours skip-lucas (task 5.54 vs
3.51) because its task literally reads "Skip Lucas test when...".
The dossier's own concept is "Lucas-first" (hyphenated compound,
"rank of apparition"), but the query "Lucas test first" is a lexical
match, not a concept match. This is the one retrieval miss that
still stands, and it is the leading Garm polish candidate the
loop has produced: the signature lane needs a way to match a
dossier's own concept words (or the ranking needs a concept
boost) when the query is the natural-language phrasing of that
dossier's approach.

## Confidence
High on the construction (crosscheck 0 mismatches at bound 200;
CRT==powmod agreement at every O_max in both runs; two pool
enumerations agree exactly, missing 0 extra 0 at both D<=30 and
D<=60; candidate o validated against rank_of_apparition for 26 +
43 primes, 0 mismatches; all Mersenne d factored, 0 skipped;
fib m skipped are the same two as Pass 18 and do not affect the
Stage A result, which is complete for its D bound). High on the 0
(0 mutual pairs at every scale: D<=30 and D<=60, O<=1..200, fib
and cross pairs; expected mutual <= 0.16 at every level, so 0 is
consistent with chance). High on the mechanism (pool grid measured
directly; same-sign wall is exact — 0 opp-sign pairs at o<=1 and
o<=3; q-side asymmetry is present at every level). The claim that
the CRT-alignment family is exhausted is a judgement from seven
passes of measured mechanisms, not a proof — the two remaining
variants are predicted dead, not run.

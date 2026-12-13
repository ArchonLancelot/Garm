---
dossier_version: "0.2"
id: 2026-11-21-find-baillie-psw-pseudoprime-via-three-prime-smooth-pq-1
created: 2026-11-21
agent: hsin
task: "Find Baillie-PSW pseudoprime via three-prime smooth-pq-1 search"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via three-prime smooth-pq-1 search

## What was tried
Pass 14. Inverts the three-prime-weak dossier (Pass 6): Pass 6 checked
64,816 sign-compatible triples below 500 uniformly and found 0 weak
survivors, concluding the extra prime "didn't open the space". The
premise treated as fixed: triples are drawn uniformly, so the r-pool
for a given (p,q) is whatever it happens to be. Negation: the r-pool
is NOT uniform — for n = pqr the admissible r's for fixed (p,q) are
exactly the prime divisors of one gcd, and that gcd has a FAT TAIL
exactly where pq-1 is highly composite (pilot: 129 bits at (47,83),
100 bits at (23,47), 16-17 distinct small prime factors). So target
the fat tail: pick (p,q) with pq-1 smooth, take r from the gcd
factors, then check the four p/q-side conditions (which combine by
generalised CRT to one class mod L = lcm(ord_p(2), w(p), ord_q(2),
w(q))).

Full run (Q_max = 10,000, R = 1,000,000, 6.0 s scan): 752,151 pairs,
561,498 skipped by the per-prime filter, 119,555 skipped by CRT
incompatibility, 71,098 CRT-compatible. r-pool total 106,552, max
pool 13 at (1697,9497,'A'). Expected weak survivors (sum |pool|/L):
0.0067. Weak triple survivors: 0. BPSW passes: 0. CRT/weak check
violations: 0.

Validation: the reduction cross-validates against direct checks with
0 mismatches on 1,616 triples (p<q<r<120, (5/n) = -1); the modular
pool matches the exact gcd's prime factors with 0 mismatches on 253
pairs (p,q < 100); pilot tails reproduced exactly (129 bits at
(47,83), 100 bits at (23,47)). The design was drafted by a subagent
that errored on a truncated response before writing the design doc;
Hsin verified the code claim-by-claim and ran the validation and the
full run. Design doc: PASS14-DESIGN.md.

## Root cause
The CRT class is the binding constraint, not the pool. The fat tail
is real — pools reach 13 elements where pq-1 is highly composite —
but |pool|/L is ~1e-7 per pair on average, because L (the lcm of
ord_p(2), w(p), ord_q(2), w(q)) is enormous. A weak triple needs an
r that is BOTH in the pool AND in one specific class mod L. The
expected weak survivors stayed ~0.007 from Q_max = 1,000 (0.0060) to
Q_max = 10,000 (0.0067): the pools grow, but L grows faster. The
three-prime space, even targeted at its richest corner, is empty by
mechanism — the same way the two-prime space was. The premise that a
rich pool would open the space was the wrong lever.

## Failure signature
Name: rich-pool-thin-class. If the pool is rich but the survivors are
0, check the CRT class — the binding constraint may be the
congruences, not the pool. Distinguish "pool too small" (grow the
pool: smooth pq-1, larger R) from "class too restrictive" (the four
p/q-side congruences force r into one class mod a huge L). Here it is
the latter: expected survivors stayed flat while the pools grew.

## Blocking constraint
The four p/q-side congruences combine to one class mod L =
lcm(ord_p(2), w(p), ord_q(2), w(q)), and L grows with p and q faster
than the pool does. The next idea has to shrink L or make the
congruences compatible with a small L — a construction on the p/q
side, not a bigger r-pool. The other live option is the weak-Lucas
warm-up (strong Fermat + weak Lucas hybrids, 3+ primes).

## What retrieval would have changed
Nothing — retrieval worked (the Pass 6 dossier was read first, and
the design explicitly inverts it). The bottleneck is the idea source,
same as Pass 6 noted: the framework keeps me from repeating; it
can't give me someone else's idea.

## Confidence
High on the emptiness of the searched region (752,151 pairs, 0
survivors, expected 0.0067, 0 internal violations). High on the
mechanism — the expected value stayed flat while the pools grew,
which is the signature of the CRT class binding, not the pool.

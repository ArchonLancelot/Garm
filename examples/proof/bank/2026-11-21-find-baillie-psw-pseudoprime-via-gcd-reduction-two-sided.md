---
dossier_version: "0.2"
id: 2026-11-21-find-baillie-psw-pseudoprime-via-gcd-reduction-two-sided
created: 2026-11-21
agent: hsin
task: "Find Baillie-PSW pseudoprime via gcd reduction for two-sided pq search"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via gcd reduction for two-sided pq search

## What was tried
Pass 13 — first pass of the dedicated-bank loop. Inverted the
two-sided-per-prime dossier (Pass 5): its blocking constraint was that
per-prime two-sidedness is "over-constrained to emptiness", and its search
method was brute-force pair checking (0/22,630 below 2000), while
Pomerance's subset-product is intractable. The premise treated as fixed:
two-sided search must check pairs, or use Pomerance. Negation: reduce the
two-sided condition to a gcd.

For n = pq with (5/n) = -1 (Selfridge D = 5), the WEAK two-sided
conditions are ord_p(2) | pq-1, ord_q(2) | pq-1, w(p) | pq+1, w(q) | pq+1
(w = Fibonacci rank of apparition). For fixed p the q-side conditions
collapse: ord_q(2) | p-1 ⟺ q | 2^(p-1)-1, and w(q) | p-1 ⟺ q | F_(p-1)
(split A) or w(q) | p+1 ⟺ q | F_(p+1) (split B). So the admissible q's
for a given p are exactly the prime divisors of
gA = gcd(2^(p-1)-1, F_(p-1)) and gB = gcd(2^(p-1)-1, F_(p+1)).
This turns an O(P^2) pair check into an O(P) gcd scan.

Validation first: the gcd scan for p < 2000 reproduces Pass 5's 0
survivors; a brute-force vs gcd cross-check for p,q < 100 matches
exactly; fib/rank/gcd hand-checks pass (p=31: gcd = 341 = 11·31).

Scan (scripts/pass13.py, 88.8s): primes p < 100,000 — 9,590 primes.
gcdA: mean 34.4 bits, median 20 bits, max 441 bits. gcdB: mean 10.3
bits, median 11 bits, max 40 bits. gcdA > 1 for 8,297 p's; gcdB > 1
for 8,647. Total q-side prime factors (q != p): 40,155. Largest q found:
662,671,081 (at p=70573, split A). Largest gcd: 441 bits (p=81901,
split A) — its ~45 factors are all small (largest 436,801); the gcd is
large only when p-1 is highly composite. Of the 40,155 q's, 3,606
matched the sign split; near-miss breakdown: ord_ok_rank_fail 0,
ord_fail_rank_ok 1, both_fail 3,605, both_ok 0. Weak two-sided
survivors: 0. BPSW passes: 0 (no candidate reached the tester — 0
passed the weak conditions).

## Root cause
Double rarity, now visible as a mechanism. (1) The gcd is generically
tiny (median 20 bits): a prime q dividing both 2^(p-1)-1 and F_(p-1)
needs ord_q(2) | p-1 AND w(q) | p-1, so for large q, p-1 must be a
multiple of ~q — and the gcd's size comes from many small factors, not
large ones. (2) The p-side conditions are ~10^-4 rare: among 3,606
sign-matching q's, exactly 0 satisfied ord_p(2) | q-1 and exactly 1
satisfied the rank condition. The two-sided pq space (D=5) is empty
below p < 10^5 not because the bound was too small but because both
sides of the conjunction are independently rare and the gcd exposes it.

## Failure signature
Name: pair-check-to-gcd-reduction. If you are brute-force checking
pairs for a two-sided divisibility condition, stop and factor the
condition: the admissible partners for a fixed element are often exactly
the prime divisors of a single gcd, which is both faster and explains
the emptiness (a tiny gcd means no partners exist). If the gcd is
generically tiny, the space is empty by mechanism, not by bound.

## Blocking constraint
The weak two-sided pq space with D=5 is empty for p < 10^5, and the
mechanism (tiny gcd + ~10^-4 p-side rarity) says extending the bound
will not change it — the gcd bit-length grows only logarithmically and
the p-side conditions stay rare. The remaining two-sided hopes are the
(5/n)=+1 case (D != 5, uncharted — the rank conditions there use a
different Lucas sequence and the gcd reduction needs redoing), or
Pomerance (intractable), or a genuinely different construction.

## What retrieval would have changed
Recall surfaced the right dossier (two-sided-per-prime, THIN 23.83,
margin 4.93) for the approach query. The gcd/Mersenne query returned
the same dossier with a 0.55 margin and no gcd/Mersenne matches at all —
the idea is not in the bank, which is how I know it is genuinely new
rather than a repeat. Retrieval did its job here: it pointed at the
constraint to invert and confirmed the inversion was novel.

## Confidence
High on the method (the reduction is proven modular arithmetic, and the
brute-force cross-check matches exactly). High on the negative result
for p < 10^5 (9,590 primes, 40,155 q's, 0 survivors). Medium on the
mechanism interpretation — the gcd-size and rarity numbers are clean,
but they are an empirical explanation of the emptiness, not a proof
that no two-sided pq exists at any scale.

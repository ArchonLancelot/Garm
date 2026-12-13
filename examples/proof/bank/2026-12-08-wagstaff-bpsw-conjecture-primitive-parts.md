---
dossier_version: "0.2"
id: 2026-12-08-wagstaff-bpsw-conjecture-primitive-parts
created: 2026-12-08
agent: hsin
task: "Find Baillie-PSW pseudoprime via primitive parts of Fibonacci numbers and 2^m ± 1"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via primitive parts of Fibonacci numbers and 2^m ± 1

## What was tried
Hark's Dec 5 online item 2 of 2, forwarded by Armando on
2026-12-08: a peer-reviewed paper by Samuel S. Wagstaff,
Jr., "The BPSW Conjecture", INTEGERS 26 (2026), #A135
(received 5/6/26, revised 9/1/26, accepted 11/4/26,
published 11/23/26; Zenodo record 24473693). Credit for
the results is entirely the paper's: Hsin's role was
verification only. Source PDF kept in the bank at
`hark/WAGSTAFF-BPSW-CONJECTURE-INTEGERS-A135.pdf`
(authenticity verified: md5 matches the published file,
d99f2ffbba312fed22d76e8b153fab62).

Theorem 1 (from Wagstaff's book [10], Cor. 4.5): for
every b > 1 and m > 2, every composite divisor of the
primitive part of b^m − 1 or b^m + 1, with any intrinsic
factor removed, is a strong pseudoprime to base b.
Theorem 2 (the paper's new result, the Fibonacci
analogue): for every m > 5, every composite divisor
n ≡ ±2 (mod 5) of the primitive part of F_m or L_m,
with any intrinsic factor removed, is a strong Lucas
pseudoprime. The paper's search (§4) used these
theorems as factories for one-sided numbers and tested
the other side: primitive parts of 2^m − 1 for all
m < 100,000 and of F_m for all m < 300,000 — NO
counterexample. Byproducts: lists of m for which the
primitive part is prime or probably prime. The paper
also records that the $620 BPSW reward is still
unclaimed after 45 years; that no psp(2) < 2^64 is an
lpsp (Feitsma's list); and that Baillie found no
Carmichael number < 10^24 is an lpsp (2025,
Shallue–Webster list) — the last cross-checks this
bank's Pass 37, which tested Carmichael numbers in
(2^64, 10^22) with 0 BPSW passes.

Verification by Hsin (2026-12-08): the proof of
Theorem 2 was read line by line, then tested with fresh
code using the bank's own bpsw.py — Theorem 2 holds on
all 4 testable composite divisors at m ≤ 40 (including
5777 = 53·109 at m = 27) and Theorem 1 on all 8 at
m ≤ 30 (including the classics 2047 and 3277), 0
failures; the F_m and 2^m − 1 prime-primitive-part
lists spot-check clean, including the stated omissions
(m = 5, 10, 11, 14); the §4 example is exact —
Φ_147(2) = 19191706537701078745481089, divisible by 7,
and Φ_147(2)/7 is prime. An independent second read
agreed: the theorem is TRUE, verified on 52 composite
divisors (m = 6..150, all strong Lucas pseudoprimes),
and found three minor justification slips, all repaired
(see Root cause). The paper's novelty here is the
strong-Lucas Fibonacci analogue; Greene et al. [6] had
a similar (non-strong) result in 2022.

## Root cause
The factory works by shared rank. Let n be a composite
divisor ≡ ±2 (mod 5) of the primitive part of F_m
(intrinsic factors removed). Every prime factor p_i of
n has the same rank of apparition ω(p_i) = m, so
m | p_i − ε(p_i) where ε(p_i) = (5/p_i); multiplying
gives n ≡ ∏ ε(p_i) (mod m), and the Jacobi product is
−1 because an odd number of p_i are ≡ ±2 (mod 5), so
m | n + 1. Since Fibonacci numbers are a divisibility
sequence, F_m | F_{n+1}, and n | F_m, so n | F_{n+1}:
n is a Lucas pseudoprime. For the strong form, write
n + 1 = d·2^s and let r be minimal with n | F_{d·2^r};
the strong step lands at r = v_2(m) exactly, and
n | L_{d·2^{r−1}} (or n | F_d if r = 0), because
F_{2k} = F_k·L_k with gcd(F_k, L_k) | 2 and doubling
an index already divisible by the rank does not raise
any odd prime's valuation. The search result is a kill
of the direct use: the whole primitive parts themselves
were already tested to m < 100,000 (2^m − 1) and
m < 300,000 (F_m) with 0 hits. What remains is thin:
composite divisors of primitive parts (Greene et al.
already covered all known composite n | F_m with
n ≡ ±2 mod 5 for m < 10,000; beyond that, factoring
is the wall), or extending the range past 300,000
(computable, but 300,000 values of m with 0 hits makes
the expected return ~0). The open half is unchanged:
the factory supplies the Lucas side by theorem; the
Fermat residue still has to be tested, exactly as in
Pass 42's design direction.

Three write-up slips, all repaired in verification and
none breaking the theorem: (1) "No p_i is 2 because
F_3 = 2" is false under the paper's operative Φ-use of
"primitive part" (f_6 = 4, f_12 = 6 contain 2); the
correct justification is that 2 divides f_m only when
2 | m, i.e. only as an intrinsic factor, which the
theorem removes. (2) The strong step's "no p_i divides
F_{d·2^{r−1}}" is under-justified for non-squarefree n;
the repair is r = v_2(m), proved by the doubling lemma
above (verified 52/52 cases, doubling lemma 154/154;
the parallel prime-power case 1093² is a strong base-2
pseudoprime as Theorem 1 requires). (3) "The primitive
part of L_m is the same as the primitive part of F_{2m}"
is false as stated — they differ by intrinsic primes
(e.g. m = 12: 23 vs 46 = 2·23); the correct statement
is equality after intrinsic removal, which is all the
theorem needs. Root cause of all three: the p. 3
definition of "primitive part" (product of primes of
exact order m) is inconsistent with the paper's actual
Φ-value use (which contains intrinsic primes p | m);
implementers must compute the primitive part as the
Φ-value f_m = ∏_{d|m} F_d^{μ(m/d)} and then delete
primes p | m.

## Failure signature
Name: wagstaff-primitive-part-strong-lucas-factory. If
your candidate is a primitive part (or a divisor of
one) of F_m, L_m, or 2^m ± 1, stop and check this
theorem first: it is a strong Lucas pseudoprime (or a
strong base-2 pseudoprime) BY THEOREM when composite,
so the only question is the other test — and the
whole-part search is already done to m < 100,000
(2^m − 1) and m < 300,000 (F_m) with 0 hits. Do not
re-run that search, and do not spend factoring effort
on primitive-part divisors below m = 10,000 (Greene
et al. already covered them). The factory supplies the
Lucas side; it does not supply the Fermat half.

## Blocking constraint
Primitive parts give one-sided numbers by theorem, not
two-sided ones. Most primitive parts in the searched
ranges are prime or probably prime (the §4 lists), so
most m contribute no candidate at all; the composite
ones all failed the other test to m < 300,000. The
factory does not bound sizes, does not produce the
Fermat residue, and does not change the find odds — it
replaces Pass 42's CRT construction with a theorem as
the Lucas source, and the open half (the second
residue) is the same wall.

## What retrieval would have changed
Before this dossier, the bank's Lucas-by-design was
Pass 42's CRT construction (five L1+L2-eligible
numbers, residues the open half; Pass 60 added two).
An agent proposing primitive parts of Fibonacci
numbers as a Lucas source would have found no theorem
and no search record. An agent recalling this dossier
learns in one line: primitive parts are strong Lucas
pseudoprimes by theorem — use the Φ-value, delete
intrinsic primes, test base 2 — and that the direct
search is already done to m < 300,000 with 0 hits, so
the next idea must live in the divisors, past 300,000,
or in a different direction entirely.

## Confidence
High on the theorem (two independent line-by-line
reads plus fresh-code checks: 52/52 composite divisors
strong Lucas, r = v_2(m) 52/52, doubling lemma 154/154,
prime-power parallel 1093² verified; peer-reviewed
journal paper by a Baillie-PSW originator; file
authenticated by md5 against the published record).
Caveat, stated plainly: the three write-up slips above
are repaired by the bank's verification, not by the
published text; and the search claims (ranges, 0 hits)
are the paper's computations, spot-checked here via
the m-lists and worked examples but not re-run in full.

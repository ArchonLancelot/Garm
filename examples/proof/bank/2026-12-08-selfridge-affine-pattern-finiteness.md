---
dossier_version: "0.2"
id: 2026-12-08-selfridge-affine-pattern-finiteness
created: 2026-12-08
agent: hsin
task: "Find Baillie-PSW pseudoprime via fixed affine prime-factor patterns (nearly proportional prime factors)"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via fixed affine prime-factor patterns (nearly proportional prime factors)

## What was tried
Hark's Dec 5 online item 1 of 2, forwarded by Armando on
2026-12-08: a short note by Yi Yu (New York University,
3 December 2026), "Selfridge's question for the
Baillie–PSW test: bounds for nearly proportional prime
factors" (source PDF kept in the bank at
`hark/YIYU-SELFRIDGE-AFFINE-PATTERNS-2026-12-03.pdf`).
Credit for the result is entirely the paper's: Hsin's role
was verification only.

The paper's Theorem 1: let n = ∏ p_i be a product of
k ≥ 2 odd primes, none equal to 5, not all equal; fix
positive integer weights a_i; put A = max a_i, s = k − 1,
P = max p_i, and H = max |a_i(p_j − 1) − a_j(p_i − 1)|
(the deviation of the p_i − 1 from proportionality to
the a_i). Then (1) if n | F_{n+1} and H = 0, P ≤ F_{2A^s};
(2) if n | F_{n+1} and H ≥ A^s + 2A,
P ≤ 1 + H + A·F_{A^s + (H+2A)^s − 1}; (3) if
2^{n−1} ≡ 1 (mod n) and H > 0,
P ≤ 1 + H + A·2^{(A+H)^s − A^s} − 2. Consequence: no
sequence passing both tests has P → ∞ with
H = o((log P)^{1/s}); if also H → ∞ the Fibonacci test
alone excludes it. In particular, for fixed integers
b_i with at least two distinct forms a_i·t + b_i, only
finitely many integers t give prime factors
p_i = a_i·t + b_i whose product passes both tests. The
congruence n ≡ ±2 (mod 5) is not used in the theorem.
The full problem remains open.

Provenance (the paper's own §7): produced in an automated
pipeline by Claude Opus 5.5, gpt-6.2-sol, and
gpt-6.2-astra; checked by Claude Sonnet, by gpt-6.2-sol at
high and xhigh effort, and by an independent Claude Opus
review including a literature search. Not formalized in
Lean; no human peer review; the author takes
responsibility for the note.

Verification by Hsin (2026-12-08): the proof (§4) was read
line by line, then tested with fresh code — the three
bounds hold on 446 applicable small cases (composites
323, 377, 3827 with n | F_{n+1}; 17 base-2
pseudoprimes; random weights), and the key identity (3)
holds in 120/120 direct finite-field checks, with the
supporting facts r_i | n+1, p_i | F_{r_i}, and
r_i | p_i − ε_i all holding. An independent second read
of the proof agreed: the theorem is TRUE, with one minor
slip — bound 2's Fibonacci index "−1" is not justified
by the steps as written (they yield F_M, and
F_M − 1 > F_{M−1} for all admissible M). The slip is
repaired by the one-line refinement |C_i| ≤ M − 1
(proved for both ε cases, checked on 2,964 random
instances above threshold, 0 failures), after which the
stated bound follows. The paper's novelty claim is
honestly scoped (§6): the k = 2 Fermat case is classical
Lehmer; the claim is limited to the quantitative form for
k factors and the Fibonacci non-cancellation argument.

## Root cause
An order-divisibility argument, not a search result. For
each prime factor p_i, let r_i be the order of α/β in the
splitting field of X² − X − 1 over F_{p_i}; n | F_{n+1}
forces r_i | n + 1, and Frobenius gives
p_i ≡ ε_i (mod r_i), where ε_i = +1 if the polynomial
splits and −1 otherwise. Scaling n + 1 by a_i^s and
replacing each other factor by (1) gives
r_i | C_i with
C_i = a_i^s + ε_i·∏_{j≠i}(a_i + h_ij + (ε_i − 1)a_j).
The deviations h_ij control the size of C_i: when H = 0
the product collapses to ±A^s and r_i ≤ 2A^s; when
H ≥ A^s + 2A a maximal positive deviation makes one
factor too large for the product to cancel a_i^s, so
C_i ≠ 0 and r_i ≤ A^s + (H + 2A)^s; on the Fermat side,
choosing i to minimize (p_i − 1)/a_i makes every
deviation nonnegative, so the order of 2 mod p_i divides
a positive integer ≤ (A + H)^s − A^s. In every case r_i
(and hence p_i, hence P) is bounded by a function of A
and H only. For a fixed affine pattern the h_ij are
t-independent, so H is fixed and P is bounded — only
finitely many t. A pseudoprime whose prime factors grow
at unrelated rates (H growing faster than
(log P)^{1/s}) is untouched, which is exactly the case
Pomerance's heuristic predicts.

## Failure signature
Name: selfridge-affine-pattern-finiteness-nearly-proportional-factors.
If your candidate is a fixed affine prime-factor pattern
p_i = a_i·t + b_i, or any family whose deviations satisfy
H = o((log P)^{1/(k−1)}), stop and check this theorem
first: only finitely many members of the pattern can pass
both tests, and the bound on P is explicit in A and H.
Do not spend search time running a fixed pattern out to
infinity — it is dead by proof, not by exhaustion. The
live counterexamples, if any, must have deviations
growing faster than (log P)^{1/s}.

## Blocking constraint
Fixed affine prime-factor patterns are finite for the
two-test problem. The search space this closes is
precisely the "nearly proportional" corner: prime factors
whose p_i − 1 stay in fixed ratios. It says nothing
about families with fast-growing deviations, about
(DK) slices at bounded scale (which are finite boxes
anyway), or about the design direction (Passes 42/44),
whose open half is the second residue, not a pattern.

## What retrieval would have changed
Before this dossier, the bank's nearest result was Pass
57's polynomial-identity theorem — a different statement
(no linear polynomial family spits out (DK) primes),
which says nothing about fixed affine patterns passing
both tests. An agent proposing to search a fixed pattern
(p = t + 1, q = 2t + 1, …) to infinity would have found
no warning. An agent recalling this dossier learns in one
line: fixed patterns are finite by proof, so either vary
the pattern or look where the deviations grow.

## Confidence
High on the theorem (two independent line-by-line reads
plus fresh-code checks: 446 bound cases, 120 identity
(3) checks, ~3,000 refinement instances, 0 failures;
the one write-up slip found and repaired with a verified
refinement). Caveat, stated plainly: no human peer
review and no Lean formalization — the bank's confidence
rests on its own two reads and numerical checks, not on
external review. The theorem's scope is exactly as the
paper states it; the affine-pattern finiteness is a
consequence of standard order-divisibility techniques,
and the paper does not claim otherwise.

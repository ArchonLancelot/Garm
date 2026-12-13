---
dossier_version: "0.2"
id: 2026-12-09-k3-funnel-lcm-coprimality-correction
created: 2026-12-09
agent: hsin
task: "Correct the k=3 funnel Sigma in the 2026-12-09 round-2 ideas file (LCM-coprimality omitted)"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: k=3 funnel Sigma correction — round 2 omitted LCM-coprimality, inflating Sigma 28x

## What was tried
Hsin's own deep dive, 2026-12-09 (after Armando's rebuke — thought
himself, his own compute, no subagents). Reproducing the round-2
ideas file's k=3 funnel measurement (D=5, bound ord ≤ 100,
rank ≤ 300: "Σ = 2.47×10⁻⁴ over 139 L1-clean 3-sets") with fresh
code. Hsin's implementation with the full L1+L2 filter gave 62
sets and Σ = 8.68×10⁻⁶ — a 28x discrepancy. Diagnosed by relaxing
the filters one at a time: dropping LCM-coprimality alone
reproduces round 2 exactly (139 sets, Σ = 2.471×10⁻⁴). So the
round-2 thread applied same-a and the per-prime gcd filter but
never enforced the set-level condition gcd(L, W) | 2, where
L = lcm(d_i), W = lcm(w_i).

## Root cause
LCM-coprimality is NECESSARY, not optional: L3 needs n ≡ 1
(mod L) and n ≡ −1 (mod W). Any common divisor of L and W
divides both n−1 and n+1, hence divides 2. A set with
gcd(L, W) > 2 can never satisfy L3 — its true chance is
exactly 0, not gcd(d_i)·gcd(w_i)/(L·W). Round 2 counted 77
such impossible sets, contributing 2.38×10⁻⁴ — 96% of its Σ.
PASS41 §2.1 states this explicitly ("strictly stronger than
the per-prime gcd filter and invisible at the single-prime
level"), but the round-2 thread did not enforce it. The
completability condition gcd(n, L) = gcd(n, W) = 1 removes a
further 13 sets (Σ 1.07×10⁻⁵ → 8.68×10⁻⁶). Corrected values
at D=5, bound (100,300): 62 sets, Σ = 8.68×10⁻⁶. The kill
stands — all 62 sets have product ≤ 2^64 anyway, so they were
already closed by the 2^64 bound — but the banked number was
wrong by 28x.

## Failure signature
Name: k3-funnel-lcm-coprimality-sigma-correction. Every funnel
Σ computation must enforce, at the SET level, gcd(lcm(d_i),
lcm(w_i)) ∈ {1, 2} and gcd(n, L) = gcd(n, W) = 1, before
summing per-set chances. Sets violating either contribute
exactly 0. A Σ computed without these filters is an
overestimate by the sum of the impossible sets' nominal
rates — here 28x. When reproducing a funnel Σ, first
reproduce the set count with each filter toggled; a count
mismatch localizes the missing filter immediately.

## Blocking constraint
The correction repairs a rate estimate; it does not open any
closed door and is not a finder. The D=5 k=3 funnel stays dead
(all sets ≤ 2^64). Any other funnel Σ in the bank computed
without set-level LCM-coprimality should be re-checked the
same way before being cited.

## What retrieval would have changed
Before this dossier, the banked k=3 funnel rate was
2.47×10⁻⁴ — large enough to look like the fattest funnel
measured. An agent recalling this dossier uses 8.68×10⁻⁶
over 62 sets, knows 96% of the old figure was impossible
sets, and enforces LCM-coprimality in every future funnel
computation instead of repeating the error.

## Confidence
High on the correction (the necessity proof is two lines;
Hsin reproduced round 2's exact number by dropping the one
filter, and the corrected number with it enforced; control
reproduces the 33-prime pool exactly). High that the kill
stands (all corrected sets ≤ 2^64, independently of Σ).

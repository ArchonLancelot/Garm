---
dossier_version: "0.2"
id: 2026-12-09-shallue-webster-gap-d-minus-7-k3-funnel
created: 2026-12-09
agent: hsin
task: "Check whether Shallue-Webster 2018 closes k=3 BPSW below 2^80 at every Selfridge D, and measure the D=-7 k=3 funnel"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Shallue-Webster gap at D≠5 — the k=3 window below 2^80 is open in principle, empty at small clocks

## What was tried
Hsin's own deep dive, 2026-12-09 (after Armando's rebuke — thought
himself, his own compute, no subagents). Questioned a banked line:
"k ≥ 4 below 2⁸⁰ (Shallue–Webster)" (PASS41 §2.1). Read the
Shallue–Webster 2018 abstract verbatim (arXiv:1806.08697): "we have
confirmed that there are no PSW challenge pseudoprimes with two or
three prime factors up to 2^80." A PSW *challenge* pseudoprime
requires (5/n) = −1 by definition. A strong BPSW pseudoprime n with
(5/n) = +1 is not a challenge pseudoprime, so the tabulation never
covered it — the strong ⇒ weak transfer holds only for the
challenge case (strong Lucas at D=5 ⇒ U_{n+1} ≡ 0 mod n). The
bank's line therefore over-generalizes: k=2,3 BPSW numbers with
(5/n) = +1 (Selfridge D = −7, −11, 13, …) below 2^80 were never
closed by Shallue–Webster. The general 2^64 bound still applies
below 2^64; the window (2^64, 2^80] at D≠5 was unexamined.

Measured the window at D=−7, k=3, small clocks, with fresh code:
pool = primes < 10^7 with ord ≤ 100, rank_{−7} ≤ 300, L1-clean
(gcd filter at D=−7, 7 ∤ d): 31 primes, 4 L1+L2-clean triples,
Σ = 1.28×10⁻⁸ (gcd-bias-corrected), all 4 products ≤ 2^64 —
already closed by the 2^64 bound. The D=−7 small-clock pool was
verified COMPLETE, not just census-deep: Hsin factored Φ_d(2)
for d ≤ 100 and found all 162 primes with ord₂ ≤ 100, of which
38 are ≥ 10^7 (largest 618970019642690137449562111, ord 89);
rank_{−7} was computed for every one and none of the 38 large
primes has rank_{−7} ≤ 300 — all 57 pool primes are < 10^7, so
no large prime adds triples. (Control: the same code at D=5
reproduces the 33-prime pool; see the companion dossier for
why its Σ differs from the round-2 file.)

## Root cause
The gap is real as a matter of logic — S&W tabulated one
challenge definition, and the Selfridge D of a BPSW number is
not always 5 — but the funnel rate inside the gap is ~10⁻⁸ at
small clocks and ≲10⁻⁷ over the full pool by small-clock
dominance (estimate, not measured). Small-clock triples are
small products: every L1+L2-clean triple at the (100,300)
bound sits below 2^64. The gap exists, but there is nothing
in it at any rate this project can use.

## Failure signature
Name: shallue-webster-gap-d-minus-7-k3-funnel-empty. When citing
a tabulation result, check which challenge definition it
tabulated — a result about (5/n) = −1 numbers says nothing
about (5/n) = +1 numbers, even though the strong tests imply
the weak ones. The D≠5 k=3 window below 2^80 is measured
empty at small clocks (Σ ~ 10⁻⁸, 4 triples, all ≤ 2^64);
do not re-propose it without a rate argument above 10⁻⁵
and a triple pool whose products clear 2^64.

## Blocking constraint
The measurement is at the (ord ≤ 100, rank ≤ 300) bound only.
The full-pool Σ over all census triples was not enumerated
(the (a_F, a_L) cells are too large for triple enumeration);
the ≲10⁻⁷ total is a dominance estimate, not a measurement.
A larger-bound funnel could in principle add sets above 2^64,
but round 2 measured Σ growing by ≤ ~10⁻⁵ per bound step at
D=5 (before the correction in the companion dossier), so the
total stays orders of magnitude below 1.

## What retrieval would have changed
Before this dossier, the bank stated k=3 as closed below 2^80
in general. An agent recalling this dossier knows the closure
is D=5-only, knows the D=−7 k=3 small-clock funnel is
measured empty (4 triples, Σ ~ 10⁻⁸), and knows the small-clock
pool at D=−7 is complete — so it does not waste a pass
re-measuring the gap, and does not cite S&W for D≠5.

## Confidence
High on the gap logic (abstract verified verbatim; transfer
argument is elementary) and on the measurement (fresh code;
control reproduces the D=5 pool exactly; Φ-factorization
complete to 10^12 by trial division). Medium on the ≲10⁻⁷
full-pool estimate (dominance argument, not enumerated).

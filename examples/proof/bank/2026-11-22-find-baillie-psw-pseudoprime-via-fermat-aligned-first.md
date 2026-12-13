---
dossier_version: "0.2"
id: 2026-11-22-find-baillie-psw-pseudoprime-via-fermat-aligned-first
created: 2026-11-22
agent: hsin
task: "Find Baillie-PSW pseudoprime via Fermat-aligned-first construction"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Find Baillie-PSW pseudoprime via Fermat-aligned-first construction

## What was tried
Pass 16. Inverts Pass 15's blocking constraint: hoping for Fermat by
chance in a Lucas-aligned population (rate ~1/(ord_p*ord_q)) ->
construct the Fermat alignment BY DESIGN, then filter for Lucas
alignment. The bank check came first (recall: "Fermat aligned first
construct pairs" -> COVERED, top is the Pass 15 dossier, which names
this direction; no dossier has tried it).

The construction. For n = pq with (5/n) = -1 (D = 5), weak Fermat is
  ord_p(2)|pq-1  <=>  ord_p(2)|q-1   (ord_p(2)|p-1)
  ord_q(2)|pq-1  <=>  ord_q(2)|p-1   (ord_q(2)|q-1)
So index primes by ord (by_ord[d] = primes with ord_q(2) = d). For
each p, the q's with ord_q(2)|p-1 are the union of by_ord[d] over
d|p-1. Keep those with ord_p(2)|q-1, q != p, q != 5, (5/p)!=(5/q).
Then check Lucas alignment (same a = v2(w), o|e) and run the verified
tester. The weak-Fermat conditions are necessary for strong Fermat; a
pair can pass weak and fail strong, so both are checked.

Validation. Crosscheck at bound 200: construction 5 pairs,
brute-force 5 pairs, 0 mismatches. validate_basics OK (reduction,
(11,31) is Fermat-aligned ignoring sign, rank, divisors). The
construction is exactly correct.

Exact numbers. Pilot (P_max=1,000, Q_max=10,000): 81 Fermat-aligned
pairs, weak-Fermat 81/81 (verified), strong-Fermat 38/81,
Lucas-aligned 0/81, weak-Lucas 0, strong-Lucas 0, BPSW 0. Main
(P_max=100,000, Q_max=1,000,000, 8.7 s): 4,024 Fermat-aligned pairs,
weak-Fermat 4024/4024, strong-Fermat 1814/4024 (45%), Lucas-aligned
0/4024, weak-Lucas 0, strong-Lucas 0, BPSW 0. Scaled (P_max=1,000,000,
Q_max=10,000,000, 89.8 s): 28,443 pairs, weak-Fermat 28443/28443,
strong-Fermat 12640/28443 (44%), Lucas-aligned 0/28443, BPSW 0.
Scaling 10x (7x more pairs) still gives 0 — the 0 is a rate problem,
not a bound problem.

Component decomposition (4024 pairs). Same a: 752/4024 (19% — NOT
binding; a is small, 0-5 mostly). o(p)|e: 8/4024 (0.2%).
o(q)|e: 5/4024 (0.12%). Both o|e: 0/4024. Intersections: same-a AND
o(p)|e: 0; same-a AND o(q)|e: 0; all three: 0. No pair is even one
component away from Lucas-aligned. The o-conditions are ~1/o rare
(o(p) median 5,208; o(q) median 25,104), so the combined rate is
~0.19 * 0.002 * 0.0012 ~ 5e-7 per pair; expected count in 4024 pairs
~0.002, in 28,443 pairs ~0.014. Zero is exactly what chance predicts
at both scales. To get 1 Lucas-aligned pair by chance would need
~2 million Fermat-aligned pairs (P_max ~ 1e8 / Q_max ~ 1e9) —
infeasible.

Sub-observation (the o=1 shortcut is a dead end). All 5 o(q)|e pairs
have q = 524287 = 2^19 - 1 (Mersenne prime): w(524287) = 2^19, so
o(q) = 1, which divides everything — the q-side o-condition comes
for free. But a(q) = 19, and the p-side a is 1 or 3, so same-a fails
badly. o = 1 means w is a power of 2, which forces a = log2(w) large
for a large prime; o = 1 with small a only happens for tiny primes
(divisors of F_{2^a}: 3, 7, 47). You cannot get o = 1 AND small a
for a large prime, so the shortcut does not help.

Scripts: pass16.py (construction + tester), analysis in /tmp
(component rates, intersections). All numbers re-run and reproduced
exactly before filing.

## Root cause
The Fermat construction controls the ord conditions but leaves the
Lucas o-congruences to chance, and they are ~1/o rare. The two sides
are independent axes: Pass 15 solved Lucas by alignment but could
not get Fermat (0/12275 weak Fermat); Pass 16 constructs Fermat
(4024/4024 weak, 1814 strong) but cannot get Lucas alignment
(0/4024). Aligning one side does not align the other, in either
direction. The premise that constructing Fermat by design would
leave a Lucas side within reach was the wrong lever — the same
mistake as Pass 15, mirrored. The o-conditions (o(p)|e, o(q)|e) are
congruences on q mod o(p) and p mod o(q); the Fermat construction
does not control q mod o(p), so they fail essentially always. Same-a
is 19% and is not the binding constraint; the o-conditions are.

## Failure signature
Name: fermat-constructed-lucas-empty. If a construction makes weak
Fermat automatic (4024/4024) and strong Fermat common (45%) but
Lucas-aligned is 0 across thousands of pairs at two scales, the
Lucas o-congruences are being left to chance at ~1/o rate. Distinguish
"same-a" (common, ~19%, not binding) from "o|e" (rare, ~1/o,
binding). A construction that aligns one side must be checked
against the other side's component rates before scaling; if the
o-conditions are ~1/o rare and uncontrolled, scaling is futile.

## Blocking constraint
The Lucas o-congruences o(p)|e and o(q)|e, with rate ~1/o(p) *
1/o(q) ~ 5e-7 per pair when left to chance. The next idea must
construct BOTH sides by design: the combined CRT construction. For
fixed p, q must satisfy q = 1 mod ord_p(2) (Fermat p-side) AND
q = -(5/p) mod o(p) (Lucas p-side) — these combine via CRT into a
single residue class mod L = lcm(ord_p(2), o(p)) — plus ord_q(2)|p-1
(Fermat q-side), p = -(5/q) mod o(q) (Lucas q-side), and a(q) == a(p).
The feasibility question is whether primes q exist in the CRT class
with ord_q(2)|p-1 at a measurable rate. Caution: L is typically
large (~ord_p * o(p)), so the CRT class is thin, and the q's with
ord_q(2)|p-1 are few — the combined construction may also be
rate-limited, and Pass 17 must measure it, not assume it works.

## What retrieval would have changed
Retrieval worked for the approach: "Fermat aligned first construct
pairs" -> COVERED 19.70, top is the Pass 15 dossier (the one that
names this direction), margin 8.79. No retrieval miss on the
approach query. The Lucas-first gap persists, unchanged: "Lucas test
first" -> THIN 10.48, top is the Pass 15 dossier, margin 0.04 over
skip-lucas (10.44) — a near-tie, and the lucas-first dossier is still
buried at 4th. The bank check was read directly, so the pass did not
repeat a dead end.

## Confidence
High on the construction (crosscheck 0 mismatches; weak-Fermat
4024/4024 and 28443/28443; reproduces the pilot's 8 Arm A tickets
plus 31 more at pilot bound). High on the 0 Lucas-alignment rate
(0/4024 and 0/28443, component rates measured, expected count ~0.002
and ~0.014 — zero is what chance predicts). High on the mechanism
(o-conditions ~1/o rare, same-a 19% not binding). The combined CRT
construction is untested — its feasibility is the open question.

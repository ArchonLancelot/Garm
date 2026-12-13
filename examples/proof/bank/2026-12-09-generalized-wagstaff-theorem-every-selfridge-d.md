---
dossier_version: "0.2"
id: 2026-12-09-generalized-wagstaff-theorem-every-selfridge-d
created: 2026-12-09
agent: hsin
task: "Verify the generalized Wagstaff theorem: rank-sharing at every Selfridge D gives strong Lucas pseudoprimes"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Generalized Wagstaff theorem — rank-sharing pairs pass strong Lucas at every Selfridge D, verified 81,500/81,500

## What was tried
Ideas round 2, 2026-12-09 (construction thread, on Armando's go):
generalize Wagstaff's Theorem 2 (dossier #33) from D=5 to every D
the Selfridge test can select. Statement: for U_n(1,Q) with
D = P^2-4Q, P=1, if all prime factors of n share rank m and
prod(D/p) = -1, then m | n+1 and n | U_m | U_{n+1}, so n is a
Lucas psp; the strong form lands at r = v_2(m). The one step
that could have failed is the doubling lemma (needs gcd(U_k,V_k)
to be a power of 2 for odd p). It holds: any odd prime dividing
both U_k and V_k divides 4Q^k, hence divides Q — but U_n = 1
(mod p) for every p | Q (since P=1, the recurrence gives
U_n = 1 mod p for all n >= 1), so no such prime ever divides
U_k. Hsin checked that step by hand; the full proof is the
thread's, following Wagstaff's Theorem 2 argument at general D.
Credit: Wagstaff for Theorem 2 at D=5 (INTEGERS 26 (2026) #A135);
the generalization and measurement are the round-2 construction
thread / coordinator, 2026-12-09.

Measured: mixed (exactly-1-inert) rank-sharing pairs pass the
strong Lucas test at D — D=5: 12,275/12,275, D=-7: 27,664/27,664,
D=-11: 24,613/24,613, D=13: 16,948/16,948 — 81,500/81,500,
0 failures. All-inert triples: 142/142 at D=5, 835/835 at D=-7.
Direct small-m check on composite divisors of primitive parts:
5/5, 4/4, 5/5 at D=-7,-11,13. This closes round 1 idea #1's
flagged caveat (the D!=5 analogue was assumed, not verified) —
it is now verified.

Hsin's verification (fresh code, 2026-12-09): the D=-7 pair
counts were reproduced exactly from the D=-7 census (27,664
mixed pairs, 16,387 with (5/n)=+1); a random sample of 300
Selfridge-ok D=-7 mixed pairs all pass strong Lucas at D=-7,
0 failures. The D=5, D=-11 and D=13 pair counts are
thread-measured and were not independently re-run by Hsin.

## Root cause
The Lucas side of the Baillie-PSW test is free by theorem
whenever the prime factors share a rank and prod(D/p) = -1 —
at every Selfridge D, not just D=5. The theorem is a
Lucas-side factory, not a finder by itself: it says nothing
about the Fermat side, and the companion dossier (#44) shows
the Fermat side is what kills these pairs below 10^7 (the
Pass 28 gcd wall). A rank-sharing set is a strong Lucas
pseudoprime by construction; making it a Baillie-PSW
pseudoprime still needs ord-sharing with gcd(ord,rank) <= 2,
which essentially never happens for a split prime.

## Failure signature
Name: generalized-wagstaff-theorem-every-selfridge-D-rank-sharing.
A rank-sharing set with prod(D/p) = -1 is a strong Lucas psp
by theorem at any Selfridge D — do not re-derive the D!=5
case, it is verified. Do not mistake the Lucas factory for a
BPSW factory: the Fermat side still needs the gcd filter (see
dossier #44), and below 10^7 that filter leaves 0 usable pairs.

## Blocking constraint
The theorem gives Lucas only. The measurement is pairs and
triples below 10^7; the theorem itself is general (proved),
the counts are census-deep. The D=5, D=-11 and D=13 pair
counts were not independently re-run by Hsin.

## What retrieval would have changed
Before this dossier, the bank had Wagstaff Theorem 2 at D=5
only (dossier #33); an agent proposing a D!=5 rank-sharing
construction had no verified basis for it. An agent recalling
this dossier knows the Lucas side is free by theorem at every
D, so the work is entirely on the Fermat / gcd side — and
knows from dossier #44 that below 10^7 that side is empty.

## Confidence
High on the theorem (doubling-lemma step checked by hand;
81,500/81,500 measured, D=-7 independently reproduced plus
300 sampled with 0 failures). Medium on the D=5, D=-11 and
D=13 pair counts (thread-measured).

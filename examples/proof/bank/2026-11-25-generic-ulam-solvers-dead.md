---
dossier_version: "0.2"
id: 2026-11-25-generic-ulam-solvers-dead
created: 2026-11-25
agent: hsin
task: "Solve the Ulam certified BPSW system with a generic solver"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Solve the Ulam certified BPSW system with a generic solver

## What was tried
The Ulam system (201 x 2030, from the Ulam/OpenAI certified BPSW
reduction) was attacked with every generic solver family available,
Passes 25 and 31–33, plus Hark's bottleneck-2 pilot. All died.

Pass 25 (MILP): the certificate reproduces exactly — pool SHA-256
matches the paper, Thm 1.1(i) 2030/2030, ranks 200/200, parity dim
1830 — but the MILP solver collapses at k = 10: largest k solved 5,
far below the >= 50 Confirm bar. Hark's bottleneck-2 pilot
(Wagner-style): best exponent 2^486 vs the 2^48 bar. Pass 31
(structured pool): best density 0.288 at 10^7, B = 220; peak ~0.245
at B = 500–1000, then declines; c not bounded by design; pool is
D = 5-only. Pass 32 (BKZ/CVP lattice on truncated Ulam systems):
beta(8) > 40 vs the 20.20 kill bar; beta(16) > 40; beta(4) = 2 is
draw-dependent — the 2000-hit enumeration cap decides k = 4, not
beta. Pass 33 (anchor-fixing + structured MITM): delta-c = 0 for
all 2030 singles and all ~2.06M pairs; the cokernel claim holds;
83/107 not in the pool.

## Root cause
The generic-solver route is closed by mechanism, not by effort:
MILP collapses an order of magnitude below the bar, the Wagner
exponent is ten orders of magnitude off, the structured pool's
density peaks and then declines instead of growing, the lattice
reduction factor is double the kill bar, and anchors buy exactly
zero. Five different machineries, five different failure modes, one
verdict: the Ulam system does not yield to generic solvers.

## Failure signature
Name: generic-ulam-solvers-dead. If your plan is to throw a generic
solver (MILP, Wagner, lattice, MITM, structured pool) at the Ulam
certified BPSW system, stop: MILP dies at k = 10, Wagner needs
2^486 against a 2^48 bar, lattice beta(8) > 40 against 20.20,
anchors gain 0. The route is closed.

## Blocking constraint
Bottleneck 2's generic-solver route is closed completely. A
genuinely new construction needs a non-generic Ulam solver or a
sharing mechanism other than smooth p ± 1 — neither was found in
this loop. Any future solver proposal must beat the bars recorded
here (k >= 50 for MILP, exponent <= 2^48 for Wagner, beta <= 20.20
for lattice, delta-c >= 2·delta-n for anchors) before it is worth
piloting.

## What retrieval would have changed
Before this dossier, no bank entry mentioned Ulam, MILP, lattice, or
anchors at all (grep-verified 2026-11-25). An agent recalling before
a solver attack would find nothing telling it the route is closed —
it would re-derive the same dead ends. This dossier puts all five
failures, with their bars, in the bank.

## Confidence
High on every arm (each pilot verified claim-by-claim with fresh
code, 0 discrepancies; Hark's pilot re-run independently with
identical output). High that the route is closed — five independent
machineries failing at their own bars is not a single unlucky draw.
Medium on the "needs a non-generic solver" framing: that is the
remaining direction, not a result.

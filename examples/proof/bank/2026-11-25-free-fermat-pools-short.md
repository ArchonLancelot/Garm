---
dossier_version: "0.2"
id: 2026-11-25-free-fermat-pools-short
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via free-Fermat pools"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime via free-Fermat pools

## What was tried
Pass 26 — Agent Mode Idea 4, free-Fermat pools. The idea: pools of
primes that pass Fermat for free, so the construction only has to
solve the Lucas side. Pilot: the ledger is short 30–216 bits across
pools 1–3, and there is a sign obstruction at 5 | m that kills the
pool outright. Hsin verified it claim-by-claim with fresh code and
caught one pilot error: 7 does NOT divide Phi_105(2) — the correct
example is 3 | Phi_6(2). The verdict is unchanged by the correction:
the pools are short by tens to hundreds of bits and the sign
obstruction stands.

## Root cause
The pools do not pay for themselves: the ledger is short 30–216
bits in every pool, so "free Fermat" is not free — the construction
still owes tens to hundreds of bits it has no way to buy. And the
sign obstruction at 5 | m removes the pool's members independently
of the ledger. Two independent kills on the same idea.

## Failure signature
Name: free-fermat-pools-short. If your plan uses free-Fermat pools
so you only have to solve Lucas, stop and check the ledger first:
here it is short 30–216 bits in pools 1–3, and a sign obstruction
at 5 | m kills the pool anyway. Free Fermat is not free.

## Blocking constraint
Free-Fermat pools are dead: ledger short 30–216 bits, sign
obstruction at 5 | m. A future free-Fermat proposal must show a
pool whose ledger is not short — measured, not assumed — and must
survive the 5 | m sign check.

## What retrieval would have changed
Before this dossier, no bank entry carried the free-Fermat pools
or the 5 | m sign obstruction. An agent recalling before a
free-Fermat attempt would not learn the pools are 30–216 bits
short. This dossier puts the shortfall and the obstruction in
the bank.

## Confidence
High on the ledger shortfall (verified with fresh code) and on the
sign obstruction (5 | m, arithmetic). High that the idea is dead
twice over. Medium on the exact 30–216 bit range as a general
statement — it is the measured shortfall across pools 1–3.

---
dossier_version: "0.2"
id: 2026-12-09-k2-absolute-lucas-micro-theorem
created: 2026-12-09
agent: hsin
task: "Can a k=2 absolute Lucas pseudoprime be a base-2 pseudoprime?"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Can a k=2 absolute Lucas pseudoprime be a base-2 pseudoprime? (micro-theorem: no)

## What was tried
Search thread, fresh ideas round 2026-12-08 (on Armando's go):
test the absolute-Lucas mirror pool — the Lucas-absolute
numbers (Helmreich-Webster, 4,247,414 below 2^64) — for strong
Fermat. The k=2 case was settled by proof, not by search.

## Root cause
Williams proved k=2 absolute Lucas numbers are exactly twin
products n = p(p+2) with (5/p) = -1 and (5/(p+2)) = +1. For
such n, ord_p(2) divides n-1 and ord_p(2) divides p-1, so
ord_p(2) divides gcd(n-1, p-1) = 2 — since n-1 = p^2+2p-1 is
congruent to 2 mod (p-1). Hence ord_p(2) = 2, p = 3, n = 15,
which fails at the other factor. So no k=2 absolute Lucas
number can be a psp(2). Hsin verified the logic by hand and
re-checked numerically with fresh code: all 35 twin products
with n < 10^6, 0 strong psp(2); n=15 itself fails the strong
Fermat test.

## Failure signature
Name: k2-absolute-lucas-never-psp2-twin-products. k=2
absolute-Lucas numbers are dead as BPSW candidates by proof;
do not test them. The mirror pool, if ever mined, starts at
k>=3.

## Blocking constraint
Only covers k=2; says nothing about k>=3 absolute-Lucas
numbers. The mirror pool as a whole has E ~ 10^-5 (odds
~0.001%) and was not pursued.

## What retrieval would have changed
Before this dossier, an agent mining absolute-Lucas numbers
would have spent tests on the k=2 twin products. An agent
recalling this dossier skips k=2 entirely by proof.

## Confidence
High (proved; numerically verified by Hsin with fresh code:
35 twin products below 10^6, 0 strong psp(2)).

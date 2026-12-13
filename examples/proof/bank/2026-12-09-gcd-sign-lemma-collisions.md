---
dossier_version: "0.2"
id: 2026-12-09-gcd-sign-lemma-collisions
created: 2026-12-09
agent: hsin
task: "Prove which (ord, rank) collision groups can possibly be usable for double-primitive-part construction"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Prove which (ord, rank) collision groups can possibly be usable for double-primitive-part construction

## What was tried
Alien thread, fresh ideas round 2026-12-08 (on Armando's go), in
service of the round's idea #1 (double-primitive-part collisions:
primes sharing (ord, rank) so that Wagstaff's Theorem 1 and
Theorem 2 both apply to one number). The thread proved a lemma
that explains the entire collision census in one stroke: a usable
collision group must have gcd(d, w) <= 2.

## Root cause
Proof. Let primes sharing (d, w) have g = gcd(d, w) > 2. Then
d | p-1 gives p congruent to 1 mod g, and w | p-epsilon_p
gives p congruent to epsilon_p mod g, so epsilon_p is
congruent to 1 mod g for every p. Hence the product of the
epsilon_p is congruent to 1 mod g. But (D/n) = -1 needs that
product to be -1, and -1 is not congruent to 1 mod g when
g > 2. So every usable collision group must have gcd(d, w) <= 2.
Hsin verified the census the lemma explains: from the D=5
census (664,577 primes below 10^7), 376 (ord, rank) collision
pairs, 0 triples, 0 with gcd <= 2, minimum gcd 97 — with fresh
code, reproduced exactly.

## Failure signature
Name: gcd-sign-lemma-collision-gcd-le-2. Any (d, w) collision
group with gcd(d, w) > 2 is dead on arrival; do not spend
factoring effort on it. The gcd <= 2 condition is a pre-filter
for any future collision search.

## Blocking constraint
The lemma does not produce collisions; it only kills gcd > 2
groups — which was all of them below 10^7. It is a filter, not
a finder.

## What retrieval would have changed
Before this dossier, the collision search had no filter and no
explanation for why the census was empty of usable pairs. An
agent recalling this dossier applies gcd <= 2 before factoring
anything, and understands the empty census as forced, not as
bad luck.

## Confidence
High (proved; census-verified by Hsin with fresh code: 376
pairs, 0 with gcd <= 2, minimum gcd 97).

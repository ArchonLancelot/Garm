---
dossier_version: "0.2"
id: 2026-11-25-inverse-proth-cubic-cancellation
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via Inverse-Proth cubic dyadic cancellation"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime via Inverse-Proth cubic dyadic cancellation

## What was tried
Pass 23 — Argon Idea 2 (rank 2): Inverse-Proth + cubic dyadic
cancellation. Primes of the form p = k·2^t - 1 with the cubic
cancellation p - 1 = 2(a1X+1)(a2X+1)((a1+a2)X-1), X = 2^s. The
Inverse-Proth lock gives a_F = 0, a_L = t = 2s+1, o(p) | k for
every such prime — verified by Hsin on 83,144 primes below 10^7,
and in the pilot's Stage 1a on 9,817 primes below 10^6 with 0
violations. Fixing s fixes a_L for the whole pool (same-a
satisfied by construction); every prime is inert, so a candidate
needs an odd number of them (target 3). Pilot harvest at fixed
s in {7, 8, 9, 10}, 1 <= a1 <= a2 <= 300, keeping twin-97-smooth
primes: total harvest across all four s values is **1 prime** —
the already-known 84,574,207 — far below the pre-registered bar
of 20. The Dickman decay kills the construction on both sides at
once, and the pools are empty, so no triple can even be attempted
(0 triples, expected count 0).

## Root cause
The lock is real but the supply is not: the cubic cancellation
needs twin-97-smooth numbers, and Dickman decay makes them so rare
that four s-pools together yield exactly one prime — one already
known. The construction dies at the harvest, before any triple
search: 1 prime cannot make a triple, and the expected count is 0.

## Failure signature
Name: inverse-proth-cubic-cancellation. If your construction needs
twin-smooth primes from a cubic cancellation, stop and harvest
first: across s = 7..10 the total twin-97-smooth harvest is 1
prime (84,574,207, already known) against a bar of 20. Dickman
decay kills the supply on both sides at once.

## Blocking constraint
Inverse-Proth cubic cancellation is dead as a supply route: 1
prime harvested against a bar of 20, 0 triples, expected 0. A
future proposal in this family must show a harvest that clears
the bar — the lock alone (verified on 83,144 primes) is not
enough, because the lock was never the bottleneck; the supply was.

## What retrieval would have changed
Before this dossier, no bank entry carried the Inverse-Proth lock
or the cubic cancellation harvest. An agent recalling before a
Proth-style construction would not learn that the lock holds
(verified on 83,144 primes) but the twin-smooth harvest is 1
prime. This dossier puts both facts in the bank.

## Confidence
High on the lock (verified by Hsin on 83,144 primes below 10^7;
Stage 1a 9,817/9,817 with 0 violations) and on the harvest (1
prime, counted across all four s-pools). High that the route is
dead at this smoothness (97) and these s values. Medium on the
Dickman-decay mechanism — it explains the emptiness, but the
harvest count is the operative fact.

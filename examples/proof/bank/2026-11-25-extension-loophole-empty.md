---
dossier_version: "0.2"
id: 2026-11-25-extension-loophole-empty
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via extension loophole"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime via extension loophole

## What was tried
Pass 27 — Agent Mode Idea 5, the extension loophole. The idea: an
extension field loophole admits a q the base field forbids. Pilot:
**0 admissible q over 10,000 seeds**, including one tau = 1536
seed — and the M_q theorem proves 0 for every 2-prime seed at any
tau, so the emptiness is not a sampling artifact. No (DK) triple
at or below 20,000 — 28 window candidates, 0 triples. Hsin verified
it claim-by-claim with fresh code, including an independent
(r^2+1)/2 re-enumeration of the (DK) search, and replaced the
subagent's pre-written verification section with his own.

## Root cause
The loophole does not exist: the M_q theorem proves 0 admissible
q for every 2-prime seed at any tau, so 0/10,000 is the theorem
working, not bad luck. The (DK) search confirms it from the other
side: 28 window candidates, 0 triples. The extension field admits
nothing the base field forbids.

## Failure signature
Name: extension-loophole-empty. If your plan uses an extension
loophole to admit a q, stop: 0 admissible q over 10,000 seeds
(including tau = 1536), and the M_q theorem proves 0 for every
2-prime seed at any tau. The loophole is closed by theorem.

## Blocking constraint
The extension loophole is dead by theorem (M_q: 0 admissible q
for every 2-prime seed at any tau) and by search (0 (DK) triples
at or below 20,000). A future extension proposal must evade the
M_q theorem's hypotheses — the theorem, not the seed count, is
the wall.

## What retrieval would have changed
Before this dossier, no bank entry carried the extension loophole
or the M_q theorem. An agent recalling before an extension attempt
would not learn that the loophole is closed by theorem. This
dossier puts the theorem and the search in the bank.

## Confidence
High on the theorem (M_q, proven in the pilot) and on the search
(0/10,000 seeds; (DK) search independently re-enumerated with
(r^2+1)/2, 28 window candidates, 0 triples). High that the
loophole is closed. Medium on the "must evade the theorem's
hypotheses" framing — that is the remaining direction, not a
result.

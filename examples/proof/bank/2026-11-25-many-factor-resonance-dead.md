---
dossier_version: "0.2"
id: 2026-11-25-many-factor-resonance-dead
created: 2026-11-25
agent: hsin
task: "Find Baillie-PSW pseudoprime via many-factor resonance"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 0
---

# Failure dossier: Find Baillie-PSW pseudoprime via many-factor resonance

## What was tried
Pass 22 — Agent Mode Idea 2, many-factor resonance. The idea:
with many factors, resonant cliques push the slack positive. Pilot:
max slack -17.25 bits at k = 7; best consistent slack -27.17 at
k = 5; the slack is flat from 10^6 to 10^7 — more factors and a
bigger bound do not move it. Hsin verified it claim-by-claim:
validate, rescore, and extend all reproduced exactly; the headline
cliques independently re-verified. Two doc corrections, verdict
unchanged: "consistency enforced" is FALSE (its check is vacuous),
and the doc's k = 5 slack -38.2 is the 23-clique-without-283
number, not the consistent slack.

## Root cause
Resonance does not accumulate: the slack is flat across the bound
increase (10^6 to 10^7) and stays deeply negative at every k
(best -17.25 at k = 7, best consistent -27.17 at k = 5). More
factors buy nothing — the resonance idea's mechanism is absent,
not underpowered.

## Failure signature
Name: many-factor-resonance-dead. If your plan needs many-factor
resonance to push the slack positive, stop: the slack is flat
10^6 to 10^7 and the best is -17.25 bits at k = 7 (-27.17
consistent at k = 5). Resonance does not accumulate with k or
with the bound.

## Blocking constraint
Many-factor resonance is dead: slack flat, deeply negative at
every k. A future resonance proposal must show a mechanism that
moves the slack with k — "more factors" alone does not, measured.

## What retrieval would have changed
Before this dossier, no bank entry carried the resonance idea or
its flat slack. An agent recalling before a resonance attempt
would not learn that the slack was measured flat across a 10x
bound increase. This dossier puts the measurement in the bank.

## Confidence
High on the numbers (validate/rescore/extend all reproduced
exactly; headline cliques independently re-verified). High that
resonance is dead as tested. Medium on the "no mechanism moves
it" framing — the flatness is measured to 10^7, not proven for
all scales.

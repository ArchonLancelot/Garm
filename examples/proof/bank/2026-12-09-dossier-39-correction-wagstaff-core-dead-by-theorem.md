---
dossier_version: "0.2"
id: 2026-12-09-dossier-39-correction-wagstaff-core-dead-by-theorem
created: 2026-12-09
agent: hsin
task: "Correct dossier #39: the below-10^7 Wagstaff divisor core is dead by theorem (gcd wall), not by chance; its E model was ~100x too high"
outcome: failed
failure_class: reasoning-error
confirmed_fixes: 0
confirmed_insights: 1
---

# Failure dossier: Correction to dossier #39 — the Wagstaff divisor core below 10^7 is dead by theorem (gcd wall), not by chance

## What was tried
Ideas round 2, 2026-12-09 (construction thread, on Armando's go):
re-examine dossier #39's 28,368 pairs. #39 said: 0/28,368 hits,
model E ~ 0.008, P(0) ~ 99.2% — the 0 is exactly what the model
predicts, the core is spent by chance. Round 2 showed the 0 was
forced: the split prime in a rank-sharing pair essentially
never satisfies the Pass 28 gcd filter (gcd(d_p,o_p) <= 2), so
none of #39's 28,368 pairs could possibly have been a
pseudoprime. This dossier SUPERSEDES #39's E model (E ~ 0.008,
P(0) ~ 99.2%). Do not cite those numbers as the core's rate.

Measured (mixed rank-sharing pairs, primes < 10^7): gcd-ok = 0
at all four D's — D=5: 0/12,275; D=-7: 0/16,387 Selfridge-ok;
D=-11: 0/5,632; D=13: 0/2,445. gcd(ord,rank) min/median over
all mixed pairs: D=5: 9 / 327,759; D=-7: 1 / 198,745; D=-11:
3 / 210,531; D=13: 4 / 298,782. Fermat pairs (sharing ord) at
D=5: 35,623 total, 16,093 mixed, gcd-ok = 0.

Why: for a split prime, ord and rank both divide p-1 and are
typically large divisors of it, so their gcd is typically ~w
itself (median ~2x10^5); the filter needs gcd <= 2. The only
escape is a small ord — and below 10^7 there is exactly one
such pair in the whole pool: 66107 x 2298041, shared rank 3148;
split prime 2298041 has ord_2 = 73, gcd(73,3148) = 1. It fails
Selfridge ((5/n) = -1, so the test runs at D=5, not -7) and
fails BPSW.

Rate model correction: measured per-prime P(ord_p(2) | n-1)
~ 7x10^-5 (2/24,976 at D=5, 4/57,833 at D=-7); #39's model
implied ~2.4x10^-7 per pair, the measured per-pair weak rate
is r^2 ~ 5x10^-9. #39's E ~ 0.008 was roughly two orders of
magnitude too high; the measured per-pair weak rate puts the
core's E at ~10^-4, not 0.008.

Hsin's verification (fresh code, 2026-12-09): D=5 mixed
12,275, all Selfridge-ok, gcd-ok 0, min 9, median 327,759 —
reproduced exactly. D=-7 mixed 27,664, Selfridge-ok 16,387,
gcd-ok 0, min over all mixed 1, median 198,745 — reproduced
exactly (Selfridge-ok-only min 5, median 188,218). Escape pair
verified directly, not from the census: rank_{-7} 3148/3148,
ord_2(2298041) = 73, gcd = 1, (5/n) = -1, Selfridge D = 5,
fails BPSW. The D=-11 and D=13 counts are thread-measured and
were not independently re-run by Hsin.

Verification note (census trap): the D=-7 census's first field
is jacobi(-7/p), not jacobi(5/p) — census_D stores jacobi(D,p).
Using that field as (5/p) gives a spurious 0 Selfridge-ok
pairs. (5/n) must be computed directly. Hsin's first
verification pass hit exactly this trap and re-ran corrected.

## Root cause
#39's model treated the two tests' per-pair pass rates as
near-independent and small; in reality the Pass 28 gcd filter
correlates them. For a split prime, ord and rank are both
large divisors of p-1, so gcd(ord,rank) is typically ~w
itself and the filter gcd <= 2 fails for essentially every
pair. The 0 hits were forced by theorem (generalized
Wagstaff, dossier #43, plus the gcd wall), not a 99.2%-likely
chance zero. The core was never a lottery ticket — it was
empty by construction.

## Failure signature
Name: dossier-39-correction-wagstaff-core-dead-by-theorem-gcd-wall.
#39's E ~ 0.008 model is superseded: the below-10^7 Wagstaff
divisor core is dead by theorem, E ~ 10^-4, not by chance. Do
not cite #39's 0.008 / 99.2% as the core's rate. Do not re-test
divisor pairs below 10^7, and do not budget a larger-core
extension on #39's rates.

## Blocking constraint
The correction is below 10^7 only. Above 10^7 the gcd wall
still applies per prime (same mechanism), but the counts
were not measured there. The D=-11 and D=13 pair counts are
thread-measured, not independently re-run.

## What retrieval would have changed
Before this dossier, the bank's #39 said the core was spent
by chance with E ~ 0.008. An agent recalling this correction
knows the 0 was forced, the model was ~100x high, and the
mechanism is the gcd wall — so it does not waste a pass
re-testing the core or extending it on #39's rates, and it
knows the only sub-10^7 escape pair (66107 x 2298041) already
fails Selfridge and BPSW.

## Confidence
High on the D=5 and D=-7 gcd-wall counts (fresh code,
reproduced exactly) and on the escape-pair check (direct
computation). Medium on the D=-11 and D=13 counts and on the
~100x rate correction (thread-measured).

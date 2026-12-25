# carry_funding_extreme_events — backtest (batch 76)

Window t in [1773525600000, 1798207200000); 6,856 aligned
funding hours. Basket APR 7.36% unconditional, funding
income $1,728 on $10k/coin always-on (funding income only,
spot costs/drag not modelled — an upper bound, and the same
always-on book other carry units report; not additive with
them, i.e. not double-counted).

Positive extremes (basket rate > 0.01%/h): 0 hours.
Negative extremes (< −0.01%/h): 0 hours. Basket rate ranged
[−0.00325%/h, +0.00687%/h] — the positive threshold is ~1.5x
the highest basket print in 286 days, the negative ~3x the
lowest. Clustering share, mean APR over next 24h/72h, and
72h retention are therefore all n/a; there is nothing to
average. Post-hoc sanity check (not part of the gate):
per-coin, HYPE alone exceeded 0.01%/h in 21 hours (max
0.0217%/h), BTC max 0.0090%/h and ETH max 0.0083%/h never
did, and no coin printed below −0.01%/h (worst HYPE
−0.0097%/h). The basket mean dilutes the one coin that
spikes below the threshold every time.

Verdict: **FAIL** the pre-registered gate — retention is
undefined because the entry condition never fires. This is
an unfireable gate at basket level, not evidence about
persistence: whether extreme funding persists remains
untested by this unit, and lowering the threshold after
seeing the data would be tuning, so it was not done. A
future unit could pre-register the same question on
single-coin (HYPE) extremes or a lower basket threshold.
For the book actually held, the conclusion stands: there
are no basket spikes to enter on; carry income arrives as
a steady ~7.4% APR stream, harvested only by being always
on.

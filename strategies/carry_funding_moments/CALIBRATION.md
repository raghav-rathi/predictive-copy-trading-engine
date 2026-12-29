# carry_funding_moments — Calibration (batch 80)

## Question
The always-on basket carry earns ~5.25% net APR at the
assumed 2% spot drag (batch 79), but an average says
nothing about shape. Is hourly funding income a steady
drip, or is it concentrated in a small share of spike
hours that an always-on book must be present for (and
that a gated/timed book would mostly miss)? Batch 77
found gated entry selects 1h spikes; this unit measures
the underlying distribution directly.

## Gate (pre-registered, before running)
PASS iff the basket's top-decile income share — the
share of total (net) funding income contributed by the
highest-funding 10% of hours — is < 50%, i.e. income is
not spike-dependent. Per-coin shares are reported
honestly either way (HYPE is expected to be spikier);
the gate is on the basket only and is not retuned after
seeing results.

## Method
Window t in [1773525600000, 1798552800000)
(2026-03-14T22:00Z to 2026-12-29T14:00Z exclusive), 1h
funding from the local cache, aligned on common hours
for BTC/ETH/HYPE. Basket hourly rate = mean of coin
rates (equal $10k notional per coin). For each coin and
the basket, over hourly rates: mean, std (population,
ddof=0), skewness (m3 / m2^1.5) and excess kurtosis
(m4 / m2^2 - 3) from population central moments,
quantiles at 1/5/25/50/75/95/99% (linear interpolation),
top-decile and top-1% income shares (sum of the largest
ceil(frac x n) hourly rates divided by the net sum of
all hourly rates; negatives therefore raise the share
relative to a gross-positive denominator — stated, not
hidden), share of hours with negative funding, and the
longest run of consecutive negative-funding hours.
Rates are fractions of notional per hour; income shares
are notional-invariant.

## Limitations
Distribution anatomy of one ~9.5-month funding climate
including the rich mid-2026 regime; moments (especially
kurtosis and top-1% share) are dominated by the tail
and will not repeat exactly. Funding-only: no basis
PnL, no spot drag in the shares (a constant drag shifts
every hour equally and would mechanically raise
concentration of net income — the gross-funding shape
is what is being measured). Hourly rates are treated
as the income stream; intra-hour funding mechanics are
out of scope. Same carry book as prior units — a
distribution study, not new alpha.

Result: PASS — basket top-decile income share 20.9%
< 50%. See BACKTEST.md (gate above was fixed first).

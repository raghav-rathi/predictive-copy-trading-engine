# carry_entry_cost_amortization — Calibration (batch 80)

## Question
Batch 79 showed the always-on basket carry clears the
4.5% gate only up to a 2.75%/yr spot-leg drag (net APR
~5.25% at the assumed 2% drag). That accounting spreads
one round trip over the whole ~9.5-month window. How long
must a position actually be held before cumulative net
funding repays the one-off entry+exit cost — and how
badly does that breakeven hold depend on the entry day?

## Gate (pre-registered, before running)
PASS iff, for the basket under the maker-haircut cost
model (9bp round trip), the median breakeven hold over
all entry days is < 14 days AND the p90 breakeven hold
is < 60 days. Breakeven quantiles are taken over entry
days with positive daily net accrual (see Method);
entry days with non-positive accrual never break even
at that day's rate, are counted in the >30d / >90d
shares, and are reported separately — if they are
numerous enough to matter, that is stated next to the
verdict rather than hidden by the quantile definition.
Thresholds are not retuned after seeing results.

## Method
$10k notional per coin ($30k basket: BTC/ETH/HYPE),
delta-neutral funding carry, window
t in [1773525600000, 1798552800000)
(2026-03-14T22:00Z to 2026-12-29T14:00Z exclusive), 1h
funding from the local cache, aligned on common hours.
Basket hourly rate = mean of coin rates (equal notional).

Entry days: the aligned hours are partitioned into
consecutive non-overlapping 24h blocks from the window
start (trailing partial block dropped); each block is
one possible entry day. Daily net accrual for an entry
day = that block's 24h funding minus one day of spot
drag at 2%/yr (drag rate per day = 0.02 x 24/8760, as a
fraction of notional). Breakeven hold (days) = one-off
round-trip cost / daily net accrual, both as fractions
of notional, under three cost models: taker 11bp,
maker-naive 3bp, maker-haircut 9bp round trip (bp of
notional, same convention as batch 79). Non-positive
daily accrual => breakeven is infinite (never). Report
per cost model, basket and per coin: median / p10 / p90
breakeven over positive-accrual entry days, share of
ALL entry days with breakeven > 30d and > 90d (infinite
counts in both), and the non-positive share.

Secondary diagnostic (not gated): realised breakeven —
for each entry block start, the actual number of days
until cumulative net funding from that start first
covers the round-trip cost, right-censored at the
window end. This checks the one-day-rate extrapolation
against what holding would actually have done.

## Limitations
The headline breakeven extrapolates a single entry
day's funding rate forward indefinitely; funding is
autocorrelated but mean-reverting, so a rich entry day
flatters and a poor entry day penalises the estimate —
the realised diagnostic bounds that error. Funding-only
accounting: no basis PnL, no liquidation/margin model,
spot drag a constant 2%/yr (batch 79 showed the gate
headroom over that assumption is only 0.75pp). One
~9.5-month funding climate. Same carry book as prior
units — an entry-cost amortisation study, not new alpha.

Result: PASS — basket maker-haircut median breakeven
5.3d < 14d and p90 17.8d < 60d (10.4% of entry days
non-positive accrual, reported in BACKTEST.md; gate
above was fixed first).

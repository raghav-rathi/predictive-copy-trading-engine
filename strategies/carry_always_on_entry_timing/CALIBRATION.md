# carry_always_on_entry_timing — Calibration (batch 79)

## Question
Batch 78 showed always-on basket carry earned 5.25% net APR
over one ~9.5-month window. How much of that is entry-date
luck? If an investor had started the same always-on book on
any given day and held 60 or 90 days, what distribution of
net APR would they have drawn?

## Gate (pre-registered, before running)
PASS iff median 60d net APR >= 4.5% (the ledger carry gate)
AND p10 60d net APR > 0%. The 90d distribution is reported
honestly either way; thresholds are not retuned after seeing
the numbers.

## Method
$10k notional per coin ($30k basket: BTC/ETH/HYPE),
delta-neutral funding carry over window t in
[1773525600000, 1798466400000) (2026-03-14T22:00Z to
2026-12-28T14:00Z exclusive). Entry at every start offset
stepped daily (24h) from the window start; fixed horizons
60d (1,440h) and 90d (2,160h); only starts whose full
horizon lies inside the window are counted. Per start:
funding income (hourly basket-mean rate x $30k, summed over
the hold) minus 2%/yr spot drag on $30k while deployed
minus one 9bp round trip (maker-haircut, primary; 11bp
taker median reported as sensitivity), annualised as net
APR on $30k over the horizon. Per horizon: n starts,
median/mean/p10/p25/p75/p90/min/max APR (numpy linear-
interpolation percentiles), fraction of starts with APR
>= 4.5%, fraction <= 0, best/worst start dates. Starts
overlap heavily (daily steps, 60-90d holds), so the
distribution describes entry-date sensitivity within this
one funding climate, not independent draws.

## Limitations
Funding-only accounting: no perp/spot basis PnL, no
liquidation or margin modelling, no borrow/spot-acquisition
frictions beyond the 2%/yr drag, fills assumed at notional
with the bp cost model. One ~9.5-month funding climate that
includes the rich mid-2026 regime; overlapping starts share
most of their hours, so percentiles are descriptive, not
confidence intervals, and the effective sample is far
smaller than the start count. Same carry book as prior
units — an entry-timing robustness check, not new alpha,
nothing double-counted.

Result: PASS — median 60d net APR 5.60% >= 4.5% and p10
60d 2.26% > 0% (90d median 6.09%). See BACKTEST.md (gate
above was fixed first).

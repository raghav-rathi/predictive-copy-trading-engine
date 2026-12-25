# carry_funding_extreme_events — Calibration (batch 76)

## Question
When basket funding prints an extreme hour (> 0.01%/h, i.e.
> 87.6% APR annualised), does the elevation persist long
enough to trade — enter carry on the spike and harvest the
following days — or does it snap back within hours, so the
spike is only harvestable by a book that was already on?
Same question, mirrored, for extreme negative hours
(< −0.01%/h), where an always-on book is paying.

## Gate (pre-registered, before running)
PASS iff mean basket funding APR over the 72h after a
positive extreme hour retains >= 50% of the mean
extreme-hour APR (persistence is tradeable). FAIL means
extreme funding mean-reverts too fast to enter on.
Threshold fixed before any batch-76 run; not tuned after.

## Method
Hourly funding, window t in [1773525600000, 1798207200000),
BTC/ETH/HYPE aligned on common timestamps; basket rate =
mean across coins each hour. Positive extreme: basket rate
> 0.0001/h; negative extreme: < −0.0001/h (strict).
Reported per sign: count and share of hours, clustering
(share of extremes with another same-sign extreme within
±24h), mean extreme-hour APR, and mean basket APR over the
next 24h and 72h after the extreme hour (hours i+1..i+24 /
i+1..i+72; the extreme hour itself excluded; events without
a full forward window are excluded from forward means and
counted). Unconditional basket APR over all hours is the
baseline. Always-on carry accounting as batch 62
($10k/coin, short perp + long spot); funding-income
diagnostic only, spot leg/drag not modelled, no
spike-entry trades simulated.

## Limitations
Extremes cluster, so forward windows overlap and the same
hot episode is counted many times — means are descriptive,
not independent-event statistics. The 50% retention bar is
deliberately hard: extreme hours annualise above 87.6% APR,
so passing requires > ~44% APR sustained for 72h. Basket
mean can hide a single-coin spike (or be diluted by calm
coins); this tests the basket book actually held, not
single-coin spike trading.

Result: FAIL — zero basket extreme hours in either direction; retention undefined. See BACKTEST.md.

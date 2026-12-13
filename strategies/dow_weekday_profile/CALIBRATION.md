# Dow weekday profile — Calibration

## Gate (pre-registered, before running)

Question: is `day_of_week_effect` a broad calendar effect, or
is it just the Thursday short leg carrying a Monday long leg?
Trades are bucketed by **entry weekday (UTC, from `entry_t`)**.
Structural fact known before running: dow by construction only
enters Mondays (long, executed Mon 00:00 UTC) and Thursdays
(short, executed Thu 00:00 UTC), so at most 2 weekdays can be
net-positive and the ex-Thursday book is exactly the Monday
leg. The gate below is applied as registered regardless; if
it fails on breadth, that is itself the finding (the shipped
strategy is a two-leg calendar bet, not a broad weekday effect).

**PASS (broad calendar effect) only if BOTH hold** under the
primary maker-haircut 9bp RT cost model:

1. **ex-Thursday dow book net-positive** (dow trades whose
   entry weekday != Thursday sum to > $0), AND
2. **≥3 entry weekdays net-positive** for dow.

Anything else is FAIL (Thursday carries it / not broad),
reported as-is. Thursday's share of dow net is reported
either way. The taker 11bp model is a sensitivity read only
and cannot flip the verdict. `hammer` per-entry-weekday is a
control (no calendar construction; its profile shows what an
unconstrained weekday split looks like on the same window).
No threshold was tuned after seeing numbers; this gate
section was written before the runner was executed.

## Method / honesty notes

- Same pooled book as `winner_coin_split`: dow+hammer signal
  frames on `data/candles/{BTC,ETH,HYPE}_1h.csv`, window
  [1773525600000, 1797170400000) (2026-03-14 22:00 →
  2026-12-13 14:00 UTC excl.), cascade_filter_v2 risk configs
  (maker-haircut 9bp RT primary, taker 11bp sensitivity), $10k
  per (slug, coin) sub-book, `winner_placebo.placebo.combine_results`
  for pooled Sharpe/maxDD, warmups from each underlying.
- Per-weekday / ex-Thursday / Thursday-only numbers are a
  **diagnostic partition of the same closed trades** — weekday
  nets sum to each slug's net (checked in-run); ex-Thursday
  and Thursday-only are complementary partitions. Never
  double-count subsets as separate books.
- Entry weekday is UTC. A trade held across midnight still
  counts under its entry day; this profiles entry timing,
  not PnL accrual by day.
- In-sample diagnostic on selection-biased winners (selection
  correction failed, batch 62): any verdict here describes
  concentration, it does not confirm edge. Forward paper is
  the arbiter.

Result: **FAIL** — ex-Thursday dow book net-positive
(+$1,106.98 / 114 trades, PF 1.19, the Monday leg) but only
2/7 entry weekdays net-positive (Mon, Thu — the only two dow
can populate by construction), so the ≥3-weekday breadth
condition fails structurally. Thursday share of dow net:
84.7% (+$6,145.38 / 117 trades, PF 2.27), haircut model;
taker agrees (86.8%). Hammer control: 5/7 weekdays positive,
Saturday 60% of hammer net. See BACKTEST.md.

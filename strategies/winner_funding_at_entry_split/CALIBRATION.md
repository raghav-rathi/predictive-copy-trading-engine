# winner_funding_at_entry_split — Calibration (batch 80)

## Question
Does the pooled dow+hammer book only work in one funding regime?
For each pooled closed trade, the funding rate of its coin at the
entry hour (data/funding/{COIN}_1h.csv, exact t == entry_t; if
absent, last rate at or before entry within 1h, else excluded and
counted). Splits: (1) by funding sign (positive / negative / zero
if any), (2) by funding-rate tercile (by trade count), (3) by
whether the trade side receives or pays funding at entry (long
pays when funding > 0, short receives; mirrored when funding < 0;
zero = neutral). Per bucket: trades, win%, net, PF, expectancy.
Also: total funding that WOULD have accrued over each trade's
hold if funding were charged — sum of hourly rates with
entry_t < t <= exit_t, signed PnL = -sum*notional for longs,
+sum*notional for shorts, notional = entry_px*qty — vs actual
net (the book runs use_funding=False, so this is a hypothetical
drag/credit). Cross-check: batch 66 funding_cost_audit found
-0.34bp/trade drag; direction and rough magnitude should agree.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff both funding-sign buckets (positive and negative) have
positive expectancy AND each has >= 30 trades. Fails closed if
either bucket is missing or <30 trades. Thresholds fixed before
any batch-80 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_gain_to_pain_ratio (cascade_filter_v2 configs verbatim,
use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1798552800000), coins
BTC/ETH/HYPE 1h. Funding cache is local CSV only, no network.
Diagnostic only, same trades; the counted print is the
dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted.

## Limitations
In-sample selected book (selection caveat, Bonferroni p~0.75 from
batch 62 stands; forward OOS contradicts it) — diagnostic, not
new alpha. Entry-hour funding is a regime label, not the funding
actually paid over the hold (reported separately). Funding sign
correlates with trend/crowding, so a sign split is not causal.
Accrual convention (entry_t, exit_t] with entry notional held
constant approximates Hyperliquid hourly funding on mark notional.

Result: PASS — positive-funding exp $18.33 (309 trades),
negative-funding exp $54.21 (59 trades), haircut. See BACKTEST.md.

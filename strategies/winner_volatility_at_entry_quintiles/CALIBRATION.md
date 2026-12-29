# winner_volatility_at_entry_quintiles — Calibration (batch 80)

## Question
Is the pooled dow+hammer book's net concentrated in high-volatility
entries? For each pooled closed trade, realized volatility of its
coin over the trailing 72h before entry: stdev (ddof=1) of the 72
hourly log returns ln(c_i/c_{i-1}) for bar times in
[entry_t-72h, entry_t), annualized as raw_hourly_stdev*sqrt(24*365)
(annualization is a constant scale; quintile membership is
identical raw or annualized). Trades sorted by this vol and split
into quintiles by trade count (near-equal counts, stable order on
ties). Per quintile: trades, win%, net, PF, expectancy, vol range.
This is volatility, NOT volume: winner_volume_gate FAILed in
batch 64 (48% retained); volatility_regime_gate PASSed in batch 62
(retains 70% net). This unit asks the concentration question, not
the gate-retention question.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (a) top-vol quintile (Q5) net < 60% of total net
(of trades with a full 72h trailing window), AND (b) at least 3 of
5 quintiles have positive expectancy. Fails closed if <30 trades
have a full trailing window or total net of included trades <= 0
(share undefined/meaningless). Thresholds fixed before any
batch-80 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_gain_to_pain_ratio (cascade_filter_v2 configs verbatim,
use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1798552800000), coins
BTC/ETH/HYPE 1h. Candle cache starts at the window start, so
trades entered in the first ~73h lack a full trailing 72h and are
excluded from quintiles (count and their net reported; gate is on
included trades). Diagnostic only, same trades; the counted print
is the dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted.

## Limitations
In-sample selected book (selection caveat, Bonferroni p~0.75 from
batch 62 stands; forward OOS contradicts it) — diagnostic, not
new alpha. Quintiles pool three coins with different vol scales
(HYPE structurally more volatile), so Q5 may be partly a coin
proxy; per-quintile coin mix is reported. Trailing vol is known
at entry (no lookahead), but quintile cutoffs are full-sample, so
this is concentration anatomy, not a tradeable vol filter.
~74 trades/quintile: expectancy signs are noisy.

Result: PASS — Q5 share 18.8% < 60%, 5/5 quintiles positive
(haircut). See BACKTEST.md.

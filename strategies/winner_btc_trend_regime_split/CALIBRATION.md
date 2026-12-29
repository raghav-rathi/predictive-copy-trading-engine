# winner_btc_trend_regime_split — Calibration (batch 80)

## Question
Does the pooled dow+hammer book make money in both BTC trend
directions, or only one? Pooled closed trades bucketed by BTC
trend regime at trade ENTRY: BTC trailing-30d return (from the
candle cache) > +5% = up, < -5% = down, else flat. Per regime:
trades, win%, net, PF, expectancy. Entries in the first 30 days
of the window have no 30d lookback in cache and are bucketed
"unknown" — reported, not gated, and never clamped to a shorter
lookback.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff both up and down regimes have positive expectancy with
>=30 trades each (haircut). Flat reported, not gated. Fails closed
if either gated regime has <30 trades. Thresholds fixed before
any batch-80 run; not tuned after.

## Prior
trend_regime_gate FAILED in batch 63 (EMA200 alignment not shared
between the two winners). This unit is the diagnostic counterpart:
it asks whether the pooled book's expectancy is regime-dependent
at all, rather than proposing a gate to trade on. A FAIL here
would corroborate batch 63; a PASS would say the book earns in
both directions even though EMA200 alignment doesn't separate the
winners.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_gain_to_pain_ratio (cascade_filter_v2 configs,
use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1798552800000).
Diagnostic only, same trades; the counted print is the dow+hammer
re-run extended 1 day from batch 79, not new alpha, and this
diagnostic is not double-counted.

## Limitations
In-sample selected book (selection caveat, Bonferroni p~0.75 from
batch 62 stands; forward OOS contradicts it) — diagnostic, not new
alpha. The +/-5% / 30d regime definition is one arbitrary cut;
adjacent thresholds could flip a bucket's sign. Regime is stamped
at entry only — a trade held through a regime flip keeps its entry
label. BTC is the regime proxy even for ETH/HYPE trades. The
unknown bucket (first 30 days) is excluded from the gate, so the
gate never sees the window's opening stretch.

Result: PASS — up expectancy $5.52 (122 trades), down $23.63 (110),
haircut; unknown bucket holds 42% of net. See BACKTEST.md.

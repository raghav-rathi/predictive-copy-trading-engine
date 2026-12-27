# winner_calmar_ratio — Calibration (batch 78)

## Question
What is the Calmar ratio (annualized return / max drawdown %)
of the pooled dow+hammer book on a stated capital base, and
how much of the window is spent underwater?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff Calmar >= 1.0. Fails closed if <30 pooled trades or
max drawdown is zero (Calmar undefined). Threshold fixed
before any batch-78 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_sprt_forward (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window
t in [1773525600000, 1798380000000). Daily pooled net PnL by
exit day (UTC), zero-filled for days with no closes inside the
window (289 daily buckets, 2026-03-14..2026-12-27 UTC).
Equity curve on $30k starting capital (3 books x $10k, stated
explicitly). Annualized return =
(total net / capital) * (365 / window_days), window_days =
287.67. Max drawdown = largest peak-to-trough decline of the
daily equity curve, % of peak equity (and $). Calmar =
ann return / maxDD%. Sterling-style sensitivity =
ann return / (maxDD% + 10%). Underwater share = fraction of
days closing below the running peak. Diagnostic only, same
trades; the counted print is the dow+hammer re-run extended
1 day, not new alpha, and this diagnostic is not
double-counted.

## Limitations
Daily-close drawdown understates intraday drawdown. The $30k
capital base drives both ann return and DD% — a smaller base
flatters return and worsens DD% (Calmar is not base-invariant
once DD is measured off peak equity including profits).
Annualization is simple, not compounded, over a 287.67-day
window. In-sample selected winners (Bonferroni p~0.75, batch
62; forward OOS cum -$1,180.22, n=16): a high in-sample
Calmar is exactly what selection produces.

Result: PASS — Calmar 6.70 >= 1.0. See BACKTEST.md.

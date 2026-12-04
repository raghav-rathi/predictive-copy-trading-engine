# Permutation Entropy Regime Filter — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| PE window | 60 bars of log returns (57 patterns) | The spec: rolling 60-bar window, ordinal patterns m=4. |
| Pattern order | m=4 (24 patterns) | Bandt & Pompe standard; 24 patterns is the largest order with enough samples per 60-bar window. |
| Entry threshold | PE < 0.75 | The spec: trade only in structured regimes. |
| Exit threshold | PE > 0.85 | The spec: exit when the regime turns noisy; hysteresis vs the 0.75 entry. |
| EMA cross | EMA(12) / EMA(26) | The spec: standard MACD-length fast/slow pair. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 70 | 60-bar PE window + margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped PE<0.75 / exit>0.85** | **0** | **—** | **0.00** | **—** | **0.00** |
| Alt PE<0.90 / exit>0.95 | 48 | 22.9% | -1296.24 | 0.47 | 415.13 |
| Alt gate-off PE<1.00 | 667 | 33.6% | -76.36 | 1.00 | 5543.94 |

The 0.90 alternate barely opens the gate (48 trades in 8.7
months) and loses badly (PF 0.47, 22.9% win): the few bars
where PE dips under 0.90 are not clean-trend bars, they are
noise excursions. The gate-off alternate (pure EMA 12/26
cross, 667 trades) is a $76 scratch at PF 1.00 — the
underlying cross has no edge either. Opening the gate does not
reveal a hidden winner; it reveals that neither the filter nor
the entries carry an edge on this window. Neither alternate
was adopted.

## Spec decisions / ambiguities

1. **Thresholds taken as written.** PE < 0.75 / > 0.85 come
   from the spec, not from the hourly-crypto PE distribution
   (mean 0.936, min 0.834 across the window). The shipped
   result is therefore a finding about the threshold, reported
   as-is, not a reason to re-pick it.
2. **PE window = 60 returns, 57 patterns.** Each bar's PE uses
   the 57 ordinal patterns inside the trailing 60 log returns;
   the first valid PE is bar 59. Counts come from one-hot
   encoding + cumulative-sum difference (no per-bar loop).
3. **Ties break by position.** Equal returns in a 4-window get
   ranks by stable argsort order. On flat bars this yields
   pattern 0123 (PE 0); it does not matter in practice because
   flat bars never coincide with an EMA cross.
4. **Entries are edge-based.** Only the EMA-cross bar can
   enter, and only while PE < 0.75 on that bar. A cross that
   happens while PE is high is missed permanently — there is
   no re-entry while the cross persists.
5. **Exit on PE > 0.85 is level-based.** Any bar with PE above
   0.85 exits an open position, even without an EMA cross.

## What the exits actually did

Shipped run: no trades, no exits. The gate never opened, so
the exit logic was never exercised on real data. On the
gate-off alternate (667 trades), the exit mix is not reported
here because it is not the shipped config; the point stands
that the EMA cross alone is a coin flip.

No bug fixes requiring re-runs, no PnL-selected tuning.

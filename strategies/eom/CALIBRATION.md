# Ease of Movement — Calibration

## Spec corrections found during implementation

None that change the shipped config. Two points worth
recording:

1. **First-bar EOM_raw is NaN, not 0.** The spec defines
   distance as `mid[i] - mid[i-1]`; bar 0 has no previous
   midpoint, so its raw value is undefined. The
   implementation leaves it NaN (the EMA's min_periods=14
   keeps the smoothed series NaN until 14 valid raw values
   exist, and the cross helpers treat NaN as no signal).
   The guards in the spec cover only the zero-range and
   zero-volume cases, which are set to exactly 0.
2. **EMA seeding follows `strategies.base.ema`** (pandas
   ewm, adjust=False, min_periods=14): the first valid raw
   value seeds the EMA. No separate warmup seeding was
   added; WARMUP=30 bars covers the 14-bar EMA warmup
   with margin.

No parameter was tuned to PnL. EMA 14, the zero-cross
rule, and the house risk config are exactly as specified.

## Diagnostic: raw vs smoothed EOM (diagnostic only)

Same Hyperliquid 1h data and window as BACKTEST.md
(BTC/ETH/HYPE, pinned batch-50 window 2026-03-14 22:00
UTC → 2026-11-29 14:00 UTC), same costs/sizing/stop/
trail/max hold. The raw variant trades zero-crosses of
EOM_raw instead of the EMA(14)-smoothed EOM. The shipped
config stays the smoothed version regardless.

| Variant | Coin | Crosses | Trades | Win% | Net $ | PF |
|---|---|---|---|---|---|---|
| Smoothed (shipped) | BTC | 964 | 963 | 21.6% | -$8,276 | 0.53 |
| Smoothed (shipped) | ETH | 992 | 989 | 24.0% | -$6,418 | 0.69 |
| Smoothed (shipped) | HYPE | 979 | 977 | 28.8% | -$3,743 | 0.84 |
| Raw | BTC | 2,800 | 2,781 | 27.3% | -$9,871 | 0.46 |
| Raw | ETH | 2,851 | 2,831 | 28.7% | -$9,588 | 0.55 |
| Raw | HYPE | 2,567 | 2,553 | 34.5% | -$8,912 | 0.58 |

- The raw EOM flips sign on ~30-34% of bars relative to
  the smoothed series (sign disagreement 0.30-0.34), so
  it crosses zero roughly 3x as often and trades ~2.9x
  as often.
- Smoothing cuts churn and loses less on every coin
  (BTC -$8,276 vs -$9,871; ETH -$6,418 vs -$9,588;
  HYPE -$3,743 vs -$8,912), but the smoothed version
  still loses heavily on all three coins. Smoothing is
  damage control, not an edge: it removes whipsaw trades
  that were even worse, and the remaining ~965 crosses
  per coin are still mostly noise.
- The raw variant's higher win rate (27-35% vs 22-29%)
  with a lower profit factor shows its wins are smaller
  relative to its losses -- more, shorter, choppier
  trades.

## Verdict

Keep the shipped config (EMA-14 smoothed zero-cross) as
specified. The diagnostic confirms the smoothing choice
is the better of the two, but neither version is close
to break-even, so there is nothing here to tune toward.

## Audit

- **Lookahead audit:** no lookahead found. EOM_raw uses
  only the current and previous bar; the EMA is causal;
  crosses compare the current bar to the previous bar.
  The truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on the
  frame truncated at j.
- **Tests:** 15/15 pass (`python3 -m unittest
  strategies.eom.test_eom`).
- **Runners agree:** `strategies/eom/run_backtest.py`
  and `scripts/run_pinned_backtest50.py eom` produce
  identical per-coin metrics (trades, win rate, net PnL,
  Sharpe, MaxDD, expectancy, PF, fees) to full printed
  precision.
- **No parameter was tuned to PnL.**

# Yang-Zhang Volatility Expansion — Calibration

No parameter was tuned to PnL. Vol window stays 20, vol SMA
stays 60, EMA(20), 2xATR stop, 3xATR trail, 72-bar max hold --
all fixed before any backtest was run. No sensitivity sweeps
were run: the brief fixes the parameters and forbids tuning,
so there is nothing to sweep for. This file documents the
spec corrections and implementation choices found while
building the strategy, so a later reader does not have to
re-derive them.

## Spec corrections found during implementation

- **k follows the window n.** The Yang-Zhang constant is
  k = 0.34 / (1.34 + (n+1)/(n-1)) where n is the averaging
  window. `yang_zhang_k(n)` is evaluated at the passed
  `vol_window`, so the shipped n = 20 gives
  k = 0.34 / (1.34 + 21/19) = 0.13904433921653034. The unit
  tests exercise the estimator with vol_window=3, where
  k = 0.34 / (1.34 + 4/2) = 0.10179640718562875, and the
  hand-computed test values use that k. An early draft of
  the tests used the n=20 k with a 3-bar window and failed;
  the implementation was correct and the test constants
  were wrong -- this is now pinned by
  `test_k_constant_hand_computed` (checks k for n=20 and
  n=10) and by the hand values in the vol tests.
- **Bar-0 overnight term is NaN.** The overnight term needs
  the previous bar's close, which does not exist for bar 0.
  With `min_periods=vol_window` on the rolling means, the
  overnight mean -- and therefore yz_vol -- first becomes
  valid at bar 20, one bar later than the Garman-Klass vol
  (bar 19, no shifted term). WARMUP=80 covers it; no
  trading impact. The alternative (filling bar 0's
  overnight term with 0) would understate the first
  window's variance and was not used.
- **The Rogers-Satchell term cannot go negative.** RS =
  ln(H/C)*ln(H/O) + ln(L/C)*ln(L/O) is a sum of products of
  same-sign logs (H >= C, H >= O; L <= C, L <= O), so it is
  >= 0 in exact arithmetic. The per-bar clip at >= 0 is
  therefore a no-op for RS and for the two squared terms;
  it is kept anyway for parity with the Garman-Klass build
  and for float safety, and the total variance is clipped
  at >= 0 before the square root per the brief.
- **No annualization.** The brief fixes the raw per-bar vol
  scale (same as GK/Parkinson in this repo) so the SMA
  comparison is apples-to-apples. Annualizing by sqrt(8760)
  would scale yz_vol and its SMA identically and change no
  signal, so this is a presentation choice, not a trading
  one.
- **The EMA(20) trend gate is a same-bar level test, not a
  fresh cross** (same as the GK build). Requiring a fresh
  EMA cross as well would be a different (stricter)
  strategy. A vol contraction exits both sides.

## Audit

- **Lookahead audit:** no lookahead found. Each variance
  term is a per-bar function of that bar's OHLC plus the
  previous bar's close (known by bar i); yz_vol is a causal
  20-bar rolling mean; the SMA and EMA are causal; entries
  are crossed_above on yz_vol vs its SMA. The truncation
  test (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether computed
  on the full frame or on the frame truncated at j.
- **Source check:** the Yang-Zhang construction (overnight
  + k-weighted open-to-close + (1-k)-weighted
  Rogers-Satchell, k as above, 20-bar average, square
  root) matches the cited LuxAlgo / Wickra references.
  The zero-overnight sanity test
  (`test_yz_vol_zero_overnight_matches_weighted_rs_oc`)
  confirms the estimator reduces to the k-weighted
  open-to-close / Rogers-Satchell blend when there are no
  overnight gaps, linking it to the sibling estimators.
- **Tests:** 12/12 pass (`python3 -m unittest
  strategies.yang_zhang.test_yang_zhang`).
- **Runner agreement:** `strategies/yang_zhang/run_backtest.py`
  and `scripts/run_pinned_backtest50.py yang_zhang` produce
  identical per-coin and combined numbers (423 trades,
  combined net -$2,467.20, fees $3,056.82).

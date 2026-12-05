# Roofing Filter

Roofing Filter (John Ehlers, Cycle Analytics for Traders,
2013, ch. 7 / "Predictive Indicators" Code Listing 2): a
two-pole high-pass filter (48-bar cutoff) on the median price
removes slow drift, and a 10-bar SuperSmoother removes
high-frequency noise. The combination is a bandpass that
isolates the cyclic component of price — the "roof" over the
cycle. The trade is the zero-cross of the filtered output.

## Rules

- **Input price:** P = (H+L)/2.
- **High-pass (two-pole, 48 bars):** alpha1 =
  (cos(0.707*360/48) + sin(0.707*360/48) - 1) / cos(0.707*360/48);
  HP_t = (1-alpha1/2)^2 * (P_t - 2P[t-1] + P[t-2])
  + 2(1-alpha1)*HP[t-1] - (1-alpha1)^2*HP[t-2].
- **SuperSmoother (10 bars):** a1 = exp(-1.414*pi/10),
  b1 = 2*a1*cos(1.414*180/10); c2 = b1, c3 = -a1^2,
  c1 = 1 - c2 - c3; Roof_t = c1*(HP_t + HP[t-1])/2
  + c2*Roof[t-1] + c3*Roof[t-2].
- **Long entry:** Roof crosses above 0, first bar only
  (edge-based).
- **Short entry:** Roof crosses below 0, first bar only.
- **Long exit:** Roof crosses below 0 (the short-entry bar).
- **Short exit:** Roof crosses above 0 (the long-entry bar).
- Always-in flip system: the exit of one side is the entry of
  the other, so the harness flips the position on the same bar
  (exit at bar i+1 open, then entry at bar i+1 open).
- The harness risk layer's 2xATR stop / 2.5xATR trail also
  applies. Max hold 120 bars.
- Warmup 120 bars (HP(48) + SuperSmoother(10) settle well
  inside 120 bars).

All computation is causal: every value on bar i uses prices
through bar i only. All angles are in degrees.

## Sources

- Roofing Filter (Ehlers, Cycle Analytics for Traders ch. 7):
  https://docs.wickra.org/Indicators/Indicator-RoofingFilter
- John Ehlers, Cycle Analytics for Traders (2013).

## Files

- `indicators.py` — two-pole HP(48) + SuperSmoother(10) + ATR(14)
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_ehlers_roofing_filter.py` — 18 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/ehlers_roofing_filter -v
python3 strategies/ehlers_roofing_filter/run_backtest.py
```

## Verdict

NET NEGATIVE — an honest loser: -$5,128.03 combined on 1,470
trades (Sharpe -1.04, MaxDD -27.0%, PF 0.91). HYPE is the only
positive coin (+$2,069.18, PF 1.10); BTC (-$4,109.46, PF 0.75)
and ETH (-$3,087.75, PF 0.83) both lose badly, and both legs
lose in near-equal measure (longs -$2,636.89, shorts
-$2,491.14). The zero-cross of a bandpassed price is a
lagging, whipsaw-prone trigger at 1h — it flips ~5.5 times a
day per coin and pays $9,696.60 in fees to do it. See
BACKTEST.md. One window, three coins, no walk-forward.

Paper only, no live execution.

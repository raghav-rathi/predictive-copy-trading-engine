# Wilder Swing Index (ASI Breakout)

J. Welles Wilder's Swing Index and Accumulative Swing Index
(ASI) from "New Concepts in Technical Trading Systems" (1978).
The ASI accumulates the per-bar Swing Index; a trend is
confirmed when the ASI breaks out of its recent swing range.

## Rules

- **Swing Index:** per Wilder,
  `SI = 50 * [(C-Cy) + 0.5*(C-O) + 0.25*(Cy-Oy)] / R * K / T`
  with `A=|H-Cy|`, `B=|L-Cy|`, `C=|H-L|`, `D=|Cy-Oy|`,
  `R = A-0.5B+0.25D` if `A>=max(B,C)`, `B-0.5A+0.25D` if `B>=C`,
  else `C+0.25D`, and `K=max(A,B)`.
- **T (limit move):** crypto has no exchange limit move, so
  `T = 3 x ATR(14)`, rolling per coin. This is a documented,
  explicit choice: T only scales SI/ASI, it never changes the
  sign of SI or the timing of ASI swing breaks.
- **ASI:** cumulative sum of SI (starts at 0; bar 0 is NaN,
  flat bars give SI 0 where R == 0).
- **Long entry:** ASI breaks above its prior 20-bar swing high
  (edge) AND close above EMA(20).
- **Short entry:** ASI breaks below its prior 20-bar swing low
  (edge) AND close below EMA(20).
- **Long exit:** ASI breaks below its prior 20-bar swing low.
- **Short exit:** ASI breaks above its prior 20-bar swing high.
- Entries are edge-based: one entry per breakout.
- The harness risk layer's 2xATR stop / 2.5xATR trail also applies.
  Max hold 120 bars.
- Warmup 60 bars (ATR(14) + EMA(20) + 20-bar ASI swing range).

All computation is causal: every value on bar i uses OHLC
through bar i only.

## Sources

- Swing Index (FinanceToolkit, after Wilder 1978):
  https://www.jeroenbouma.com/projects/financetoolkit/docs/technicals/swing-index

## Files

- `indicators.py` — SI / ASI / T = 3xATR(14) / EMA(20) / swing extremes
- `signals.py` — entry/exit booleans
- `risk.py` — batch-standard RiskConfig + WARMUP
- `test_swing_index.py` — 19 unit tests, synthetic data only
- `run_backtest.py` — local-cache backtest runner
- `BACKTEST.md` — shipped backtest results
- `CALIBRATION.md` — parameter choices + sweep

## How to run

From the repo root:

```
python3 -m unittest discover -s strategies/swing_index -v
python3 strategies/swing_index/run_backtest.py
```

## Verdict

MODEST WIN on the shipped window: +$3,508.96 on 901 trades
(combined Sharpe 0.80, MaxDD -12.1%, PF 1.08). HYPE wins
(+$2,561.23, PF 1.17, Sharpe 1.28) and ETH wins (+$1,162.58)
while BTC scratches (-$214.84); the combined result is one
coin's win plus another's, not a shared edge, and the exit mix
is stop-heavy (819 of 901 trades end on the stop/trail). See
BACKTEST.md.

Paper only, no live execution.

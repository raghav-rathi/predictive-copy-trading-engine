# Ease of Movement (Richard Arms)

Richard Arms' Ease of Movement (EOM) measures how easily
price moves: a given midpoint move counts for more when it
happens on a small price range per unit of volume. The
strategy trades zero-crosses of the smoothed EOM.

## Mechanism

Per bar:

    mid[i]      = (H[i] + L[i]) / 2
    distance[i] = mid[i] - mid[i-1]
    EOM_raw[i]  = distance[i] * (H[i] - L[i]) / v[i]

`EOM_raw` is the classic Arms value: distance divided by
the box ratio `v / (H - L)`. A large midpoint move on a
narrow range with little volume gives a large positive
value (easy upward movement); the same move on heavy
volume gives a small value (the move took effort).

Guards: a zero-range bar (H == L) or a zero-volume bar
(v == 0) gives EOM_raw = 0, not inf/NaN. The first bar has
no previous midpoint, so EOM_raw is NaN there.

Smoothed EOM = EMA(14) of EOM_raw.

## Signals

    long_entry  -- smoothed EOM crosses above 0
    short_entry -- smoothed EOM crosses below 0
    long_exit   -- smoothed EOM crosses below 0
    short_exit  -- smoothed EOM crosses above 0

The harness executes a signal on bar i at bar i+1's open.
A cross requires a strict sign change between consecutive
bars, so a flat stretch sitting exactly at 0 does not
re-fire.

## Parameters (fixed, not tuned)

- EMA smoothing: 14 bars
- Risk (house standard): 2xATR hard stop, 3xATR
  chandelier trail, no take-profit target, 48-bar max
  hold, 1% equity risk per trade, 3x leverage cap,
  0.045% taker fee + 0.01% slippage per side
- WARMUP = 30 bars

## Files

- `indicators.py` -- EOM_raw, EMA(14) smoothed EOM, ATR(14)
- `signals.py` -- zero-cross entries/exits
- `risk.py` -- RiskConfig + WARMUP
- `run_backtest.py` -- pinned batch-50 window runner
- `test_eom.py` -- 15 network-free tests (synthetic data)
- `CALIBRATION.md` -- spec corrections + raw-vs-smoothed diagnostic
- `BACKTEST.md` -- results

## Source

Ease of Movement — Richard Arms,
https://www.investopedia.com/terms/e/easeofmovement.asp

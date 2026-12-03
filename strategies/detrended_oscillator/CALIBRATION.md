# Detrended Price Oscillator (DPO) — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| SMA / shift | 20 / 11 (20/2+1) | The textbook DPO: a 20-bar average centred on the current bar (StockCharts / Investopedia). |
| Entry | DPO crosses above/below 0 | The spec: the zero cross is the cycle turn. |
| Exit | opposite zero cross | The spec: hold exactly while DPO stays on its side of zero. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 40 | DPO is valid from bar 30 (SMA(20) shifted 11); 40 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped SMA(20), shift 11** | **1430** | **24.1%** | **-8758.10** | **0.81** | **9895.43** |
| Alt SMA(10), shift 6 | 2103 | 25.5% | -10961.15 | 0.82 | 12636.48 |
| Alt SMA(30), shift 16 | 1145 | 25.4% | -2567.47 | 0.93 | 8604.74 |

The faster alternate is worse (more whipsaws, more fees); the
slower alternate loses less (-$2,567 vs -$8,758) mostly by
trading less often (1,145 vs 1,430 trades) and paying $1,291
less in fees — but it still loses with PF 0.93, so slowing the
oscillator down does not create an edge, it only dilutes the
losing one. Neither was adopted: picking the slower DPO on
this window would be PnL-tuning a losing configuration.

## Spec decisions / ambiguities

1. **Zero is the only level.** No band around zero: a cross is a
   cross the moment DPO changes sign, even by a fraction of a
   cent. A hysteresis band would be a different strategy.
2. **Cross is strict.** A cross requires DPO strictly above 0 on
   bar i and at or below 0 on bar i-1 (and the mirror for cross
   down). DPO exactly 0 (e.g. a flat series) never crosses.
3. **SMA uses min_periods=n** (as in strategies/base.py sma);
   shifted back 11, DPO is NaN until bar 30; no entry can fire
   before then.
4. **Entry and exit are the same cross.** A long's exit is the
   short's entry signal on the same bar — the harness exits the
   old position and enters the new one on the next bar's open.
5. **No re-entry while DPO stays above 0.** Entries are
   edge-based: one entry per zero crossing.

## What the exits actually did

Shipped run (1,430 trades): 700 trades ended on the harness
stop / trail and 730 on the signal exit (the opposite zero
cross) — the most balanced exit mix in this batch, and it
still loses. The stop and the signal exit split the book
almost evenly, which means the loss is not an exit-timing
story: the zero-cross entries themselves lose on both sides
of the trade lifecycle.

No bug fixes requiring re-runs, no PnL-selected tuning.

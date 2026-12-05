# Price Momentum Oscillator — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 351 | 32.2% | -2874.80 | -1.59 | -36.0% | -8.19 | 0.81 |
| ETH | 369 | 30.6% | -1989.15 | -0.95 | -28.1% | -5.39 | 0.87 |
| HYPE | 354 | 36.7% | 3401.93 | 1.66 | -16.6% | 9.61 | 1.20 |
| **Combined** | **1074** | **33.1%** | **-1462.02** | **-0.19** | **-15.9%** | **-1.36** | **0.97** |

Total fees: $8,458.52.
Combined start equity: $30,000.00, end equity: $28,682.00.

Exit mix: BTC stop 248 / signal 103; ETH stop 277 / signal 92;
HYPE stop 247 / signal 107 — 772 stop exits vs 302 signal
exits overall. The PMO cross is slow enough that the 2xATR
stop usually fires first; the signal exit catches about a
quarter of trades. The trade count (1,074 — the most of the
three batch-56 strategies) is the story: the cross fires
~350 times per coin, and at $7.88 of fees per trade the
strategy needs a real edge just to stand still.

## Long / short split

| Side | Trades | Net $ |
|---|---|---|
| Long (BTC 175, ETH 184, HYPE 177) | 536 | -247.35 |
| Short (BTC 176, ETH 185, HYPE 177) | 538 | -1214.66 |

Entries are almost perfectly balanced (536 long / 538 short)
and both legs are near breakeven-to-negative. The long leg is
essentially flat (−$247) only because HYPE longs (+$3,183)
offset BTC longs (−$1,736) and ETH longs (−$1,694). The
short leg is worse (−$1,215), again HYPE-positive (+$219)
but BTC/ETH-negative. Nothing here separates cleanly by
side — the cross is symmetric and the losses are spread
evenly.

## Verdict

NEAR-BREAKEVEN — the closest to a pass of the three batch-56
strategies, and still a loser. −$1,462.02 combined (Sharpe
−0.19, MaxDD −15.9%, PF 0.97) on 1,074 trades. The shape is
familiar: HYPE carries (+$3,402, PF 1.20, Sharpe 1.66) while
BTC and ETH bleed, and the fee load ($8,459) exceeds the
entire net loss five times over. The slower-smoothing
alternate (CALIBRATION.md) is marginally less negative
(−$958) on 214 fewer trades, which suggests the cross is
too fast for 1h crypto — but it stays negative, so the
shipped config was fixed a priori and was not changed.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- HYPE-dependent: remove HYPE and the combined result is
  −$4,863.95 — the strategy loses outright on the majors.
- 1,074 trades is a churn problem, not an edge: gross PnL
  before fees is positive (+$6,996.50) and the strategy
  loses ONLY after fees — the signal is roughly breakeven
  and the fee load decides the outcome.
- BTC MaxDD −36.0% on a $10k start is the deepest single-coin
  drawdown of batch 56; the stop layer does not contain the
  whipsaw sequence on BTC.
- Funding is OFF in this run; shorts earn funding in reality,
  which would soften the short-leg loss slightly, and longs
  pay it.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).

# Supertrend (ATR) — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 155 | 29.7% | -2472.78 | -2.02 | -30.6% | -15.95 | 0.66 |
| ETH | 165 | 34.5% | -1532.57 | -1.09 | -21.8% | -9.29 | 0.81 |
| HYPE | 164 | 36.6% | 2425.22 | 1.52 | -11.6% | 14.79 | 1.28 |
| **Combined** | **484** | **33.7%** | **-1580.12** | **-0.41** | **-14.1%** | **-3.26** | **0.93** |

Total fees: $3,649.69.
Combined start equity: $30,000.00, end equity: $28,490.66.

Exit mix: BTC stop 152 / signal 3; ETH stop 162 / signal 3;
HYPE stop 163 / signal 1 — 477 stop exits vs 7 signal exits
overall. The flip exit almost never fires: the 2xATR stop sits
inside the 3xATR band, so price hits the stop long before it
can close through the band and flip the state. The strategy
is effectively "enter on the flip, exit on the stop".

## Long / short split

| Side | Trades | Net $ |
|---|---|---|
| Long (BTC 77, ETH 82, HYPE 82) | 241 | +1470.03 |
| Short (BTC 78, ETH 83, HYPE 82) | 243 | -3050.15 |

The long leg is net-positive (+$1,470, carried by HYPE
+$2,145) while the short leg loses on every coin except HYPE
(BTC shorts −$2,146, ETH shorts −$1,184). Entries are almost
perfectly balanced long/short — Supertrend flips both ways —
but the downside flips in this window were whipsaws: the
March–December 2026 tape fell hard, then chopped, and the
short entries kept firing into bounces that stopped out.

## Verdict

NET NEGATIVE — a clean loser, reported as-is. −$1,580.12
combined (Sharpe −0.41, MaxDD −14.1%, PF 0.93) on 484 trades.
The win rate (33.7%) and the stop-dominated exit mix say the
3.0-multiplier band is too slow for 1h crypto: by the time a
flip confirms, the move is mostly done, and the 2xATR stop
chops the position up in between. The multiplier-4.0 alternate
(CALIBRATION.md) is net-positive, which suggests the band
width — not the flip idea — is the weak knob, but the shipped
config was fixed a priori and was not changed on that basis.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- HYPE-dependent in the other direction: remove HYPE and the
  combined result is −$4,005.34 — the strategy loses on the
  two majors outright.
- The signal exit is vestigial (7 of 484 exits): the risk
  layer, not the indicator, decides almost every exit.
- BTC MaxDD −30.6% on a $10k start is the worst single-coin
  drawdown of the three batch-56 strategies so far; the stop
  layer does not contain the whipsaw sequence.
- Funding is OFF in this run; shorts earn funding in reality,
  which would soften the short-leg loss slightly, and longs
  pay it, which would shave the long leg.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).

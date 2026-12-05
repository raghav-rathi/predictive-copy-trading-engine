# Session VWAP Mean Reversion — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 125 | 48.0% | -1765.74 | -2.34 | -21.7% | -14.13 | 0.62 |
| ETH | 120 | 46.7% | -2563.34 | -2.70 | -26.7% | -21.36 | 0.52 |
| HYPE | 138 | 45.7% | -1262.64 | -1.64 | -14.9% | -9.15 | 0.75 |
| **Combined** | **383** | **46.7%** | **-5591.73** | **-3.54** | **-19.1%** | **-14.60** | **0.63** |

Total fees: $3,024.48.
Combined start equity: $30,000.00, end equity: $24,408.27.

Exit mix: BTC signal 79 / stop 46; ETH signal 72 / stop 48;
HYPE signal 87 / stop 51 — 238 signal exits vs 145 stop exits
overall. The VWAP-return exit fires as designed on most trades.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 220 (BTC 76, ETH 62, HYPE 82) | 192 | -2216.88 |
| Short | 238 (BTC 80, ETH 78, HYPE 80) | 191 | -3374.85 |

Both sides lose; shorts lose about 50% more than longs in
absolute dollars. Fading upside stretches was worse than fading
downside stretches on this window — the Dec crash leg punishes
dip-buying less than it punishes fading the rallies that preceded
it, but neither side is close to breakeven.

## Verdict

LOSER — the least-bad result in batch 56, and still clearly
negative. −$5,592 combined (Sharpe −3.54, MaxDD −19.1%, PF
0.63) on 383 trades: a near-coin-flip win rate (46.7%) with
expectancy −$14.60 per trade. The mean-reversion premise does
not hold on hourly crypto at a 2-sigma daily-VWAP stretch:
price returns to VWAP slowly and often keeps going, so winners
are small and losers run to the stop. The ADX regime filter
does not rescue it — it admits only ~37–42% of bars and the
admitted trades still lose, and the wider-band alternate
(CALIBRATION.md) only trims the loss to −$4,180. The best
reading is "fades are a small, steady bleed, not a blow-up":
MaxDD −19.1% is the mildest in the batch. Not an edge.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- The UTC-day VWAP reset is an adaptation for 24/7 crypto; a
  different anchor (e.g. weekly VWAP, or a rolling VWAP) is a
  different strategy, untested here.
- The first bars of each UTC day have a thin VWAP sample by
  design; entries in the first hours of a day rest on few bars.
- Funding is OFF in this run; shorts would earn funding in
  reality, which would shave the short leg's −$3,375 but not
  reverse the combined result.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).

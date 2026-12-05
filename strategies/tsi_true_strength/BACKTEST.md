# True Strength Index — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 208 | 29.3% | -1681.07 | -1.22 | -24.5% | -8.08 | 0.77 |
| ETH | 213 | 28.2% | -429.58 | -0.19 | -23.6% | -2.02 | 0.95 |
| HYPE | 190 | 26.3% | -2272.27 | -2.12 | -26.4% | -11.96 | 0.65 |
| **Combined** | **611** | **28.0%** | **-4382.92** | **-1.43** | **-22.2%** | **-7.17** | **0.80** |

Total fees: $4,333.80.
Combined start equity: $30,000.00, end equity: $25,659.36.

Exit mix: BTC signal 120 / stop 88; ETH stop 111 / signal 102;
HYPE signal 104 / stop 86 — 326 signal exits vs 285 stop exits
overall. Unlike Supertrend, the TSI exit actually fires: the
cross is fast enough that the signal exit usually beats the
stop. The problem is the entries, not the exits — the cross
fires ~200 times per coin and wins only 28% of them.

## Long / short split

| Side | Trades | Net $ |
|---|---|---|
| Long (BTC 92, ETH 100, HYPE 93) | 285 | -816.20 |
| Short (BTC 116, ETH 113, HYPE 97) | 326 | -3566.73 |

Both legs lose, but the short leg is far worse (−$3,567 vs
−$816): HYPE shorts alone lose −$2,418.57. In this window the
TSI cross kept shorting HYPE's grind higher and BTC/ETH
bounces, and the zero-line filter (short only while TSI < 0)
did not filter those out — TSI goes negative on every
pullback, and pullbacks in an uptrend are exactly where
shorts get run over.

## Verdict

NET NEGATIVE — the worst of the three batch-56 strategies.
−$4,382.92 combined (Sharpe −1.43, MaxDD −22.2%, PF 0.80) on
611 trades, losing on every coin and both sides. The
signal-14 alternate (CALIBRATION.md) is less bad (−$1,376)
but still negative, which says the cross itself — not just
its speed — has no edge on 1h crypto in this window: a
double-smoothed momentum cross is a lagging trend-following
entry that pays the spread on every chop and arrives late to
every real move. Reported as-is; the shipped config was fixed
a priori and was not changed on the sweep's basis.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- Loses on all three coins, so this is not a HYPE story —
  the failure is broad-based.
- 611 trades at $4,334 in fees: even a breakeven signal
  would need a real edge to survive the fee load.
- The zero-line filter was supposed to keep entries on the
  trend's side; in practice TSI crosses zero on every
  pullback, so the filter admits counter-trend shorts in
  uptrends (HYPE) and counter-trend longs in downtrends.
- Funding is OFF in this run; shorts earn funding in reality,
  which would soften the short-leg loss somewhat, and longs
  pay it.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).

# Inverse Fisher Transform of RSI(5) — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 325 | 34.2% | -1432.55 | -0.63 | -32.3% | -4.41 | 0.90 |
| ETH | 352 | 33.5% | -907.12 | -0.31 | -30.8% | -2.58 | 0.94 |
| HYPE | 329 | 36.8% | 2796.00 | 1.40 | -17.4% | 8.50 | 1.16 |
| **Combined** | **1006** | **34.8%** | **456.32** | **0.23** | **-22.1%** | **0.45** | **1.01** |

Total fees: $7,947.90.
Combined start equity: $30,000.00, end equity: $30,593.83
(the $137.51 gap vs net +$456.32 is an open position's
unrealised MTM at the window end).

Exit mix: BTC stop 268 / signal 57; ETH stop 288 / signal 64;
HYPE stop 268 / signal 61 — 824 stop exits vs 182 signal exits
overall. The signal exit is slow: by the time IFish crosses the
opposite level, price has usually already hit the 2xATR stop.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 631 (BTC 211, ETH 217, HYPE 203) | 489 | +1,559.95 |
| Short | 644 (BTC 209, ETH 219, HYPE 216) | 517 | -1,103.63 |

Both legs fire in balance (the flip system is symmetric) and
both are near breakeven: longs +$1,560 on 489 trades, shorts
-$1,104 on 517 trades. The HYPE long leg (+$3,589.91) is the
only leg with a real-looking gain; the BTC long leg (-$1,485.40)
is the worst. (Long + short nets sum to +$456.32 exactly.)

## Oscillator diagnostics (over the window, post-warmup)

| Coin | Share of bars \|IFish\| > 0.5 |
|---|---|
| BTC | 73.8% |
| ETH | 72.3% |
| HYPE | 74.6% |

IFish spends roughly three quarters of bars beyond the trigger
levels — RSI(5) pins at 0/100 on any sustained 5-bar move, so
the oscillator is saturated most of the time and the +-0.5
cross is a frequent, low-information event. The strategy fires
~5.6 entries per day per coin; at that frequency the 0.045%
taker + 0.01% slippage per side ($7,947.90 total) is the dominant
cost and the gross edge is ~zero.

## Verdict

BARELY POSITIVE — effectively breakeven. +$456.32 combined
(Sharpe 0.23, MaxDD -22.1%, PF 1.01) on 1,006 trades is noise
around zero: remove HYPE and the combined result is -$2,339.67
on 677 trades. The stricter 0.6-level alternate (CALIBRATION.md)
does better (+$1,454) but on the same ~1,000-trade churn, so
nothing here proves a repeatable edge; the level sensitivity
itself is a warning sign. The -22.1% combined MaxDD on a
breakeven strategy is the real cost: the system rides 2xATR
stops through choppy reversals and pays full fees on every
flip.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- HYPE-dependent: remove HYPE and the combined result is
  -$2,339.67 — the "positive" headline is one coin's long leg.
- Churn: ~1,000 trades in 266 days; fees ($7,947.90) exceed the
  net by 17x. Any live version would need a filter that cuts
  trade count, not a level tweak.
- Stop-heavy exit mix (824/1,006 on the stop) — the signal exit
  rarely gets to act first.
- Funding is OFF in this run; the always-in system holds a
  position ~100% of the time, so funding would be a material
  real-world cost on the long leg.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).

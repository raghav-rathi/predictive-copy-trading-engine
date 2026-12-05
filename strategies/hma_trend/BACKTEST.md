# Hull Moving Average Trend — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 875 | 26.7% | -7899.83 | -6.16 | -80.7% | -9.03 | 0.58 |
| ETH | 867 | 30.0% | -6131.20 | -3.57 | -64.9% | -7.07 | 0.70 |
| HYPE | 828 | 32.6% | -4306.02 | -2.36 | -48.4% | -5.20 | 0.81 |
| **Combined** | **2570** | **29.7%** | **-18337.05** | **-5.05** | **-62.5%** | **-7.14** | **0.70** |

Total fees: $11,869.31.
Combined start equity: $30,000.00, end equity: $11,667.21.

Exit mix: BTC signal 516 / stop 359; ETH signal 487 / stop 380;
HYPE signal 504 / stop 324 — 1,507 signal exits vs 1,063 stop
exits overall. The slope-flip exit fires constantly, so most
positions die on the signal, not the stop.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 1769 (BTC 592, ETH 587, HYPE 590) | 1276 | -8929.73 |
| Short | 1790 (BTC 602, ETH 594, HYPE 594) | 1294 | -9407.34 |

Both sides lose almost equally — there is no directional bias
to salvage. Entries signalled (3,559) exceed trades (2,570)
because the harness takes one position at a time and ignores
entries that fire while a position is open. (Long + short nets
sum to −$18,337.07 vs the −$18,337.05 combined figure: 2¢ of
rounding.)

## Verdict

CLEAR LOSER — the worst batch-56 result and one of the worst
trend-following results in the repo. −$18,337 combined
(Sharpe −5.05, MaxDD −62.5%, PF 0.70) on 2,570 trades: the
strategy trades itself to death. The HMA's low lag, which is
its selling point, becomes a liability on 1h crypto: the
average's slope flips on every wiggle, the exit fires, and the
next entry fires almost immediately in either direction. Win
rate 29.7% says entries are not even coin-flips — price above
a rising HMA at 1h has no follow-through here. The slower
HMA(32) alternate (CALIBRATION.md) loses "only" −$7,023, which
confirms the diagnosis (slower = fewer whipsaws) without
rescuing the idea: even at 32 bars the PF is 0.88. A Hull
trend system on hourly crypto needs a real trend filter or a
much slower exit; the slope-flip exit as specified is
untradeable.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- The window includes the Dec 3–4 crash leg; trend systems
  were always going to be tested hard here — but the loss is
  spread across the whole window, not one event (MaxDD −62.5%
  is a grind, not a gap).
- Fees are a third of the loss ($11,869 of $18,337); even at
  zero fees the strategy loses ~$6,468 gross.
- Funding is OFF in this run; the near-50/50 long/short mix
  means funding would not change the sign of the result.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).

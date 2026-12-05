# Bill Williams Market Facilitation Index — Backtest

Window: t in [1773525600000, 1796479200000) =
2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC.
Bar counts used: BTC 6376, ETH 6376, HYPE 6374.
Standard directional harness, $10,000 start per coin, batch-standard
risk layer (2xATR stop, 2.5xATR trail, max hold 120 bars, 1% risk,
3x leverage, 0.045% taker + 0.01% slippage per side), funding OFF.

## Results

| Coin | Trades | Win% | Net $ | Sharpe | MaxDD | Expectancy | PF |
|---|---|---|---|---|---|---|---|
| BTC | 399 | 30.3% | -4694.54 | -4.57 | -48.9% | -11.77 | 0.52 |
| ETH | 383 | 33.7% | -1948.59 | -1.37 | -26.9% | -5.09 | 0.81 |
| HYPE | 394 | 44.9% | -1387.42 | -1.20 | -16.2% | -3.52 | 0.85 |
| **Combined** | **1176** | **36.3%** | **-8030.55** | **-3.27** | **-28.5%** | **-6.83** | **0.73** |

Total fees: $7,716.80.
Combined start equity: $30,000.00, end equity: $21,971.91.

Exit mix: BTC signal 296 / stop 103; ETH signal 278 / stop 105;
HYPE signal 318 / stop 76 — 892 signal exits vs 284 stop exits
overall. Fade bars are common, so most positions close on the
signal within a few bars.

## Long / short split

| Side | Entries signalled | Trades | Net $ |
|---|---|---|---|
| Long | 722 (BTC 234, ETH 233, HYPE 255) | 556 | -3598.18 |
| Short | 771 (BTC 255, ETH 256, HYPE 260) | 620 | -4432.37 |

Shorts lose more than longs. The one near-breakeven pocket is
HYPE longs (−$91.44 on 188 trades, 44.9% win rate on the coin
overall) — the squat resolution has a faint upward lean on
HYPE and nothing anywhere else.

## Verdict

LOSER. −$8,031 combined (Sharpe −3.27, MaxDD −28.5%, PF 0.73)
on 1,176 trades. Williams' squat is a real market-microstructure
observation on daily bars, but on hourly crypto a squat is
usually just a quiet hour: ~2,100–2,300 squats per coin, and
only ~1,500 resolutions signalled from ~6,600 squats, most of
which go nowhere. The Fade exit then closes positions fast,
so the strategy pays fees ($7,717, nearly the whole loss) to
churn through noise. The stricter 1.5x-volume alternate
(CALIBRATION.md) loses less (−$5,223) and the Fade-only-exit
alternate loses less (−$6,744), which both point the same way:
the entry is too permissive and the exit reference moves. Even
so, no alternate is close to breakeven. Not an edge at 1h.

## Limitations

- Single window (Mar 14 – Dec 5, 2026), three coins, no
  walk-forward validation.
- The "most recent squat" reading of the exit reference is a
  documented ambiguity (CALIBRATION.md §1); a position-aware
  exit (remember the entry squat's levels) is a different
  implementation, untested here.
- Hourly bars are not Williams' timeframe: the MFI
  classification was designed for daily bars, where a squat is
  a rarer, more meaningful event.
- Funding is OFF in this run; the short-heavy mix (620 shorts
  vs 556 longs) means funding would shave the short leg's
  −$4,432 slightly, not reverse the result.
- No parameter was tuned to PnL; see CALIBRATION.md for the
  two alternates (neither adopted).

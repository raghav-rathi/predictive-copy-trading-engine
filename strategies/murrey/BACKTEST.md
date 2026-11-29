# Murrey Math Octave Grid (Gann Eighths) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 2026-11-29 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=70 bars.

## Results (shipped config: fade 0/8 and 8/8 on rejection,
exit at the 4/8 magnet; 2xATR stop, 3xATR trail, 48-bar
max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 162 | 38.3% | -$1,737.26 | -16.0% | -1.30 | -28.9% | -$10.72 | 0.80 | $1,362.27 |
| ETH | 137 | 47.4% | +$1,162.48 | +13.4% | 1.15 | -11.7% | +$8.49 | 1.17 | $1,005.87 |
| HYPE | 195 | 38.5% | -$767.79 | -7.7% | -0.49 | -17.8% | -$3.94 | 0.92 | $863.90 |
| **Combined** | **494** | **40.9%** | **-$1,342.57** | **-3.4%** | **-0.31** | **-17.8%** | **-$2.72** | **0.95** | **$3,232.03** |

Exit-reason breakdown: BTC stop 106 / signal 51 / max_hold 5;
ETH stop 77 / signal 57 / max_hold 3; HYPE stop 126 / signal
66 / max_hold 3. Combined: stop 309, signal 174, max_hold 11.
Net % is the final-equity return ($30k combined ->
$28,967.78); Net $ is the sum of closed-trade PnL (the small
gap vs the equity return is the mark-to-market of the open
position at the last bar).

Per side (shipped run, grouped by side; sizing follows the
shared equity path, so these are attribution, not
standalone runs): longs 253 trades, 98 wins (38.7%), net
-$1,237.69 (BTC -$1,211.31, ETH +$666.76, HYPE -$693.14);
shorts 241 trades, 104 wins (43.2%), net -$104.88 (BTC
-$525.95, ETH +$495.72, HYPE -$74.65). Both sides lose;
the shorts are nearly breakeven and the longs carry the
loss.

## Verdict: a loser, and a fee story on top

Combined -$1,342.57 on 494 trades (win rate 40.9%, PF 0.95,
Sharpe -0.31) is a plain loss. Two facts about it:

1. **Fees do the killing at the combined level.** Gross PnL
   before the $3,232 of fees is +$1,889.47 -- the strategy
   is a hair above water before costs and dies on 494
   round-trips of 0.055% per side. But that is not a
   defence: BTC is gross-negative too (-$375.00 before
   fees), and a +$1,889 gross over 494 trades is $3.82 per
   trade, far too thin to survive any realistic cost.
2. **The stop does most of the exiting.** 309 of 494 trades
   (63%) die on the 2xATR stop, not the 4/8 magnet exit.
   The fade is supposed to ride a rejection back to the
   middle of the octave; in this window price more often
   kept going through the stop. The 4/8 exit only fired on
   174 trades.

ETH is the only green coin (+$1,162, PF 1.17, Sharpe 1.15)
and the only leg that looks like anything at all -- on 137
trades, in the same window where BTC lost 16% of equity.
That is exactly what one coin's worth of noise looks like;
do not size on it.

Honest read: the octave fade as specified has no edge on
this window. The mechanism is cheap to run and the
downside is bounded by the stop, but fading a 64-bar
extreme on 1h crypto in a down-drifting regime mostly
buys into continuation. Do not ship a variant of this
without an out-of-sample check and a cost rethink --
see CALIBRATION.md for why the rejection filter itself
adds nothing over the bare cross.

## Mechanism

indicators.py computes the trailing 64-bar frame (H64/L64),
lagged one bar -- see CALIBRATION.md for why the lag is
required -- and splits it into 8ths: 0/8 = L64, 4/8 =
midpoint (the magnet), 8/8 = H64, plus -2/8 and +2/8
extensions. signals.py fires long_entry when the close
crosses back above 0/8 after closing below it in the last
3 bars (bottom fade), short_entry on the mirror at 8/8,
and exits at a 4/8 cross. The house 2xATR stop / 3xATR
trail sit behind the 4/8 exits, with a 48-bar max hold.

Source: Murrey Math, T.H. Murrey (1995), Gann eighths --
https://www.mql5.com/en/blogs/post/770790

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 494 trades is a real sample for the combined figure, but
  the per-side split (253/241) and per-coin split are thin,
  and the three coins are not independent bets.
- The 2xATR stop dominates exits (63%): the result is
  sensitive to the stop width, which is a house parameter,
  not part of the Murrey hypothesis.
- The entry as implemented is effectively "first close back
  above the trailing 64-bar low after a new low" -- the
  rejection filter is redundant (see CALIBRATION.md).
- Never tune the shipped config on this window.

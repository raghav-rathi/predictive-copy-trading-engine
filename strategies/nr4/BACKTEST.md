# NR4 Bracket Breakout — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE. Funding not
modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=10 bars.

## Results (shipped config: NR4 = range strictly narrower
than each of the previous 3 bars; bracket = NR4 high/low,
valid on the next bar only; entry on that bar's close outside
the bracket; exit on the opposite entry; 2xATR stop, 3xATR
trail, 24-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 575 | 30.4% | -$6,327.62 | -63.3% | -4.46 | -65.3% | -$11.00 | 0.62 | $3,951.28 |
| ETH | 540 | 31.5% | -$3,822.82 | -38.2% | -1.96 | -46.8% | -$7.08 | 0.78 | $3,283.51 |
| HYPE | 547 | 35.1% | -$4,089.34 | -40.9% | -2.30 | -43.2% | -$7.48 | 0.77 | $2,005.96 |
| **Combined** | **1,662** | **32.3%** | **-$14,239.78** | **-47.5%** | **-3.97** | **-50.3%** | **-$8.57** | **0.72** | **$9,240.76** |

Exit-reason breakdown: BTC signal 293 / stop 247 / max_hold 35;
ETH signal 278 / stop 234 / max_hold 28; HYPE signal 274 /
stop 232 / max_hold 41. Combined: signal 845 / stop 713 /
max_hold 104. Net % is the final-equity return ($30k
combined -> $15,760.22); Net $ is the sum of closed-trade
PnL. The strategy's own runner
(`strategies/nr4/run_backtest.py`) and the pinned batch-50
driver (`scripts/run_pinned_backtest50.py nr4`) produce
identical numbers.

## Verdict: the NR4 bracket is a loser on 1h crypto, same failure as NR7

Combined -$14,239.78 on 1,662 trades (win rate 32.3%, PF
0.72) is a decisive loser, and it is not a fee story:
gross PnL before the $9,240.76 of fees is still about
-$4,999. The setup fires constantly -- ~1,750 NR4 bars and
~3,000 armed-bracket bars per coin, ~850 entry signals per
coin -- because on 1h bars the narrowest range of 4 is a
routine event, not a rare contraction. Half the trades die
on the signal exit (845 of 1,662): the close breaks out of
the NR4 bracket and the very next NR4 breakout in the
opposite direction closes it, i.e. the "expansion" is
usually a 1-bar poke that immediately reverses, not a
trend. The 2xATR stop takes another 713. No coin is
profitable, no coin clears a 36% win rate, and the
no-expiry diagnostic (see CALIBRATION.md) loses even more
(-$24,364), so a longer validity window is not the fix.
Honest read: the NR4 bracket as specified churns on 1h
crypto -- the setup needs a trend or volume filter it does
not have, and adding one would be a different strategy.

## Mechanism

State machine in indicators.py: a bar whose range is
strictly less than each of the previous three ranges is an
NR4; its high/low arm a bracket live on that bar and the
next bar only (a newer NR4 re-arms). signals.py enters long
if the next bar's close is above the NR4 high, short if
below the NR4 low; a close inside the bracket lets the
setup expire with no entry. Exits are the opposite entry
(long_exit = short_entry, short_exit = long_entry); the
house 2xATR stop / 3xATR trail sit behind the signal exit,
with a 24-bar max hold.

Source: Toby Crabel NR4 —
https://ideas.finetiqsystems.com/en/ideas/crabel-nr4-orb/

## Limitations

- 1,662 trades is plenty of sample: the loss is not a
  small-sample artefact, it is the strategy.
- The 24-bar max hold binds on 104 trades -- the signal
  exit and the stop do most of the exiting.
- Single ~8.5-month crypto window, all three coins in the
  same down-drifting regime for much of it; funding
  unmodeled; next-bar-open execution vs idealized entry.
- Never tune the shipped NR window or bracket validity on
  this window.

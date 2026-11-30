# Intraday Seasonality — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=780 bars.

## Results (shipped config: trailing 30-day mean log-return
per UTC hour, ranked each bar; LONG top-6 hour runs, SHORT
bottom-6 hour runs, entered on the bar before the target
hour; 2xATR stop, 3xATR trail, 24-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 1,890 | 35.7% | -$9,322.35 | -93.2% | -14.77 | -93.6% | -$4.93 | 0.41 | $7,445.70 |
| ETH | 1,862 | 37.1% | -$8,640.37 | -86.5% | -11.03 | -86.6% | -$4.64 | 0.48 | $6,740.72 |
| HYPE | 1,807 | 42.9% | -$7,852.14 | -78.6% | -9.19 | -79.0% | -$4.35 | 0.61 | $4,675.32 |
| **Combined** | **5,559** | **38.5%** | **-$25,814.87** | **-86.1%** | **-15.97** | **-86.2%** | **-$4.64** | **0.51** | **$18,861.74** |

Exit-reason breakdown: BTC signal 1,703 / stop 187 /
max_hold 0; ETH signal 1,690 / stop 172 / max_hold 0; HYPE
signal 1,656 / stop 151 / max_hold 0. Combined: signal
5,049, stop 510, max_hold 0. Net % is the final-equity
return ($30k combined -> $4,168.74); Net $ is the sum of
closed-trade PnL (the small gap vs the equity return is
the mark-to-market of the open position at the last bar).

Per side (shipped run, grouped by side; sizing follows the
shared equity path, so these are attribution, not
standalone runs): longs 2,682 trades, 1,032 wins (38.5%),
net -$13,426.02 (BTC -$4,987.43, ETH -$4,176.09, HYPE
-$4,262.50); shorts 2,877 trades, 1,108 wins (38.5%), net
-$12,388.84 (BTC -$4,334.92, ETH -$4,464.28, HYPE
-$3,589.64). Both sides lose on every coin -- there is no
leg to salvage.

## Verdict: a heavy loser, and not a fee story

Combined -$25,814.87 on 5,559 trades (win rate 38.5%, PF
0.51, Sharpe -15.97) wipes out 86% of the $30k. Two facts
about it:

1. **It loses before fees too.** Gross PnL before the
   $18,862 of fees is -$6,953.14 -- the per-hour edge is
   negative, and the fees then triple the damage. Cutting
   costs would not save this system.
2. **It is effectively always in the market.** The signal
   exits do 91% of the exiting (5,049 of 5,559 trades):
   the strategy flips between long top-6 runs and short
   bottom-6 runs several times a day (~7 trades/day per
   coin), so each trade's -$4.64 expectancy compounds
   into ruin at 1% risk per trade. The 24-bar max hold
   never fires -- the run structure exits first.

The honest read: hour-of-day seasonality, as learned from
trailing 30-day mean returns on this window, has no
tradeable edge at 1h granularity. The learned hours do not
reproduce QuantPedia's 22:00/23:00 finding (see
CALIBRATION.md), they differ across coins, and both sides
lose. Do not ship any variant of this without an
out-of-sample check -- and note the top-3 variant in
CALIBRATION.md still loses $20,597, so narrowing the set
is not the fix.

## Mechanism

indicators.py computes the UTC hour of each bar, log
returns, and the trailing 720-bar mean log-return per hour
from 24 masked return columns, then ranks the 24 hours
each bar (rank 1 = highest mean) and records the current
hour's rank and mean. signals.py fires long_entry when
hour_next is in the top-6 and the current hour is not
(enter at the next bar's open, exactly the target hour's
open), long_exit when the run ends, and the mirror for
shorts on the bottom-6. The house 2xATR stop / 3xATR
trail sit behind the signal exits, with a 24-bar max hold.

Sources: QuantPedia, "The Seasonality of Bitcoin" --
https://quantpedia.com/the-seasonality-of-bitcoin/?a=6080 ;
Hansen et al. -- https://arxiv.org/html/2109.12142v2 ;
Baur et al. 2019, Finance Research Letters --
https://doi.org/10.1016/j.frl.2019.04.023

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 5,559 trades is a large sample for the combined figure,
  but the three coins are not independent bets, and the
  always-in structure means the result is dominated by
  the same few slow-moving rank regimes.
- The 30-day trailing means move slowly: the strategy can
  hold a stale hour ranking for weeks after the underlying
  seasonality has shifted.
- The result is per-trade-edge driven (negative on both
  sides), not cost driven -- do not expect a cheaper
  execution venue to fix it.
- Never tune the shipped config on this window.

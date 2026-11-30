# Cross-Sectional Momentum Rotation — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-51 window ms `[1773525600000, 1796047200000)`
(2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last
bar 2026-11-30 13:00 UTC): 6,256 bars BTC/ETH, 6,254 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=120 bars.

## Results (shipped config: formation 72, skip 24; long rank-1
with mom > 0, short rank-3 with mom < 0, exit on rank loss;
2xATR stop, 3xATR trail, 168-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 134 | 43.3% | -$1,456.98 | -14.6% | -2.03 | -19.0% | -$10.87 | 0.62 | $1,366.00 |
| ETH | 237 | 33.8% | -$3,045.84 | -30.5% | -3.18 | -35.2% | -$12.85 | 0.55 | $1,536.61 |
| HYPE | 245 | 46.1% | +$119.56 | +1.2% | 0.19 | -8.7% | +$0.49 | 1.02 | $1,294.21 |
| **Combined** | **616** | **40.7%** | **-$4,383.26** | **-14.6%** | **-2.78** | **-17.2%** | **-$7.12** | **0.75** | **$4,196.82** |

Exit-reason breakdown: BTC signal 98 / stop 36; ETH signal 172 /
stop 65; HYPE signal 178 / stop 67. Combined: signal 448,
stop 168, max_hold 0. Net % is the final-equity return ($30k
combined -> $25,616.74); Net $ is the sum of closed-trade PnL
(the two agree here — no open position at the last bar).

Per side (shipped run, grouped by side; sizing follows the
shared equity path, so these are attribution, not standalone
runs): longs 310 trades, 131 wins (42.3%), net
-$3,058.78 (BTC -$1,284.34, ETH -$2,064.04, HYPE +$289.60);
shorts 306 trades, 120 wins (39.2%), net
-$1,324.48 (BTC -$172.64, ETH -$981.80, HYPE -$170.04). Both
sides lose; the longs lose more than twice what the shorts do.

## Verdict: a loser on both sides

Combined -$4,383.26 on 616 trades (win rate 40.7%, PF 0.75,
Sharpe -2.78) is a plain loss, and it is not a fee story
alone: gross PnL before the $4,197 of fees is -$186.44, so
the strategy loses even at zero fees. Two facts about it:

1. **The rank-loss exit does most of the exiting.**
   448 of 616 trades (73%) die on the signal exit, not the
   stop. Positions are entered on a rank change and then
   exited on the next rank change — the rotation holds a
   coin only until another coin's skipped momentum overtakes
   it, which on 1h bars is often just the noise of the
   72-bar window rolling forward.
2. **ETH carries the loss.** ETH is -$3,045.84 (PF 0.55,
   Sharpe -3.18, MaxDD -35.2%); its longs lost -$2,064.04
   and its shorts -$981.80. It spent the most bars at rank 3
   (2,117 of 6,256) and the most bars being shorted, but the
   damage came from both sides — buying its rank-1 spells
   and shorting its rank-3 spells both lost. HYPE is the only
   green coin (+$119.56, PF 1.02) —
   on 245 trades that is breakeven with noise on top; do
   not size on it.

Honest read: cross-sectional momentum on 3 hourly crypto
coins has no edge in this window. The J-T effect was
documented on hundreds of stocks over 3–12 month horizons;
a 3-coin, 3-day-formation version is a different animal,
and the skip-a-period that protects the equity version
mostly just lags this one by a day. See CALIBRATION.md:
no formation length (48 / 72 / 144) is profitable.

## Mechanism

indicators.py computes per coin `mom72 = c[i-24]/c[i-96] - 1`
from log closes and ranks the 3 coins each bar (rank 1 =
highest momentum), aligned on timestamp. signals.py fires
long_entry when a coin becomes rank 1 with positive momentum
and short_entry when a coin becomes rank 3 with negative
momentum, and exits when the rank is lost. The house 2xATR
stop / 3xATR trail sit behind the rank exits, with a 168-bar
max hold (never binding in this run).

Sources: Jegadeesh & Titman (1993) —
https://doi.org/10.1111/j.1540-6261.1993.tb04702.x ;
review https://foxholm.com/q/research/jegadeesh-titman-momentum/

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 616 trades is a real sample for the combined figure, but
  the three coins are not independent bets, and a 3-asset
  cross-section is too coarse to test the J-T hypothesis.
- The 2xATR stop exits only 27% of trades; the result is
  driven by the rank-change rule, which is the hypothesis
  under test — but the per-trade edge is negative even
  before fees, so costs are not the explanation.
- Never tune the shipped config on this window.

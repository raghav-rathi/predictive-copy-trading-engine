# Smart Money Concepts (SMC) — Backtest

Strategy: 5-bar swing pivots define market structure; BOS continues
the trend and CHoCH reverses it; entries are the first retest of the
order block (last opposing candle before the break) within 20 bars;
exits are the opposing CHoCH. 2xATR stop, 3xATR trail, 48-bar max
hold, 1% risk/trade, 3x leverage cap. Funding not modeled.

Window: 2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC (exclusive;
last bar 2026-11-29 13:00 UTC), 1h candles from the local Hyperliquid
cache only. Bars in window: BTC 6,232, ETH 6,232, HYPE 6,230.
Start equity $10,000 per coin ($30,000 combined).

## Results

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | PF | Fees $ |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 147 | 27.9% | -$992.95 | -9.93% | -0.77 | -19.3% | -$6.75 | 0.86 | $1,639.24 |
| ETH | 132 | 29.5% | -$214.67 | -2.15% | -0.12 | -13.7% | -$1.63 | 0.96 | $1,088.11 |
| HYPE | 147 | 27.2% | -$1,543.46 | -15.86% | -1.39 | -21.4% | -$10.50 | 0.75 | $645.44 |
| **Combined** | **426** | **28.2%** | **-$2,751.08** | **-9.17%** | **-1.29** | **-14.7%** | **-$6.46** | **0.85** | **$3,372.80** |

## Exit reasons (combined, 426 trades)

| Exit | Trades |
|---|---|
| signal (opposing CHoCH) | 217 |
| stop (2xATR hard stop) | 203 |
| max_hold (48 bars) | 6 |

Per coin: BTC signal 77 / stop 67 / max_hold 3; ETH signal 67 /
stop 63 / max_hold 2; HYPE signal 73 / stop 73 / max_hold 1.

## Verdict

Loser, on all three coins. Combined -$2,751 on 426 trades, win rate
28.2%, profit factor 0.85, Sharpe -1.29, max drawdown -14.7%. No
coin is profitable: ETH is closest to breakeven (-$215, PF 0.96)
and HYPE is the worst (-$1,543, PF 0.75, Sharpe -1.39). The exit
split is near-even between CHoCH signal exits (217) and hard stops
(203), so the strategy is not being saved by its exits either —
about half the trades run into the 2xATR stop before any opposing
CHoCH appears, and the 28% win rate is too low for the 2xATR stop
/ open-ended (trail-only) payoff to carry. Fees ($3,373) exceed
the net loss, so this is not purely a fee story: gross PnL before
fees is +$622, i.e. the entries roughly break even before costs
and the costs turn it negative — but with a 28% win rate and PF
0.85 there is no edge here to rescue by cheaper execution.

The order-block retest, as mechanized here (first close back
inside the block within 20 bars of the break), does not produce
winning trades on 1h crypto in this window. Do not ship live;
do not tune the pivot length, window, or hold to chase this
window — see CALIBRATION.md for the diagnostic split, which is
also negative on both legs.

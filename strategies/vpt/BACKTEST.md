# Volume Price Trend (Granville) — Backtest

Window: 2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC (exclusive;
last bar 2026-11-29 13:00 UTC). Hyperliquid 1h candles from the
local cache only. In-window bars: BTC 6,232, ETH 6,232, HYPE 6,230.
$10,000 start equity per coin ($30,000 combined). Funding NOT
modeled. Costs: 0.045% taker fee + 0.01% slippage per side.
Risk: 2xATR stop, 3xATR trail, no target, 48-bar max hold,
1% risk/trade, 3x leverage cap. WARMUP 30 bars.

## Results

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | PF | Fees $ |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 785 | 22.8% | -$7,248.19 | -72.5% | -5.41 | -74.2% | -$9.23 | 0.58 | $4,719.69 |
| ETH | 747 | 24.0% | -$5,461.45 | -54.6% | -3.14 | -60.9% | -$7.31 | 0.70 | $4,057.11 |
| HYPE | 809 | 26.7% | -$3,152.32 | -31.2% | -1.56 | -37.0% | -$3.90 | 0.86 | $3,305.89 |
| **Combined** | **2,341** | **24.5%** | **-$15,861.97** | **-52.9%** | **-4.27** | **-53.4%** | **-$6.78** | **0.73** | **$12,082.69** |

Combined end equity: $14,172.87 on $30,000 start.

## Exit reasons

| Coin | signal (opposite cross) | stop (2xATR) | max_hold (48 bars) |
|---|---|---|---|
| BTC | 529 | 254 | 2 |
| ETH | 506 | 239 | 2 |
| HYPE | 623 | 182 | 4 |
| **Combined** | **1,658** | **675** | **8** |

## Verdict

A clear loser. VPT/signal-line crosses on 1h crypto fire far too
often — 2,341 trades across three coins in ~8.5 months, roughly
9 trades per coin per day — and the win rate (22.8–26.7%) is far
below what the 2xATR stop / 3xATR trail payoff structure needs.
Every coin loses, every Sharpe is negative, and the combined
equity curve loses 52.9% with a -53.4% max drawdown. BTC is the
worst (-72.5%, Sharpe -5.41); HYPE is the least bad (-31.2%,
PF 0.86, still negative).

Fees are not the story here: gross PnL before fees is about
-$3,779, so the strategy loses even at zero fees — the signal
itself is wrong on this timeframe, not just expensive. The
opposite cross exits 71% of trades, so most positions are
whipsawed out by the next cross before the trail can pay.

The zero-line diagnostic (CALIBRATION.md) is near breakeven
(-$190 on 73 trades) but that is a different, much slower
signal — VPT crossing zero only 73 times in the whole window
— and it is not the shipped config. Do not ship any VPT
variant on this evidence: the EMA(9) cross is a churn
machine, and the slower variants only lose less because they
trade less, not because they find edge.

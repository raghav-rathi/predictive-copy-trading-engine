# Weekend Effect (Friday momentum into the weekend) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-58 window ms `[1773525600000, 1796652000000)`
(2026-03-14 22:00 UTC → 2026-12-07 14:00 UTC exclusive, last
bar 2026-12-07 13:00 UTC): 6,424 bars BTC/ETH, 6,422 HYPE.
Funding not modeled (fully offline run).
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=30 bars.
**Weekends:** 38 available per coin; every Friday had a
nonzero return (38 with direction); the volatility filter
skipped 1 weekend on BTC and ETH (the 2026-05-22 weekend)
and 0 on HYPE.

## Results — taker model (0.045% fee + 0.01% slippage per side, 11bp round trip)

| Coin | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD | Expectancy | Gross exp |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 37 | 40.5% | -$470.49 | -$183.11 | $287.38 | 0.72 | -0.72 | -12.2% | -$12.72 (-18.0bp) | -7.0bp |
| ETH | 37 | 35.1% | -$56.51 | +$180.57 | $237.08 | 0.97 | -0.03 | -10.9% | -$1.53 (-2.6bp) | +8.4bp |
| HYPE | 38 | 28.9% | -$1,469.01 | -$1,322.91 | $146.10 | 0.29 | -2.58 | -16.7% | -$38.66 (-110.5bp) | -99.5bp |
| **Combined** | **112** | **34.8%** | **-$1,996.01** | **-$1,325.44** | **$670.57** | **0.64** | **-1.39** | **-11.8%** | **-$17.82 (-32.7bp)** | **-21.7bp** |

Exit-reason breakdown (taker): BTC stop 26 / signal 11; ETH
stop 30 / signal 7; HYPE stop 32 / signal 6. Combined: stop
88, signal 24, max_hold 0. No position was open at the last
bar, so Net $ equals the equity move exactly
($30,000 -> $28,003.99).

## Results — maker-with-haircut model (0.015% fee + 0.03% slippage per side, 9bp round trip)

| Coin | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD | Expectancy | Gross exp |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 37 | 40.5% | -$416.98 | -$181.22 | $235.76 | 0.75 | -0.63 | -11.8% | -$11.27 (-15.9bp) | -6.9bp |
| ETH | 37 | 35.1% | -$11.64 | +$182.76 | $194.40 | 0.99 | 0.03 | -10.6% | -$0.31 (-0.5bp) | +8.5bp |
| HYPE | 38 | 31.6% | -$1,444.64 | -$1,324.94 | $119.70 | 0.30 | -2.53 | -16.5% | -$38.02 (-108.5bp) | -99.6bp |
| **Combined** | **112** | **35.7%** | **-$1,873.26** | **-$1,323.40** | **$549.86** | **0.65** | **-1.30** | **-11.4%** | **-$16.73 (-30.7bp)** | **-21.7bp** |

The maker model saves ~$121 of fees combined but changes
nothing about the verdict: the strategy loses before fees
on both models.

## Side split (taker model, combined $10k/coin books)

- BTC: longs 14 trades -$181.87 (42.9% win); shorts 23
  trades -$288.62 (39.1% win). Both sides lose.
- ETH: longs 15 trades -$168.47 (33.3% win); shorts 22
  trades +$111.96 (36.4% win). The only green sub-cell in
  the whole run — 22 trades, PF ~1.1, noise-sized.
- HYPE: longs 20 trades -$824.77 (25.0% win); shorts 18
  trades -$644.24 (33.3% win). Both sides lose badly.

## Verdict: FAIL — Friday momentum reverses over the weekend, it does not continue

Combined -$1,996.01 on 112 trades (win rate 34.8%, PF 0.64,
Sharpe -1.39, maxDD -11.8%) under taker costs, and
-$1,873.26 under the maker-with-haircut model. Gross PnL is
-$1,325.44 — this is NOT a fee story. The gross expectancy
is -21.7bp/trade: Friday's direction is, on average,
reversed over the weekend rather than continued, and the
reversal is worst on HYPE (-99.5bp gross per trade, PF
0.29, Sharpe -2.58). ETH is the only coin that is even
gross-positive (+$180.57, +8.4bp/trade) and it still loses
net on both cost models.

Cost-hurdle verdict: the ledger requires a new 1h strategy
to clear >15bp/trade expectancy at taker costs or survive
the maker-with-haircut model. This one prints -32.7bp net
at taker and -30.7bp net under the haircut model — it fails
both gates by ~45bp. Do not forward-paper it, do not flip
it to a Friday-reversal variant on the strength of this
window (that would be fitting the sign to the same 38
weekends), and do not re-run it with a different entry hour
or filter multiple. The weekend session holds no
Friday-momentum edge on this data.

## Mechanism

indicators.py computes weekday/hour (UTC), Wilder ATR(14),
the UTC day's 00:00 open (`day_open`), and Friday's return
so far (`fri_ret` = close - day_open). signals.py fires the
entry on the Friday 19:00 bar — long if `fri_ret` > 0,
short if < 0, nothing if exactly 0 — unless that bar's 1h
range exceeds 2x ATR(14), in which case the weekend is
skipped. The harness executes at the Friday 20:00 open.
Exits fire on the Sunday 23:00 bar and execute at the
Monday 00:00 open. The house 2xATR stop / 3xATR trail sit
behind the timed exit, with a 56-bar max hold (never fired;
the leg is 52 bars).

## Limitations

- 38 weekends per coin is a small sample, and the three
  coins are not independent bets — but the loss is gross,
  not fee-driven, and HYPE's -99.5bp gross expectancy is
  not a small-sample wobble.
- Single ~8.75-month window; funding unmodeled; the
  weekend leg holds through Saturday/Sunday bars with no
  intraday exit except the stop/trail.
- The ETH-short sub-cell (+$112) is the only green number
  and is noise-sized; do not cherry-pick it.
- Never tune the shipped config on this window.

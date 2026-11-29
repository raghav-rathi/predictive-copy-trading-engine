# Ease of Movement (Richard Arms) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 2026-11-29 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=30 bars.

## Results (shipped config: EMA(14) EOM zero-cross, long on
cross above 0, short on cross below 0; 2xATR stop, 3xATR
trail, 48-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 963 | 21.6% | -$8,276.39 | -82.8% | -7.24 | -83.5% | -$8.59 | 0.53 | $5,114.24 |
| ETH | 989 | 24.0% | -$6,417.56 | -63.9% | -3.92 | -65.3% | -$6.49 | 0.69 | $5,269.53 |
| HYPE | 977 | 28.8% | -$3,743.27 | -37.1% | -1.83 | -37.6% | -$3.83 | 0.84 | $3,682.98 |
| **Combined** | **2,929** | **24.8%** | **-$18,437.22** | **-61.3%** | **-5.18** | **-62.0%** | **-$6.29** | **0.70** | **$14,066.76** |

Exit-reason breakdown: BTC signal 698 / stop 263 /
max_hold 2; ETH signal 726 / stop 263 / max_hold 0; HYPE
signal 772 / stop 203 / max_hold 2. Combined: signal
2,196, stop 729, max_hold 4. Net % is the final-equity
return ($30k combined -> $11,617.93); Net $ is the sum of
closed-trade PnL.

Per side (shipped run, grouped by side): longs 1,463
trades, 353 wins (24.1%), net -$9,377.42 (BTC -$4,371.29,
ETH -$3,716.09, HYPE -$1,290.04); shorts 1,466 trades, 373
wins (25.4%), net -$9,059.80 (BTC -$3,905.10, ETH
-$2,701.47, HYPE -$2,453.22). Neither side works.

## Verdict: a clear loser — do not trade this

Combined -$18,437.22 on 2,929 trades (win rate 24.8%, PF
0.70, Sharpe -5.18) is a heavy loser, and the loss is not
a fee story:
gross PnL before the $14,066.76 of fees is still
-$4,370.46. The strategy loses money before costs on all
three coins. Three facts pin down why:

1. **The zero-cross fires constantly.** ~965 smoothed
   crosses per coin over 6,232 bars -- roughly one trade
   every 6.4 hours, 2,929 trades total. EOM on 1h crypto
   bars whipsaws across zero all day; the EMA(14)
   smoothing (see CALIBRATION.md) cuts the raw version's
   ~2,800 crosses down to ~965 and still loses less, but
   the remaining signal is mostly noise.
2. **Both sides lose equally.** Longs -$9,377, shorts
   -$9,060. There is no directional bias to salvage --
   the cross carries no information about the next move
   in either direction, on any coin.
3. **The exits do the exiting, the stops do the damage.**
   75% of trades end on the opposite zero-cross (signal),
   so the strategy flips position almost every time the
   smoothed EOM changes sign; the 25% that hit the 2xATR
   stop are the ones that ran against the trade far
   enough to matter. Win rate 22-29% with PF 0.53-0.84
   means losers are both more frequent and larger than
   winners.

Honest read: Ease of Movement was designed for daily
equity bars, where a volume-weighted ease-of-move over a
day means something. On 1h crypto bars, volume is
dominated by intraday noise and the midpoint jitters
across zero faster than any trend can form. The idea is
not fixable by widening the EMA or the stop -- those are
different strategies, and the raw-vs-smoothed diagnostic
already shows the direction of travel (less churn, still
losing). Archive as a loser.

## Mechanism

indicators.py computes EOM_raw = midpoint move x range /
volume per bar (0 on zero-range and zero-volume bars),
smooths it with EMA(14), and adds ATR(14). signals.py
fires long_entry/short_exit on a cross above 0 and
short_entry/long_exit on a cross below 0; the harness
executes each at the next bar's open. The house 2xATR
stop / 3xATR trail sit behind the signal exits, with a
48-bar max hold.

Source: Ease of Movement — Richard Arms,
https://www.investopedia.com/terms/e/easeofmovement.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 2,929 trades is a large sample for the combined figure,
  so the negative verdict is statistically solid for this
  window -- but it is still one window, and the per-coin
  MaxDD figures (-83.5% BTC) reflect the compounding of
  1%-risk sizing on a near-continuous losing streak, not
  a single catastrophic trade.
- Never tune the shipped config on this window.

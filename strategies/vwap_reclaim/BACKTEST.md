# VWAP Reclaim (daily-anchored) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-52 window ms `[1773525600000, 1796133600000)`
(2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last
bar 2026-12-01 13:00 UTC): 6,280 bars BTC/ETH, 6,278 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=60 bars.

## Results (shipped config: >= 6-bar run + reclaim cross +
flat-to-rising/falling VWAP slope; exit on opposite
reclaim; 2xATR stop, 3xATR trail, 3xATR target, 120-bar
max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 47 | 36.2% | -$185.41 | -1.85% | -0.25 | -6.9% | -$3.94 | 0.93 | $467.43 |
| ETH | 55 | 41.8% | +$712.82 | +7.13% | 1.04 | -9.8% | +$12.96 | 1.27 | $508.98 |
| HYPE | 42 | 40.5% | +$276.86 | +2.77% | 0.48 | -10.6% | +$6.59 | 1.12 | $208.75 |
| **Combined** | **144** | **39.6%** | **+$804.26** | **+2.68%** | **0.68** | **-6.7%** | **+$5.59** | **1.11** | **$1,185.16** |

Exit-reason breakdown: BTC stop 28 / target 17 / signal 2;
ETH stop 30 / target 23 / signal 2; HYPE stop 24 / target
17 / signal 1. Combined: stop 82, target 57, signal 5,
max_hold 0. Net % is the final-equity return ($30k
combined -> $30,804.26); no position was open at the last
bar, so Net $ equals the equity move exactly.

## Verdict: net positive, on a PF of 1.11 -- do not mistake it for an edge

Combined +$804.26 on 144 trades (win rate 39.6%, PF 1.11,
Sharpe 0.68) is a small positive, but the shape of it is
the warning: expectancy is +$5.59 per trade against
$8.23 of fees per trade, so the gross edge (+$1,989.42
before fees) is barely above the cost of trading it.
BTC loses in every variant tested (see CALIBRATION.md)
and ETH (+$713, PF 1.27) does most of the work; HYPE
is a modest +$277. Any one of the larger winners
turning into a loser flips the combined figure, and the
run-length sensitivity (4 bars -> -$249, 8 bars ->
-$423) shows the shipped 6-bar reading sits between
two losing readings.

The exits are stop/target-dominated (139 of 144): the
opposite-reclaim signal exit fires only 5 times, so the
"exit on opposite reclaim" leg of the brief is not
what resolves trades in practice -- the 2xATR stop and
3xATR target are. The 120-bar max hold never fired.

Honest read: a frequently-firing, two-sided VWAP
reclaim that roughly breaks even after fees on this
window (PF 1.11, Sharpe 0.68). It is a "not a loser"
result, not a green light. See CALIBRATION.md for why
the 6-bar run and the 3xATR target drive everything
and why the target-off reading (+$3,715) must not be
chased.

## Mechanism

indicators.py computes the daily-anchored VWAP
(base.anchored_vwap: cumulative typical-price x volume
/ cumulative volume since 00:00 UTC), Wilder ATR(14),
and the 12-bar VWAP slope. signals.py fires long_entry
when the close crosses back above VWAP after >= 6 bars
below it with a flat-to-rising 12-bar VWAP slope, and
short_entry symmetrically; long_exit is the short-entry
condition and short_exit the long-entry condition. The
house 2xATR stop / 3xATR trail / 3xATR target sit
behind the signal exit, with a 120-bar max hold.

Source: VWAP definition --
https://www.investopedia.com/terms/v/vwap.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 144 trades is a workable sample but the per-coin
  splits (47/55/42) are thinner, the three coins are not
  independent bets, and BTC loses in every variant.
- The result is sensitive to the 6-bar run length (see
  CALIBRATION.md) and to whether the 3xATR target is
  on -- both are brief-specified, not tuned, but the
  sensitivity means the +$804 print is fragile.
- Never tune the shipped config on this window.

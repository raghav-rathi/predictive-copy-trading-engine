# Opening Range Breakout (Crabel) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 13:00 UTC Nov 29): 6,232 bars BTC/ETH, 6,230 HYPE. Funding
not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=30 bars. Both sides.

## Results (shipped config: OR = first 4 bars of the UTC day,
entry in the 04:00-08:00 window on a close beyond the OR
level with a bar range at least the Stretch; one entry per
day per side; exit on a close back across the opposite OR
level or when the next day's range completes; 2xATR stop,
3xATR trail, 24-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 161 | 38.5% | -$1,529.98 | -15.3% | -1.14 | -18.4% | -$9.50 | 0.81 | $1,632.79 |
| ETH | 156 | 32.1% | -$1,468.00 | -14.7% | -1.02 | -16.9% | -$9.41 | 0.82 | $1,222.75 |
| HYPE | 185 | 38.9% | +$934.51 | +9.3% | 0.71 | -13.4% | +$5.05 | 1.09 | $1,014.25 |
| **Combined** | **502** | **36.7%** | **-$2,063.46** | **-6.9%** | **-0.62** | **-12.1%** | **-$4.11** | **0.92** | **$3,869.79** |

Exit-reason breakdown: BTC stop 109 / signal 44 / max_hold 8;
ETH stop 110 / signal 42 / max_hold 4; HYPE stop 127 /
signal 45 / max_hold 13. Net % is the final-equity return
($30k combined -> $27,936.54); Net $ is the sum of
closed-trade PnL.

## Verdict: a loser, and the stops say why

Combined -$2,063 on 502 trades (win rate 36.7%, PF 0.92)
is a plain loser, but the mechanism is informative: 346 of
502 exits (69%) are the 2xATR hard stop. Breakouts of the
4-bar opening range mostly do not follow through -- price
breaks out in the 04:00-08:00 window, then reverses into
the stop before the close-based exit can save it. The
signal exits (131) are the minority, so the close-based
"failed breakout" exit is not doing the work; the stop is.

Gross PnL before fees is +$1,806 combined (BTC +$103, ETH
-$245, HYPE +$1,949) -- the system is roughly break-even
before costs, and the $3,870 of fees on 502 trades flips it
negative. HYPE is the only winner (+$934.51, PF 1.09,
Sharpe +0.71); BTC and ETH lose almost identically
(-$1,530 and -$1,468), which is what you expect from two
coins breaking the same narrow range on the same days.

Contrast with batch 49's `orb_fade` (same range, opposite
trade): the fade lost -$6,279 on 783 trades, the breakout
loses -$2,063 on 502. Neither direction of this opening
range has an edge on 1h crypto in this window -- the fade
churns worse, the breakout bleeds slower, but both lose.
The 4-bar UTC opening range is too narrow to mean anything
on 1h crypto: price breaks it and re-enters it within the
same morning, so the breakout is usually noise, not a
trend day. Honest read: no edge here; do not trade either
direction of this range without a follow-through filter
that actually binds (the Stretch filter does not -- see
CALIBRATION.md).

## Mechanism

indicators.py computes each UTC day's opening range from its
00:00-03:00 bars and forward-fills it from 04:00, plus the
Stretch (10-bar mean of min(H-O, O-L) over the bars before
the current bar). signals.py enters on the first qualifying
bar per day per side in the 04:00-08:00 window (close beyond
the OR level, bar range >= Stretch), and exits on a close
back across the opposite OR level or at the next day's
04:00 bar (range completion). Entry signals: BTC 84 long /
78 short, ETH 82 / 75, HYPE 100 / 85 (one BTC and one ETH
signal fired while a position was already open and the
harness ignored them, hence 161/156 closed trades vs 162/157
signals; HYPE signals and trades match at 185).

Source: Crabel NR4 / Opening Range Breakout --
https://ideas.finetiqsystems.com/en/ideas/crabel-nr4-orb/

## Limitations

- 502 trades: the backtest measures a stop-dominated
  churn regime, not a handful of clean trend days;
  per-trade expectancy (-$4.11) is small next to the fee
  drag, and gross PnL near zero means the verdict is
  fee-driven: at zero fees this is roughly break-even, not
  an edge.
- Single ~8.5-month crypto window; funding unmodeled;
  next-bar-open execution vs idealized entry.
- The Stretch filter is nearly non-binding in this window
  (see CALIBRATION.md): the shipped config is effectively
  a plain OR breakout, and the plain OR breakout loses.
- Never tune the shipped OR window, entry window, or
  Stretch length on this window.

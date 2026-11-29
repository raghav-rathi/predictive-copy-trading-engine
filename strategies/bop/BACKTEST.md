# Balance of Power (Livshin) — Backtest

**Data:** Hyperliquid 1h bars, BTC + ETH + HYPE, read from the
local cache only (`data/candles/{BTC,ETH,HYPE}_1h.csv`), pinned
batch-50 window ms `[1773525600000, 1795960800000)`
(2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last
bar 2026-11-29 13:00 UTC): 6,232 bars BTC/ETH, 6,230 HYPE.
Funding not modeled (fully offline run).
**Costs:** 0.045% taker fee + 0.01% slippage per side.
**Sizing:** 1% equity risk per trade on the 2xATR stop, 3x
leverage cap, $10k start per coin. WARMUP=30 bars.

## Results (shipped config: EMA(14) of raw BOP, zero-cross
entries/exits; 2xATR stop, 3xATR trail, 48-bar max hold)

| Coin | Trades | Win% | Net $ | Net % | Sharpe | MaxDD | Expectancy | Profit factor | Fees |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 1341 | 20.6% | -$8,895.46 | -89.0% | -9.00 | -89.5% | -$6.63 | 0.51 | $5,950.11 |
| ETH | 1287 | 21.7% | -$7,090.68 | -70.9% | -4.75 | -72.3% | -$5.51 | 0.67 | $6,195.57 |
| HYPE | 1217 | 23.3% | -$6,063.02 | -60.6% | -3.86 | -65.7% | -$4.98 | 0.73 | $3,778.89 |
| **Combined** | **3845** | **21.8%** | **-$22,049.17** | **-73.5%** | **-7.17** | **-74.6%** | **-$5.73** | **0.64** | **$15,924.57** |

Exit-reason breakdown: BTC signal 1077 / stop 264; ETH
signal 1044 / stop 243; HYPE signal 1032 / stop 185.
Combined: signal 3153, stop 692, max_hold 0, target 0.
Net % is the final-equity return ($30k combined ->
$7,950.83); Net $ is the sum of closed-trade PnL.

Per side (shipped run, grouped by side; sizing follows the
shared equity path, so these are attribution, not
standalone runs): longs 1,921 trades, 409 wins (21.3%);
shorts 1,924 trades, 429 wins (22.3%). Neither side works;
the loss is symmetric, not a one-sided failure.

## Verdict: a clear loser — do not trade this

Combined -$22,049.17 on 3,845 trades (win rate 21.8%, PF
0.64, Sharpe -7.17) loses 73.5% of the combined $30k in
one 8.5-month window. BTC alone loses 89.0% of its $10k
(maxDD -89.5%). Every coin loses, every side loses, and
the loss is not a fee story: gross PnL before the
$15,924.57 of fees is already -$6,124.60 (BTC -$2,945.36,
ETH -$895.11, HYPE -$2,284.13). Fees then multiply the
damage roughly 3.6x because the strategy turns over so
fast.

Three facts explain it:

1. **The smoothed BOP still flips constantly on 1h
   crypto.** EMA(14) cuts the raw BOP's ~3,300 sign
   changes per coin to ~1,300 crosses, but that is still
   a flip every ~4.6 bars; average hold is 4.2–4.8 hours
   (see CALIBRATION.md). A zero-cross of a bounded
   oscillator on hourly bars is mostly noise, and each
   flip pays the 0.055%-per-side round-trip cost.
2. **The win rate is ~22% with no compensating winners.**
   PF 0.51–0.73 means losers outweigh winners even before
   costs; the 2xATR stop / 3xATR trail does not rescue the
   entries because the entries have no directional edge
   at this horizon — 82% of exits are the opposite
   zero-cross (signal), i.e. the trade is reversed out
   almost as soon as it is put on.
3. **The 48-bar max hold never binds** (0 max_hold exits):
   the strategy exits itself long before any hold cap
   could matter, so the hold parameter is irrelevant to
   this result.

Honest read: the Livshin zero-cross, as specified, has no
edge on 1h BTC/ETH/HYPE in this window. It is a churn
machine: ~3,845 flips, ~22% wins, and a near-total loss
of equity. Do not ship, do not size up, do not "fix" it
by tuning the smoothing length on this window — that
would be fitting noise. The mechanism would need a
fundamentally different trigger (e.g. a threshold band
around zero, or a longer smoothing window chosen on
out-of-sample data) before it deserves another look.

## Mechanism

indicators.py computes raw BOP = (close - open) /
(high - low) per bar (0 on zero-range bars) and smooths
it with EMA(14), plus ATR(14) for risk. signals.py fires
long_entry on a cross of smoothed BOP above 0, short_entry
on a cross below 0, with exits on the opposite cross --
each flip fires on exactly one bar; the harness executes
each at the next bar's open. The house 2xATR stop / 3xATR
trail sit behind the signal exits, with a 48-bar max hold.

Source: Balance of Power — Igor Livshin --
https://www.investopedia.com/terms/b/balanceofpower.asp

## Limitations

- Single ~8.5-month window, all three coins in the same
  regime for much of it; funding unmodeled; next-bar-open
  execution vs idealized entry.
- 3,845 trades is a large sample, but the three coins are
  not independent bets, and the result is one window in a
  down-drifting regime.
- The result is sensitive to the flip frequency, which is
  a property of the oscillator at this horizon, not of the
  risk parameters.
- Never tune the shipped parameters on this window.

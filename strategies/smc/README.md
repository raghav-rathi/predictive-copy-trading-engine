# Smart Money Concepts (SMC)

A Smart Money Concepts system on 1h candles: market structure from
swing pivots, entries on order-block retests, exits on changes of
character.

## Mechanism

1. **Swing pivots (5-bar).** A swing high at bar k if its high is
   strictly greater than the highs of the 2 bars each side; a swing
   low mirrors it. The most recent confirmed swing high/low are the
   structure levels. A pivot is only knowable once bars k+1 and k+2
   have closed, so confirmed pivots lag by 2 bars — the state
   machine never tests a close against a level that was not yet
   knowable (see CALIBRATION.md).
2. **Structure.** The prevailing trend is +1 (uptrend) or -1
   (downtrend), set by the first close beyond a swing level.
3. **BOS (break of structure).** Close crosses above the last swing
   high while in an uptrend, or below the last swing low while in a
   downtrend — trend continuation.
4. **CHoCH (change of character).** Close crosses above the last
   swing high while in a downtrend, or below the last swing low
   while in an uptrend — the trend flips.
5. **Order block.** The last opposing candle before the break: the
   last down candle (close < open) before a bullish BOS/CHoCH, the
   last up candle before a bearish one. The block zone is that
   candle's body, [min(open, close), max(open, close)].
6. **Entry.** After a BOS/CHoCH, the first bar within 20 bars whose
   close lands back inside the block zone enters in the break's
   direction (long on a bullish block, short on a bearish one).
   One entry per event — the first retest consumes it. A newer
   break replaces any pending event.
7. **Exit.** The opposing CHoCH (bearish CHoCH exits a long,
   bullish CHoCH exits a short). Behind it sit the house risk
   exits: 2xATR hard stop, 3xATR chandelier trail, 48-bar max hold.

## Parameters (fixed, not tuned)

| Parameter | Value |
|---|---|
| Pivot | 5-bar (2 each side), strict inequality |
| Pivot confirmation lag | 2 bars |
| Retest window | 20 bars |
| OB search | last opposing candle, strictly before the break bar, max 100 bars back |
| Stop | 2.0x ATR(14) |
| Trail | 3.0x ATR(14) chandelier |
| Target | none |
| Max hold | 48 bars |
| Risk per trade | 1% of equity |
| Max leverage | 3.0x |
| Fee / slippage | 0.045% / 0.01% per side |
| Warmup | 50 bars |

## Sources

- Smart Money Concepts (SMC): How Institutional Price Action Really
  Works — BY Strategy, MQL5 blog, 2026-07-05:
  https://www.mql5.com/en/blogs/post/772237
  (Methodology write-up; note it promotes the author's paid MT5 SMC
  indicator. FVGs, liquidity pools, and strong/weak levels from the
  post are not implemented — they were not in the brief.)

## Backtest

Batch-50 window, 2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC,
BTC/ETH/HYPE 1h, local cache only, funding not modeled. See
BACKTEST.md: combined **-$2,751 on 426 trades (28.2% win, PF 0.85,
Sharpe -1.29)** — a loser on all three coins. Do not ship live.

Run it with `python3 strategies/smc/run_backtest.py` from the repo
root (or `python3 scripts/run_pinned_backtest50.py smc` — the two
agree exactly). Tests: `python3 -m unittest strategies.smc.test_smc -v`
(15 tests, network-free).

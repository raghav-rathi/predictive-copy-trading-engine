# Session VWAP Mean Reversion — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Session anchor | UTC day (00:00 UTC reset) | Crypto trades 24/7; the spec's adaptation of the session VWAP. |
| Typical price | (H+L+C)/3 | Standard VWAP definition. |
| Band width | 2.0 sigma | The spec: a 2-sigma stretch is the fade trigger. |
| Band std window | 20 bars, sample std of (close − VWAP) | The spec; pandas rolling std (ddof=1). |
| ADX enter / exit | < 22 / > 25 | The spec: enter only in a range, exit when a trend breaks out. |
| ADX | Wilder ADX(14), shared `strategies.base.adx` | The spec; the base helper was already there, not re-implemented. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 100 | 20-bar band std + ADX(14) + margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (2.0 sigma / ADX 22)** | **383** | **46.7%** | **-5,591.73** | **0.63** | **3,024.48** |
| Alt A tighter (1.5 sigma / ADX 18) | 354 | 45.8% | -7,141.30 | 0.49 | 2,973.28 |
| Alt B wider (2.5 sigma / ADX 28) | 387 | 46.0% | -4,180.10 | 0.65 | 3,119.69 |

Every config loses, and the trade count barely moves (354–387):
the ADX filter, not the band width, is what throttles entries.
The wider band loses least (−$4,180, PF 0.65) and the tighter
band loses most (−$7,141, PF 0.49) — fading smaller stretches
is worse, which is the opposite of what a real mean-reversion
edge would look like. Neither alternate was adopted.

## Spec decisions / ambiguities

1. **ADX comes from `strategies.base.adx`.** The task brief
   said to implement Wilder ADX(14) in the strategy only if
   base.py lacked one; base.py has a full Wilder ADX (+DI/−DI)
   helper, so the strategy uses it directly. A unit test
   asserts the column reproduces base.adx exactly. No spec
   correction was needed beyond this reuse.
2. **Bands use the sample std (ddof=1).** pandas' rolling std
   default; the spec says "rolling 20-bar std" without
   specifying, and the difference between ddof=0/1 at n=20 is
   ~2.5% of band width — immaterial to the verdict.
3. **The first bars of each UTC day have a tiny VWAP sample.**
   Per spec, nothing is smoothed across days; a unit test
   asserts the VWAP resets to the first bar's typical price
   exactly at 00:00 UTC.
4. **ADX is valid from bar 26** (the base helper's DX smoothing
   needs 14 bars past the first valid DI at bar 13). Signal
   columns may fire from bar 26; the harness enforces the
   100-bar warmup at execution (unit-tested: no trade executes
   before bar 100).
5. **Entries and exits can never coincide**: a long entry needs
   close below VWAP − 2 sigma with ADX < 22; a long exit needs
   close at/above VWAP or ADX > 25.

## What the exits actually did

Shipped run (383 trades): 238 signal exits vs 145 stop exits.
The VWAP-return exit works as designed — most trades close on
the signal — but the win rate is 46.7% with PF 0.63, so the
winners are much smaller than the losers: price returns to
VWAP slowly and often keeps going, while the 2xATR stop cuts
the other side. The ADX filter admits only 36.6–41.5% of bars,
yet the admitted trades still lose — the range filter is not
finding ranges that actually revert.

## Diagnostics (over the window, post-warmup)

| Coin | Share of bars ADX < 22 | Band-touch bars (either side) |
|---|---|---|
| BTC | 36.6% | 908 |
| ETH | 38.0% | 812 |
| HYPE | 41.5% | 908 |

Band touches are frequent (812–908 bars) but only 458 entries
were signalled across the three coins: most touches happen
while ADX ≥ 22 or while a position is already open. The filter
is doing its job of throttling; the throttled trades still lose.

No bug fixes requiring re-runs, no PnL-selected tuning.

# Intraday Seasonality — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-51 window
2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC, 6,256 bars
BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 24-bar max hold). The shipped config was fixed from
the brief before any backtest was run; the variant below
is diagnostic only.

## Spec correction (required): min_periods 240 -> 10

The brief specifies the hour means as masked return columns
with rolling(720, min_periods=240).mean(). That can never
produce a value: each hour occurs once per 24 bars, so any
720-bar window holds at most 30 non-NaN values for a given
hour -- min_periods=240 is unreachable, every hour_mean
would be NaN forever, and the strategy would take zero
trades. The shipped value is min_periods=10, i.e. at least
10 of the 30 possible observations of that hour in the
window (10 days of that hour). First values appear at bar
~216 (hour 0's first return is NaN, so its 10th valid value
lands at bar 240); WARMUP=780 covers it. This is a
correction of an impossible parameter, not a tuning choice:
with min_periods=240 the strategy is undefined.

## Which UTC hours do the trailing means pick?

Bars where each hour is in the top-6, counted from WARMUP
onward (5,476 bars BTC/ETH, 5,474 HYPE; uniform expectation
is 6 x bars / 24 = ~1,369 bars per hour):

| UTC hour | BTC | ETH | HYPE |
|---|---|---|---|---|
| 00 | 1,139 | 1,310 | 2,185 |
| 01 | 535 | 185 | 1,041 |
| 02 | 614 | 573 | 1,190 |
| 03 | 1,317 | 1,256 | 265 |
| 04 | 1,842 | 1,255 | 1,645 |
| 05 | 220 | 586 | 905 |
| 06 | 746 | 1,216 | 2,034 |
| 07 | 1,023 | 1,004 | 1,550 |
| 08 | 2,810 | 2,183 | 1,739 |
| 09 | 1,183 | 454 | 1,026 |
| 10 | 749 | 407 | 2,000 |
| 11 | 2,831 | 3,400 | 1,627 |
| 12 | 1,228 | 1,271 | 1,497 |
| 13 | 1,072 | 1,430 | 1,263 |
| 14 | 2,840 | 1,718 | 1,655 |
| 15 | 2,269 | 2,328 | 1,252 |
| 16 | 1,279 | 1,878 | 1,427 |
| 17 | 1,247 | 2,222 | 933 |
| 18 | 97 | 258 | 675 |
| 19 | 1,884 | 1,918 | 1,757 |
| 20 | 2,247 | 2,256 | 827 |
| 21 | 1,659 | 1,893 | 1,707 |
| 22 | 781 | 1,055 | 799 |
| 23 | 1,244 | 800 | 1,845 |

Three things stand out:

1. **The learned hours are not QuantPedia's.** BTC's
   most-picked hours are 14:00 (2,840 bars, 52%), 11:00
   (2,831) and 08:00 (2,810); 22:00 (781) and 23:00
   (1,244) sit below the uniform expectation. The
   03:00/04:00-weakest half-agrees (05:00 is near the
   bottom on BTC at 220), but the strong-hours finding
   does not reproduce on this window.
2. **The seasonality is coin-specific.** ETH agrees with
   BTC on 11:00 (3,400 bars, 62%) but HYPE's top hours
   are 00:00 (2,185), 06:00 (2,034) and 10:00 (2,000) --
   a different set entirely. A single "crypto day" does
   not exist in this data.
3. **18:00 UTC is near-universally weak** (97 bars on BTC,
   258 on ETH, 675 on HYPE) and 01:00 is weak on BTC/ETH
   -- the only cross-coin agreement, and it is on the
   weak side, not the strong side the strategy longs.

The concentration is strong (top hours picked 2x the
uniform rate, bottom hours near zero) because the 30-day
means move slowly -- ranks are persistent for weeks, so
the strategy holds the same hours' runs for long stretches
and flips only when the slow means cross.

## Sensitivity: top-6 -> top-3

Varying ONE parameter -- the set size, 6 shipped vs 3 --
keeping everything else identical:

| Variant | Coin | Trades | Win% | Net $ | PF |
|---|---|---|---|---|---|
| Top-6 (shipped) | BTC | 1,890 | 35.7% | -$9,322 | 0.41 |
| Top-6 (shipped) | ETH | 1,862 | 37.1% | -$8,640 | 0.48 |
| Top-6 (shipped) | HYPE | 1,807 | 42.9% | -$7,852 | 0.61 |
| Top-6 (shipped) | **Combined** | **5,559** | **38.5%** | **-$25,815** | **0.51** |
| Top-3 | BTC | 1,090 | 35.4% | -$7,545 | 0.48 |
| Top-3 | ETH | 1,065 | 37.6% | -$7,005 | 0.52 |
| Top-3 | HYPE | 1,069 | 45.0% | -$6,047 | 0.61 |
| Top-3 | **Combined** | **3,224** | **39.2%** | **-$20,597** | **0.54** |

Top-3 loses $5,218 less, purely by trading less (3,224
trades vs 5,559 -- shorter runs, fewer round trips, less
fee drag). It is still a heavy loser on every coin (PF
0.48-0.61), so this is not an improvement worth shipping:
picking top-3 on this window would be tuning to PnL, and
it would still be a losing system. The sensitivity check
says the loss is driven by the per-trade edge (negative
on both sides, see BACKTEST.md), not by the set size.

## Audit

- **Lookahead audit:** no lookahead found. Hour means at
  bar i use only returns through bar i; hour_next is
  computed from bar i's own timestamp; rank membership of
  hour_next is evaluated with data through bar i. The
  truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on the
  frame truncated at j.
- **Partial-validity exits (documented):** before all 24
  means are valid (bars ~217-240), an hour whose mean is
  already valid can rank in the top-6 while the next
  hour's mean is still NaN, so an exit fires with no
  position behind it. Harmless -- the harness ignores
  exits with no position, and WARMUP=780 means none of
  this reaches the backtest.
- **Source check:** the mechanism (trailing hour means,
  rank the 24 hours, trade the strong/weak runs) follows
  the QuantPedia seasonality premise; the hours are
  learned, not hard-coded, per the brief. The learned
  hours do not reproduce QuantPedia's 22:00/23:00 on this
  window (see above) -- that is a finding about the
  premise, not an implementation error.
- **Tests:** 19/19 pass (`python3 -m unittest
  strategies.intraday_seasonality.test_intraday_seasonality`).
- **No parameter was tuned to PnL.** The lookback (720),
  min_periods (10, corrected from an impossible 240),
  set size (6), exits, and risk config are fixed from the
  brief.

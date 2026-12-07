# Weekend Effect — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-58 window
2026-03-14 22:00 UTC → 2026-12-07 14:00 UTC, 6,424 bars
BTC/ETH, 6,422 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 56-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Window, thresholds, limitations

- **Window:** ms `[1773525600000, 1796652000000)`, re-derived
  for batch 58 (2026-03-14 22:00 UTC → 2026-12-07 14:00
  UTC exclusive). 38 weekends per coin.
- **Thresholds (all fixed from the brief, none tuned):**
  entry Friday 20:00 UTC (signal on the Friday 19:00 bar,
  executed at the next bar's open); exit Monday 00:00 UTC
  (signal on the Sunday 23:00 bar); direction = sign of
  Friday's return, Friday 00:00 open → Friday 19:00 close;
  volatility filter skips the weekend if the Friday 19:00
  bar's 1h range > 2x ATR(14); 2xATR stop, 3xATR trail,
  56-bar max hold, 1% risk/trade, 3x leverage cap.
- **Limitations:** 38 weekends is a small sample; the
  weekend leg is a single 52-bar hold per week with no
  intraday signal exit (only the stop/trail can cut it
  early); HYPE's history starts 2h into the window
  (first bar 2026-03-15 00:00 UTC) but that costs no
  weekends — all 38 Fridays are present on all coins.

## How this differs from the shipped calendar strategies

- **vs `day_of_week_effect` (batch 49, +$5,064):** that
  engine trades INTRADAY weekday legs — long Mondays
  (enter Sunday 23:00, exit Monday 23:00) and short
  Thursdays (enter Wednesday 23:00, exit Thursday 23:00),
  with the direction FIXED per weekday from the
  literature. `weekend_effect` trades a different
  session (Friday 20:00 → Monday 00:00, the weekend
  itself) and its direction is DATA-DEPENDENT — it
  follows whatever Friday did, long or short. No leg,
  no entry hour, and no exit overlaps with
  `day_of_week_effect`: the Thursday short exits Friday
  00:00, twelve hours before this engine's first possible
  entry, and the Monday long exits Monday 23:00, a full
  day after this engine's Monday 00:00 exit.
- **vs `turn_of_month`:** that engine is a monthly
  calendar effect — long-only, entered on the last
  calendar day of the month and held into the 3rd/4th
  of the next month. `weekend_effect` is weekly, two-
  sided, and direction-dependent. The mechanisms do not
  overlap; a turn-of-month weekend and a weekend-effect
  weekend can coincide, but neither strategy's signal
  depends on the other's calendar.
- **Why a distinct weekend variant was worth testing
  despite the family resemblance:** the weekday legs
  are intraday, weekday-liquidity trades; the weekend
  is the one session with no traditional-market flow
  and thinnest liquidity, and the direction here is
  Friday's own momentum rather than a fixed weekday
  bias. The test result (gross -21.7bp/trade) says the
  weekend does NOT carry Friday's momentum — the
  opposite of the weekday legs' finding, which is
  itself informative: calendar effects do not
  generalize across sessions.

## Diagnostic: the volatility filter

The filter fired exactly once per coin on BTC and ETH
(the 2026-05-22 weekend) and never on HYPE. Re-running
with the filter disabled (diagnostic only, same window
and costs) gives BTC 38 trades net -$430.56 (vs -$470.49
shipped) and ETH 38 trades net -$29.30 (vs -$56.51
shipped). The two skipped trades were both small
winners that exited on the trailing stop (BTC short
+$40.25, ETH short +$27.32). So the filter cost ~$40 /
~$27 of realized PnL on this window — negligible, and
it did what it was built to do (keep a violent Friday
close out of the book). The verdict is unchanged either
way: with or without the filter the strategy loses
gross. Do not loosen or remove the filter on the
strength of this diagnostic — one skipped weekend is
not evidence about the filter, and the filter's purpose
is risk control, not PnL.

## Diagnostic: exit composition

88 of 112 exits (79%) are stops/trails and 24 are the
timed Monday exit. The stop dominance is expected for a
52-bar hold with a 2xATR stop in a reversing regime —
the position is usually stopped out before Monday. This
is a property of the trade on this data, not a defect
to tune away: widening the stop to let more legs reach
Monday would be fitting the stop to the same 38
weekends.

## One-line verdict

- **Shipped (Friday-momentum weekend, 2xATR filter):**
  combined -$1,996.01 on 112 trades, PF 0.64, Sharpe
  -1.39, maxDD -11.8% (taker); -$1,873.26 under the
  maker-with-haircut model — FAIL on both cost models,
  loses gross (-21.7bp/trade). Friday momentum does not
  survive the weekend.

## Audit

- **Lookahead audit:** no lookahead found. weekday/hour
  come from the bar's own timestamp; `day_open` is the
  current day's 00:00 open; `fri_ret` uses closes
  through the Friday 19:00 bar only; the filter uses
  that bar's range and ATR(14) through that bar. The
  truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on
  the frame truncated at j.
- **Source check:** the weekend session and
  Friday-momentum continuation are the brief's
  mechanism; the day-of-week literature behind the
  sibling strategy is Decourt et al. 2017 / Caporale &
  Plastun 2018 (see `day_of_week_effect`). No
  parameter was tuned to PnL — the entry/exit hours,
  the Friday-return definition, the 2x ATR filter
  multiple, and the risk config are fixed from the
  brief.
- **Tests:** 15/15 pass (`python3 -m unittest discover
  -s strategies/weekend_effect -t .`).

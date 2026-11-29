# Opening Range Breakout (Crabel) — Calibration

Stretch-filter sensitivity on the same Hyperliquid 1h data
as BACKTEST.md (BTC/ETH/HYPE, pinned batch-50 window
2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC, 6,232 bars
BTC/ETH, 6,230 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 24-bar max hold). The sweep re-runs
`add_signals(df, stretch_filter=...)` -- everything else
stays fixed. The shipped config was fixed from the source
before any backtest was run; this variant is diagnostic only.

## Stretch filter on vs off

| Variant | Coin | Entries L/S | Trades | Win% | Net $ | Sharpe | PF | Expectancy |
|---|---|---|---|---|---|---|---|---|
| Stretch on (shipped) | BTC | 84 / 78 | 161 | 38.5% | -$1,530 | -1.14 | 0.81 | -$9.50 |
| Stretch on (shipped) | ETH | 82 / 75 | 156 | 32.1% | -$1,468 | -1.02 | 0.82 | -$9.41 |
| Stretch on (shipped) | HYPE | 100 / 85 | 185 | 38.9% | +$935 | 0.71 | 1.09 | +$5.05 |
| Stretch on (shipped) | **Combined** | — | **502** | **36.7%** | **-$2,063** | **-0.62** | **0.92** | **-$4.11** |
| Stretch off | BTC | 84 / 78 | 161 | 38.5% | -$1,530 | -1.14 | 0.81 | -$9.50 |
| Stretch off | ETH | 82 / 75 | 156 | 32.1% | -$1,468 | -1.02 | 0.82 | -$9.41 |
| Stretch off | HYPE | 100 / 86 | 185 | 38.9% | +$935 | 0.71 | 1.09 | +$5.05 |
| Stretch off | **Combined** | — | **502** | **36.7%** | **-$2,063** | **-0.62** | **0.92** | **-$4.11** |

## One-line verdict

- **The Stretch filter is nearly non-binding.** With it
  off, exactly one extra entry signal appears (a HYPE
  short) and zero extra trades close: identical PnL on
  every coin. The reason is arithmetic, not a bug: the
  Stretch is the mean of min(H-O, O-L), which is at most
  half a bar's range on average and usually far less,
  while a bar that closes outside the opening range
  almost always has a full range well above that mean.
  The filter only bites on a bar that closes beyond the
  range on a tiny body -- which, on 1h crypto, is rare.
  The shipped config is therefore effectively a plain
  opening-range breakout, and the plain breakout loses
  (see BACKTEST.md). Do not ship a "no-Stretch" variant
  on the strength of this diagnostic -- it is the same
  system -- and do not lengthen or re-weight the Stretch
  to make it bind: that would be tuning to this window.

## Spec corrections made during implementation

- **Stretch window (clarified, not tuned):** the brief
  said "10-bar average of min(open-to-high, open-to-low)
  ... computed causally on completed bars" without
  saying whether the breakout bar itself counts. The
  Stretch at bar i is computed over the 10 bars strictly
  BEFORE bar i (rolling mean shifted by 1), so the filter
  is independent of the bar being judged. Including the
  breakout bar would make the filter partly
  self-referential (a big breakout bar inflates its own
  Stretch). The prior-10 reading is also the standard
  Crabel reading (Stretch from prior sessions).
- **Entry is a level condition, not a cross:** the brief
  says "a bar closes above OR_high". Implemented as
  `c > or_high` on the bar, so a breakout that closes on
  the 04:00 bar itself is picked up. (The sibling
  `orb_fade` needs a cross to detect a break, because its
  level series starts at 04:00 with no prior-bar level;
  this strategy has no such constraint.)
- **Next-day reset (clarified):** "exit ... on the next
  day's range completing" is implemented as an exit
  signal on the 04:00 bar of the next UTC day -- the
  first bar on which the new day's range is exposed --
  executing at the 05:00 open. A position entered today
  cannot self-exit at its own 04:00 bar (entries are
  recorded after the exit check in the same loop pass).
  The reset roughly coincides with the 24-bar max hold
  (entry at 05:00-09:00 open, reset at next day's 05:00
  open), which is why max_hold exits are only 25 of 502.
- **One entry per day per side** is enforced on the
  signal arrays (first qualifying bar only), independent
  of whether the harness took the trade -- so a fast
  stop-out inside the window does not re-enter the same
  day.

## Audit

- **Lookahead audit:** no lookahead found. The OR level
  of a day uses only that day's 00:00-03:00 bars and is
  exposed from 04:00 on; the Stretch uses only bars
  strictly before the current bar; entries are level
  conditions on the current bar's close, executed at the
  next bar's open by the harness. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether
  computed on the full frame or on the frame truncated
  at j.
- **Source check:** the mechanism (4-bar opening range,
  Stretch volatility filter, entry in the hours after the
  range, exit on failure or next-day reset) matches the
  cited Crabel NR4/ORB write-up. The source does not
  prescribe the exit levels used here beyond the
  failure/next-day logic; the 2xATR stop / 3xATR trail /
  24-bar hold are the house standard, not Crabel's.
- **Tests:** 18/18 pass (`python3 -m unittest
  strategies.orb_breakout.test_orb_breakout`).
- **Runners agree exactly:** `strategies/orb_breakout/
  run_backtest.py` and `scripts/run_pinned_backtest50.py
  orb_breakout` produce identical per-coin metrics.
- **No parameter was tuned to PnL.** OR_N=4, the
  04:00-08:00 entry window, Stretch length 10, and the
  house risk config are fixed from the brief.

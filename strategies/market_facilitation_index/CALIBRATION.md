# Bill Williams Market Facilitation Index — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| MFI | (H−L)/V, 0 when V = 0 | Williams' definition; zero volume has no facilitation. |
| Classification | vs prior bar, strict inequalities | Green/Fade/Fake/Squat per Williams; equal MFI or equal volume counts as "down". |
| Entry | previous bar Squat + close past squat extreme + volume up vs squat bar | Williams' squat-absorption resolution, per spec. |
| Entry volume factor | 1.0x (any increase) | The spec: "volume up vs the squat bar". |
| Exit | Fade bar OR close past the squat bar's other extreme | The spec: failed breakout + momentum dying. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | MFI needs one prior bar; 30 leaves ample margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (vol > 1.0x, Fade + fail exit)** | **1176** | **36.3%** | **-8,030.55** | **0.73** | **7,716.80** |
| Alt A stricter entry (vol > 1.5x squat bar) | 755 | 36.4% | -5,223.42 | 0.75 | 5,471.88 |
| Alt B Fade-only exits (no failed-breakout exit) | 1098 | 39.0% | -6,743.89 | 0.78 | 7,458.44 |

Every config loses. Requiring 1.5x volume cuts trades by a
third and the loss by a third (−$5,223, PF 0.75) — the extra
participation filter removes some noise, but the remaining
trades still lose. Dropping the failed-breakout exit also helps
(−$6,744, PF 0.78, win rate 39.0%): the failed-breakout exit
was cutting winners, not just losers. Neither alternate was
adopted; both only make a loser smaller.

## Spec decisions / ambiguities

1. **"The squat bar's low/high" for the exit is the most
   recent squat bar's low/high.** The signal layer is
   stateless — it cannot know which squat triggered the open
   position — so squat_high / squat_low forward-fill from the
   last squat print. This is the one genuine spec ambiguity in
   this strategy, and the reading is documented here rather
   than silently assumed. Note the failure mode it creates: a
   new squat printing while a position is open moves the
   failed-breakout reference. Alt B in the sweep (Fade-only
   exits) removes that reference entirely and does better,
   which suggests the moving reference hurts.
2. **Strict inequalities for classification.** MFI up means
   strictly greater than the prior bar; equal MFI or equal
   volume counts as down. Ties are rare on real data and the
   choice is documented, not tuned.
3. **Bar 0 is classified as none of the four** (no prior bar).
   A naive implementation would call bar 0 a Fade (MFI "down"
   from NaN); the unit tests pin the none-classification.
4. **Entries can repeat while flat.** If two consecutive bars
   each follow a squat and resolve upward, both signal long;
   the harness takes the first and ignores the second. This is
   harness behaviour, not a bug.
5. **Entries and exits can never coincide on the same bar**:
   an entry needs volume up vs the squat bar, a Fade exit
   needs volume down; and an entry bar closes past the squat
   extreme on its own side, above the failed-breakout level on
   the other side.

## What the exits actually did

Shipped run (1,176 trades): 892 signal exits vs 284 stop
exits. The Fade exit dominates — Fade bars are common (835–
1,046 per coin over the window), so positions get closed
quickly, often within a few bars of entry. Win rate 36.3%
with PF 0.73: the squat resolution has a small directional
lean (HYPE longs are nearly breakeven at −$91 on 188 trades)
but not enough to survive the stop/trail and fees.

## Diagnostics (over the window, post-warmup)

| Coin | Squats | Green | Fade | Fake |
|---|---|---|---|---|
| BTC | 2119 | 893 | 1046 | 2317 |
| ETH | 2342 | 728 | 835 | 2470 |
| HYPE | 2151 | 861 | 1002 | 2359 |

Squats are frequent (~2,100–2,300 per coin, a third of all
bars) and Fake is the most common class — on hourly crypto,
range narrowing with rising volume is usually just a quiet
hour, not absorption before a move. Only 1,493 squat
resolutions were signalled from ~6,600 squats: most squats
are followed by bars that close inside the squat range.

No bug fixes requiring re-runs, no PnL-selected tuning.

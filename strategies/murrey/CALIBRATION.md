# Murrey Math Octave Grid — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-50 window
2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC, 6,232 bars
BTC/ETH, 6,230 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 48-bar max hold). The shipped config was fixed from
the brief before any backtest was run; the variant below
is diagnostic only.

## Spec corrections found during implementation

### 1. The frame must be lagged one bar (required, not a choice)

The brief defined H64[i] / L64[i] over bars i-63..i, i.e.
including the current bar. With that window the rejection
entries can never fire, by construction:

    L64[i] <= l[i] <= c[i] <= h[i] <= H64[i]

so a close is never below 0/8 and never above 8/8 at any
bar. The shipped implementation therefore lags the frame
one bar: the levels at bar i are the trailing 64-bar range
over bars i-64..i-1 (the frame as it stood before the
current bar's close). This is the closest faithful
reading -- the octave is still the recent 64-bar range,
and the current close is judged against it. Levels are
first valid at bar 64; WARMUP=70 covers it.

### 2. The frame ratchets to the probe low/high (consequence, documented)

Because the frame is trailing, a probe bar's own low
becomes the new 0/8 level on the next bar. The "cross back
above 0/8" is therefore measured against the *updated*
frame: in practice the entry fires on the first close back
above the probe bar's low, which is weaker than recovering
above the pre-probe octave bottom. The mirror holds at
8/8. This is the direct implementation of the brief's rule,
not an added filter, and it is part of why the entry fires
often (494 trades across the three coins).

### 3. No octave rounding (simplification, per the brief)

Classic Murrey Math rounds the octave to a standard frame
(powers of two / Murrey's table). The brief fixes the raw
64-bar range as the frame, so no rounding is applied.
A rounded-frame variant was not tested -- it would be a
different strategy, not a calibration of this one.

## Diagnostic: touch-only entries vs rejection entries

The shipped entry requires a close on the far side of the
extreme level within the last 3 bars, on top of the cross
back. The diagnostic variant drops the probe requirement
and enters on any cross back above 0/8 / below 8/8
(`crossed_above` / `crossed_below` alone). Results are
identical to the trade:

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF |
|---|---|---|---|---|---|---|
| Rejection (shipped) | BTC | 162 | 38.3% | -$1,737 | -1.30 | 0.80 |
| Rejection (shipped) | ETH | 137 | 47.4% | +$1,162 | 1.15 | 1.17 |
| Rejection (shipped) | HYPE | 195 | 38.5% | -$768 | -0.49 | 0.92 |
| Rejection (shipped) | **Combined** | **494** | **40.9%** | **-$1,343** | **-0.31** | **0.95** |
| Touch-only (no probe) | BTC | 162 | 38.3% | -$1,737 | -1.30 | 0.80 |
| Touch-only (no probe) | ETH | 137 | 47.4% | +$1,162 | 1.15 | 1.17 |
| Touch-only (no probe) | HYPE | 195 | 38.5% | -$768 | -0.49 | 0.92 |
| Touch-only (no probe) | **Combined** | **494** | **40.9%** | **-$1,343** | **-0.31** | **0.95** |

The probe filter is redundant: a cross back above 0/8
already implies the prior close was at or below the level,
and in this data it was strictly below within 3 bars in
every case. The shipped entry is therefore effectively
"first close back above the trailing 64-bar low after a
new low" (mirror at the top). The rejection language in the
brief sounds selective; the implementation is not. That is
a property of the rule as written, and any future version
that wants a genuinely selective fade would need a
different probe definition (e.g. close back above the
*pre-probe* level, or a minimum excursion below it) --
not a tweak to these parameters.

## One-line verdict

- **Shipped (rejection fade, exit at 4/8):** combined
  -$1,343 on 494 trades, PF 0.95 -- a loser, and a fee
  story on top (gross +$1,889 before $3,232 fees).
- **Touch-only variant:** identical -- the probe filter
  adds nothing. Do not ship a different entry filter on
  the strength of this diagnostic; there is nothing here
  to tune toward.

## Audit

- **Lookahead audit:** no lookahead found. Levels use
  only bars through i-1 (lagged frame); ATR(14) is Wilder
  smoothing; signals compare each bar's close only to its
  own frame. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator and
  signal values at bar j are identical whether computed on
  the full frame or on the frame truncated at j.
- **Source check:** the mechanism (octave split into
  eighths, 0/8 and 8/8 as extremes, 4/8 as the magnet,
  fade the extremes) matches the cited MQL5 Murrey Math
  write-up; the 64-bar trailing frame and the no-rounding
  simplification are the brief's, documented above.
- **Tests:** 15/15 pass (`python3 -m unittest
  strategies.murrey.test_murrey`).
- **Runner cross-check:** `strategies/murrey/run_backtest.py`
  and `scripts/run_pinned_backtest50.py murrey` agree
  exactly on every per-coin and combined figure.
- **No parameter was tuned to PnL.** The lookback (64),
  probe window (3 bars), exits, and risk config are fixed
  from the brief.

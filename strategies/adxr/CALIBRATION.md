# ADXR — Calibration

ADXR-gate sensitivity on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-50 window
2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC, 6,232 bars
BTC/ETH, 6,230 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 48-bar max hold). The sweep re-runs
`add_signals(df, adxr_gate=...)` -- everything else stays
fixed. The shipped config (gate on) was fixed before any
backtest was run; the gate-off variant is diagnostic only.

## ADXR gate on vs off

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF | Expectancy |
|---|---|---|---|---|---|---|---|
| Gate on (shipped) | BTC | 83 | 22.9% | -$2,311 | -2.91 | 0.38 | -$27.84 |
| Gate on (shipped) | ETH | 76 | 22.4% | -$1,468 | -1.48 | 0.60 | -$19.31 |
| Gate on (shipped) | HYPE | 89 | 31.5% | +$708 | 0.77 | 1.17 | +$7.96 |
| Gate on (shipped) | **Combined** | **248** | **25.8%** | **-$3,071** | **-1.76** | **0.74** | **-$12.38** |
| Gate off | BTC | 491 | 22.8% | -$5,226 | -3.35 | 0.66 | -$10.64 |
| Gate off | ETH | 457 | 26.3% | -$2,305 | -1.06 | 0.85 | -$5.04 |
| Gate off | HYPE | 511 | 26.8% | -$1,495 | -0.63 | 0.91 | -$2.93 |
| Gate off | **Combined** | **1,459** | **25.4%** | **-$9,026** | — | — | **-$6.19** |

## One-line verdict

- **Gate on (shipped):** combined -$3,071 on 248 trades.
- **Gate off:** combined -$9,026 on 1,459 trades, fees
  $9,573.91 (vs $1,956.79 gated). The gate removes 83%
  of trades, saves ~$5,955, and flips HYPE from -$1,495
  to +$708 -- the gate is doing real filtering work.
- **But:** gated BTC expectancy (-$27.84/trade) is worse
  than ungated (-$10.64/trade). The gate keeps the
  entries that look strongest and they lose more per
  trade. Filtering toward "strengthening trends" selects
  for entries that are late, not entries that win.
- **Shipped decision:** keep the gate on as specified.
  It is the system Wilder describes and the one fixed
  before the backtest; the diagnostic shows it helps
  relative to no gate, but the system still loses, so
  there is nothing here to rescue by tuning.

## Spec corrections found during implementation

1. **WARMUP=40 is exactly sufficient, not comfortably
   so.** `base.adx` is first valid at bar 26, not bar 13:
   DM is NaN on bar 0, so the +DI/-DI EWMs need 14 valid
   rows (first valid at bar 14) and the ADX EWM needs 14
   valid DX rows on top of that (first valid at bar 26).
   ADXR then needs the ADX value 14 bars earlier, so it
   is first valid at bar 40 -- verified on all three
   coins in the pinned window. WARMUP=40 (the fixed spec)
   therefore holds exactly, with zero margin: if a future
   cache's first bars had different NaN structure, ADXR
   could first appear after warmup. No change made -- the
   spec value works on this window -- but note that
   `adxr_rising` is False at bar 40 itself (it needs
   ADXR[39], which is NaN), so the first possible entry
   is bar 41. The test
   `test_adxr_formula_shift_alignment` pins the first
   valid indices (ADX 26, ADXR 40) so a regression here
   fails loudly.
2. **Flat-bar quirk in `base.adx` (not fixed, documented
   here).** On perfectly flat bars (DM = 0, TR > 0), DX is
   0/0 = NaN and the ADX EWM skips NaN, so ADX freezes at
   its last value instead of decaying toward 0. This only
   affects synthetic perfectly-flat series; real bars
   always have nonzero DM somewhere. It is `base.py`
   behavior shared by every ADX strategy, so it was left
   alone -- but the flat-decay test uses a tiny sine
   wiggle instead of perfectly flat bars for this reason.
   (With the wiggle, ADXR falls from ~100 to ~11.5 over
   150 bars, as expected.)
3. **Gate strictness on clean reversals (behavior, not a
   bug).** On a clean V-shaped reversal the DI cross fires
   while ADX dips through the direction flip, so ADXR is
   falling at the cross and the gate blocks the entry
   (`test_cross_on_clean_reversal_is_blocked` pins this:
   crosses at bars 110 and 126 on the pullback series,
   both blocked). Entries in real data happen when a cross
   lands mid-ramp in ADX. This is the gate working as
   specified -- it is why the system takes only 248 trades
   against 1,459 ungated crosses -- but it also means the
   system systematically enters late, which is consistent
   with the stop-dominated exit profile in BACKTEST.md.

## Audit

- **Lookahead audit:** no lookahead found. ADX/+DI/-DI
  are Wilder smoothing; ADXR uses only ADX[i] and
  ADX[i-14]; the rising test compares ADXR[i] to
  ADXR[i-1]. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator and
  signal values at bar j are identical whether computed on
  the full frame or on the frame truncated at j.
- **Source check:** the mechanism matches Wilder (1978)
  as cited: ADXR is the average of ADX now and ADX 14
  bars ago; entries on DI crosses confirmed by a rising
  ADXR; exits on the opposite DI cross. This is distinct
  from the existing `adx_di_cross`, `adx_dmi_trend`, and
  `adx_trend_system` strategies, none of which use ADXR.
- **Tests:** 15/15 pass (`python3 -m unittest
  strategies.adxr.test_adxr`).
- **Runners agree:** `strategies/adxr/run_backtest.py`
  and `scripts/run_pinned_backtest50.py adxr` produce
  identical per-coin metrics (BTC -$2,311.08 / 83 trades,
  ETH -$1,467.66 / 76, HYPE +$708.02 / 89; combined
  -$3,070.73 / 248 trades).
- **No parameter was tuned to PnL.** ADX(14), ADXR lag
  14, the rising gate, and the house risk config were
  fixed before any backtest was run.

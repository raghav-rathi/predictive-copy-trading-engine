# Calibration — trend_regime_gate (batch 63)

## Question
Batch 62's volatility gate passed (low-vol entries carry better
expectancy). This tests a different regime axis: trend. Are the
registry winners' (day_of_week_effect + hammer) entries better when
aligned with the prevailing trend — longs only above the 1h EMA(200),
shorts only below — or is their edge counter-trend / regime-uniform?
Conditional audit of existing winners, not a new strategy; the
diagnostic aligned/anti-aligned split must not be double-counted
alongside either book.

## Gate — pre-registered BEFORE any results were computed
PASS requires ALL THREE, primary cost model (maker-with-haircut,
9bp RT), combined book, trend-aligned gated vs ungated:
1. Gated expectancy > ungated expectancy.
2. Gated net ≥ 50% of ungated net.
3. Gated trades ≥ 40% of ungated trades.
Anything else is FAIL. If anti-aligned entries carry the better
expectancy, that is reported two-sided as the finding; the gate
direction is NOT flipped after seeing numbers.

## Design fixed a priori
| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1797084000000) | Batch-63 window; candles fresh to Dec 12. |
| Cost models | haircut 9bp RT primary, taker 11bp sensitivity; configs reused via volatility_regime_gate/risk.py | Same as batch 62, comparable. |
| Trend variable | EMA(200) on 1h close, adjust=False, min_periods=200, per coin | Standard slow-trend line (~8.3 days); no span tuning. |
| Alignment | Long entry kept only if signal-bar close > EMA; short only if close < EMA; equality/warmup = neither (gate stands aside) | Directional gate, unlike vol gate's symmetric mask. |
| Timing | Read on signal bar (last completed bar before next-open entry) | Causal; entry bar close would be lookahead. |
| Mechanics | Entry signals masked; exits/stops/sizing untouched; full rerun | Occupancy re-compounds; gated ≠ aligned subset of ungated. Both reported, labelled. |
| Diagnostic | Ungated trades split aligned vs anti-aligned by side + signal-bar trend | Partitions the ungated book; never double-counted. |

## Mandatory caveats
- Selection bias (batch 61) applies: winners picked from ~670
  strategies on overlapping data; a trend effect here is a
  hypothesis for forward paper, not proven improvement.
- EMA(200) warmup removes the first 200 bars from the gated book
  only; underlyings' own warmups are 30/60 bars, so the first
  ~140-170 bars of potential gated entries are stood aside.
- Trend regimes correlate across coins; retention is on the
  combined book for that reason.
- Vol gate and trend gate overlap (low-vol ≈ uptrend drift in
  this window possibly); no claim of independent effects.

## What was NOT tuned
No EMA span, alignment direction, cost model, or gate threshold
chosen after seeing results. Underlyings untouched.

## Outcome (recorded after the run; gate above unchanged)
**FAIL.** Gated expectancy $30.88 vs ungated $30.92 (not >);
net retention 42.4% (<50%); trade retention 42.5% (≥40%).
Two-sided per underlying: hammer aligned $56.87/trade vs anti
$19.65; dow aligned $22.90 vs anti $37.84. Trend is not a
shared axis (contrast batch-62 vol gate PASS); gate direction
not flipped. Hammer-only trend filter would be a new
pre-registration needing OOS data.

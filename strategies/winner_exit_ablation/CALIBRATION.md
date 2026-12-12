# Calibration — winner_exit_ablation (batch 63)

## Question

The registry winners (`day_of_week_effect` + `hammer`) ship with a
2xATR hard stop, a 3xATR chandelier trail, no ATR target, and a
max-hold backstop (30 / 120 bars). Is the pooled edge carried by
the entry signals, or is one exit component load-bearing — i.e.
does removing it flip the book's sign? Each component is ablated
one at a time against the full baseline, maker-haircut costs.

## Gate — pre-registered BEFORE any results were computed

PASS (exits not load-bearing) only if EVERY single ablation
(a)–(d) below stays net-positive on the combined
day_of_week_effect + hammer book under the maker-haircut 9bp RT
cost model. If the baseline itself is net-nonpositive the gate
fails closed (nothing to ablate). Any ablation flipping sign is
FAIL, and that component is reported as carrying the edge; the
largest net/expectancy drop is named either way. Per-underlying
nets are reported alongside — a combined PASS masking a
single-underlying sign flip is stated, not hidden.

## Design fixed a priori

| Choice | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1797084000000), 2026-03-14 22:00 UTC → 2026-12-12 14:00 UTC excl. | Batch-63 fixed window; same start as batches 57–62, extended to today. |
| Cost model | maker-haircut 9bp RT (0.015% fee + 0.03% haircut per side), configs from `volatility_regime_gate/risk.py` | The ledger's graduation model. No taker sensitivity: the question is exit attribution at the graduation cost. |
| Baseline | Shipped configs verbatim: stop 2xATR, trail 3xATR, target None, max-hold 30 (dow) / 120 (hammer), 1% risk, 3x cap | Must reproduce the batch-62 ungated book extended by the new bars. |
| (a) no hard stop | `stop_atr_mult=1000`, `risk_frac` scaled ×(1000/2) so sizing is IDENTICAL (see sizing note); trail/target/max-hold untouched | Removes only the initial stop level; the chandelier still ratchets from peak∓3xATR. |
| (b) no chandelier | `trail_atr_mult=None`; everything else untouched | Clean single-field ablation. |
| (c) no ATR target | `target_atr_mult=None` | Both winners already ship `target_atr_mult=None`, so this is an IDENTITY check by construction — it must reproduce baseline exactly, and its "pass" carries no information. Stated up front so the gate is not padded by a freebie. |
| (d) signal-exit only | stop removed as in (a), trail None, target None, AND `max_hold_bars=None` | "All risk exits off" taken literally: only the strategies' own exit signals (dow timed exits; hammer opposite-shape exits) close trades. Positions still open at window end are unclosed, uncounted in net, and block re-entry — trade-count collapse is part of the finding. |
| Diagnostic (not gated) | `signal_plus_maxhold`: as (d) but max-hold retained | Separates "signal exits are weak" from "one stuck position blocked the book for months" in (d). |
| Metrics | trades, win%, net, gross, fees, PF, Sharpe, maxDD, expectancy, exit-reason counts, mean hold bars, worst trade — combined + per underlying | Exit-reason counts prove the ablation bit (e.g. stop-reason exits vanish in (d)). Note harness labels chandelier exits `stop` (the trail ratchets the stop price), so baseline stop-reason count mixes hard-stop and trail exits; the ablation deltas, not the labels, identify each component. |

## Sizing interaction — handled explicitly

The harness sizes off the hard-stop distance:
`notional = min(equity·risk_frac / (stop_atr_mult·ATR/entry),
equity·max_leverage)`. Naively widening/removing the stop would
shrink every position and confound exit attribution with a sizing
change. Instead `risk_frac` is scaled in exact proportion to
`stop_atr_mult` (0.01 → 5.0 at mult 1000), leaving the notional
formula — including the 3x leverage cap — numerically identical
trade by trade at equal equity. Equity paths then diverge only
through the exit rule itself, which is the effect being measured.
A unit test asserts the notional identity.

## Mandatory caveats

- Selection bias (batch 61) applies unchanged: winners picked
  from ~670 strategies on overlapping data; ablation deltas on
  the same data are attribution, not OOS proof.
- Ablations re-compound: occupancy and equity (hence sizing)
  differ across variants, so a variant's net is not "baseline
  trades with one exit rule re-priced" — it is a full rerun.
  That is the honest counterfactual for "ship without this exit".
- (c) is vacuous (see table). The informative ablations are
  (a), (b), (d).
- In (a) the chandelier becomes the effective stop from the
  first bar after entry (peak∓3xATR ≫ entry∓1000xATR), so (a)
  tests the *initial* 2xATR stop specifically, not "no stop
  protection at all" — that stronger claim is (d).

## What was NOT tuned

No stop/trail/target multiple, max-hold, cost model, window, or
gate threshold was chosen after seeing results. Entries and
sizing are untouched in every variant.

## Outcome (recorded after the run; gate above unchanged)

**PASS.** Baseline +$10,853.60 (351 trades, PF 1.63, Sharpe
2.83 — identical to batch-62 ungated; no winner trade closed in
the added bars). (a) No hard stop +$11,904.11 — removing the
initial stop *improves* net by $1,050.51 on both underlyings;
the chandelier is the effective stop. (b) No chandelier
+$10,305.53 combined, masking dow +$1,096.42 vs hammer
−$1,644.50 (win% 41.7 → 21.4): the trail is load-bearing for
hammer only. (c) Identity, as pre-registered (target already
None; exact reproduction verified). (d) Signal-exit only
+$7,748.94 (PF 1.26) but Sharpe 0.78, maxDD −9.2%, worst trade
−$2,389.52 vs −$137.07 baseline, hammer down to 63 trades from
stuck-position occupancy; signal+maxhold diagnostic +$9,126.48.
Reading: no exit carries the sign; risk exits are risk/occupancy
control, except hammer's trail which also harvests the edge.
In-sample attribution — forward-paper A/B before any config
change.

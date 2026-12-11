# Calibration — drawdown_circuit_breaker (batch 62, gate + grid fixed BEFORE running)

## Question

Does halting new entries after a realized portfolio drawdown —
an entry-level circuit breaker on the combined `day_of_week_effect`
+ `hammer` book — cut drawdown enough to justify the trades it
skips? Diagnostic overlay only; not double-counted as a strategy.

**Prior, stated honestly:** batch 61's `portfolio_overlay` already
tested portfolio-level risk overlays on these same winners
(inverse-vol sizing and a 10%/5% drawdown throttle on daily
returns) and **FAILED** its gate (maxDD improvement >= 20% relative
with >= 80% net retained). This unit is the entry-level variant
with tighter thresholds and hard halts instead of a throttle; the
batch-61 failure is the base rate, and a pass here has to overcome
it, not ignore it.

## Gate fixed before running

**PASS only if some grid cell BOTH:**

- cuts max drawdown by **>= 30% relative** vs the no-breaker
  baseline (|cell maxDD| <= 0.70 × |baseline maxDD|, same
  realized-equity basis), AND
- retains **>= 80% of baseline net**.

Otherwise FAIL. The full 3×3 grid is reported either way; picking
the best cell ex post is exactly what the gate's two conditions are
meant to discipline, and with 9 cells a chance pass is possible —
a marginal pass should be read that way.

## Design (fixed a priori)

| Parameter | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC → 2026-12-11 14:00 UTC excl. | Batch-62 fixed window. |
| Books | dow + hammer × BTC/ETH/HYPE, $10k/coin book ($60k combined), maker-haircut 9bp RT (cascade_filter_v2 configs), funding off | Same books/cost model as winner_placebo. |
| Stream | All closed trades pooled, chronological by entry time | Breaker acts on entries; open trades always close and count. |
| Equity/DD basis | Realized equity = $60k + net PnL of taken trades closed by the candidate entry time; DD vs running peak of realized equity | No lookahead: only closed-trade information at entry. Understates MTM drawdown (open-position MTM excluded) — baseline and cells share the basis. |
| Grid | Thresholds 2% / 3% / 5% × cooldowns 3 / 7 / 14 days (9 cells) | Stated pre-run; tighter than batch 61's 10% throttle because realized DD on this book is single-digit. |
| Halt mechanics | Breach checked before each entry; triggering entry skipped; entries with entry time < halt start + cooldown skipped; on resume, peak resets to current realized equity | Peak reset prevents permanent re-triggering with no trades taken to recover. Time halted = cooldown durations clipped at window end. |
| Metrics per cell | Net, maxDD (realized basis), trades taken/skipped, halts, days halted, vs no-breaker baseline | Baseline maxDD/net on the identical realized basis for the gate. |

## Caveats stated up front

- In-sample, selection-biased underlyings (winners from ~650
  strategies); baseline net is upward-biased, and the breaker's
  apparent value depends on where this sample's drawdowns happened
  to sit relative to the thresholds.
- Skipped trades are removed at their realized PnL; in reality
  skipping an entry changes nothing else here (books are
  independent, one position per book), but a live breaker would
  also interact with per-book sizing — not modelled.
- Realized-equity DD ignores intra-trade MTM; a live breaker keyed
  on MTM equity would trigger earlier and more often.

## Verdict (after running)

**PASS on the gate, fragile — do not over-read.** One cell (2%
threshold / 14d cooldown) qualifies: maxDD −2.02% vs baseline
−3.15% realized (36.0% relative cut, >= 30% required) with net
$11,594.53 = 106.8% of baseline (>= 80% required). But every
triggering cell fired exactly **one halt** in the entire window;
the pass is a single episode where 19 skipped trades netted
−$740.93. The 3% cells worsen maxDD (−3.73%, −3.67%), the 5%
threshold never triggers, and batch 61's overlay failed outright.
One episode in a 9-cell grid is consistent with luck. No live/paper
breaker is justified on this alone; the 2%/14d cell is a hypothesis
for forward paper, nothing more.

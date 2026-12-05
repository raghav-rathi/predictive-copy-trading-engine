# Inverse Fisher Transform of RSI(5) — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| RSI period | 5 | The spec: Ehlers' original uses RSI(5) — a fast oscillator, so the transform has something to squash. |
| Value1 scale | 0.1 * (RSI - 50) | The spec: centres RSI on zero and scales it into [-5, 5] for the tanh. |
| WMA period | 9, weights 1..9 | The spec: Ehlers' original 9-bar linearly-weighted average of Value1. |
| IFish | tanh(Value2) | Exactly (exp(2x)-1)/(exp(2x)+1), computed as tanh for numerical stability (identical mathematically, unit-tested against the exp form). |
| Entry / exit levels | +-0.5 crosses | The spec: Ehlers' original trigger levels. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 60 | First valid IFish is bar 8; 60 for margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|
| **Shipped (level 0.5)** | **1006** | **+456.32** | **1.01** | **7,947.90** |
| Alt A looser (level 0.4) | 1083 | -1,987.56 | 0.96 | 8,247.93 |
| Alt B stricter (level 0.6) | 947 | +1,453.89 | 1.03 | 7,586.35 |

The stricter level is better on net (+$1,454 vs +$456) and PF
(1.03 vs 1.01) on fewer trades — the 0.5 level fires on
marginal crossings that the 0.6 level filters out. But all
three configs sit within ~$2,000 of breakeven on ~1,000 trades,
so the difference is noise-level, not a tunable edge; the
shipped config stays as specified a priori and neither
alternate was adopted.

## Spec decisions / ambiguities

1. **base.rsi() fills leading NaNs with 0.** RSI(5) is defined
   from bar 0 (no gains yet -> 0), so value1 is defined from
   bar 0 and the first valid IFish is bar 8 (WMA-9), not bar
   12. Unit-tested.
2. **IFish is computed as tanh(Value2)**, mathematically
   identical to the exp-ratio form and stable for large |Value2|
   (Value2 is bounded by [-5, 5] anyway). Unit-tested against
   the exp form to 1e-12.
3. **Exits are the opposite entries.** Long exit = short-entry
   cross and short exit = long-entry cross, so the system is
   always in the market (modulo the harness stop/trail/max-hold
   exits). The harness exits at bar i+1 open and re-enters on
   the same bar's open, so the flip costs one extra round-trip
   of fees per flip.
4. **IFish saturates fast.** RSI(5) pins at 0 or 100 on any
   sustained 5-bar move, so IFish spends 72-75% of bars beyond
   +-0.5 in absolute value. The trigger is therefore not a
   rare event — the strategy fires ~5.6 entries/day/coin and
   churns. That is a property of the spec as written, not a
   bug.
5. **Entry is edge-based on the cross**, not on the level: the
   first bar IFish moves from <= +0.5 to > +0.5 (and the
   mirror). No re-entry while IFish stays above the level.

## What the exits actually did

Shipped run (1,006 trades): 824 trades ended on the harness
stop and only 182 on the signal exit (opposite cross). The
signal exit is slow relative to the stop — by the time IFish
crosses the opposite level, price has usually already hit the
2xATR stop. Entries are roughly breakeven on BTC/ETH and
positive on HYPE; the exit mix decides the result.

No bug fixes requiring re-runs, no PnL-selected tuning.

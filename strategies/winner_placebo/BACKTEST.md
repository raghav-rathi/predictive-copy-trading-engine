# Backtest — winner_placebo (batch 61)

Window t in [1773525600000, 1796911200000), 2026-03-14 22:00 UTC →
2026-12-10 14:00 UTC excl. (BTC/ETH 6,496 bars, HYPE 6,494).
Hyperliquid 1h, $10k/coin per underlying, funding off, paper only.
Primary cost model: maker-with-adverse-selection-haircut, 9bp RT
(0.015% fee + 0.03% haircut per side, `cascade_filter_v2/risk.py`
configs). Taker 11bp RT as sensitivity. Gate pre-registered in
CALIBRATION.md before this run.

## Real (unshifted) winners

| Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Expectancy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| day_of_week_effect (haircut) | 228 | 43.9 | $6,565.85 | $8,221.59 | $1,655.74 | 1.61 | 2.22 | −5.1% | $28.80 |
| hammer (haircut) | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.88 | −3.9% | $30.01 |
| **Combined (haircut)** | **348** | **43.1** | **$10,167.09** | **$12,721.73** | **$2,554.64** | **1.59** | **2.76** | **−3.4%** | **$29.22** |
| Combined (taker 11bp) | 348 | 43.1 | $9,560.37 | $12,667.23 | $3,106.86 | 1.55 | 2.61 | −3.5% | $27.47 |

## (a) Sign-flip permutation — 10,000 flips, seed 61001, haircut net PnLs

| Book | n | Mean/trade | PF | p (mean) | p (PF) | Flip-mean p95 |
|---|---:|---:|---:|---:|---:|---:|
| day_of_week_effect | 228 | $28.80 | 1.61 | **0.0049** | 0.0049 | $18.26 |
| hammer | 120 | $30.01 | 1.56 | **0.0540** | 0.0540 | $30.63 |
| **Combined** | **348** | **$29.22** | **1.59** | **0.0011** | **0.0011** | **$15.80** |

Hammer alone does NOT clear p < 0.05 (0.054) — its 120 trades are
too few / too fat-tailed. The combined book clears it comfortably,
carried mostly by day_of_week_effect.

## (b) Entry-time-shift placebo — 200 random shifts, seed 61002, haircut

Same k for both underlyings and all coins; k in 1..336 excluding
multiples of 168. Placebo nets are mostly negative (median
−$1,562 combined): rigidly shifted signals pay the same fees for
randomly-timed entries, which is the correct null.

| Book | Real net | Placebo mean | SD | p50 | p95 | Max | Pct rank | Emp. p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| day_of_week_effect | $6,565.85 | −$805.91 | $2,829.01 | −$1,566.89 | $4,253.20 | $8,293.42 | 98.5 | 0.0199 |
| hammer | $3,601.24 | −$408.60 | $1,724.92 | −$704.65 | $2,767.13 | $4,557.28 | 98.5 | 0.0199 |
| **Combined** | **$10,167.09** | **−$1,214.51** | **$3,356.71** | **−$1,562.25** | **$5,714.75** | **$8,321.03** | **100.0** | **0.0050** |

The real combined net beats all 200 shift placebos (best placebo
$8,321). Each underlying individually sits at the 98.5th
percentile of its own shift distribution (3 of 200 shifts beat it).

Fixed shifts (combined net, haircut): +24h −$1,391.09,
+48h −$2,628.31, +72h −$5,691.03. The +168h weekday-preserving
control: combined +$4,522.57, of which day_of_week_effect
+$6,148.91 (≈ its real $6,565.85, as it must be — same weekday
alignment one week later) and hammer −$1,626.34. That split is a
useful sanity check that the shift machinery does what it claims.

## Gate verdict: PASS (with the mandatory caveat)

1. Combined sign-flip p = 0.0011 < 0.05 ✓
2. Real combined net $10,167.09 > placebo p95 $5,714.75 ✓

**Honest reading.** Within-sample, the combined winners' timing is
not indistinguishable from luck: randomly re-timing the same
signals destroys the profit, and the trade-PnL mean is 3× the
sign-flip 95th percentile. BUT these two strategies were selected
as the best of ~670 tried on overlapping data (CALIBRATION.md).
Neither test corrects for that search; a Bonferroni correction
over ~670 trials would require p ≲ 7.5e-5, which 0.0011 does not
meet. Hammer alone is marginal (sign-flip p = 0.054). So: the
winners survive falsification as *hypotheses worth the forward
paper they are already in* — this PASS is not evidence of a proven
edge, and the OOS forward record remains the real test. Anyone
quoting the p-values without the selection caveat is misquoting
this unit.

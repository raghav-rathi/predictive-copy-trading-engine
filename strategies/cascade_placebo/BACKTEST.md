# Backtest — cascade_placebo (batch 61)

Window t in [1773525600000, 1796911200000), 2026-03-14 22:00 UTC →
2026-12-10 14:00 UTC excl. (BTC/ETH 6,496 bars, HYPE 6,494).
Hyperliquid 1h, $10k/coin per underlying, funding off, paper only.
Primary cost model: maker-with-adverse-selection-haircut, 9bp RT
(`cascade_filter_v2/risk.py` configs); taker 11bp RT sensitivity.
Gate pre-registered in CALIBRATION.md before this run. The extra
day vs batch 60's window changed nothing: batch 60's margins
reproduce exactly (dir3 − none = +$108.37, dir3 − blanket6 =
+$47.36).

## Real variants (combined both underlyings)

| Variant | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Expectancy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| none (haircut) | 348 | 43.1 | $10,167.09 | $12,721.73 | $2,554.64 | 1.59 | 2.76 | −3.4% | $29.22 |
| blanket6 (haircut) | 318 | 43.7 | $10,228.10 | $12,549.83 | $2,321.74 | 1.66 | 2.90 | −2.5% | $32.16 |
| dir3 (haircut) | 337 | 43.3 | $10,275.46 | $12,740.76 | $2,465.30 | 1.62 | 2.83 | −3.1% | $30.49 |
| none (taker) | 348 | 43.1 | $9,560.37 | $12,667.23 | $3,106.86 | 1.55 | 2.61 | −3.5% | $27.47 |
| blanket6 (taker) | 318 | 43.7 | $9,674.72 | $12,500.04 | $2,825.32 | 1.62 | 2.76 | −2.6% | $30.42 |
| dir3 (taker) | 337 | 43.3 | $9,688.42 | $12,687.31 | $2,998.89 | 1.58 | 2.68 | −3.2% | $28.75 |

Per underlying (haircut): day_of_week_effect none $6,565.85 /
blanket6 $7,115.57 / dir3 $6,603.51 (228/202/218 trades, PF
1.61/1.78/1.65, Sharpe 2.22/2.47/2.27, maxDD −5.1/−4.5/−4.9%);
hammer none $3,601.24 / blanket6 $3,112.53 / dir3 $3,671.95
(120/116/119 trades, PF 1.56/1.49/1.58, Sharpe 1.88/1.72/1.91,
maxDD −3.9/−3.6/−3.9%).

## Veto dose (raw entry signals vetoed)

dir3 vetoes just **11 entries total** (9 long, 2 short):
day_of_week_effect BTC 4L/0S, ETH 4L/1S, HYPE 1L/0S; hammer
BTC 0/0, ETH 0L/1S, HYPE 0/0. blanket6 vetoes 32 (27L, 5S).
The entire dir3 "improvement" rests on 11 vetoed signals, and its
hammer leg on exactly one.

## Random-veto placebo — 200 draws each, haircut

Improvement = combined net − none combined net ($10,167.09).

| Rule | Real improvement | Placebo mean | SD | p50 | p95 | Max | Pct rank | Emp. p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **dir3 (gate)** | **+$108.37** | −$9.38 | $460.73 | $63.45 | **$650.90** | $922.85 | **53.5** | 0.4677 |
| blanket6 (context) | +$61.01 | −$522.27 | $804.71 | −$452.83 | $661.84 | $1,578.23 | 76.0 | 0.2438 |

Per underlying, dir3: day_of_week_effect real +$37.66 vs placebo
mean −$116.92, p95 $570.73, rank 57.5, emp. p 0.4279; hammer real
+$70.72 vs placebo mean +$107.53, p95 $159.33, rank 21.5, emp.
p 0.8557 (vetoing one random hammer ETH short usually does
*better* than dir3's chosen one). Blanket6 per underlying:
day_of_week_effect +$549.72, rank 91.0, emp. p 0.0945 (the only
near-signal anywhere in this unit, still not < 0.05); hammer
−$488.71, rank 11.0 — blanket6 actively hurts hammer, as batch 57
already showed.

55% of random 11-entry vetoes improve on no-filter at all; the
median random veto gains $63, i.e. most of dir3's $108 is what you
get from vetoing *anything* (fewer trades, fewer fees, knock-on
re-entries), not from vetoing post-cascade entries specifically.

## Gate verdict: FAIL

dir3 improvement +$108.37 is at the **53.5th percentile** of the
random-veto distribution, nowhere near the pre-registered 95th
percentile ($650.90). Batch 60's dir3 margins were noise, as
suspected: which entries dir3 vetoes carries no detectable
information beyond the count vetoed. Recommendation: do not carry
dir3 (or blanket6) into the forward-paper book as an improvement;
if a cascade filter is ever revisited it needs a mechanism-level
reason and a veto count large enough to measure, not another
in-sample margin. The blanket6-on-day_of_week_effect rank-91
result is noted for the ledger but is exactly the kind of
post-hoc per-strategy pick CALIBRATION.md forbids acting on.

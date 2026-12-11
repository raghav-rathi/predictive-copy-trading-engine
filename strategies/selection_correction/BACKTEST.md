# Backtest — selection_correction (batch 62)

Diagnostic audit on the registry winners' trade set — NOT
double-counted as new alpha. Window t in [1773525600000,
1796997600000) (2026-03-14 22:00 UTC → 2026-12-11 14:00 UTC excl.),
Hyperliquid 1h BTC/ETH/HYPE, $10k/coin per underlying, funding off,
paper only. Cost models: maker-haircut 9bp RT primary (0.015% fee +
0.03% haircut per side, `cascade_filter_v2/risk.py` configs), taker
11bp RT sensitivity. Full numbers in `results.json`; regenerate with
`python3 strategies/selection_correction/run_selection_correction.py`.

## Headline (current window, same trade set as winner_subperiod)

| Model | Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | Max DD | Expectancy |
|---|---|---|---|---|---|---|---|---|---|---|
| haircut 9bp | day_of_week_effect | 231 | 44.6 | $7,252.36 | $8,918.79 | $1,666.43 | 1.67 | 2.31 | −5.1% | $31.40 |
| haircut 9bp | hammer | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.87 | −3.9% | $30.01 |
| haircut 9bp | **combined** | **351** | **43.6** | **$10,853.60** | **$13,418.93** | **$2,565.33** | **1.63** | **2.83** | **−3.4%** | **$30.92** |
| taker 11bp | day_of_week_effect | 231 | 44.6 | $6,842.84 | $8,867.53 | $2,024.69 | 1.62 | 2.19 | −5.3% | $29.62 |
| taker 11bp | hammer | 120 | 41.7 | $3,393.96 | $4,489.05 | $1,095.08 | 1.52 | 1.77 | −4.0% | $28.28 |
| taker 11bp | combined | 351 | 43.6 | $10,236.80 | $13,356.58 | $3,119.78 | 1.59 | 2.68 | −3.5% | $29.16 |

Observed one-sample t (haircut): day_of_week_effect 2.902, hammer
1.636, combined 3.264.

## Sensitivity table (batch-61 sign-flip p, corrected)

Raw p: combined 0.001100, day_of_week_effect 0.004900, hammer
0.053995. BH q assumes best-case ranks 1–3 (most charitable; see
CALIBRATION.md). Sidak = P(min of m null p-values ≤ raw p).

| Trials m | E[false pos.] @α=.05 | P(≥1 FP) | Book | Bonferroni p | BH q (best case) | Sidak p |
|---|---|---|---|---|---|---|
| 100 | 5.0 | 0.9941 | combined | 0.1100 | 0.1100 | 0.1042 |
| 100 | | | day_of_week_effect | 0.4900 | 0.2450 | 0.3881 |
| 100 | | | hammer | 1.0000 | 1.0000 | 0.9961 |
| 300 | 15.0 | ≈1.0000 | combined | 0.3300 | 0.3300 | 0.2812 |
| 300 | | | day_of_week_effect | 1.0000 | 0.7349 | 0.7709 |
| 300 | | | hammer | 1.0000 | 1.0000 | ≈1.0000 |
| 678 | 33.9 | ≈1.0000 | combined | **0.7457** | 0.7457 | 0.5258 |
| 678 | | | day_of_week_effect | 1.0000 | 1.0000 | 0.9642 |
| 678 | | | hammer | 1.0000 | 1.0000 | ≈1.0000 |

The combined evidence survives Bonferroni at α=0.05 only if the
effective search was ≤45 trials (0.05/0.001100 ≈ 45.5). At every
plausible trial count (≥100) it fails; at 678 the adjusted p is
0.746, and there is a 52.6% chance that the best of 678 pure-noise
strategies would show a p at least this small.

## Best-of-N null simulation (2,000 reps, seed 62001)

Null strategy = random signs on the pooled 351 |trade PnLs|;
observed combined t = 3.264.

| N | max t mean | max t p50 | max t p95 | max t p99 | P(max t ≥ 3.264) | max \|t\| p95 | P(max \|t\| ≥ 3.264) |
|---|---|---|---|---|---|---|---|
| 100 | 2.519 | 2.476 | 3.300 | 3.766 | 0.056 | 3.489 | 0.110 |
| 300 | 2.881 | 2.831 | 3.589 | 3.932 | 0.149 | 3.766 | 0.286 |
| 678 | 3.131 | 3.095 | 3.781 | 4.152 | 0.308 | 3.923 | 0.540 |

The observed t sits at roughly the 69th percentile of the best-of-678
null max-t distribution — an entirely ordinary outcome for the best
of a large noise search. Even best-of-100 produces a t this large
5.6% of the time (one-sided).

## Gate verdict: FAIL

Pre-registered gate (CALIBRATION.md): combined Bonferroni-adjusted
p < 0.05 at 678 trials. Actual: **0.7457**. FAIL, by a wide margin —
and it also fails at 300 (0.330) and at the charitable 100 (0.110).
Batch 61's PASS was a within-sample statement; after pricing the
search that found the winners, the in-sample evidence does not
distinguish them from luck. Forward paper is the only remaining
arbiter.

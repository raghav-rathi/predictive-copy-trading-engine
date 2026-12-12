# Backtest — cost_curve_winners (batch 63)

Window t in [1773525600000, 1797084000000), 2026-03-14 22:00 UTC →
2026-12-12 14:00 UTC excl. (BTC/ETH 6,544 bars, HYPE 6,542).
Hyperliquid 1h, $10k/coin per underlying, funding off, paper only.
Cost split: maker fee fixed 1.5bp/side, slippage/haircut per side
= RT/2 − 1.5bp (batch-61 split verbatim; harness sees only the
per-side sum). Full rerun per grid point. Gate pre-registered in
CALIBRATION.md before this run. Trade count is cost-invariant
(351 at every point, as pre-registered) and net is monotone
decreasing in RT cost.

## Primary grid — combined book

| RT bp | Slip/side | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Expectancy |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | −1.50bp | 351 | 44.7 | $13,707.06 | $13,707.06 | $0.00 | 1.85 | 3.52 | −3.0% | $39.05 (56.8bp) |
| 3 | 0.00bp | 351 | 44.4 | $12,741.54 | $13,609.63 | $868.09 | 1.77 | 3.29 | −3.1% | $36.30 (53.8bp) |
| 5 | +1.00bp | 351 | 44.4 | $12,105.90 | $13,545.45 | $1,439.55 | 1.72 | 3.13 | −3.2% | $34.49 (51.8bp) |
| 7 | +2.00bp | 351 | 44.2 | $11,476.61 | $13,481.89 | $2,005.28 | 1.68 | 2.98 | −3.3% | $32.70 (49.8bp) |
| 9 | +3.00bp | 351 | 43.6 | $10,853.60 | $13,418.93 | $2,565.33 | 1.63 | 2.83 | −3.4% | $30.92 (47.8bp) |
| 11 | +4.00bp | 351 | 43.6 | $10,236.80 | $13,356.58 | $3,119.78 | 1.59 | 2.68 | −3.5% | $29.16 (45.8bp) |
| 15 | +6.00bp | 351 | 42.7 | $9,021.54 | $13,233.64 | $4,212.09 | 1.50 | 2.38 | −3.7% | $25.70 (41.8bp) |
| 20 | +8.50bp | 351 | 41.6 | $7,536.19 | $13,083.22 | $5,547.03 | 1.41 | 2.00 | −3.9% | $21.47 (36.8bp) |
| 30 | +13.50bp | 351 | 40.7 | $4,673.98 | $12,792.83 | $8,118.85 | 1.24 | 1.27 | −4.4% | $13.32 (26.8bp) |

Reference points: 3bp = naive maker, 9bp = maker-haircut
graduation model, 11bp = taker-equivalent total, 15bp = ledger
hurdle. Even at 30bp RT (3.3× graduation cost) the book nets
+$4,673.98, PF 1.24. Per-underlying nets at 9/11/15/30bp:
dow $7,252.36 / $6,842.84 / $6,038.18 / $3,184.52;
hammer $3,601.24 / $3,393.96 / $2,983.36 / $1,489.46 — both
underlyings stay positive across the whole primary grid.

## Breakeven (extension + interpolation)

Net is still +$4,673.98 at 30bp, so the pre-registered extension
ran: 35bp +$3,295.16, 40bp +$1,949.93, 45bp +$637.37, then
0.5bp refinement through the sign change (47.0bp +$121.30,
47.5bp −$6.93). Linear interpolation:

- **Combined breakeven: 47.47bp RT**
- day_of_week_effect: 48.47bp
- hammer: 45.71bp

## Reconciliation vs batch 61 (45.44bp)

No model difference to reconcile: this runner reuses batch 61's
cost split (`cost_breakeven/risk.py`) and breakeven estimator
(`cost_breakeven/sweep.py`) verbatim, and the harness only sees
fee+slippage per side = RT/2, so split choice is inert anyway.
Proof: rerunning this sweep on batch 61's exact window (end
1796911200000, 6,496/6,496/6,494 bars) reproduces its print
exactly — combined breakeven **45.438bp** vs printed 45.44bp,
9bp net $10,167.09 / 348 trades, matching `cost_breakeven`
results.json to the cent.

The batch-63 difference (+2.03bp, 45.44 → 47.47) is therefore
purely the window extension Dec 10 14:00 → Dec 12 14:00 UTC
(+48 bars/coin): 3 new closed trades, all day_of_week_effect
(228 → 231; hammer unchanged at 120, and its breakeven is
unchanged at 45.71bp to 2dp). Those trades added +$686.51 net
at 9bp ($10,167.09 → $10,853.60) and lifted dow's breakeven
45.29 → 48.47bp; compounding through the larger equity base
does the rest. Three trades moving breakeven by 2bp is itself
the concentration warning (batch 62 leave-one-out) in cost
units: the margin is fat but estimated on a thin, selected
sample.

## Gate verdict: PASS

Combined breakeven 47.47bp ≥ 15bp ledger hurdle, by 3.2×; both
underlyings individually clear it (48.47 / 45.71bp). Fees are
not the binding risk for this book at any realistic Hyperliquid
cost (9bp haircut, 11bp taker) — selection bias and trade
concentration are, per CALIBRATION.md caveats. In-sample
breakeven overstates OOS cost tolerance; this bounds the fee
question, it does not certify the edge.

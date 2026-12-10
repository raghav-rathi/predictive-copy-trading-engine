# Calibration — portfolio_overlay (batch 61, gate fixed BEFORE running)

## Question

`day_of_week_effect` + `hammer` are the registry winners in forward
paper. This unit asks whether portfolio-level risk overlays improve
the combined book, or whether they just give back return: (a) equal
$10k/coin/strategy baseline (6 books, $60k), (b) inverse-volatility
sizing across coins, (c) a drawdown throttle. This unit's baseline
combined book under the 9bp haircut model is batch 61's counted
book.

## Gate fixed before running

An overlay variant **passes only if BOTH**:

- its max drawdown improves by **>= 20% relative** vs the baseline
  (e.g. −5.0% → −4.0% or better), AND
- its net retains **>= 80%** of baseline net.

Each variant (inverse-vol, throttle) is judged separately on the
same daily-return basis; the unit verdict is PASS iff at least one
pre-registered variant passes both conditions, with both variants
reported either way. Rationale: a risk overlay that cannot cut
drawdown by a fifth, or that pays for the cut with more than a
fifth of the return, is decoration on a book this size.

## Design (fixed a priori)

| Parameter | Value | Why |
|---|---|---|
| Window | t in [1773525600000, 1796911200000), 2026-03-14 22:00 UTC → 2026-12-10 14:00 UTC excl. | Batch-61 fixed window; BTC/ETH 6,496 bars, HYPE 6,494. |
| Books | dow + hammer × BTC/ETH/HYPE, $10k each, own RiskConfigs, haircut cost model 9bp RT (1.5bp maker fee + 3bp haircut per side), funding off | Identical books to cascade_filter_v2 "none" variant, extended window. |
| Daily returns | Per book: last hourly MTM equity of each UTC day, day-over-day return. Baseline portfolio daily return = mean of the 6 book returns (equal capital). | The harness sizing is fixed per book, so overlays are applied at the daily-return scaling level (documented approximation: intra-day path and per-trade sizing do not re-scale; compounding is daily). |
| Inverse-vol | Coin vol = stdev of trailing 30 daily log close returns (data strictly before the rebalance day). Book weight ∝ 1/vol of its coin, renormalized over the 6 books to sum to 1 (equal-weight baseline is 1/6 each, so the return multiplier is 6×weight). Rebalanced weekly (first return day of each UTC Mon–Sun week); equal weights until 30 daily returns exist. | Standard risk-parity-lite; 30d is the shortest window that is not pure noise, weekly rebalancing limits churn/lookahead disputes. Same coin ⇒ same vol for dow and hammer books. |
| Drawdown throttle | Exposure 1.0 → 0.5 when the throttled portfolio's drawdown (prior day, no lookahead) exceeds 10%; restored to 1.0 when prior-day DD is back under 5%. Applied as a multiplier on the baseline daily return. | Hysteresis band prevents flip-flopping at one threshold. 10%/5% fixed here, not fitted to the observed DD. |
| Metrics | Net ($ on $60k, daily-compounded), Sharpe (daily, ×√365), maxDD (daily equity incl. start), worst rolling 7-day return, Pearson correlation of dow vs hammer daily portfolio returns | Daily basis for all variants so the gate comparison is apples-to-apples. |
| Counted baseline | `results.json: baseline` = trade-frame aggregates (trades, wins, win_rate, net, gross, fees, PF) for coordinator aggregation | Trade-frame net excludes MTM of positions still open at window end; the daily-compounded baseline net includes it. Both are reported and the difference named. |

## What was NOT tuned

- Overlay parameters (30d vol, weekly rebalance, 10%/5% throttle,
  halving) were fixed in this file before the runner was executed.
  No threshold was swept against PnL or drawdown.
- Neither underlying's entries/exits/sizing changed.
- Selection-bias caveat applies as in cost_breakeven: the two
  underlyings are selected winners on overlapping data, so baseline
  net/Sharpe are upward-biased; the overlay *comparison* (same
  books, same days) is less exposed to that bias than the levels.

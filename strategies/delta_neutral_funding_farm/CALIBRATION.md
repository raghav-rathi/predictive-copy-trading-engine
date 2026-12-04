# Delta-Neutral Funding Farm — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the research note (paper/STRATEGY_RESEARCH.md §3) and
the djienne repo it cites, and the backtest numbers were reported
as-is. A small two-alternate sweep was run after the fact and is
reported honestly below; the shipped config was NOT changed on
its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Notional | $10,000 (1x) | Paper-test size from the research note; 1x keeps the farm delta-neutral without liquidation risk. |
| Ranking metric | 7-day (168h) mean funding rate | The research note / djienne rule: rank by 7d average, not the noisy hourly print. |
| Switch horizon | 720h (30 days) | The horizon over which a switch must pay for itself (djienne-calibrated). |
| Switch threshold | (candidate − held) × 720h × $10,000 > $22.00, i.e. > 2.68 APY points | 4-leg switch cost: close short + sell spot + open new short + buy new spot, each leg 0.045% taker + 0.01% slippage on $10,000. |
| Open/close cost | $11.00 (2 legs) | Same per-leg costs for opening from flat / closing to flat. |
| Close rule | held coin's 7d avg funding < 0 → flat | The research note: close if the 7d average turns negative (the farm would bleed). |
| Fees / slippage | 0.00045 / 0.0001 per leg | Hyperliquid base taker + slippage, batch-standard. |
| WARMUP | 168 | One full 7-day averaging window. |

## Sweep (2 alternates, run after the shipped backtest)

Same window, same costs, only the switch horizon (hence the
APY-point threshold) varies:

| Config | Switches | Funding $ | Fees $ | Net $ | APY |
|---|---|---|---|---|---|
| **Shipped horizon 720h (2.68 APY pts)** | **11** | **660.04** | **264.00** | **396.04** | **5.46%** |
| Alt horizon 360h (5.35 APY pts) | 0 | 688.25 | 22.00 | 666.25 | 9.19% |
| Alt horizon 1440h (1.34 APY pts) | 23 | 662.44 | 528.00 | 134.44 | 1.85% |

Read this honestly: in THIS window HYPE's 7d average funding
never went negative and HYPE was top-ranked 62% of hours, so
never switching (the 360h alternate) happened to be best — it
kept the farm on HYPE the whole time, earned $28 more funding
than shipped, and paid $242 less in switch fees. The 1440h
alternate shows the other side: a loose threshold churns (23
switches, $528 of fees) for $2 more funding than shipped. The
sweep says switching cost more than it earned in this window —
which is exactly the churn risk the threshold exists to control
— but it does NOT prove 360h is the right horizon: on a window
where HYPE's funding collapses mid-window, a farm that never
switches would sit on a dead coin. One window, one regime
(HYPE funding elevated throughout); the shipped 720h horizon
was fixed a priori from the cited repo and is kept.

## Spec decisions / ambiguities

1. **Switch cost is 4 legs ($22.00).** A switch closes the old
   farm (2 legs) and opens the new one (2 legs). Opening from
   flat and closing to flat are 2 legs ($11.00) each. The
   research note's "2 × (0.045% + 0.01%) per switch" phrasing
   is ambiguous; this build follows the explicit 4-leg
   definition (close short, sell spot, open new short, buy new
   spot).
2. **Funding accrues to the coin held entering the bar.** The
   decision for bar i is applied at the end of bar i, so it
   takes effect for hour i+1. A switch therefore earns the old
   coin's funding for the switch hour.
3. **The farm is flat for the first 146 hours of the window.**
   The 7d average needs 168h of funding history but the cache
   starts only 22h before the window, so the average is NaN
   until bar 146 and no farm opens before then. That is causal
   behaviour, not a bug — but it means 2.3% of the window is
   uninvested for a data reason, not a strategy reason.
4. **No compounding.** Notional stays $10,000; funding earned
   is not reinvested. APY is net / $10,000 annualised over the
   window's 6,352 hours.
5. **Spot-leg costs NOT modelled** (see BACKTEST.md): no
   borrow/custody cost for the long spot leg, no basis risk
   between spot and perp, no withdrawal or transfer fees.
   The $396 net is therefore an upper bound on the real yield.

No bug fixes requiring re-runs, no PnL-selected tuning.

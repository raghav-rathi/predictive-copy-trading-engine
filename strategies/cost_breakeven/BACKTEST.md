# Backtest — cost_breakeven (batch 61)

Window: `t in [1773525600000, 1796911200000)` = 2026-03-14 22:00 UTC
→ 2026-12-10 14:00 UTC exclusive. Local candle cache
`data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,496 bars, HYPE
6,494; HYPE starts 2026-03-15 00:00 UTC). $10k per coin per
strategy, funding off. Each underlying under its OWN RiskConfig
with only cost rates replaced. Runner:
`python3 strategies/cost_breakeven/run_cost_breakeven.py`.

Cost split: maker fee fixed 1.5bp/side; slippage/haircut per side
= RT/2 − 1.5bp. "Fees $" below is the harness `fees_usd` = fee +
slippage/haircut on entry+exit notionals. Trade counts are
identical at every cost (entries/exits are price-driven; only
sizing drifts with equity), so the sweep reprices the same
348 trades.

Note: the Dec 9→10 window extension closed no new trades (the
Thursday dow shorts were still open at window end), so the 9bp
row reproduces batch 60's cascade_filter_v2 "none" numbers
exactly — a useful cross-check, not new evidence.

## Headline: breakeven round-trip cost

| Book | Breakeven RT | Margin vs 9bp | Multiple of 9bp | Gate bar | Pass? |
|---|---|---|---|---|---|
| day_of_week_effect | **45.29bp** | +36.29bp | 5.03x | >= 15bp | yes |
| hammer | **45.71bp** | +36.71bp | 5.08x | >= 15bp | yes |
| **Combined** | **45.44bp** | **+36.44bp** | **5.05x** | **>= 25bp** | **yes** |

Breakeven by linear interpolation on the 0.5bp-refined bracket
(45.0bp: combined +$111.74; 45.5bp: −$15.81).

## Reference points: 9bp (haircut) and 11bp (taker-equivalent)

| Book | RT | Trades | Wins | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD% | Expectancy $ | Expectancy bp/trade |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dow | 9bp | 228 | 100 | 43.9 | 6,565.85 | 8,221.59 | 1,655.74 | 1.61 | 2.22 | −5.15 | 28.80 | +43.1 |
| dow | 11bp | 228 | 100 | 43.9 | 6,166.41 | 8,178.18 | 2,011.77 | 1.56 | 2.10 | −5.28 | 27.05 | +41.1 |
| hammer | 9bp | 120 | 50 | 41.7 | 3,601.24 | 4,500.14 | 898.90 | 1.56 | 1.88 | −3.85 | 30.01 | +43.4 |
| hammer | 11bp | 120 | 50 | 41.7 | 3,393.96 | 4,489.05 | 1,095.08 | 1.52 | 1.77 | −3.97 | 28.28 | +41.4 |
| **Combined** | **9bp** | **348** | **150** | **43.1** | **10,167.09** | **12,721.73** | **2,554.64** | **1.59** | **2.76** | **−3.37** | **29.22** | **+43.2** |
| **Combined** | **11bp** | **348** | **150** | **43.1** | **9,560.37** | **12,667.23** | **3,106.86** | **1.55** | **2.61** | **−3.47** | **27.47** | **+41.2** |

Sharpe/maxDD from the summed hourly equity curves ($30k per
underlying, $60k combined, MTM). Expectancy bp/trade = mean of
net_pnl / entry notional (avg entry notional ~$8,155 combined).
Gross edge before costs: +52.2bp/trade combined (dow +52.1,
hammer +52.5) — invariant to the cost point, as it must be.

## Per-coin at 9bp (where the margin actually lives)

| Book | Coin | Trades | Win% | Net $ | Gross $ | Fees $ | PF | Sharpe | MaxDD% | Expectancy bp/trade |
|---|---|---|---|---|---|---|---|---|---|---|
| dow | BTC | 76 | 39.5 | 1,462.73 | 2,183.50 | 720.77 | 1.39 | 1.40 | −12.58 | +25.9 |
| dow | ETH | 76 | 52.6 | 3,535.59 | 4,131.11 | 595.52 | 2.07 | 2.75 | −7.54 | +60.1 |
| dow | HYPE | 76 | 39.5 | 1,567.52 | 1,906.98 | 339.46 | 1.41 | 1.54 | −8.29 | +43.2 |
| hammer | BTC | 37 | 37.8 | 254.66 | 594.18 | 339.51 | 1.12 | 0.37 | −6.41 | +5.3 |
| hammer | ETH | 41 | 43.9 | 2,695.32 | 3,067.92 | 372.61 | 2.20 | 2.12 | −5.85 | +71.0 |
| hammer | HYPE | 42 | 42.9 | 651.25 | 838.04 | 186.78 | 1.32 | 0.83 | −7.28 | +50.1 |

hammer/BTC (+5.3bp/trade) would not survive even the 9bp model on
its own expectancy margin — its breakeven is ~14bp RT. The
combined 45bp figure is carried by the ETH books. Reported, not
hidden: the gate is on the combined/underlying books as
pre-registered, and per-coin fragility is a sizing question for
portfolio_overlay, not a reason to re-cut this gate after the fact.

## Full sweep (net $ vs round-trip cost)

| RT bp | Slippage/side bp | dow net $ | hammer net $ | Combined net $ |
|---|---|---|---|---|
| 0 | −1.50 | 8,422.75 | 4,550.53 | 12,973.28 |
| 3 | 0.00 | 7,792.80 | 4,231.06 | 12,023.86 |
| 6 | +1.50 | 7,173.90 | 3,914.64 | 11,088.54 |
| 9 | +3.00 | 6,565.85 | 3,601.24 | 10,167.09 |
| 11 | +4.00 | 6,166.41 | 3,393.96 | 9,560.37 |
| 12 | +4.50 | 5,968.45 | 3,290.82 | 9,259.27 |
| 15 | +6.00 | 5,381.50 | 2,983.36 | 8,364.86 |
| 18 | +7.50 | 4,804.81 | 2,678.83 | 7,483.64 |
| 21 | +9.00 | 4,238.20 | 2,377.21 | 6,615.40 |
| 24 | +10.50 | 3,681.47 | 2,078.46 | 5,759.92 |
| 27 | +12.00 | 3,134.44 | 1,782.55 | 4,916.99 |
| 30 | +13.50 | 2,596.94 | 1,489.46 | 4,086.41 |
| 33 | +15.00 | 2,068.80 | 1,199.17 | 3,267.97 |
| 36 | +16.50 | 1,549.83 | 911.64 | 2,461.47 |
| 39 | +18.00 | 1,039.88 | 626.85 | 1,666.73 |
| 42 | +19.50 | 538.78 | 344.77 | 883.55 |
| 45 | +21.00 | 46.36 | 65.38 | 111.74 |
| 45.5 | +21.25 | −34.88 | 19.07 | −15.81 |
| 46 | +21.50 | −115.88 | −27.16 | −143.04 |
| 48 | +22.50 | −437.53 | −211.35 | −648.89 |
| 51 | +24.00 | −913.05 | −485.45 | −1,398.51 |
| 54 | +25.50 | −1,380.36 | −756.94 | −2,137.30 |
| 57 | +27.00 | −1,839.59 | −1,025.85 | −2,865.43 |
| 60 | +28.50 | −2,290.90 | −1,292.19 | −3,583.09 |

(46.5/47/47.5bp refinement points in `results.json`.)

## Verdict — PASS on cost robustness; selection bias untouched

- **Gate: PASS.** Combined breakeven 45.44bp >= 25bp; dow 45.29bp
  and hammer 45.71bp >= 15bp. The haircut would have to be ~7x
  larger than modelled (21.2bp/side vs 3bp/side) before the
  combined book loses money on this window. Cost-model error is
  **not** the risk in these two books — unlike the 1h churn
  program the ledger closed, whose 1–3bp/trade gross edge sat
  under the 11bp hurdle.
- **Why so large:** expectancy is +43bp/trade because these books
  hold for days and size off ATR stops; per-trade edge dwarfs
  per-trade cost. The binding risks are elsewhere: regime
  dependence (dow Thursday shorts, hammer ETH longs), sample size
  (348 trades), and selection bias.
- **Selection-bias caveat (part of the verdict):** dow and hammer
  are the two best of ~670 strategy dirs tried on overlapping
  windows. Their in-window gross edge (+52bp/trade) is an
  upper-biased estimate of any true edge; the true breakeven is
  correspondingly lower, by an amount this test cannot measure.
  Passing here means "not a cost artifact", nothing more. The
  forward-paper window is the only honest arbiter, and per-coin
  hammer/BTC already looks like a passenger.

## Limitations

- Same window the winners were selected on; no out-of-sample
  component. Breakevens are in-sample properties.
- Cost is modelled as a flat bp rate on notional; real adverse
  selection is state-dependent (worse exactly when entries are
  crowded/toxic — see cascade_filter_v2 markouts). A flat-rate
  sweep cannot capture that correlation.
- Funding off, matching winner grading; dow Thursday shorts would
  typically *earn* funding, hammer longs pay it — net effect
  unmeasured here.
- Negative-slippage points (<3bp RT) are extrapolation anchors.

# AGENTS.md — Predictive Copy Trading Engine: Experiment Ledger & Operating Manual

This file is the single record of every experiment this engine has run, what it
learned, and how it works. The orchestrator (`orchestrator/`) reads the
structured ledger in this file to plan each day's batch and appends a new
record after every run. If it is not written here, it did not happen.

## Mission

Build an ultimately profitable copy-trading engine on Hyperliquid that runs
from a single local machine: score wallets by real skill, copy only persistent
skill slowly, collect structural payments (funding) where they exist, and
execute as a maker. Paper-first, always. The live executor stays unimplemented
by design until a strategy survives the honest cost model (see Fee math) in a
forward paper window.

## The daily loop (how work happens here)

1. **Research** — read what real builders publish (posts, repos, competition
   writeups); mechanism-level ideas only, no guru marketing.
2. **Plan** — `python -m orchestrator.run plan` reads this ledger, ranks
   candidate strategies against everything already learned, and picks the
   day's commit volume (varied rule: 25–90, never the same ballpark two days
   running).
3. **Build** — strategies on a dated feature branch, granular commits, every
   commit a real unit of work, authored Raghav Rathi
   <raghav-rathi@users.noreply.github.com>.
4. **Pull request** — NEVER commit or merge directly to `main`. Open a PR;
   the CI pipeline (`.github/workflows/ci.yml`) byte-compiles the package,
   runs the shared infra tests and the changed strategies' unit tests.
5. **Merge** — only when CI is green, merge the PR into `main` (GitHub counts
   contributions on the default branch). On conflict, fix the branch, never
   force anything.
6. **Record** — `python -m orchestrator.run record ...` appends the batch's
   structured record to the ledger below, winners and losers both.

## Fee math (the constraint that decides everything)

Hyperliquid perps, base tier:

- Taker 0.045%/side → round trip 0.090%; with ~1bp/side slippage ≈ **11bp per
  round trip**. A taker strategy needs >11bp expectancy per trade to break
  even.
- Maker (post-only/ALO) 0.015%/side → round trip ≈ **3bp** + adverse
  selection. Maker execution is the single largest lever this engine has.
- Batches 11–56 ran taker-style on 1h bars: gross edge was ~1–3bp/trade
  against the ~11bp hurdle. That gap — not signal quality — is why almost
  every batch lost. Three straight batches (54, 55, 56) were gross-positive
  and lost only after fees.
- Graduation rule: a strategy goes to forward paper only if it survives the
  maker-with-adverse-selection-haircut cost model, not the naive one.

## What has actually worked (winners registry)

- `day_of_week_effect` (batch 49): +$5,064, 219 trades, PF 1.48, Sharpe 1.80,
  all 3 coins green, ~75% of profit from Thursday shorts. UNPROVEN — treat as
  a hypothesis until it survives a true out-of-sample forward window.
- `hammer` (batch 52): +$3,665, 116 trades, PF 1.60, Sharpe 1.95, ETH-driven
  (longs +$4,398 vs shorts −$732). Also unproven at this sample size.
- Funding carry (batch 55, separate book): +$396 at 5.46% APY — an UPPER
  BOUND (spot costs not modelled), but consistent with independent published
  measurements of ~4–6% net APR for the same trade in 2026.
- Batch 43 (+$2,719) is the only net-positive batch of 56 — entirely
  HYPE-dependent, no robust winner inside it.

## Failure taxonomy (paid for in full — do not re-buy)

- **Fee drag on churn**: oscillator crossovers, smoothed-line crosses, and
  always-in flip systems generate thousands of trades at 1–3bp gross edge.
  Worst offenders: batch 34 (−$126,826, worst by dollars), batch 42
  (−$110,216, first all-loser batch), obv_system + relative_vigor
  (−$46,321 combined in batch 54).
- **Unfireable gates**: linear_regression_slope, entropy_regime, pi_cycle,
  keltner_mean_reversion, squeeze_momentum — the entry condition structurally
  never occurs on 1h crypto bars. 0 trades is a design failure, not a result.
- **Session/gap patterns on a 24/7 market**: london_breakout, new_york_open,
  judas_swing, gap_and_go, two_crows — no sessions, no gaps, no edge.
- **Per-batch parameter tuning**: ~650 strategies shipped; with that many
  trials, several PF > 1.0 results are expected by chance. Winners above are
  hypotheses, not edges, until forward-validated.
- **Leaderboard-PnL wallet ranking** (copy book): selects for leverage and
  luck. Rank by markout + net-of-fee PnL + drawdown instead.
- **Copying fast traders**: median hold under ~1h is uncopyable from this
  machine — delay + missed runaways + double taker fees exceed the edge.
  (Evidence: only ~44% of followers profit from profitable leaders.)

## Experiment ledger

Structured records, one per batch. Written by the orchestrator; batches
22–56 backfilled 2026-12-06 from the verified batch reports. All backtests:
Hyperliquid 1h BTC/ETH/HYPE, $10k/coin, 0.045% fee + 0.01% slippage per side,
funding off, unless a record says otherwise.

<!-- experiment:start id=batch-22 -->
batch: 22
date: 2026-10-31
commits: 73
strategies: 12
trades: 13457
net_usd: -79697
winners: none robust
losers: field-wide losses
verdict: combined-negative; only noise greens
<!-- experiment:end -->

<!-- experiment:start id=batch-23 -->
batch: 23
date: 2026-11-01
commits: 73
strategies: 12
trades: 16704
net_usd: -115913
winners: none
losers: field-wide losses
verdict: second-worst batch by dollars
<!-- experiment:end -->

<!-- experiment:start id=batch-24 -->
batch: 24
date: 2026-11-02
commits: 73
strategies: 12
trades: 12425
net_usd: -94202
winners: none
losers: field-wide losses
verdict: combined-negative
<!-- experiment:end -->

<!-- experiment:start id=batch-25 -->
batch: 25
date: 2026-11-03
commits: 61
strategies: 12
trades: 11767
net_usd: -73599
winners: none robust
losers: field-wide losses
verdict: combined-negative
<!-- experiment:end -->

<!-- experiment:start id=batch-26 -->
batch: 26
date: 2026-11-04
commits: 73
strategies: 12
trades: 5081
net_usd: -38242
winners: none robust
losers: episodic_pivot 0 trades, gap_and_go 0 trades
verdict: gap setups untestable on 1h crypto (no session gaps)
<!-- experiment:end -->

<!-- experiment:start id=batch-27 -->
batch: 27
date: 2026-11-05
commits: 73
strategies: 12
trades: 13692
net_usd: -88128
winners: none robust
losers: field-wide losses
verdict: exit-on-first-weakness systems fail on 1h crypto
<!-- experiment:end -->

<!-- experiment:start id=batch-28 -->
batch: 28
date: 2026-11-06
commits: 73
strategies: 12
trades: 5585
net_usd: -46205
winners: five_zero_pattern +62
losers: field-wide losses
verdict: only winner is a scratch
<!-- experiment:end -->

<!-- experiment:start id=batch-29 -->
batch: 29
date: 2026-11-07
commits: 73
strategies: 12
trades: 8221
net_usd: -52794
winners: floor_pivots +1134
losers: field-wide losses
verdict: combined-negative
<!-- experiment:end -->

<!-- experiment:start id=batch-30 -->
batch: 30
date: 2026-11-08
commits: 73
strategies: 12
trades: 4722
net_usd: -45095
winners: none robust
losers: field-wide losses
verdict: STALE backtest window (ended Oct 18) — non-comparable
<!-- experiment:end -->

<!-- experiment:start id=batch-31 -->
batch: 31
date: 2026-11-09
commits: 73
strategies: 12
trades: 13524
net_usd: -65682
winners: none robust
losers: linear_regression_slope 0 trades
verdict: R-squared gate can never fire at a reversal — unfireable by construction
<!-- experiment:end -->

<!-- experiment:start id=batch-32 -->
batch: 32
date: 2026-11-10
commits: 73
strategies: 12
trades: 9979
net_usd: -81225
fees_usd: 60738
winners: none
losers: field-wide losses
verdict: no genuine winner
<!-- experiment:end -->

<!-- experiment:start id=batch-33 -->
batch: 33
date: 2026-11-11
commits: 74
strategies: 12
trades: 9166
net_usd: -28551
winners: wilder_volatility_system +3758
losers: field-wide losses
verdict: smallest dollar loss of any batch at the time; one genuine winner
<!-- experiment:end -->

<!-- experiment:start id=batch-34 -->
batch: 34
date: 2026-11-12
commits: 71
strategies: 14
trades: 24266
net_usd: -126826
winners: stochastic_momentum_index +1687
losers: field-wide losses
verdict: WORST batch by dollars; filters trim frequency without fixing losing entries
<!-- experiment:end -->

<!-- experiment:start id=batch-35 -->
batch: 35
date: 2026-11-13
commits: 66
strategies: 13
trades: 6598
net_usd: -49000
winners: climax_reversal +2583, atr_trailing_stop +2383
losers: field-wide losses
verdict: two genuine winners; discretionary-pattern ports fire and still lose on 1h
<!-- experiment:end -->

<!-- experiment:start id=batch-36 -->
batch: 36
date: 2026-11-14
commits: 73
strategies: 12
trades: 16733
net_usd: -111363
winners: none
losers: field-wide losses
verdict: STALE backtest window (ended Oct 18) — non-comparable; zero genuine winners
<!-- experiment:end -->

<!-- experiment:start id=batch-37 -->
batch: 37
date: 2026-11-16
commits: 61
strategies: 12
trades: 11929
net_usd: -101897
gross_usd: -8869
fees_usd: 93028
winners: none
losers: volatility_quality_index -20285, wavelet_trend -18401, demark_pivots -12665
verdict: all 12 losers; loses even before fees
<!-- experiment:end -->

<!-- experiment:start id=batch-38 -->
batch: 38
date: 2026-11-17
commits: 61
strategies: 12
trades: 8649
net_usd: -56719
gross_usd: 5598
fees_usd: 62318
winners: none
losers: triple_rsi -11465, swing_high_low_breakout -10731
verdict: gross-positive — entries break even, fees do the killing
<!-- experiment:end -->

<!-- experiment:start id=batch-39 -->
batch: 39
date: 2026-11-18
commits: 61
strategies: 12
trades: 6302
net_usd: -55116
gross_usd: -14071
fees_usd: 41045
winners: none robust (quasimodo +573 on 22 trades is noise)
losers: stochastic_rsi -17715, three_bar_triangle -10225, sfp -8569
verdict: session-structure ideas keep failing in 24/7 crypto
<!-- experiment:end -->

<!-- experiment:start id=batch-40 -->
batch: 40
date: 2026-11-19
commits: 61
strategies: 12
trades: 5794
net_usd: -35666
gross_usd: 6068
fees_usd: 41733
winners: none robust (fibonacci_time_zones +1349 HYPE-carried)
losers: schiff_pitchfork -13889
verdict: gross-positive before fees; sweep-fades lose
<!-- experiment:end -->

<!-- experiment:start id=batch-41 -->
batch: 41
date: 2026-11-20
commits: 73
strategies: 12
trades: 10794
net_usd: -95275
winners: none robust (bollinger_keltner_squeeze +366 is noise)
losers: heikin_ashi_ema -24287, bollinger_reversion -17012, weekly_pivot_breakout -16032
verdict: combined-negative
<!-- experiment:end -->

<!-- experiment:start id=batch-42 -->
batch: 42
date: 2026-11-21
commits: 61
strategies: 12
trades: 17894
net_usd: -110216
fees_usd: 93457
winners: none
losers: relative_vigor_index -25796, center_of_gravity -20893, accumulation_distribution -16977
verdict: first ALL-LOSER batch; fees were 85% of the loss
<!-- experiment:end -->

<!-- experiment:start id=batch-43 -->
batch: 43
date: 2026-11-22
commits: 62
strategies: 12
trades: 2311
net_usd: 2719
gross_usd: 19180
fees_usd: 16461
pf: 1.03
winners: btc_breakout_trend_climber +2322
losers: statoasis_rule4_momentum -2663, squeeze_momentum 0 trades, ict_inducement_sweep 0 trades
verdict: ONLY net-positive batch — entirely HYPE-dependent, no robust winner
<!-- experiment:end -->

<!-- experiment:start id=batch-44 -->
batch: 44
date: 2026-11-23
commits: 61
strategies: 12
trades: 14100
net_usd: -92309
gross_usd: -4884
fees_usd: 87425
pf: 0.78
winners: none robust (macd_rsi_divergence +50 is exact breakeven)
losers: hull_ma_trend -17329, ehlers_instantaneous_trend -16412, fisher_transform_trend -15322
verdict: entries nearly break even, fees do the killing
<!-- experiment:end -->

<!-- experiment:start id=batch-45 -->
batch: 45
date: 2026-11-24
commits: 62
strategies: 12
trades: 8613
net_usd: -50462
gross_usd: 6370
fees_usd: 56832
pf: 0.84
winners: none robust
losers: ut_bot -12325, pi_cycle 0 trades
verdict: gross-positive before fees; pi_cycle trigger untestable on 1h
<!-- experiment:end -->

<!-- experiment:start id=batch-46 -->
batch: 46
date: 2026-11-25
commits: 74
strategies: 12
trades: 9451
net_usd: -60032
gross_usd: 3720
fees_usd: 63752
pf: 0.80
winners: none robust (adx_bollinger_squeeze +670, donchian_rsi_combo +642 — marginal)
losers: mesa_sine_wave -15174, chaikin_vwap_combo -12368
verdict: gross-positive before fees
<!-- experiment:end -->

<!-- experiment:start id=batch-47 -->
batch: 47
date: 2026-11-26
commits: 62
strategies: 12
trades: 12242
net_usd: -106027
gross_usd: -41578
fees_usd: 64449
pf: 0.66
winners: none robust (ict_killzone +10 on 2 trades is a non-result)
losers: supertrend_vwap -23112, ehlers_universal_osc -19996, heikin_ashi_adx -17962
verdict: loses even at zero fees — NOT a fee story; Ehlers cycle oscillators chop on phase noise
<!-- experiment:end -->

<!-- experiment:start id=batch-48 -->
batch: 48
date: 2026-11-27
commits: 36
strategies: 6
trades: 3077
net_usd: -31335
gross_usd: -12652
fees_usd: 18732
pf: 0.70
winners: none
losers: atr_expansion_breakout -17359, keltner_mean_reversion 0 trades
verdict: WORST per-trade (-$10.18); first batch under the varied-volume rule; keltner gate structurally unfireable
<!-- experiment:end -->

<!-- experiment:start id=batch-49 -->
batch: 49
date: 2026-11-28
commits: 53
strategies: 10
trades: 5225
net_usd: -33361
gross_usd: 3120
fees_usd: 36482
pf: 0.83
winners: day_of_week_effect +5064
losers: balance_line_pullback -11431, streak_fade -7399
verdict: day_of_week_effect is a REAL-LOOKING winner (PF 1.48, Sharpe 1.80, all coins green, ~75% from Thursday shorts) — forward-validate it
<!-- experiment:end -->

<!-- experiment:start id=batch-50 -->
batch: 50
date: 2026-11-29
commits: 70
strategies: 11
trades: 14404
net_usd: -89648
gross_usd: -12810
fees_usd: 76838
pf: 0.76
winners: none
losers: bop -22049, eom -18437, vpt -15862
verdict: zero green strategies; loses even at zero fees
<!-- experiment:end -->

<!-- experiment:start id=batch-51 -->
batch: 51
date: 2026-11-30
commits: 44
strategies: 8
trades: 6428
net_usd: -29230
gross_usd: -4408
fees_usd: 24822
pf: 0.65
winners: none robust (stick_sandwich +620 on 27 trades is thin)
losers: intraday_seasonality -25815, two_crows 0 trades
verdict: intraday_seasonality alone is ~88% of the loss (always-in churn); best per-trade of any batch (-$4.55)
<!-- experiment:end -->

<!-- experiment:start id=batch-52 -->
batch: 52
date: 2026-12-01
commits: 65
strategies: 11
trades: 1859
net_usd: -8812
gross_usd: 5475
fees_usd: 14287
pf: 0.91
winners: hammer +3665, vwap_reclaim +804
losers: outside_bar -3905, engulfing -3802
verdict: SMALLEST dollar loss of any losing batch; hammer is a REAL-LOOKING winner (PF 1.60, Sharpe 1.95, ETH-driven) — forward-validate it
<!-- experiment:end -->

<!-- experiment:start id=batch-53 -->
batch: 53
date: 2026-12-02
commits: 38
strategies: 6
trades: 8195
net_usd: -63858
gross_usd: -12806
fees_usd: 51052
pf: 0.75
winners: none (ema_crossover -185 is a scratch)
losers: zscore_mean_reversion -16989, williams_r -16852, cci_system -12396
verdict: textbook indicators, textbook result — loses even at zero fees
<!-- experiment:end -->

<!-- experiment:start id=batch-54 -->
batch: 54
date: 2026-12-03
commits: 76
strategies: 12
trades: 16897
net_usd: -86860
gross_usd: 6740
fees_usd: 93600
pf: 0.80
winners: none robust (ma_ribbon +197 is a scratch)
losers: obv_system -24607, relative_vigor -21714, kst_oscillator -12970
verdict: gross-positive — loses ONLY after fees; raw flip triggers churn at 1h
<!-- experiment:end -->

<!-- experiment:start id=batch-55 -->
batch: 55
date: 2026-12-04
commits: 50
strategies: 8
trades: 7809
net_usd: -38150
gross_usd: 8766
fees_usd: 46916
pf: 0.82
winners: fourier_cycle +3384, swing_index +3509
losers: williams_accumulation_distribution -16145, arima_forecast -14508, entropy_regime 0 trades
verdict: gross-positive — loses ONLY after fees (2nd straight); both winners HYPE-driven; funding farm +$396 on a separate book (5.46% APY, upper bound)
<!-- experiment:end -->

<!-- experiment:start id=batch-56 -->
batch: 56
date: 2026-12-05
commits: 72
strategies: 10
trades: 12516
net_usd: -62192
gross_usd: 13571
fees_usd: 75763
pf: 0.84
winners: ehlers_mama +1551, ehlers_fisher_transform +456
losers: alma_trend -19687, hma_trend -18337
verdict: gross-positive — loses ONLY after fees (3rd straight); winners thin and HYPE-driven; slope-flip exits on fast averages churn to death
<!-- experiment:end -->

<!-- experiment:start id=57 -->
batch: 57
date: 2026-12-06
commits: 37
strategies: 6
trades: 321
net_usd: 9743.04
gross_usd: 12576.36
fees_usd: 2833.33
pf: 1.63
winners: cascade_standaside +9892.30, carry_v2 +33.65
losers: slow_copy_book -182.91 realized, fade_loser_book 0 trades, markout_scorer no book
verdict: Net-positive print is re-run registry winners with an overlay, not new alpha — carry v2 FAIL (2.05% APR), markout/slow-copy INCONCLUSIVE (1m retention kills 60s), fade FAIL; dow + hammer graduate under the maker-haircut model
<!-- experiment:end -->
<!-- experiment:start id=58 -->
batch: 58
date: 2026-12-07
commits: 27
strategies: 6
trades: 2060
net_usd: 1019.66
gross_usd: 1783.36
fees_usd: 763.7
pf: 1.13
winners: fade_v2 +2727.13, piercing_line +288.55
losers: weekend_effect -1996.01, slow_copy_v2 0 trades, markout_universe mixed rho, forward_paper replay only
verdict: Net-positive print is fade-driven and single-wallet-dependent (ex-aac091f5 the book is -$1,363.68); markout persistence still not robust (10min 0.321 / 15min 0.086 / 60min -0.136, n=15); batch-57 fade FAIL overturned - fade_loser_book signed side A as buy, backwards; copy thesis stays on probation; CI fix added 2 commits (vault targets shipped in-repo after the outside-repo default failed CI), final count 27
<!-- experiment:end -->

## Correction — batch 57 fade record (found by batch 58, 2026-12-07)

Batch 57's `fade_loser_book` verdict (FAIL, 0 eligible) does not stand as
computed. Its `parse_fill` signed Hyperliquid `side` "A" as a buy; live
fills prove "A" is the ask side (the taker sold) — side "A" pairs only
with sell-side `dir` values ("Close Long", "Open Short"), 2000/2000
fills checked, and a full 383,998-fill replay reproduces positions
from `dir`-based signs (81,355/81,407) vs side-based (95/81,407). All
batch-57 fade markouts were therefore negated: its gate-A decile was
inverted and its "most markout-positive loser" headline (Black Ops
+0.00164, Ultron +0.00138) is wrong — corrected values are Black Ops
−0.00239, Ultron −0.00108 (markout-negative). The same unit's book
reset position to 0.0 after any close, losing remainders on partial
closes (952 spurious mismatches on one wallet). Scope checked
2026-12-07: `markout_scorer` and `slow_copy_book` both sign from
`dir` first with the correct A/B fallback, so batch 57's markout
persistence rhos (10min 0.309, 15min 0.261) and slow-copy results
stand; only `fade_loser_book` is affected. fade_v2 re-screens with
corrected signs: 4 eligible of 55, technical PASS (+$2,727.13) but
single-wallet-driven — see the batch-58 record.
<!-- experiment:start id=59 -->
batch: 59
date: 2026-12-08
commits: 49
strategies: 7
trades: 638
net_usd: 1183.0
gross_usd: 2865.39
fees_usd: 1682.39
pf: 1.07
winners: wallet_flow_gate:hammer +1857.71, fade_v3 +37.07, carry_v3 +37.73
losers: slow_copy_v3 -461.95, wallet_flow_gate:dow -287.57
verdict: Net-positive print is NOT new alpha - gated-hammer re-run (+$1,857.71) dominates; all new mechanisms failed gates except markout 60s technical pass (rho +0.500, n=17; 300s/600s fail); carry v3 FAIL 2.30% APR; slow-copy FAIL realized -$461.95 (20.6% filled); fade FAIL 37 trades; flow gate FAIL (destroys dow); dow+hammer graduation HOLDS under ALO
<!-- experiment:end -->
<!-- experiment:start id=60 -->
batch: 60
date: 2026-12-09
commits: 61
strategies: 8
trades: 48583
net_usd: -50636.96
gross_usd: -33267.17
fees_usd: 17369.78
pf: 0.78
winners: cascade_filter_v2:dir3 +10275.46
losers: fade_v4 -41605.57, maker_pullback -12426.03, slow_copy_v4 -6880.81, flow_gate_v2 gated +3735.90 vs ungated +10167.09 FAIL, markout_v2 60s rho +0.191 FAIL, carry_v4 0 deployments, forward_paper_v2 -125.72 OOS
verdict: Worst batch by dollars since the fee-story era (-$50,637 across 48,583 trades, PF 0.78) — fade_v4's 46k-trade book is a real negative, not a scratch; markout 60s pass does NOT replicate (rho +0.191, n=16); slow-copy selection gap $27.57/trip fills losers and misses winners; carry trigger never fired in 90 days; cascade dir3 passes gate by $47 (noise); copy thesis CLOSED — persistence, selection and fade all fail
<!-- experiment:end -->
<!-- experiment:start id=61 -->
batch: 61
date: 2026-12-10
commits: 33
strategies: 6
trades: 348
net_usd: 10167.09
gross_usd: 12721.73
fees_usd: 2554.64
pf: 1.59
winners: portfolio_overlay baseline +10167.09 (re-run winners, not new alpha), winner_placebo PASS p=0.0011, cost_breakeven 45.44bp
losers: cascade_placebo FAIL dir3 53.5th pct, portfolio_overlay FAIL, carry_frontier selective trigger falsified
verdict: Falsification batch: counted print is dow+hammer re-run, not new alpha; winners survive placebo+cost tests but selection uncorrected, cascade dir3 shown noise, overlays fail, carry trigger falsified (always-on wins), forward OOS day3 0 fills 2 open
<!-- experiment:end -->
<!-- experiment:start id=62 -->
batch: 62
date: 2026-12-11
commits: 74
strategies: 10
trades: 351
net_usd: 10853.6
gross_usd: 13418.93
fees_usd: 2565.33
pf: 1.63
winners: winner_subperiod PASS halves, volatility_regime_gate PASS, carry_deployment PASS 5.18% APR, execution_latency PASS 283ms, forward_paper_v4 OOS +170.51 n=3
losers: selection_correction FAIL Bonferroni p=0.7457, winner_leave_one_out FAIL top10=59% net, funding_overlay_winners FAIL, risk_sizing_kelly FAIL half-Kelly ruin 100%
verdict: Winner audit: counted print is dow+hammer re-run extended 1 day, not new alpha; selection correction kills significance (p=0.75 at 678 trials), concentration high, but subperiod/vol-gate/carry/latency pass and forward OOS day4 cum +170.51 (n=3); no sizing up, forward paper remains arbiter
<!-- experiment:end -->
<!-- experiment:start id=63 -->
batch: 63
date: 2026-12-12
commits: 49
strategies: 8
trades: 351
net_usd: 10853.6
gross_usd: 13418.93
fees_usd: 2565.33
pf: 1.63
winners: forward_paper_v5 OOS +170.51 n=3 silent day5, winner_coin_split PASS 3/3 coins, winner_entry_delay PASS 78% at +2 bars, winner_bootstrap PASS CI95 lower 12.76, winner_exit_ablation PASS all ablations positive, cost_curve_winners PASS breakeven 47.47bp
losers: trend_regime_gate FAIL exp flat 42% retained, carry_stress FAIL combined stress -1.48% APR
verdict: Robustness audit: counted print identical to batch 62 (no new closed trades), not new alpha; coin/delay/bootstrap/exit/cost gates pass, trend gate and carry stress fail; selection correction still stands, forward paper OOS day5 silent at +170.51 n=3, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=64 -->
batch: 64
date: 2026-12-13
commits: 61
strategies: 10
trades: 351
net_usd: 10853.6
gross_usd: 13418.93
fees_usd: 2565.33
pf: 1.63
winners: winner_side_split PASS both sides +, maker_fill_simulation PASS 98.9% fill, carry_rebalance_sweep PASS monthly +0.77pp, forward_paper_v6 OOS +170.51 n=3 silent
losers: dow_weekday_profile FAIL Thu 84.7%, winner_mfe_mae FAIL capture -0.171, winner_volume_gate FAIL 48% retained, winner_correlation_gate FAIL exp 18.84, winner_streak_runs FAIL z=-5.28, winner_tail_risk FAIL CVaR95 4.3x exp
verdict: Anatomy audit: counted print identical to batch 62/63 (no new closed trades), not new alpha; side balance compositional, maker fill near-tautological, monthly carry rotation passes; weekday breadth, capture, volume/correlation gates, streak independence and tail gates fail; forward OOS day6 silent +170.51 n=3, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=65 -->
batch: 65
date: 2026-12-14
commits: 34
strategies: 6
trades: 354
net_usd: 10555.77
gross_usd: 13144.22
fees_usd: 2588.44
pf: 1.6
winners: winner_drawdown_anatomy PASS maxDD 3.43% recovery 5.13
losers: winner_hold_time FAIL short holds bleed, winner_entry_hour FAIL 00Z 79.3% net, winner_exit_reason FAIL signal 100.3% net, carry_funding_persistence FAIL 6 episodes, forward_paper_v7 OOS cum -29.05 n=6
verdict: Anatomy batch: counted print +10555.77/354/PF1.60 is dow+hammer re-run extended 1 day (3 new dow trades -297.83), not new alpha; drawdown path passes, hold/hour/exit/carry-trigger gates fail, forward OOS day7 turned cumulative negative -29.05 n=6; no sizing up
<!-- experiment:end -->
<!-- experiment:start id=66 -->
batch: 66
date: 2026-12-15
commits: 58
strategies: 9
trades: 354
net_usd: 10555.77
gross_usd: 13144.22
fees_usd: 2588.44
pf: 1.6
winners: carry_coin_concentration PASS excl-HYPE 3.96% APR, winner_funding_cost_audit PASS -0.34bp/trade, forward_paper_v8 harness PASS silent
losers: winner_take_profit_overlay FAIL best -6077 vs base, winner_atr_stop_sweep FAIL, winner_equity_curve_gate FAIL, dow_hammer_allocation FAIL, winner_position_overlap FAIL max conc 5, winner_trade_size_sensitivity FAIL +6.37% superlinear
verdict: Exit-shape audit: counted print identical to batch 65 (+10555.77/354/PF1.60), not new alpha; TP overlay destroys book, stop/equity/allocation overlays fail, funding drag negligible and carry not HYPE-load-bearing; forward OOS day8 silent cum -29.05 n=6; no sizing up
<!-- experiment:end -->
<!-- experiment:start id=67 -->
batch: 67
date: 2026-12-16
commits: 46
strategies: 7
trades: 354
net_usd: 10555.77
gross_usd: 13144.22
fees_usd: 2588.44
pf: 1.6
winners: winner_monthly_stability PASS 8/10 months, winner_rolling_expectancy PASS 90% windows, winner_return_moments PASS skew 1.96, carry_funding_autocorrelation PASS lag24 0.40/0.39, forward_paper_v9 harness PASS silent
losers: dow_hammer_signal_overlap FAIL exp -67.31 n=4, carry_leverage_buffer FAIL 0/3 at 2x
verdict: Stability batch: counted print identical to batches 65/66 (+10555.77/354/PF1.60), not new alpha; monthly/rolling/moments gates pass but expectancy halved first-to-final window and top decile is 143% of net; carry funding persists at 24h yet 2x leverage liquidates on HYPE worst week; forward OOS day9 silent cum -29.05 n=6; no sizing up
<!-- experiment:end -->
<!-- experiment:start id=68 -->
batch: 68
date: 2026-12-17
commits: 33
strategies: 5
trades: 357
net_usd: 10173.38
gross_usd: 12774.67
fees_usd: 2601.29
pf: 1.57
winners: dow_hammer_daily_correlation PASS rho+0.114, carry_breakeven_drag PASS dragAt4.5 2.67pct, winner_entry_slippage_proxy PASS near-tautological
losers: winner_pnl_concentration FAIL top10 63pct, forward_paper_v10 OOS cum -363.11 n=9
verdict: Concentration batch: counted print +10173.38/357/PF1.57 is dow+hammer re-run extended 1 day (3 new dow closes -382.39), not new alpha; top-10 trades 63% of net and 8 trades to half (FAIL), daily diversification is calendar non-overlap (rho +0.11, both-active +0.32), slippage proxy vacuous, carry gate HYPE-carried; forward OOS day10 cum -363.11 n=9 PF0.45; no sizing up
<!-- experiment:end -->
<!-- experiment:start id=69 -->
batch: 69
date: 2026-12-18
commits: 72
strategies: 9
trades: 357
net_usd: 10173.38
gross_usd: 12774.67
fees_usd: 2601.29
pf: 1.57
winners: winner_loss_concentration PASS worst10 7.6pct, winner_expectancy_decay PASS last/first 0.52, winner_fee_share PASS multiple 4.91x, winner_payoff_asymmetry PASS payoff 2.09, dow_hammer_lead_lag PASS maxLagged 0.113, carry_weekend_funding PASS ratio 0.93
losers: carry_funding_sign_flip FAIL medianPosRun 4h, winner_risk_adjusted_daily PASS flattering Sortino 6.03 discounted, forward_paper_v11 OOS cum -363.11 n=9
verdict: Asymmetry batch: counted print identical to batch 68 (+10173.38/357/PF1.57, no new closes), not new alpha; losses diffuse vs wins concentrated, payoff 2.09, fees 8.9pct of gross wins, expectancy plateaued at half, no lead-lag; carry sign flips 2.3x/day median run 4h FAIL, weekends pay 93pct; forward OOS day11 cum -363.11 n=9 1 open; no sizing up
<!-- experiment:end -->
<!-- experiment:start id=70 -->
batch: 70
date: 2026-12-19
commits: 41
strategies: 6
trades: 358
net_usd: 10113.48
gross_usd: 12718.08
fees_usd: 2604.59
pf: 1.56
winners: winner_capital_efficiency PASS 17.47bp, winner_pf_stability PASS medianPF1.39
losers: winner_drawdown_duration FAIL 77.9pct underwater, carry_funding_dispersion FAIL lag24 0.162, carry_negative_funding_episodes FAIL worst7d -5.21pct, forward_paper_v12 OOS cum -425.61 n=10
verdict: Capital/time batch: counted print +10113.48/358/PF1.56 is dow+hammer re-run extended 1 day (1 new hammer close -59.90), not new alpha; capital efficiency and rolling PF pass narrowly, but 77.9pct days underwater, carry dispersion does not persist daily and negative funding clusters into -5.21pct weeks; forward OOS day12 cum -425.61 n=10 PF0.41; no sizing up
<!-- experiment:end -->
<!-- experiment:start id=71 -->
batch: 71
date: 2026-12-20
commits: 59
strategies: 9
trades: 358
net_usd: 10113.48
gross_usd: 12718.08
fees_usd: 2604.59
pf: 1.56
winners: carry_funding_tail_events PASS top5pct13.7pct, forward_paper_v13 harness PASS silent
losers: winner_pnl_autocorrelation FAIL lag1 0.381, winner_win_rate_stability FAIL min31.7pct, winner_weekend_pnl_share FAIL 7.5pct, winner_coin_drawdown FAIL BTC0.84x, winner_equity_curve_correlation FAIL 11pct, carry_funding_level_regimes FAIL 1.87pp, carry_funding_coin_leadlag FAIL 0.056, forward_paper_v13 OOS cum -425.61 n=10
verdict: Dependence batch: counted print identical to batch 70 (+10113.48/358/PF1.56, no new closes), not new alpha; dow PnL serially correlated (lag1 +0.44, iid SEs invalid), book weekday-only (weekend exp 3.65 vs 30.26), BTC maxDD 0.84x own net unrecovered, correlation usually +0.1 but >0.5 in 11pct of months; carry income not tail-concentrated (PASS) but regime timing and coin lead-lag fail; forward OOS day13 silent cum -425.61 n=10; no sizing up
<!-- experiment:end -->
<!-- experiment:start id=72 -->
batch: 72
date: 2026-12-21
commits: 29
strategies: 5
trades: 361
net_usd: 9755.16
gross_usd: 12375.81
fees_usd: 2620.65
pf: 1.53
winners: winner_newey_west_significance PASS HACt2.24, winner_block_bootstrap PASS CIlo7.02, winner_trade_clustering PASS topdec36.3pct, carry_funding_hour_of_day PASS best4 17.5pct
losers: forward_paper_v14 OOS cum -765.78 n=13 PF0.28, dow HAC t1.92 below 2 alone
verdict: Dependence follow-up: counted print +9755.16/361/PF1.53 is dow+hammer re-run extended 1 day (3 new dow closes -358.32), not new alpha; pooled expectancy survives HAC (t 2.24 vs iid 2.91) and block-bootstrap (CI lo 7.02) corrections but dow alone is marginal under both; clustering and funding hour-of-day pass; forward OOS day14 cum -765.78 n=13 PF0.28; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=73 -->
batch: 73
date: 2026-12-22
commits: 68
strategies: 9
trades: 361
net_usd: 9755.16
gross_usd: 12375.81
fees_usd: 2620.65
pf: 1.53
winners: winner_heteroskedasticity PASS ratio3.37 BFp0.913, winner_winsorization PASS exp18.14 PF1.36, winner_var_es PASS ES95 133.10, carry_funding_drawdown PASS DD0.141pct, carry_funding_sharpe PASS Sharpe32.8 flattered, forward_paper_v15 harness PASS silent
losers: winner_trade_duration FAIL corr0.466, winner_max_consecutive_losses FAIL 17/-1700.28, carry_funding_monthly_seasonality FAIL spread8.30pp, forward_paper_v15 OOS cum -765.78 n=13 PF0.28
verdict: Risk-shape batch: counted print identical to batch 72 (+9755.16/361/PF1.53, no new closes), not new alpha; variance stable and edge survives 5pct winsorization with stop-capped tail, but expectancy is duration-loaded (corr +0.47) and losing streaks run 17 trades/-1700; carry seasonal (Apr 1.28pct vs Aug 9.57pct APR) yet income-curve DD tiny; forward OOS day15 silent cum -765.78 n=13 PF0.28; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=74 -->
batch: 74
date: 2026-12-23
commits: 47
strategies: 7
trades: 361
net_usd: 9755.16
gross_usd: 12375.81
fees_usd: 2620.65
pf: 1.53
winners: winner_gini_concentration PASS winGini0.458 eff82.4, winner_coin_side_matrix PASS 5/6 cells, forward_paper_v16 harness PASS silent
losers: winner_median_expectancy FAIL median-31.94 IQM-22.02, winner_consecutive_wins FAIL longest7 iid6.43, carry_funding_level_correlation FAIL meanRho0.195, carry_funding_acf_decay FAIL half-life5.9h, forward_paper_v16 OOS cum -765.78 n=13 PF0.28
verdict: Central-tendency batch: counted print identical to batch 72/73 (+9755.16/361/PF1.53, no new closes), not new alpha; typical trade loses (median -31.94, IQM -22.02 FAIL) yet wins broad (Gini 0.458 PASS) and 5/6 coin-side cells positive; win streaks iid-like while losses cluster; carry not single-factor hourly (rho 0.195) and funding half-life only 5.9h; forward OOS day16 silent cum -765.78 n=13 PF0.28; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=75 -->
batch: 75
date: 2026-12-24
commits: 30
strategies: 5
trades: 363
net_usd: 9495.55
gross_usd: 12128.16
fees_usd: 2632.61
pf: 1.51
winners: winner_omega_ratio PASS Omega5 1.391 Omega20 1.098, winner_ulcer_index PASS ulcer1.115pct martin18.86 flattered, winner_equity_curve_r2 PASS R2 0.922 K3.43, forward_paper_v17 harness PASS
losers: carry_funding_rank_stability FAIL persistence0.526 tau0.240, forward_paper_v17 OOS cum -1077.55 n=15 PF0.22, dow curve R2 0.720 alone
verdict: Distribution-shape batch: counted print +9495.55/363/PF1.51 is dow+hammer re-run extended 1 day (2 new closes -259.61), not new alpha; Omega/Ulcer/curve-R2 gates pass in-sample (Martin and pooled-R2 flattered, dow alone bends), carry rank persistence fails so rotation stays off; forward OOS day17 cum -1077.55 n=15 PF0.22 deteriorating; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=76 -->
batch: 76
date: 2026-12-25
commits: 80
strategies: 12
trades: 364
net_usd: 9377.23
gross_usd: 12013.67
fees_usd: 2636.44
pf: 1.5
winners: winner_fee_tier_sensitivity PASS breakeven41.02bp, winner_rolling_sharpe_stability PASS 100pct90d, winner_intramonth_profile PASS maxshare39.4pct, carry_funding_beta_market PASS corr+0.022, carry_funding_weekday_profile PASS spread1.47pp, forward_paper_v18 harness PASS
losers: winner_forward_power FAIL Precover30=0.150, winner_thursday_dependence FAIL Thu92.3pct, winner_tail_dependence_coins FAIL 5.57x, winner_trade_spacing FAIL CV1.379, carry_funding_volatility_regime FAIL -1.65pp, carry_funding_extreme_events FAIL unfireable, forward_paper_v18 OOS cum -1180.22 n=16 PF0.20
verdict: Concentration batch: counted print +9377.23/364/PF1.50 is dow+hammer re-run extended 1 day (1 new close -118.32), not new alpha; book is one correlated Thursday bet (Thu 92.3pct of dow net, joint tail 5.57x, spacing CV 1.379 FAIL) with cost headroom and rolling-Sharpe stability passing in-sample; forward recovery P(by n=30)=0.150 FAIL so n=20 falsification settles nothing; carry diversifies (corr +0.022) with no weekday/vol timing; forward OOS day18 cum -1180.22 n=16 PF0.20; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=77 -->
batch: 77
date: 2026-12-26
commits: 46
strategies: 7
trades: 364
net_usd: 9377.23
gross_usd: 12013.67
fees_usd: 2636.44
pf: 1.5
winners: winner_sprt_forward PASS-inconclusive LLR-1.148, winner_bayesian_posterior PASS P0.9875, winner_ruin_probability PASS ruin5k0.0000, forward_paper_v19 harness PASS silent
losers: winner_jarque_bera_normality FAIL JB820 p6.8e-179, carry_funding_gap_audit FAIL stale ETH336h, carry_funding_regime_duration FAIL medianrun1.0h, forward_paper_v19 OOS cum -1180.22 n=16 PF0.20
verdict: Inference batch: counted print identical to batch 76 (+9377.23/364/PF1.50, no new closes), not new alpha; SPRT inconclusive (LLR -1.148, 384 trades to decide) and Bayes P=0.9875 is in-sample arithmetic, ruin ~0 only under iid distribution JB rejects (p=6.8e-179, +2sigma trades 100.8pct of net); funding cache clean but default-rate pinning (ETH 336h stale) and carry-v2 gate selects 1h spikes (median run 1.0h) so gated-entry premise false; forward OOS day19 silent cum -1180.22 n=16 PF0.20; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=78 -->
batch: 78
date: 2026-12-27
commits: 58
strategies: 9
trades: 365
net_usd: 9241.23
gross_usd: 11886.72
fees_usd: 2645.49
pf: 1.49
winners: carry_always_on_vs_gated PASS APR5.25pct, carry_funding_ewma_forecast PASS MAE-2.8pct, winner_kelly_fraction_audit PASS f0.138, winner_calmar_ratio PASS 6.70, winner_information_ratio PASS IR2.04 flattered, forward_paper_v20 harness PASS
losers: carry_smoothed_gate FAIL median34h, winner_effective_bets FAIL 46.3pct clusters EB80, winner_exit_hour_profile FAIL 00Z114.4pct, forward_paper_v20 OOS cum -1273.43 n=17 PF0.19
verdict: Carry-design batch: counted print +9241.23/365/PF1.49 is dow+hammer re-run extended 1 day (1 new close -136.00), not new alpha; smoothed 72h gate still too short-lived at basket level (median 34h FAIL, ON APR 9.44 vs 7.41) and always-on beats gated on total capital (5.25 vs 4.30pct APR, clears 4.5 gate) so always-on stands; EWMA funding forecast PASS small; Kelly/Calmar/IR pass as in-sample arithmetic while effective bets (80) and exit-hour concentration (00Z 114.4pct) fail; forward OOS day20 cum -1273.43 n=17 PF0.19; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=79 -->
batch: 79
date: 2026-12-28
commits: 39
strategies: 6
trades: 368
net_usd: 8863.4
gross_usd: 11528.36
fees_usd: 2664.95
pf: 1.46
winners: carry_always_on_entry_timing PASS median60d5.60pct p10 2.26pct, winner_gain_to_pain_ratio PASS monthly12.17 daily0.545, winner_sterling_burke_ratio PASS Sterling11.25 Burke4.92, forward_paper_v21 harness PASS
losers: carry_spot_leg_drag_sweep FAIL APR@3pctdrag4.25pct breakeven2.75pct, winner_conditional_expectancy_after_loss FAIL after-loss exp-24.29 diff-115.80 p4e-9, forward_paper_v21 OOS cum -1551.43 n=20 PF0.16
verdict: Carry-robustness batch: counted print +8863.40/368/PF1.46 is dow+hammer re-run extended 1 day (3 new dow closes -377.83), not new alpha; always-on entry timing PASS (60d median APR 5.60pct, p10 2.26pct, no losing starts) but spot-drag headroom thin (gate-breakeven drag 2.75pct/yr, FAIL at 3pct, BTC/ETH legs sub-gate, HYPE carries); gain-to-pain/Sterling/Burke pass as in-sample arithmetic (daily GPR 0.545 honest granularity) while after-loss expectancy -24.29 vs after-win +91.50 FAILS (clustering, partly mechanical); forward OOS day21 cum -1551.43 n=20 PF0.16; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=80 -->
batch: 80
date: 2026-12-29
commits: 65
strategies: 10
trades: 368
net_usd: 8863.4
gross_usd: 11528.36
fees_usd: 2664.95
pf: 1.46
winners: carry_entry_cost_amortization PASS median5.3d p90 17.8d, carry_funding_moments PASS topdecile20.9pct, winner_quarterly_stability PASS Q2-Q4 positive, winner_btc_trend_regime_split PASS up5.52 down23.63, winner_volatility_at_entry_quintiles PASS 5/5 positive, winner_funding_at_entry_split PASS negfunding exp54.21, forward_paper_v22 harness PASS silent
losers: carry_basket_weighting_sweep FAIL tilt+0.46pp gate0.5, carry_exit_rule_sweep FAIL +0.00pp, winner_consecutive_loss_recovery FAIL terminal17-loss streak -1990.20 unrecovered, forward_paper_v22 OOS cum -1551.43 n=20 PF0.16
verdict: Carry design narrows to plain always-on equal-weight: counted print identical to batch 79 (+8863.40/368/PF1.46, extra day closed nothing), not new alpha; funding tilt +0.46pp FAILs 0.5pp gate (HYPE concentration), exit rules +0.00pp FAIL, while entry-cost amortization (median breakeven 5.3d) and funding moments (top-decile 20.9pct of income) PASS — income is a drip, nothing for gated entry to harvest; winner splits PASS on sign (quarters, BTC regimes, vol quintiles, funding sign) but magnitudes decay and recovery audit FAILS on terminal 17-loss streak -1990.20 unrecovered; forward OOS day22 silent cum -1551.43 n=20 PF0.16; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:start id=81 -->
batch: 81
date: 2026-12-30
commits: 32
strategies: 5
trades: 368
net_usd: 8863.4
gross_usd: 11528.36
fees_usd: 2664.95
pf: 1.46
winners: winner_expectancy_bp_normalized PASS 36.57bp, winner_fee_drag_by_coin PASS 9.1pct, forward_paper_v23 harness PASS open MTM +189.87
losers: carry_leave_one_coin_out FAIL drop-HYPE APR4.10pct, winner_exit_weekday_profile FAIL Fri89.4pct, forward_paper_v23 OOS cum -1551.43 n=20 PF0.16
verdict: Counted print identical to batch 79/80 (+8863.40/368/PF1.46, extra day closed nothing), not new alpha; carry leave-one-coin-out FAILS (drop-HYPE 4.10pct APR below 4.5 gate, HYPE leg load-bearing); winner bp expectancy PASS 36.57bp (BTC 16.27 marginal, ETH 55.19 carries) and fee drag PASS 9.1pct, exit-weekday FAIL Fri 89.4pct mechanical calendar concentration; forward OOS day23 no closes, open hammer ETH long MTM +189.87, cum -1551.43 n=20 PF0.16; selection correction stands, no sizing up
<!-- experiment:end -->
<!-- experiment:append -->

## Copy paper book (forward test, separate from the batches)

The Hyperliquid vault copy paper test ($10k, live mainnet fills) has been
flat since 2026-11-03: equity $10,021.37, +$21.37 realized, 247 closed trades
(114W/131L), 0 open. Attribution: Aaroh +$64.46 (57 trades) carries the book;
the four original targets net −$27.66 combined (winning-fortunes −$27.26 is
the drag). Both copy-classified vaults (AIQuantPulse, Queen [Bee]) are
walk-forward paused, so no copy signals are being taken. Diagnosis, per the
2026-12-06 research review: the book ranked targets by leaderboard-style PnL
and copied without markout or hold-time gates — exactly the failure mode the
evidence warns about. The markout scorer experiment below is the fix.

## Research review — 2026-12-06 (HFT & copy trading, evidence-graded)

Full source list is in the research notes; the load-bearing findings:

1. **Fees decide everything** (see Fee math). Maker execution moves the
   break-even from ~11bp to ~3–5bp per round trip.
2. **Latency reality**: Hyperliquid finality ~70–200ms; a US VM sees
   150–900ms order-to-fill. This machine cannot win millisecond races
   (queue games, tick scalping, cross-venue arb). It competes at
   seconds-to-days horizons against retail flow. Use the WebSocket for
   orders/fills, not REST.
3. **Wallet skill persists on Hyperliquid**: markout-ranked wallets keep
   their ranking across adjacent 10-day windows (Spearman ρ ≈ 0.52, academic
   reconstruction of the full HL book); top wallets show ~+3.1bp markouts —
   below the taker round trip, which is why copy must be slow + maker.
4. **The follower gap is the killer**: ~97% of lead traders are profitable on
   their own accounts but only ~44% of their followers profit. Delay,
   slippage caps cancelling runaway winners, and double taker fees. Copy
   only wallets with median hold ≥ ~4h; mirror exits exactly; log the gap
   itself as the primary metric.
5. **Funding carry is a structural payment, not a prediction**: realistic
   2026 net ≈ 4–8% APR after costs (2024's 20%+ regime is gone). Enter on
   funding persistence, both legs maker-first, minimum ~7-day hold,
   ≤2× perp leverage with a wide margin buffer (one-leg liquidation/ADL is
   the real risk).
6. **Liquidation cascades are a filter, not a signal**: continuation after a
   visible cascade ≈ 44%, signal value ≈ 1.2bp vs ~10bp cost. Use cascades
   to stand aside and pull maker quotes, never to enter.
7. **Order-flow imbalance** predicts at seconds horizons — the wrong fight
   for this machine as a taker. The daily/weekly cross-sectional version
   (aggregate top-wallet flow per coin) is latency-insensitive and worth
   testing as a gate on directional entries.

### Stop doing (evidence-based)

- 1h single-indicator TA churn as the main program (batches 11–56 are the
  evidence).
- Taker-in/taker-out execution in backtests and paper; any candidate under
  ~15bp/trade expectancy at taker costs is discarded before it is built.
- Ranking copy targets by leaderboard PnL.
- Copying wallets with median hold < 1h.
- Liquidation-cascade entries in either direction.
- Grid bots as an income idea; cross-exchange arb on majors.
- Per-batch parameter optimization presented as discovery.

## Next experiments (ranked, with success gates)

1. **Carry v2** — maker-executed, persistence-gated funding carry (funding
   >0.0025%/hr for 24h + predicted funding agrees; ALO both legs, IOC-cap
   fallback; ≥7-day hold; rotate only when the replacement beats the
   incumbent by >2× rotation cost). Gate: net APR > 4.5% after all modelled
   costs over a 60-day paper window.
2. **Markout scorer** — replicate the persistence result on live HL data:
   userFills history for ~500 leaderboard wallets + all vault leaders;
   signed markouts at 10s/60s/10min + net-of-fee PnL + drawdown; rank
   correlation across two adjacent 10-day windows. Gate: Spearman ρ > 0.3
   out-of-sample. If it fails, the copy thesis dies cheaply — run this
   before committing more copy effort.
3. **Slow-copy paper book with a follower-gap ledger** — copy only
   markout-positive wallets with max DD < 30%, median hold ≥ 4h, ≥50
   trades, no coin > 80% of volume. ALO entries at the leader's price or
   better, 0.1% slippage cap, exits mirrored exactly. Gate: median gap
   < 25% of the leader's per-trade gross edge over ≥100 trades, book
   net-positive after fees.
4. **Fade-the-loser paper book** — bottom-decile markout wallets that are
   ALSO net-PnL-negative over 90 days (dual gate; a PnL-negative
   overtrader can be markout-positive, and fading that wallet loses).
   Half size. Gate: net-positive after fees over ≥100 trades.
5. **Execution-layer A/B + cost-model calibration** — measure this VM's
   real latency (RTT, WS vs REST ack, fill confirmation) for 7 days;
   re-run day_of_week_effect, hammer, and batch 56's gross-positive
   pmo_price_momentum under three cost models: taker (11bp), maker-naive
   (3bp), maker with adverse-selection haircut. Gate: a strategy graduates
   to forward paper only if it survives the haircut model.

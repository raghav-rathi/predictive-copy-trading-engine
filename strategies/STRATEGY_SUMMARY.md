# Strategy Library — Empirical Summary (2026-10-09)

12 technical strategies, each: indicators + signals + risk config + unit
tests (87 green) + backtest on real Hyperliquid 1h candles
(2026-03-14 → 2026-10-09, ~5,000 bars/coin). Costs: 0.045% taker +
0.01% slippage/side. Sizing: 1% equity risk/trade, 3x leverage cap, $10k.

Net return % by coin (Sharpe in parens):

| Strategy | BTC | ETH | HYPE | Verdict |
|---|---|---|---|---|
| donchian (480/240) | +4.4 (0.74) | -5.7 (-0.92) | +4.6 (0.67) | mixed |
| supertrend | -21.0 (-3.11) | -13.2 (-1.63) | **+17.7 (1.90)** | regime-dependent |
| rsi2 | -15.2 (-2.06) | -14.6 (-1.98) | -6.3 (-0.89) | loser |
| bollinger_squeeze | +3.2 (0.36) | +3.0 (0.35) | -1.5 (-0.05) | small positive |
| macd_momentum | -24.6 (-2.34) | -16.8 (-1.28) | +7.0 (0.64) | regime-dependent |
| ichimoku | -3.6 (-0.43) | -2.3 (-0.26) | **+11.2 (1.54)** | regime-dependent |
| vwap_reversion | -64.1 (-5.64) | -40.0 (-2.68) | -58.0 (-5.13) | loser (killed) |
| keltner_adx | -15.4 (-1.57) | -6.3 (-0.56) | +1.8 (0.29) | loser |
| funding_tilt | +2.4 (0.43) | -9.6 (-1.14) | +0.1 (0.06) | mixed |
| williams_breakout | +7.3 (0.83) | +0.8 (0.17) | **+25.3 (3.28)** | small positive |
| ema_vwap_retest | -35.9 (-5.62) | -13.1 (-1.05) | -17.8 (-2.36) | loser (port failure) |
| opening_range_breakout | -62.3 (-3.92) | -19.9 (-0.68) | -17.3 (-0.59) | loser (port failure) |

## Read it straight

- **No strategy wins on all three coins.** The closest: williams_breakout
  and bollinger_squeeze are positive-or-flat everywhere, but thin.
- **HYPE was a parabolic alt in 2026** — trend systems (supertrend,
  ichimoku, macd, williams) print on HYPE and bleed on choppy BTC/ETH.
  That's regime, not alpha. Any "winner" must survive BTC/ETH chop too.
- **1h breakout systems die in chop**: donchian-20, supertrend, keltner —
  all negative on BTC/ETH. The Donchian calibration proved the edge only
  exists at the daily scale (480/240 bars).
- **Mean-reversion dies in trends**: rsi2 and vwap_reversion fade moves
  that keep moving. VWAP reversion (-64%) is the worst in the library.
- **Port failures are honest failures**: ema_vwap_retest (10m equities →
  1h crypto) and opening_range_breakout (tick scalp → 1h bars) lose because
  the timeframe/market changed, not because the original systems are bad.
- **Lookahead almost shipped**: the first Ichimoku run showed +16%/+18%
  (Sharpe 2.3/2.7) from a Chikou implementation peeking 26 bars ahead.
  Caught, fixed, true result is a mild loser. Forward-shifted indicators
  are now a known trap in this codebase.

## What clears the bar for an ensemble sleeve

williams_breakout and bollinger_squeeze (positive-or-flat on all three,
right-shaped risk profiles). Everything else is research material until
it proves itself on more coins and longer windows. Nothing here is for
live capital as a standalone.

---

# Batch 2 — 2026-10-10 (10 new strategies, 60 commits)

10 classic published systems, each: indicators + signals + risk config +
unit tests (96 green across the batch) + backtest on real Hyperliquid 1h
candles (2026-03-14 → 2026-10-10, ~5,030 bars/coin). Costs: 0.045% taker +
0.01% slippage/side. Sizing: 1% equity risk/trade, 3x leverage cap, $10k.

Net return % by coin (Sharpe in parens):

| Strategy | BTC | ETH | HYPE | Verdict |
|---|---|---|---|---|
| dual_thrust (0.7/0.7) | +3.9 (0.91) | +10.3 (1.41) | +13.9 (2.03) | **WINNER** |
| chandelier_exit | -21.8 (-1.43) | -3.4 (-0.06) | +17.0 (1.06) | mixed |
| darvas_box | -11.7 (-1.68) | +27.1 (1.82) | +4.4 (0.49) | mixed |
| kama_trend | -21.6 (-3.06) | -6.6 (-0.82) | +8.9 (1.11) | mixed |
| awesome_oscillator | -0.6 (-0.08) | -15.3 (-0.57) | +1.6 (0.25) | mixed/leaning loser |
| parabolic_sar | -25.6 (-1.97) | -16.7 (-1.17) | +3.1 (0.35) | loser |
| connors_rsi | -13.4 (-3.76) | -12.5 (-2.88) | -10.8 (-2.78) | loser |
| gmma | -21.8 (-1.71) | -25.2 (-2.09) | -10.5 (-0.78) | loser |
| demarker | -29.3 (-2.51) | -17.1 (-1.39) | -35.0 (-3.72) | loser |
| nr7 | -57.0 (-3.44) | -33.6 (-1.49) | -55.0 (-4.06) | loser |

## Read it straight

- **dual_thrust is the batch's only clean winner**: positive on all three
  coins with positive Sharpe everywhere (BTC +3.9%, ETH +10.3%, HYPE
  +13.9%, PF up to 3.70). Caveat: only 50 combined trades — the Sharpe is
  fragile. The K-sweep (0.5/0.7/0.9) shows 0.7 sits in a stable region, not
  on a knife edge. Needs walk-forward validation before any sleeve talk.
- **HYPE flatters trend systems again** (chandelier +17%, darvas +4.4%,
  kama +8.9%): same regime artifact as batch 1 — these systems print on
  the one trending coin and bleed on BTC/ETH chop.
- **Churn is the killer on 1h**: nr7 (1,086 trades), parabolic_sar
  (1,301), awesome_oscillator (687), demarker (737) — fee drag of
  $5k–$8k combined per strategy. Daily-bar originals (Crabel NR7, Wilder
  SAR, Connors R3, Guppy GMMA) lose their edge's rarity/selectivity at 1h.
- **Port failures, honestly labeled**: connors_rsi (daily equity →
  1h crypto), nr7 (daily futures → 1h crypto), gmma (daily + compression
  filter omitted → 1h), parabolic_sar (1978 commodity dailies → 1h;
  the slower AF 0.01→0.10 variant recovers most of it — parametric, not
  structural). darvas_box's volume filter earned its keep in the sweep.
- **kama_trend's n=14 ER-window variant** (+$50 combined, HYPE Sharpe
  2.02) is the one variant across the batch worth walk-forward testing.

## Sleeve bar update (both batches)

dual_thrust joins williams_breakout and bollinger_squeeze as
positive-or-flat on all three coins — the only three of 32 that clear it.
Everything else stays research material. Nothing is for live capital.

---

# Batch 3 — 2026-10-12 (14 new strategies, 84 build commits + consolidation)

14 engines built in parallel tracks and consolidated here: six classic/Wilder
systems, five more classics, and three fresh 2026 mechanisms (funding squeeze
reversal, Asia session sweep, dual-bear pullback short). Each: indicators +
signals + risk config + unit tests (369 green across the consolidated tree)
+ backtest on real Hyperliquid 1h candles (2026-03-14 → 2026-10-12,
~5,080 bars/coin). Costs: 0.045% taker + 0.01% slippage/side. Sizing: 1% risk
per trade, 3x leverage cap, $10k start. funding_squeeze_reversal also accrues
real hourly funding.

Net return % by coin (Sharpe in parens):

| Strategy | BTC | ETH | HYPE | Verdict |
|---|---|---|---|---|
| adx_dmi (Wilder, ADX≥25) | -5.2 (-0.50) | -10.0 (-1.49) | -11.8 (-1.87) | loser |
| cci_woodies (hook ±100) | -50.2 (-4.15) | -54.8 (-4.78) | +18.9 (+1.22) | mixed |
| hull_ma (HMA 16) | -69.0 (-7.39) | -50.9 (-3.98) | -38.5 (-3.02) | loser |
| aroon (Aroon 25) | -16.3 (-1.15) | +11.9 (+0.91) | +22.9 (+1.51) | mixed |
| trix (TRIX 15) | -2.7 (+0.02) | +0.6 (+0.16) | +53.3 (+2.95) | mixed |
| kst (Pring, signal 9) | -26.9 (-1.81) | -26.2 (-1.77) | +39.0 (+2.13) | mixed |
| stoch_rsi (Chande&Kroll) | -52.9 (-5.14) | -40.1 (-3.44) | -48.5 (-5.12) | loser |
| mfi (Quong&Soudack) | +3.0 (+0.33) | -38.2 (-3.46) | -22.0 (-1.92) | loser |
| obv_trend (Granville) | -56.4 (-4.00) | -38.3 (-2.15) | -7.0 (-0.27) | loser |
| pivot_breakout (floor pivots) | +5.4 (+0.43) | +8.4 (+0.56) | +5.2 (+0.43) | **WINNER** (thin) |
| lsma_slope (LSMA 21) | -30.9 (-1.52) | -54.0 (-3.41) | +31.7 (+1.59) | mixed |
| funding_squeeze_reversal | 0 trades | +$52 (1 trade) | +$385, PF 2.08 (16 trades, 68.8% WR) | mixed |
| asia_sweep | -12.1 (-1.49) | -9.6 (-1.01) | -13.1 (-1.75) | loser |
| dual_bear_short | 0 trades | -$12 (1 trade) | 0 trades | port failure (no-signal) |

## Read it straight

- **pivot_breakout is the batch's only clean winner** — positive on all three
  coins with positive Sharpe, ~108 trades/coin, stop sweep {1.5,2.0,2.5}xATR
  all positive. Honest caveat: PF ~1.06 and −20% drawdowns — a legitimate
  low-win-rate breakout system, not a reliable engine.
- **HYPE momentum is the batch's real signal.** trix (+53.3%, Sharpe 2.95,
  526 trades), kst (+39.0%, Sharpe 2.13), cci_woodies (+18.9%), and
  funding_squeeze_reversal (+$385, PF 2.08 on HYPE alone) all print on HYPE
  while BTC/ETH chop kills the same mechanics. That is 4 independent engines
  pointing the same way — a HYPE-momentum sleeve deserves its own study.
- **Classic oscillators don't survive 1h crypto.** stoch_rsi (1,339 trades),
  obv_trend (1,445), hull_ma (1,916), lsma_slope (1,158) — churn is the
  killer again: fee drag overwhelms any edge. mfi's BTC +3% is fee-level
  noise (PF 1.04); fading volume-backed momentum fails on 1h perps.
- **Session narratives don't port.** asia_sweep (stop-hunt reversal,
  PF 5.35 on XAUUSD per its author) loses uniformly on crypto (PF 0.58–0.71);
  depth sweep confirms structural failure. The forex liquidity story doesn't
  transfer to 24/7 tape.
- **Selectivity can be a no-signal trap.** dual_bear_short's four-condition
  gate fires ~0–1× per coin per 7 months — the port is unevaluable, not
  falsified. funding_squeeze_reversal's author thresholds (+0.030%/8h) are
  unreachable on HL's tame funding — BTC sat flat all 7 months; the edge, if
  any, only lives on wild-funding coins like HYPE.

## Sleeve bar update (all three batches)

pivot_breakout joins williams_breakout, bollinger_squeeze, and dual_thrust as
positive-or-flat on all three coins — the only four of 47 that clear it.
HYPE-momentum (trix, kst, cci_woodies, funding_squeeze_reversal) is the
strongest single-regime pattern in the library and the leading candidate for
a dedicated sleeve study. Everything else stays research material. Nothing is
for live capital.

---

# Batch-4 strategy summary (2026-10-13)

12 strategies, 75 build commits + 2 merge commits + infra/docs commits,
105 unit tests green. Backtests: Hyperliquid 1h candles BTC/ETH/HYPE,
2026-03-14 → 2026-10-10/13, $10k equity, 1% risk/trade, 3x leverage cap,
0.045% taker + 0.01% slippage per side, no funding accrual.
Honest verdicts — losers named.

## Batch A (classics: DeMark / Raschke / Wilder)

| slug | source | result |
|---|---|---|
| td_sequential | Tom DeMark Sequential (setup 9 + countdown 13, perfection filter, TDST) | **Earner**: ETH +$4,076 (Sharpe 2.80), BTC +$1,590; HYPE loser. Shipped: 1.5xATR stop + 96-bar hold (sweep-stable on all 3 coins) |
| holy_grail | Raschke "Holy Grail" (ADX>30-rising trend + first 20-EMA touch) | Non-earner: 11 trades in 7 months; BTC/ETH 0% WR. Gate not diluted |
| wilder_dm | Wilder DMS (DI cross + ADX>25-rising, SAR/range exits; SAR loop local) | Research-grade: 8 trades total, conjunction almost never fires on 1h |
| mass_index | Dorsey Mass Index (bulge 27/26.5; SMA(20) direction = OUR extension) | Mixed: ETH +$1,882 (Sharpe 2.06), HYPE +$157, **BTC -$927 — do not run on BTC** |

## Batch B (classics: Vortex / Camarilla / Blau / Raschke)

| slug | source | result |
|---|---|---|
| vortex | Botes & Siepman Vortex Indicator (VI+/VI- cross, ADX>20 gate shipped) | Loser on BTC/ETH at every setting; HYPE +$544 only |
| camarilla_pivots | Nick Stott Camarilla (R3/S3 fade, UTC session; breakout variant tested) | Fade loses on all 3 (59% WR, negative expectancy). Breakout/rolling variant positive but thin — not shipped |
| tsi | Blau True Strength Index (double-smoothed, signal cross, zero-gate) | **HYPE +$4,304 (Sharpe 2.73)** — batch-4 best single result; BTC/ETH losers. Coin-scoped, not general |
| raschke_anti | Raschke "Anti" (3/10/16, %D-slope trend, %K-hook re-alignment) | **Decisive loser everywhere** (BTC -$5,498, Sharpe -5.10). No param rescue |

## Batch C (Elder + fresh 2026 finds)

| slug | source | result |
|---|---|---|
| force_index | Elder Force Index (FI13 trend, FI2 pullback trigger) | Loser everywhere (2,533 trades, fee drag ~$3.4k, PF 0.53–0.89) |
| triple_screen | Elder Triple Screen (4h MACD-hist tide + FI2 wave; composes force_index) | Loser everywhere (PF 0.54–0.66); three-screen conjunction does NOT produce sparse signals (~1,030 trades) |
| rsi_extreme_edge | @Vision33X / visioneth rsi-extreme-edge (RSI(14) 1H: >90 cross-back short, <10 cross-back long; ATR 1.5x stop, 1.5R target) | **Unvalidatable on 1h**: 4 trades in 7 months. Author's coin-personality findings can't be confirmed/denied at this timeframe |
| jhadchiti_trend | jhadchiti crypto-trading-system (55-bar breakout + BTC SMA(200) regime + ±20bp/8h funding filter + coin-vs-BTC momentum) | **Mixed**: ETH +$556 (23.4% WR, 3.75x win/loss skew — author's profile; positive in 7/9 param combos); HYPE -$1,268; BTC 0 trades by construction (benchmark degenerate in momentum filter) |

## Batch 5 (2026-10-14) — named-author classic-indicator sweep

10 strategies from documented, named-author mechanisms (Coppock, Blau,
Klinger, Chande x2, Chaikin, Elder, Mark Johnson, ChartSchool DPO, BTC
RSI+Bollinger reference). 1h bars, 2026-03-20 → 2026-10-14.

| slug | source | result |
|---|---|---|
| coppock_curve | E.S. Coppock 1962 (WMA10 of ROC14+ROC11, zero-cross) | **HYPE +$5,015 (+50.2%, Sharpe 2.61)** — batch-5 best; BTC/ETH losers. Coin-scoped, not general |
| smi_ergodic | Blau SMI Ergodic (double-EMA momentum, 5-bar signal, zero-gate) | Loser everywhere (−$7,736 combined, −$8.45/trade). Lag is structural |
| klinger_oscillator | Klinger Volume Oscillator (VF, 34/55 EMAs, 13 signal) | Loser everywhere (−$9,971, 1,742 trades). 1h volume force is chop noise |
| qstick | Chande Qstick (SMA8 of bodies, zero-cross) | **Worst in batch**: −$17,746, 2,571 trades, 26.6% WR. Noise trigger |
| rsi_bollinger | Bollinger Bands (20, 2σ) on RSI(14), midline exits | 47.4% WR and −$13,075 anyway — negative-skew machine. Killed |
| cmf_trend | Chaikin Money Flow (21) zero-cross + 200-SMA regime | Loser (−$6,658); HYPE +3.2% is noise (Sharpe 0.36) |
| chande_cmo | Chande Momentum Oscillator (±50 crosses, zero-line exits) | Loser everywhere incl. HYPE (−22.7%). Timing inverted for 1h |
| elder_ray | Elder Bull/Bear Power vs EMA(13), exhaustion entries | Loser (−$5,347); HYPE +5.4% noise. Single-bar turn detection too fast |
| dpo_cycle | Detrended Price Oscillator, causal displacement, zero-cross | Loser (−$5,835). Causal DPO is a lagged momentum osc, not a cycle timer |
| pgo | Mark Johnson Pretty Good Oscillator (±1.0 thrust entries) | Least-bad loser (−$4,785); HYPE +6.8% (Sharpe 0.54). Exit logic suspect |

## Empirical direction

Exhaustion counters (TD Sequential) and double-smoothed momentum (TSI on
HYPE) are the only positive classic systems this batch; pullback-continuation
systems (Holy Grail, Raschke Anti, Force Index) fail decisively on 1h crypto.
HYPE remains the friendliest coin for momentum systems; BTC 1h chop kills
unfiltered oscillators. Per-coin, per-strategy detail lives in each
strategy's BACKTEST.md / CALIBRATION.md.

Batch-5 addendum: slow regime systems (Coppock on HYPE, +50.2%) are the
only thing that worked; fast oscillator triggers (Qstick, Klinger, SMI,
CMO) all died on whipsaw, and the RSI+Bollinger mean-reversion showed
that a high win rate (47%) with negative skew still loses −$13k.
Causal DPO confirmed as a descriptive-not-predictive indicator.

## Batch 6 (2026-10-15) — volume-price & adaptive-average systems

10 strategies from documented, named-author mechanisms (Granville,
Arms, Dysart/Fosback, Chaikin, McGinley, Tillson, Ehlers de-lagged
ZLEMA, Glaz, Wyckoff, renko). 1h bars, 2026-03-20 → 2026-10-15
(BTC 5,152 bars; ETH 5,152; HYPE 5,150). Costs: 0.045% taker + 0.01%
slippage/side. Sizing: 1% equity risk/trade, 3x leverage cap, $10k.

| slug | source | result |
|---|---|---|
| pvt_trend | Granville Price-Volume Trend (PVT/MA20 cross) | Loser on majors (−32%/−44%), HYPE +17.7% (Sharpe 1.02). Regime-dependent |
| ease_of_movement | Arms EMV(14) zero-cross | Loser everywhere (−49.5%/−57.6%/−13.2%, 1,760 trades). Killed |
| nvi_pvi | Dysart/Fosback NVI/EMA255 + PVI filter | Loser (−$2,715, expectancy −$10.52/trade). 255-bar "regime" ≠ 255-day regime |
| chaikin_osc | Chaikin Oscillator (3,10) zero-cross | Loser everywhere (−$16,056, 1,798 trades); (2,6) variant −$22,667. Killed |
| mcginley_dynamic | McGinley MD(10)/MD(30) cross | **Batch best**: combined +$2,640, BTC +27.4% (Sharpe 1.47), HYPE +16.7% (1.13). ETH −11.7% weak leg |
| t3_trend | Tillson T3(5)/T3(15) cross, a=0.7 | Mixed: HYPE +30.3% (Sharpe 1.54), majors losers, combined −$1,301 |
| zlema_cross | De-lagged ZLEMA(10)/ZLEMA(30) cross | Loser on majors (−62.8%/−45.7%); "zero lag" = faster whipsaw. Slow (20,60) variant flips positive |
| qqe | Glaz QQE Fast-TL/Slow-TL cross (4.236) | **HYPE star**: +61.8% (Sharpe 2.48, PF 1.29); majors −40%/−37%. Coin-scoped |
| wyckoff_spring | Wyckoff spring/upthrust, 50-bar range | Mixed: ETH +25.8% (1.14) on 20% win rate = lottery; BTC/HYPE losers |
| renko_trend | 0.5xATR renko brick reversals | **Worst in batch**: −$19,662, 2,571 trades, Sharpe −7.44 BTC. Killed |

## Empirical direction

Slower beats faster in every calibration sweep this batch (PVT MA40,
EMV28, NVI EMA500, CHO 6/21, MD 20/60, T3 8/21, ZLEMA 20/60, brick
1.0xATR all beat their fast counterparts) — 1h churn is the structural
killer, and de-lagging/fast smoothing just manufactures whipsaw. The two
systems worth remembering are both slow adaptive MAs: McGinley (the only
positive-combined system in the batch) and QQE-on-HYPE (+61.8%, the
batch's best single print, same HYPE-momentum story as Coppock). Renko
confirmed as a fee-donation machine on 1h perps. Per-coin, per-strategy
detail lives in each strategy's BACKTEST.md / CALIBRATION.md.

Batch-6 addendum: the "volume" half of the theme mostly failed —
EMV, Chaikin, NVI/PVI, PVT all lose on majors — because 1h volume flow
is bar-noise, not the multi-day accumulation these authors designed
for. The adaptive-average half (McGinley, T3, ZLEMA-slow, QQE) is where
the batch's only wins live.

## Batch 7 (2026-10-16) — published systems + classic patterns

12 strategies from documented, named-author mechanisms (Shannon, Ehlers,
L. Williams x2, Wilder-lineage divergence, classic price action, Raschke,
Bonde, Minervini, Dorsey/Wheeler, Gann). 1h bars, 2026-03-14 → 2026-10-15
(BTC/ETH 5,157 bars; HYPE 5,155). Costs: 0.045% taker + 0.01% slippage/side.
Sizing: 1% equity risk/trade, 3x leverage cap, $10k. 111 unit tests green.

| slug | source | result |
|---|---|---|
| anchored_vwap | Shannon AVWAP reclaim (fractal anchors) | HYPE +19.6% (Sharpe 1.69); BTC −22.9%, ETH −14.2%. Coin-scoped |
| rvi_ehlers | Ehlers RVI / weighted signal-line cross | BTC +16.1% (0.89); ETH −4.1%, HYPE −19.5%. Unfiltered = whipsaw |
| ultimate_osc | Williams UO(7,14,28) divergence (1985 rules) | Loser everywhere (−19.1%/−9.2%/−7.6%). Divergence marks pauses, not reversals |
| rsi_divergence | RSI(14) regular divergence + confirmation | −3.8%/−4.3%/−5.9%, 22 trades. Too sparse; pivot lag eats entries |
| inside_bar | Inside-bar mother-bar breakout, EMA50 bias | HYPE +10.1% (0.83); BTC −15.1%, ETH −0.9%. Chop victim on majors |
| raschke_tail | Raschke "Tail" at 20-bar extremes | Loser everywhere (−18.1%/−5.9%/−5.9%) |
| episodic_thrust | Bonde Episodic Pivot (crypto volume/range proxy) | 8 trades in 7 months (−2.3%/+0.6%/+2.1%). Inconclusive — no edge shown |
| williams_pct_r | Williams %R 5-bar extreme trigger (1979) | **Worst in batch**: −40.9%/−43.1%/−48.3%, 890 trades. Trigger wrong for 1h |
| minervini_trend | Minervini Trend Template (long-only) | 7 trades, UNTESTABLE — 4,900-bar warmup leaves ~258 tradeable bars |
| point_figure | P&F 3-box reversal, 0.5xATR boxes | **Batch winner**: +10.8%/+8.7%/+13.1% all green. Thin PFs (1.05–1.12); walk-forward wanted |
| gann_swing | Gann 1-bar/3-bar swing system | **Rejected**: −74.3%/−59.8%/−23.3%, 1,733 trades. 1-bar churn blowup |
| key_reversal | Key reversal bar, 20-bar extreme | Mixed+: ETH +12.6% (1.79), HYPE +9.3% (1.32), BTC −3.1% |

## Empirical direction

Point & Figure is the batch's only all-coin winner — and it wins the way
this library keeps winning: by being SLOW. Box-filtered trend capture beat
every oscillator in the batch. But profit factors are 1.05–1.12 — a working
edge, not a proven one; it needs walk-forward before any promotion talk.
The HYPE-scoped story repeats: anchored_vwap (+19.6%) and inside_bar
(+10.1%) print only on HYPE and bleed on BTC/ETH — same 2026-HYPE-parabola
regime as batch 6's QQE, not general alpha. Divergence is dead on 1h:
ultimate_osc, rsi_divergence, williams_pct_r all lose — on hourly crypto,
momentum divergence marks a pause, not a reversal, and Williams' published
%R trigger (−100, wait 5 bars, hook back) is the single worst system in the
batch. Two honest non-results: minervini_trend cannot be evaluated (the
200-day template needs a 4,900-bar warmup on 1h; 7 trades), and
episodic_thrust's 8 trades say nothing — Bonde's catalyst mechanism does not
port to hourly bars without real catalysts. Both are port failures, not
strategy failures. Gann's 1-bar swing is the blowup (−74% BTC): single-bar
direction changes are pure chop on 1h; the 3-bar trend half was fine, the
1-bar timing half killed it.

## Batch 8 (2026-10-17) — 12 systems: named-author classics + SMC mechanics

12 strategies, each: indicators + signals + risk config + unit tests (63 green)
+ backtest on real Hyperliquid 1h candles (2026-03-14 → 2026-10-17, ~5,000
bars/coin). Costs: 0.045% taker + 0.01% slippage/side. Sizing: 1% equity
risk/trade, 3x leverage cap, $10k. Rough batch: 7 losers, 4 mixed, 1 flat.

Net return % by coin (Sharpe in parens):

| Strategy | BTC | ETH | HYPE | Verdict |
|---|---|---|---|---|
| momentum_pinball (Raschke LBR/RSI) | -67.7 (-5.16) | -69.5 (-5.62) | -55.0 (-3.89) | loser (port failure: 706 trades, costs eat 2x equity) |
| tdi (Dean Malone TDI) | -83.6 (-12.95) | -82.1 (-12.19) | -75.1 (-11.54) | loser (1,282 trades of green/red whipsaw) |
| half_trend (everget HalfTrend) | -10.9 (-1.57) | -7.5 (-1.20) | +1.0 (+0.21) | flat (33-40 trades; slow filter, no edge) |
| vidya (Chande VIDYA) | -12.5 (-1.35) | -6.3 (-0.68) | -2.9 (-0.35) | loser (adaptivity ≠ edge) |
| frama (Ehlers FRAMA) | -17.8 (-2.12) | -7.3 (-0.63) | -7.1 (-0.99) | loser (alpha correct, signal loses) |
| liquidity_sweep (ICT stop-hunt fade) | -24.3 (-2.80) | -14.9 (-1.69) | -17.2 (-2.04) | loser (54-56% WR, negative skew: short the breakout tail) |
| market_structure (BOS/CHoCH) | -30.8 (-1.93) | -31.3 (-1.93) | **+32.0 (+1.74)** | mixed (HYPE edge stable at (3,3) pivots: +32.9) |
| candle_patterns (engulfing + pin) | -87.6 (-9.21) | -87.1 (-9.69) | -53.1 (-3.54) | loser (port failure: 1h patterns are noise) |
| linreg_channel (Raff channel fade) | -52.5 (-4.29) | -47.0 (-3.90) | -41.2 (-3.43) | loser (tags fade into riding trends) |
| choppiness (Dreiss CHOP + Donchian) | +6.2 (+0.70) | -27.1 (-3.35) | +6.9 (+0.81) | mixed (thin; regime gate works, ETH bleeds) |
| vwma_cross (VWMA 20/50 + volume) | -5.9 (-0.65) | -2.5 (-0.20) | +20.0 (+1.87) | mixed/unstable ((10,30) moves the edge to ETH: fluke) |
| ribbon_trend (EMA 8/13/21/34/55) | -14.3 (-1.41) | -18.0 (-2.09) | **+17.3 (+1.36)** | mixed (HYPE edge survives MIN_FAN=0.008: +26.2) |

## Empirical direction

The batch's lesson is costs and timeframe, not indicators. Momentum Pinball
and candle_patterns are port failures of the same kind: systems designed for
daily bars / first-hour entries that fire hundreds of times on 1h crypto —
at 0.11% round-trip on ~3x notional, 700+ trades cost more than the account.
TDI is the extreme: 1,282 green/red crosses, 24-29% win rate. The adaptive
averages (VIDYA, FRAMA) verify perfectly as indicators and still lose —
adaptivity solves lag, not direction. Liquidity-sweep is the interesting
loser: 54-56% win rate, negative expectancy — fading hunts wins the small
battles and pays the breakout tail. The HYPE regime story repeats for the
fourth batch: market_structure (+32.0%, stable across pivot sizes) and
ribbon_trend (+17.3%, better at stricter fan) print on HYPE and bleed on
choppy BTC/ETH. vwma_cross is the cautionary tale: the (10,30) sweep moves
the "edge" to ETH — when the winner changes coins with the parameter, it was
never an edge. choppiness is the only system that wins by sitting out:
+6.2/+6.9 on 70-odd trades, and the honest counterweight is ETH −27.1%.

## Batch 9 (2026-10-18) — named-author classics sweep (Elder, DeMark, Wilder, Williams, Carver, Sperandeo, Hurst, Taylor, Unger, Ehlers, Raschke, ICT)

12 strategies from documented, named-author mechanisms. 1h bars,
2026-03-14 → 2026-10-18 (BTC/ETH/HYPE ~5,224 bars each). Costs: 0.045%
taker + 0.01% slippage/side. Sizing: 1% equity risk/trade, 3x leverage
cap, $10k.

| slug | source | result |
|---|---|---|
| td_combo | Tom DeMark TD Combo (9-setup + 13-countdown) | Thin scratch: +$432 combined on 15 trades. Ungradable sample — setups barely fire on 1h |
| ehlers_cyber_cycle | John Ehlers Cyber Cycle (alpha=0.07, trigger cross) | **Worst churn in library**: −$28,060 combined, 6,833 trades. Killed |
| raschke_3_10 | Linda Raschke 3/10 oscillator (signal-line cross) | Loser everywhere (−$8,872, 953 trades) |
| elder_impulse | Alexander Elder Impulse System (EMA13 + MACD hist) | Loser (−$27,044, 3,532 trades); exit-on-flip churns ~1 trade/4.4 bars. Killed |
| wilder_swing_index | Welles Wilder Swing Index / ASI (20-bar breakout) | Loser (−$7,333 combined) |
| williams_alligator | Bill Williams Alligator + fractal breakout | Loser (−$6,273 combined) |
| carver_ewmac | Rob Carver EWMAC forecast (+/−10 bands) | **Batch best**: combined +$807, BTC +8.2% (0.68), ETH +8.7% (0.68), HYPE −8.9%. Mixed/regime-dependent |
| sperandeo_123 | Victor Sperandeo 1-2-3 trend change | Loser (−$773 combined; BTC −9.5% decisive) |
| ict_silver_bullet | ICT Silver Bullet (FVG + MSS in NY killzones) | Loser (−$379) on 13 trades in 7 months — conjunction never fires. Ungradable |
| hurst_fld | J.M. Hurst FLD(20/40/80) cascade | Loser (−$6,032 combined); cascade filter only brakes churn |
| taylor_3day_cycle | George Douglass Taylor 3-day Book Method | Loser (−$5,973 combined; BTC −40.7%) |
| unger_opening_breakout | Andrea Unger 3h opening-range breakout | Loser (−$11,759); no session structure in 24/7 crypto. Port failure |

## Empirical direction

The big-name systems port worst. Elder, Ehlers, and Unger are churn
machines on 1h crypto — ehlers_cyber_cycle's 6,833 trades at 0.11%
round-trip is a fee-donation system with an indicator attached, and
elder_impulse's exit-on-any-flip is the same failure in a different
font. The discretionary classics (Sperandeo 1-2-3, ICT Silver Bullet,
Taylor cycle) barely fire at this granularity: ict_silver_bullet took
13 trades in 7 months because four independent conditions never align
on hourly bars — faithful ports of tape-reading systems need
lower-timeframe data. Carver's EWMAC is the batch's only live pulse:
+8.2%/+8.7% on BTC/ETH (Sharpe 0.68 each) with the same HYPE failure as
every other trend system — and the calibration sweep is the lesson
(keep the shipped 3-rule blend; the better single-rule variant is
in-sample selection). The HYPE regime story repeats for a fifth batch:
trend systems print on the parabolic alt and bleed on choppy majors.
td_combo is the honest curiosity: +$432 on 15 trades says nothing, but
the mechanism fired almost never — DeMark's setup is a daily-chart
system, and on 1h it is a museum piece. Per-coin, per-strategy detail
lives in each strategy's BACKTEST.md / CALIBRATION.md.

## Batch 10 (2026-10-19) — indicator/author classics not yet in the library (Williams, Chande, Twiggs, Mulloy, Ehlers, Murrey, Kagi, 3-line-break, fractals, harmonics, Fib)

12 strategies from documented, named mechanisms, all new vs the 114-dir
main tree (duplicate candidates kst/tsi/vortex/rvi/trix/ultimate_osc/
force_index/vidya/stoch_rsi/rsi_divergence/klinger/mass_index/camarilla/
half_trend/linreg_channel were rejected against the remote tree). 1h bars,
2026-03-14 → 2026-10-19 13:00 UTC (BTC/ETH 5,247 bars, HYPE 5,245). Costs:
0.045% taker + 0.01% slippage/side. Sizing: 1% equity risk/trade, 3x
leverage cap, $10k. 139 new unit tests green.

| slug | source | result |
|---|---|---|
| williams_ad | Larry Williams A/D (WAD/SMA20 cross, price SMA50 gate) | Loser: −$10,361 combined, 1,133 trades, PF 0.60–0.75. Confirmation arrives after the move |
| cvd_divergence | CVD (close-location approx) regular divergence | Loser: −$5,076 combined, 763 trades. Re-enters longs on every bar of a decline |
| chande_forecast_osc | Chande Forecast Oscillator (FO/3-bar signal cross) | **Worst churn in library**: −$18,561 combined, 2,832 trades (~1/5 bars), $15,659 fees |
| twiggs_money_flow | Twiggs Money Flow (21-period, zero-line cross) | Loser: −$8,478 combined, 1,401 trades; HYPE +$192 only green print |
| tema_trend | Mulloy TEMA20/50 cross, SMA200 filter | Flat: +$131 combined on 341 trades. HYPE +$2,131 (Sharpe 2.14, PF 1.63), BTC −$1,750 |
| harmonic_gartley | Gartley XABCD (±6% ratio stack) | Inconclusive: 2 trades in 7 months, −$216. Detector verified on synthetic patterns |
| laguerre_rsi | Ehlers Laguerre RSI (γ=0.5, 0.2/0.8 reversals) | Loser: −$13,464 combined, 2,069 trades. Per-bar (not cumulative) LRSI per source |
| fibonacci_pullback | Fib 50–61.8% pocket reclaim, swing-high target | **Batch best**: +$2,723 combined, 274 trades. ETH +$1,375 (0.79), HYPE +$1,830 (1.13), BTC −$482 |
| fractal_breakout | Bill Williams 5-bar fractals, SMA200 filter | Loser: −$7,952 combined, 945 trades |
| murray_math | Murrey Math 64-bar octave, extreme-zone reversals | Loser: −$4,329 combined, 532 trades, all three coins |
| kagi_trend | Kagi 4×ATR reversal, yin/yang transitions | Mixed: +$2,057 combined, 69 trades. BTC +$3,371 (Sharpe 2.70, PF 2.73), ETH/HYPE negative |
| three_line_break | 3-line-break turnaround entries | No evaluable edge: 10 trades, +$9 combined. Under-trades at 1h |

## Empirical direction

The honest-loser pattern holds for a sixth batch: 8 of 12 lose outright,
and the two "winners" are coin-regime artifacts — fibonacci_pullback wins
only on ETH/HYPE while BTC bleeds, kagi_trend's +$2,057 is one BTC run
(+33.5%, Sharpe 2.70) against two losing coins. chande_forecast_osc
(-$18,561, 2,832 trades) replaces ehlers_cyber_cycle as the library's
worst churn machine: a 3-bar signal line on a regression oscillator
crosses roughly once every five bars on 1h crypto. The two
never-fire systems (harmonic_gartley: 2 trades; three_line_break: 10)
are the daily-chart problem in miniature — classical ratio/pattern
completeness rarely survives hourly granularity. CVD divergence and
fractal breakouts both lose the same way: re-entering into continuation
moves. The HYPE regime story repeats: tema_trend prints +21.3% on HYPE
and −17.5% on BTC. Per-coin, per-strategy detail lives in each
strategy's BACKTEST.md / CALIBRATION.md.

## Batch 11 (2026-10-20) — volatility/filter classics + statistical systems + classic patterns (Williams, Waddah Attar, Legoux, Ehlers, Kalman, VPIN, OU, volume profile, Chesler, Ross, O'Neil)

12 strategies from documented, named mechanisms, all new vs the 126-dir
main tree (checked against the remote tree before building). 1h bars,
2026-03-14 00:00 UTC → 2026-10-20 13:00 UTC (BTC/ETH ~5,271 bars, HYPE
~5,269; cache extended a few bars during the build). Costs: 0.045%
taker + 0.01% slippage/side, funding not modeled. Sizing: 1% equity
risk/trade, 3x leverage cap, $10k. 159 new unit tests green.

| slug | source | result |
|---|---|---|
| vix_fix | Larry Williams VIX Fix (WVF(22), BB(20,2.0), 24-bar max hold) | Loser: −$6,178 combined, 802 trades, PF 0.81. Midline exit books bounces, the 2xATR stop takes the breakdowns |
| waddah_attar | Waddah Attar Explosion (sens 150, hist above explosion line + dead zone) | Loser: −$5,813 combined, 719 trades, PF 0.67. Entries chase momentum acceleration, buy burst tops |
| ssl_channel | SSL SMA(10) high/low channel flips | Loser: −$10,083 combined, 1,284 trades, PF 0.80. Fees $7,856. n=20 on HYPE +$2,636 flagged in calibration but not adopted |
| alma | ALMA 9/21 cross + 20-bar high/low confirmation | **Batch best**: +$2,186 combined, 233 trades. Positive on all 3 coins; ETH near-noise (PF 1.06, $3/trade) |
| mama_fama | Ehlers MAMA/FAMA Hilbert-adaptive cross | Loser: −$11,909 combined, 1,660 trades, PF 0.69. MAMA hugs price, crosses ~1/9 bars |
| kalman_trend | Kalman price+velocity filter, cross + slope | **Second-worst in the library**: −$19,946 combined, 3,102 trades, PF 0.59–0.66. Near-zero-lag filter = price with extra steps |
| vpin | VPIN toxicity exhaustion (90th pct + 20-bar extreme) | Loser: −$3,545 combined, 178 trades, PF 0.65. Experimental read: toxicity predicts volatility, not direction |
| ou_zscore | OU half-life z-score mean reversion | Loser: −$8,112 combined, 451 trades, PF 0.67. BTC Sharpe −3.3 |
| volume_profile | Value-area fade (VAL/VAH reclaim, 70% VA) | Loser: −$2,969 combined, 254 trades, PF 0.81. Roughly cost-dragged to zero before fees |
| hikkake | Chesler Hikkake false-breakout (2004) | Loser: −$4,367 combined, 364 trades, PF 0.72–0.94. 35–38% WR can't clear the 2R breakeven |
| ross_hook | Joe Ross 1-2-3 + hook continuation | Loser: −$3,921 combined, 327 trades, PF 0.63–0.90. Mechanical pivots fire on too many low-quality setups |
| cup_handle | O'Neil cup & handle breakout | No evaluable edge: 0 trades. 1h crypto cup depth (median ~20xATR) is mutually exclusive with the spec's 1–4xATR band |

## Empirical direction

The honest-loser streak holds for a seventh batch: 10 of 12 lose, one
never fires, and the one winner (alma, +$2,186) is the thinnest book of
the day at 233 trades with ETH contributing a near-noise PF 1.06. The
batch's real story is the zero-lag trap: kalman_trend (−$19,946, 3,102
trades) and mama_fama (−$11,909, 1,660) both track price so tightly that
the filter cross is just a lagged price cross — chop turns them into
fee-donation systems with indicator branding, and both are robust losers
by trade count, not noise. The pattern ports repeat the batch-9 lesson:
hikkake and ross_hook lose on hourly granularity where discretionary
filters (Chesler's 3-bar confirmation discipline, Ross's own "wait for
the hook") can't be coded without overfitting, and cup_handle is the
daily-chart problem in its purest form — the detector is verified on
synthetic patterns but the real 1h data admits zero candidates. The two
statistical systems earned their keep in the limitations sections:
ou_zscore's build exposed that deviations from a trailing SMA are
mechanically mean-reverting, so the half-life gate admits random walks
instead of filtering them; vpin's fade is systematically early because
the academic metric flags toxicity ahead of volatility, not direction.
ssl_channel's calibration bright spot (n=20, HYPE +$2,636, PF 1.18) is
flagged for out-of-sample follow-up, not adopted. Per-coin, per-strategy
detail lives in each strategy's BACKTEST.md / CALIBRATION.md.

## Batch 12 (2026-10-21)

12 new strategies shipped, each: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h (BTC/ETH/HYPE, 2026-03-14 → 2026-10-21,
~5,295 bars/coin). Costs: 0.045% taker + 0.01% slippage/side. Sizing: 1%
equity risk/trade on the ATR stop, 3x leverage cap, $10k. 142 new unit
tests green.

| slug | source | result |
|---|---|---|
| vortex | Vortex Indicator (Botes & Siepman), VI(14) cross | Loser: −$8,576 combined, 1,676 trades, PF 0.66–0.96. Raw VI cross whipsaws on 1h (~2.5 trades/day); BTC Sharpe −3.85, MaxDD −55.5% |
| trix | TRIX (Hutson), 14/9, turn-from-extreme filter | +$5,290 combined, 545 trades — **HYPE-carried**: HYPE +$5,573 (Sharpe +2.94, PF 1.50); BTC −$724, ETH +$441 (fees 4x net) |
| coppock_curve | Coppock Curve (1962), WMA(10) of ROC14+ROC11 | Loser: −$535 combined, 779 trades. Monthly indicator shoehorned onto 1h; HYPE +$3,089 is the only green leg |
| kst | Know Sure Thing (Pring), 10/15/20/30 + signal 9 | +$1,449 combined, 606 trades — **HYPE-only**: HYPE +$5,582 (Sharpe +2.89); BTC −$2,287, ETH −$1,846 |
| obv_divergence | Granville OBV + pivot-confirmed divergence | Loser: −$551 combined, 49 trades. k=10 confirmed divergences too rare on 1h to be tradeable |
| elder_force_index | Force Index (Elder), FI2 timer + FI13 trend gauge | Loser: −$8,224 combined, 1,051 trades, PF 0.67–0.89. FI2 zero-cross pullback churns into chop; BTC MaxDD −44.7% |
| klinger_osc | Klinger Volume Oscillator (34/55/13) | **Batch worst**: −$13,767 combined, 2,122 trades, PF 0.63–0.86. Cumulative-range `cm` saturates; every swept setting loses on every coin |
| pretty_good_osc | Pretty Good Oscillator (Mark Johnson), ±3 breakout | Inconclusive: +$282 combined, 201 trades. BTC/ETH dead; the only green is a thin 48-trade HYPE leg (+$1,535) |
| stoch_rsi | Stochastic RSI (14,14,3,3) | Loser: −$4,505 combined, 891 trades. BTC −$4,524 (Sharpe −3.44); the 20/80 exhaustion trigger whipsaws on 1h |
| woodies_cci | Woodies CCI zero-line reject (14/6) | Loser: −$1,385 combined, 233 trades, WR 23.6%. Gross of fees +$481; $1,867 of fees makes it a steady loser |
| elder_triple_screen | Elder Triple Screen (6h MACD + FI2 pullback) | Loser: −$6,702 combined, 548 trades. 6h trend screen arrives too late on 1h; verified 89.7% WR on synthetic uptrend, so the signal is anti-predictive here, not buggy |
| lbr_holy_grail | Holy Grail (Raschke), ADX>30 + 20EMA pullback | No evidence: −$137 combined, 15 trades in 7 months. ADX(14)>30+rising is rare on 1h; the daily setup doesn't transfer |

## Empirical direction

The honest-loser streak holds for an eighth batch: 8 of 12 print red
combined, the 2 green ones (trix, kst) are HYPE-only regime luck with
BTC/ETH firmly red, pretty_good_osc is a noise-level +$282, and
lbr_holy_grail barely trades. The batch's through-line is trigger
churn: volume-acceleration pullbacks (elder_force_index, klinger_osc,
stoch_rsi) fire 2,000–1,000 trades and donate to fees; the raw VI
cross (vortex) repeats the batch-11 zero-lag lesson at 1,676 trades.
Indicators designed for slower clocks fail at 1h the same way:
coppock's monthly construction, the triple screen's 6h MACD tide,
woodies' 6-bar persistence, and Raschke's daily ADX gate all arrive
late or never fire. The pullback-to-structure family (holy grail,
obv_divergence) suffers the opposite disease — patterns too rare to
trade. Nothing here is anywhere near a live gate. Per-coin detail
lives in each strategy's BACKTEST.md / CALIBRATION.md.

## Batch 13 (2026-10-22)

12 new strategies shipped, each: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h (BTC/ETH/HYPE, 2026-03-14 -> 2026-10-21,
~5,300 bars/coin). Costs: 0.045% taker + 0.01% slippage/side. Sizing: 1%
equity risk/trade on the ATR stop, 3x leverage cap, $10k. 212 new unit
tests green.

| slug | source | result |
|---|---|---|
| detrended_price_oscillator | DPO(20) zero-line cross + SMA50 trend filter | Loser: -$4,738 combined, 757 trades, WR 24.2%. The 11-bar displacement makes entries structurally late: buys cycle tops, sells cycle bottoms |
| ulcer_index | Ulcer Index(14) long-only regime gate + Donchian-20 breakout | Inconclusive: +$1,598 combined, 335 trades - but fee-bound noise (ETH/HYPE nets ~= their fees) and Martin's 5/10 UI thresholds are out of scale for 1h bars (UI lives in 0-4); effectively a Donchian long-only wearing an Ulcer Index costume |
| chaikin_volatility | Chaikin Volatility(10/10) threshold cross + SMA50 filter | Loser: -$9,944 combined, 973 trades. Trades *into* volatility expansion - the wrong side of Chaikin's own observation: spikes mark climactic participation |
| dema_trend | DEMA(21/55) cross (Mulloy) | Loser: -$632 combined, 514 trades, PF 0.85-1.06. Mulloy's lag reduction reacts to moves that don't persist; all swept settings lose |
| ehlers_supersmoother | SuperSmoother(20) slope-gated price cross | Loser: -$7,047 combined, 914 trades, WR 26.3%. Slope gate halves the loss vs raw crosses, but entries still arrive when legs are spent |
| ehlers_decycler | Decycler(20) price cross | Loser: -$15,448 combined, 1,900 trades, WR 26.2%. Zero-lag is the flaw: price crosses the lag-free trend line constantly; every swept cutoff loses |
| ehlers_reflex | Reflex(20) zero-cross | Inconclusive: -$982 combined, 607 trades, PF 0.96. BTC -$2,290, ETH/HYPE near-noise; the naked zero-cross needs a chop filter |
| oops_pattern | Larry Williams Oops, 24-bar session | +$3,176 combined, 526 trades - **HYPE-only**: HYPE +$6,652 (Sharpe +2.80, PF 1.48); BTC -$3,501, ETH +$25. Fading breakdowns only works where they snap back |
| turtle_classic | Original Turtle S1(20/10)+S2(55/20) with skip rule | Breakeven noise: +$332 combined, 254 trades, PF 1.02. The skip rule self-extinguishes on 1h (>90% of entries are S2 failsafe); BTC an outright loser |
| accelerator_oscillator | Bill Williams AC(5/34/5), 2/3-bar color rule | **Batch worst**: -$25,444 combined, 3,113 trades, PF 0.38-0.65. A whipsaw machine: ~1,000 trades/coin at 30-37% win rate |
| gator_oscillator | Bill Williams Gator states + fan direction | Loser: -$7,538 combined, 1,025 trades. The 8-bar-displaced balance lines fan after the leg ends; eats expansion marks exhaustion, not initiation |
| balance_of_power | Livshin BOP(14) zero-cross | Loser: -$15,141 combined, 2,264 trades, WR 26.0%. The smoothed BOP cross is too slow a trigger for 1h crypto; 800+ whipsaw trades/coin feed the fee man |

## Batch 14 (2026-10-23)

12 strategies built, 9 shipped (elder_ray, smi_ergodic, rsi_divergence were
built and tested but SKIPPED as duplicates - first-shipped versions from
earlier batches kept per the duplicate rule; the branch's overwrites were
reverted). Each shipped strategy: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h (BTC/ETH/HYPE, 2026-03-14 -> 2026-10-22,
~5,330 bars/coin). Costs: 0.045% taker + 0.01% slippage/side. Sizing: 1%
equity risk/trade on the ATR stop, 3x leverage cap, $10k. 176 new unit
tests green. All 9 shipped print red: combined -$69,139 across 5,621 trades.

| slug | source | result |
|---|---|---|
| ultimate_oscillator | Larry Williams UO(7/14/28), 3-step divergence method | Loser: -$798 combined, 41 trades, WR 26.8%. Divergence setups are rare (~1 per coin per fortnight) and the breakout trigger fires after the snapback is priced in; ETH 0-for-7 |
| true_strength_index | William Blau TSI(25/13) + signal(7), zero-territory filter | Loser: -$7,855 combined, 507 trades, Sharpes -1.6 to -3.4. Double smoothing is elegant on daily bars and late on 1h: crosses confirm after the move is spent |
| wave_trend | LazyBear WaveTrend(10/21), cross-in-zone +/-53 | Loser: -$5,656 combined, 430 trades. Loses gross of fees (~-$1,720 ex-fees): the +/-53 lines fire late into exhausted moves on 1h crypto |
| fair_value_gap | ICT/SMC 3-candle imbalance retest, 1.5xATR displacement | Loser: -$5,440 combined, 486 trades. The displacement filter is far too weak on 1h: zones active 53-61% of bars, so "imbalances" are ordinary volatility; 64-75% die on the 2xATR stop |
| pin_bar_reversal | Pring pin bar (2/3 tail) at 5-bar swing extremes | Loser: -$10,378 combined, 579 trades, PF 0.72. Violent 1h wicks read as stop-hunts/continuation, not absorption; 35% win rate can't clear a 2R break-even |
| inside_bar_breakout | Strict inside bar, mother high/low breakout, 5-bar expiry | Loser: -$14,075 combined, 1,471 trades. 17.4% of bars are inside bars: ~1 trade per 10 bars at 36-39% win rates; breakouts of 1h mother levels are noise, not expansion |
| engulfing_pattern | Body-engulf + EMA(20) trend alignment, act on close | Loser: -$13,431 combined, 1,325 trades, PF 0.54-0.91. Negative gross before costs (BTC Sharpe -5.57): the EMA trend filter admits everything the raw pattern fires, and the canon's location half (structure/S&R) is missing |
| breakout_retest | 20-bar range breakout, clean throwback retest, 20-bar window | Loser: -$8,578 combined, 556 trades, PF 0.68-0.87. The 1.0xATR stop takes ~64% of trades; the level-loss signal exit fires only ~7% - retests that hold are the minority |
| vwap_cross | Rolling 24-bar VWAP cross + slope + 1.2x volume | Loser: -$2,928 combined, 226 trades. Slope/volume filters are nearly always satisfied on 1h bars, so it behaves like a bare VWAP cross - a whipsaw machine; shorts bleed hardest |

## Empirical direction

The honest-loser streak holds for a tenth batch: all 9 shipped strategies
print red combined, -$69,139 across 5,621 trades, with inside_bar_breakout
(-$14,075) the worst of the shipped set. Three more (elder_ray, smi_ergodic,
rsi_divergence) were built and tested in this batch but skipped as
duplicates of first-shipped versions - and notably, all three duplicates
were ALSO losers in their original form, which is its own kind of
replication. The through-line now spans indicator families and the
price-action canon alike: classic oscillators (TSI, WaveTrend, UO) lose
because their daily-bar tuning is late on 1h crypto, and the discretionary
price-action patterns (pin bars, engulfings, inside bars, FVGs, throwbacks)
lose because their edge lives in location and selectivity - swing structure,
support/resistance, confirmed exhaustion - which the mechanized 1h versions
replace with frequency. Nothing here is anywhere near a live gate.
Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.

## Batch 15 (2026-10-24)

12 new strategies shipped, each: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h (BTC/ETH/HYPE, 2026-03-14 22:00 UTC ->
2026-10-22 23:00 UTC, BTC/ETH 5,335 bars, HYPE 5,333). Costs: 0.045%
taker + 0.01% slippage/side. Sizing: 1% equity risk/trade on the ATR stop,
3x leverage cap, $10k. 197 new unit tests green. All 12 shipped print
red-or-flat combined: -$111,696 across 12,842 trades.

| slug | source | result |
|---|---|---|
| elder_safezone | Elder SafeZone (Come Into My Trading Room) + EMA22 cross | Loser: -$8,644 combined, 1,202 trades, PF 0.61-0.89. SafeZone barely filters the bare EMA cross |
| slow_stochastic | Lane Slow Stochastic %K(14)/%D(3) in 20/80 zones | Loser: -$12,184 combined, 940 trades, PF 0.44-0.68. Zone crosses whipsaw |
| cci_extreme | Lambert CCI(20) cross back through +/-100 | Loser: -$5,766 combined, 872 trades. ETH nearly flat (-$422, PF 0.96) |
| bollinger_pctb | Bollinger %B reclaim of 0 / loss of 1, exit at 0.5 | Loser: -$8,995 combined, 741 trades. 605 of 741 trades exit on the stop |
| keltner_squeeze | TTM-style squeeze (BB width < KC width) + band breakout | Mixed: +$900 combined, 408 trades. ETH +$2,042 only green leg; signal exit nearly decorative (12 of 408) |
| golden_cross | SMA(50)/SMA(200) cross | Thin loser: -$1,466 combined, 95 trades. 93 of 95 exit on the stop — lagging cross confirms after the move |
| chaikin_adl_trend | Chaikin ADL vs SMA(10) + SMA50 price gate | Loser: -$16,483 combined, 1,512 trades, PF 0.52-0.78. Loses before fees too |
| rsi_ma_cross | RSI(14) vs SMA(14) of RSI | **Batch worst**: -$22,746 combined, 2,744 trades, PF 0.55-0.74. Near-perfect long/short symmetry is structural |
| ehlers_instantaneous | Ehlers Instantaneous Trendline (alpha 0.07) price cross | Loser: -$22,082 combined, 2,448 trades, PF 0.55-0.69. Second-worst in batch |
| ehlers_roofing | Ehlers Roofing Filter (48-bar HP + SuperSmoother 10) zero cross | Loser: -$13,043 combined, 1,559 trades, PF 0.62-0.90. ~71% stop exits |
| order_block_retest | ICT/SMC order-block retest after >=1.5xATR displacement | Mild loser: -$1,146 combined, 288 trades. ETH -$35 is flat; no edge shown |
| abcd_pattern | ABCD harmonic (BC 38.2-88.6%, CD 127.2-161.8%, \|CD\|~= \|AB\|) | Inconclusive: -$41 combined on 33 trades. HYPE +$717 on 11 trades is noise |

## Empirical direction

The honest-loser streak holds for an eleventh batch: 10 of 12 lose
outright, keltner_squeeze is a +$900 mixed print carried by one ETH leg,
and abcd_pattern's 33 trades say nothing. The batch's through-line is
the cross trap in both directions: fast crosses (RSI-vs-its-average,
Instantaneous Trendline, Roofing zero-line, ADL-vs-average) fire
2,000+ times and donate to fees, while slow crosses (golden cross,
ABCD) confirm after the move or almost never fire. SafeZone is the
batch's cautionary filter: a respected exit discipline barely changes
the bare EMA cross it is supposed to protect (-$8,644 vs the same
churn). The SMC half repeats batch 14: order blocks retest into
continuation as often as reversal, and harmonic completeness at 1h
granularity is a museum piece (33 completions in 7 months). Nothing
here is anywhere near a live gate. Per-coin detail lives in each
strategy's BACKTEST.md / CALIBRATION.md.

## Batch 16 (2026-10-25)

12 new strategies shipped, each: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h (BTC/ETH/HYPE, 2026-03-14 22:00 UTC →
2026-10-25 00:00 UTC, BTC/ETH 5,379 bars, HYPE 5,377). Costs: 0.045%
taker + 0.01% slippage/side. Sizing: 1% equity risk/trade on the ATR stop,
3x leverage cap, $10k. 87 new unit tests green. Combined -$60,971 across
10,590 trades — a number dominated by two structural failures (see below).

| slug | source | result |
|---|---|---|
| ema_cross | EMA(9)/EMA(21) crossover (Murphy) | Loser: -$2,054 combined, 729 trades, PF 0.78-1.11. HYPE +$1,147 only green leg |
| sma_cross | SMA(20)/SMA(50) crossover (Murphy) | Loser: -$2,412 combined, 375 trades, PF 0.70-1.06. 94% stop exits — slower is later, not better |
| atr_channel | SMA(20) +/- 1.5xATR(14) breakout | Loser: -$1,839 combined, 639 trades, PF 0.74-1.18. HYPE +$1,943 only green leg |
| envelope_trend | SMA(20) +/- 5% envelope breakout | Green but thin: +$1,524 combined, 48 trades. HYPE +$1,209 (PF 1.93) is the only leg with weight; BTC 3 trades |
| classic_pivots | Floor-trader PP/R1/S1 from prior bar | **Batch worst, structural**: -$27,883 combined, 4,476 trades, PF 0.44-0.54, drawdowns 90-97% on every coin. One-bar levels break every 3-4 bars |
| double_top_bottom | Double top/bottom, 5-bar zigzag, 1.5% tolerance | Loser: -$1,186 combined, 64 trades, PF 0.44-2.29. BTC -$1,207 does all the damage; ETH/HYPE thin |
| head_shoulders | H&S / inverse H&S, 3% shoulder tolerance | Flat: +$458 combined, 60 trades. ETH +$558 (PF 1.97) is the best small pattern leg; BTC +$36 is noise |
| triangle_breakout | Ascending/descending triangles, 1% flat side | Green but thin: +$905 combined, 81 trades. ETH +$713 (PF 2.45) on 20 trades is interesting, not significant |
| wedge_breakout | Rising/falling wedges, two-pivot trendlines | Loser: -$3,174 combined, 495 trades, PF 0.61-1.27. Two-pivot trendlines converge constantly on noisy 1h data |
| flag_pattern | Flag: >=3xATR pole + tight consolidation + breakout | Loser: -$1,500 combined, 68 trades, PF 0.29-2.74. ETH 13.6% win is the batch's worst leg |
| swing_sr_bounce | Swing S/R bounce, 2+ touches within 0.5% | **Second structural failure**: -$25,365 combined, 3,311 trades, PF 0.46-0.59, drawdowns 78-94% on every coin. Two-touch levels break more than they hold |
| macd_divergence | MACD histogram divergence (Appel/Aspray) | **Batch best**: +$1,557 combined, 244 trades. HYPE +$3,383 (42.9% win, PF 1.91, Sharpe 2.70) carries it; BTC -$1,729, ETH flat |

## Empirical direction

The honest-loser streak extends, but batch 16 splits into two distinct
stories. Story one is the two structural failures: classic_pivots and
swing_sr_bounce together lose -$53,248 — 87% of the batch's combined
loss — on 7,787 trades, because both build "levels" out of almost no
information (one bar's range, two touches) and then trade every touch
of them. Levels need memory to mean anything; without it they are just
lines price crosses constantly, and the failure exits turn the account
into a fee pump. Neither is tunable — both need a different level
definition to be a different strategy, and the prior for that working
is low. Story two is the rest: the crossover/channel family keeps
losing the same way (fast crosses churn, slow crosses confirm late),
the chart patterns split between thin greens (envelope, triangle,
head & shoulders — all under 100 trades, none significant) and
ordinary losers (double tops, wedges, flags), and exactly one
strategy earns a follow-up: macd_divergence, whose HYPE leg (+$3,383,
PF 1.91) is the strongest single leg in the batch. The follow-up is a
longer window or more coins for macd_divergence only — everything
else in this batch is either dead or too thin to matter. Nothing here
is anywhere near a live gate. Per-coin detail lives in each strategy's
BACKTEST.md / CALIBRATION.md.

## Batch 17 — 2026-10-26 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, 2026-03-14 → 2026-10-25, $10k, 0.045% fee + 0.01% slip/side, funding off)

| Slug | Mechanism | Result |
|---|---|---|
| roc_momentum | ROC(12) zero-cross | Loser: -$14,293 combined, 2,237 trades, PF 0.59-0.89 |
| volatility_breakout | Williams prior-close +/- 0.5x prior range | Structural loser: -$24,013 combined, 3,499 trades, PF 0.52-0.64 |
| volume_spike_breakout | 20-bar breakout + volume >2x avg | Near-flat loser: -$354 combined, 443 trades; ETH/HYPE green, BTC drags under |
| volatility_contraction_pattern | Minervini VCP proxy (1h): uptrend + falling ATR + tight range + breakout on volume, long only | Thin green: +$1,170 combined, 66 trades, all three legs positive — too thin to call |
| three_soldiers_crows | Nison three strong candles, inside opens | Thin loser: -$933 combined, 41 trades |
| morning_evening_star | Nison star reversal (gap adapted for 24/7 crypto) | Thin green: +$1,346 combined, 29 trades, all legs positive — too few to be a finding |
| dark_cloud_piercing | Nison dark cloud / piercing (gap adapted) | Loser: -$5,675 combined, 428 trades, loses on every coin |
| harami_pattern | Nison harami, small body inside large body | Loser: -$870 combined, 160 trades; ETH leg green (PF 1.99), BTC/HYPE red |
| tweezer_pattern | Nison tweezers, equal extremes within 0.15% | Structural loser: -$23,152 combined, 4,442 trades — equal extremes are everywhere on 1h data |
| fibonacci_extension | SMA50 trend + turn from 38.2-61.8% zone of 50-bar range | Loser: -$6,110 combined, 491 trades, win rates ~21% |
| bollinger_band_walk | First close outside BB(20,2), exit at mid-band | Flat: +$43 combined, 626 trades |
| supertrend_adx_filter | Supertrend flip gated by ADX(14)>25 | Loser: -$2,085 combined, 122 trades; the gate cuts trades but not losses |

Batch combined: -$74,926 across 12,584 trades. 98 tests green.

## Empirical direction (batch 17)

Two structural failures dominate: volatility_breakout and tweezer_pattern
together lose -$47,165 on 7,941 trades, because both fire on conditions
that are near-constant on 1h crypto bars (every bar has a prior range to
break; equal extremes occur constantly in a jittery market). The
candlestick family splits the same way as before: strict textbook
patterns either never fire in a gapless 24/7 market (the strict-gap
star and dark-cloud versions produced exactly 0 trades and had to be
adapted to open-beyond-prior-close) or, once adapted, lose steadily.
The only greens are thin by construction — VCP (+$1,170, 66 trades)
and morning star (+$1,346, 29 trades) — and neither has the trade
count to survive a significance claim. The honest read for the batch:
nothing here earns a follow-up window, and the candlestick lane on 1h
crypto looks exhausted as a source of new strategies. Per-coin detail
lives in each strategy's BACKTEST.md / CALIBRATION.md.

## Batch 18 (2026-10-27)

12 new strategies shipped, each: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h (BTC/ETH/HYPE, 2026-03-14 22:00 UTC →
2026-10-27 13:00 UTC, BTC/ETH 5,440 bars, HYPE 5,438). Costs: 0.045%
taker + 0.01% slippage/side, funding off. Sizing: 1% equity risk/trade
on the 2xATR stop, 3x leverage cap, $10k. 96 new unit tests green.
Combined -$57,189 across 10,232 trades.

| slug | source | result |
|---|---|---|
| ehlers_sinewave | Ehlers Even Better Sinewave (sine/lead-sine cross; causal lead approx) | **Batch worst**: -$22,962 combined, 4,089 trades, PF ~0.5-0.7. The cross fires ~8x/day/coin on 1h bars — cycle-mode theory drowned in whipsaw |
| fast_stochastic | Lane Fast Stochastic %K(14)/%D(3), cross in 20/80 zones | Loser: -$10,930 combined, 1,078 trades. Removing %K smoothing makes slow_stochastic's failure worse, not better |
| bollinger_bandwidth | BB(20,2) bandwidth expansion breakout, exit at mid-band | Loser: -$2,539 combined, 333 trades. Expansion filter does not save the band breakout; HYPE +$661 only green leg |
| rsi_trendline | RSI(14) trendline break (confirmed 3-bar pivots) | Loser: -$7,390 combined, 1,136 trades. Breaks mark pauses, not reversals |
| elder_thermometer | Elder Market Thermometer (range < 60% of 20-bar avg + trend-side close) | Loser: -$10,114 combined, 841 trades. Quiet prints are continuation pauses as often as reversals |
| volume_oscillator | Volume Oscillator (5/10) zero-cross + SMA20 trend filter | Flat: +$10 combined, 846 trades, expectancy $0.01/trade. No directional edge at 1h |
| relative_momentum_index | Altman RMI(20,5), 50-midline cross; RMI(14,1)==RSI asserted in tests | Flat: +$346 combined, 670 trades. Smoother RSI, same non-edge |
| hammer_pattern | Nison hammer / shooting star (trend + body-position rules) | Loser: -$2,191 combined, 427 trades. Stricter than pin_bar_reversal, same outcome |
| doji_reversal | Nison doji at 10-bar extreme after 3-bar trend | Loser: -$648 combined, 398 trades. ETH +$2,201 (Sharpe 1.81) is the batch's best leg, BTC drags it under |
| marubozu_breakout | Nison marubozu (body >= 90% of range) conviction candle | Loser: -$1,138 combined, 399 trades. Conviction candles continue as often as they reverse |
| three_methods_pattern | Nison rising/falling three methods (5-bar containment) | Inconclusive: +$452 on 13 trades. Too strict to evaluate on 1h |
| bat_pattern | Carney Bat (2001): AB 38.2-50%, CD 161.8-261.8%, AD 88.6% ±6% | Inconclusive: -$86 on 2 trades (0 on HYPE). Harmonic completeness is a daily-chart property, as with Gartley |

| macd_zero_cross | Appel MACD(12,26,9) zero-line cross | Loser: -$1,222 combined, 572 trades. HYPE +$760 only green leg |
| ppo_cross | Percentage Price Oscillator signal cross | Loser: -$7,752 combined, 1,221 trades. Normalising MACD by price fixes nothing |
| keltner_rsi | Keltner breakout + RSI(14) band filter | Loser: -$5,665 combined, 660 trades, worst expectancy -$8.58/trade in its group |
| rsi_macd_combo | RSI 50-cross + MACD histogram confluence | Loser: -$5,940 combined, 1,039 trades. ETH win rate 19.4% |
| adx_macd_trend | ADX(14)>25 + MACD signal cross | Loser: -$3,331 combined, 188 trades. ADX filter does not save the MACD cross |
| heikin_ashi_smoothed | Smoothed Heikin-Ashi trend flips | **Batch worst**: -$17,167 combined, 2,235 trades, fees $11,985. No flat state — chop traded continuously |
| cypher_pattern | Carney Cypher harmonic (78.6% XC completion) | Inconclusive: -$167 on 8 trades. Tolerances not loosened; pattern barely occurs at 1h |
| pennant_pattern | Pennant pole + converging-range breakout | Flat-to-loser: -$159 on 24 trades. Thin sample, HYPE leg -$326 |
| rectangle_breakout | Rectangle range breakout + volume confirm | Loser: -$1,266 combined, 229 trades. ETH +$1,004 only green leg |
| triple_top_bottom | Triple top/bottom neckline break | Loser: -$1,006 combined, 130 trades. Loses on all three coins |
| diamond_pattern | Diamond expand-then-contract breakout | Loser: -$376 combined, 97 trades. Smallest loss; ETH +$934 (PF 1.57) vs HYPE -$1,161 |
| cci_divergence | Lambert CCI(20) pivot divergence | Loser: -$962 combined, 156 trades. ETH/HYPE green, BTC -$1,908 drags it under |

## Empirical direction (batch 18)

The honest-loser streak holds for a twelfth batch: 8 of 12 lose
outright, 2 are flat to the dollar, and 2 never fire enough to judge.
The batch's through-line is that *every* remaining classic lane now
fails the same way: the oscillator lane (SineWave, fast stochastic,
RSI trendline, RMI) loses on cross frequency, the candle lane
(hammer, doji, marubozu) loses on location-without-structure, and the
pattern lane (three methods, Bat) does not fire at all. The two flat
prints (volume_oscillator +$10, relative_momentum_index +$346) are
the interesting non-results: both are verified implementations
(RMI(14,1)==RSI is a unit test) of respected mechanisms that simply
have no edge on hourly crypto — the library's null results are now
as well-identified as its losers. Nothing here is anywhere near a
live gate. Per-coin detail lives in each strategy's BACKTEST.md /
CALIBRATION.md.

## Empirical direction (batch 19)

The honest-loser streak holds for a thirteenth batch: 10 of 12 lose
outright, 1 is flat-to-loser on 24 trades, and 1 never fires enough
to judge (8 trades). Combined -$45,013 across 6,559 trades; nothing
here is anywhere near a live gate. The batch's through-line is that
the confluence idea fails the same way the single-indicator idea
did: adding a filter (ADX, RSI band, RSI+MACD agreement) delays
entries into moves already underway without cutting the whipsaw —
keltner_rsi, rsi_macd_combo and adx_macd_trend all lose on every
coin. The pattern lane splits cleanly: the strict harmonics and
chart patterns (Cypher, pennant) barely fire at 1h, while the ones
that do fire (rectangle, triple top/bottom, diamond) lose small
because their breakouts mean-revert. The batch's worst print,
heikin_ashi_smoothed (-$17,167, fees $11,985), is a structural
lesson: a flip-on-every-cross system with no flat state pays full
fees through chop. Per-coin detail lives in each strategy's
BACKTEST.md / CALIBRATION.md.

## Batch 20 — 2026-10-29 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)

12 new strategies shipped, each: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h. Window: 2026-03-14 22:00 UTC →
2026-10-28 00:00 UTC for nine strategies (BTC/ETH 5,451 bars after
dedup, HYPE 5,449); the three builder-C strategies (ema_triple_cross,
relative_strength_breakout, abandoned_baby_pattern) were run before a
mid-batch cache extension and cover → 2026-10-27 13:00 UTC (BTC/ETH
5,445 bars, HYPE 5,443). Costs: 0.045% taker + 0.01% slippage/side.
Sizing: 1% equity risk/trade, 3x leverage cap, $10k. 118 new unit tests
green. Combined -$66,502 across 6,963 trades.

| slug | source | result |
|---|---|---|
| macd_bollinger | Bollinger Bands on the MACD line (Carter-style band-edge / squeeze release) | Loser: -$5,711 combined, 417 trades. Loses on all three coins |
| cci_zero_cross | Lambert CCI(20) zero-line cross + SMA(50) trend filter | Loser: -$9,926 combined, 920 trades. Worst leg BTC -$4,217 |
| macd_histogram_reversal | Elder MACD-histogram slope-flip (histogram tick reversal) | **Batch worst**: -$18,600 combined, 1,844 trades. Fires on nearly every local wiggle |
| rsi_failure_swing | Cardwell RSI failure swings (RSI breaks its own prior swing) | Loser: -$2,310 combined, 100 trades. 94/100 exits are stops |
| stochastic_pop | Raschke Stochastic Pop (fast-%K cross + 20-bar breakout) | Loser: -$2,189 combined, 373 trades. Fees $3,946 exceed the loss — churn, not edge |
| keltner_pullback | Keltner midline pullback in an EMA50 trend | Loser: -$11,461 combined, 1,253 trades. 865/1,253 exits are opposite-cross whipsaws |
| ema_triple_cross | 3-EMA (3/8/21) stack alignment | Loser: -$11,917 combined, 1,451 trades. Exit churns on EMA wobble (971 signal exits) |
| relative_strength_breakout | Coin/BTC ratio-line breakout of prior 20-bar range | Loser: -$3,610 combined, 531 traded-leg trades. BTC is the benchmark (0 trades, excluded) |
| abandoned_baby_pattern | Nison abandoned baby (gap, doji, gap reversal) | No-trade: 0 trades on all coins. 24/7 crypto has essentially no true inter-bar gaps at 1h — untradeable as specified |
| kicker_pattern | Nison kicker (gap + strong opposite candle) | No evidence: -$76 on 5 trades. Textbook gap test nearly impossible at 1h |
| tasuki_gap_pattern | Nison tasuki gap continuation (adapted retracement bound — see BACKTEST.md) | Mildly green, not a win: +$238 on 42 trades, 39/42 exits are stops. Literal textbook rule fires 0 times in ~16,300 bars |
| counterattack_lines | Nison counterattack lines (close within 0.2xATR of prior close) | Loser: -$940 combined, 27 trades. BTC 0-for-8; a stalemate candle reads as a pause, not a turn |

## Empirical direction (batch 20)

The honest-loser streak holds for a fourteenth batch: 9 of 12 lose
outright, 1 is mildly green on noise (tasuki +$238 on $30k), and 2
never fire enough to judge (abandoned baby 0 trades, kicker 5).
Combined -$66,502 across 6,963 trades; nothing here is anywhere near
a live gate. The batch's through-line is that the candle-pattern lane
hits a structural wall on 24/7 hourly crypto: the textbook patterns
that assume an overnight close (abandoned baby, kicker, literal
tasuki) barely occur, and the adapted tasuki that does fire still
loses on stops. The oscillator lane keeps failing on frequency:
histogram reversal (1,844 trades) and EMA-stack flips (1,451) pay
their edge away in fees and whipsaw exits, and the pullback lane
(keltner_pullback) whipsaws on the opposite cross 69% of the time.
Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.

## Batch 21 — 2026-10-30 (12 built, 10 merged, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)

12 new strategies built, each: indicators + signals + risk config + unit
tests + backtest on Hyperliquid 1h. Window: 2026-03-14 22:00 UTC →
2026-10-30 00:00 UTC (BTC/ETH 5,499 bars after dedup, HYPE 5,497).
Costs: 0.045% taker + 0.01% slippage/side. Sizing: 1% equity risk/trade,
3x leverage cap, $10k. 132 new unit tests green across the 12 builds.

MERGE NOTE: anchored_vwap and liquidity_sweep already existed on main
(first shipped in earlier windows — anchored_vwap backtested →2026-10-15,
liquidity_sweep →2026-10-17). Per the first-shipped rule their batch-21
builds were NOT merged; main keeps the earlier versions. The 10 merged
strategies total 111 tests and combined -$38,957 across 6,480 trades.
All 12 builds' backtest figures are recorded below for the record; the
two DUPLICATE rows describe builds that were not merged.

| slug | source | result |
|---|---|---|
| anchored_vwap | Brian Shannon anchored VWAP (pivot-anchored, Investopedia) | DUPLICATE — not merged; first-shipped version kept. Batch-21 build: -$5,543 combined, 525 trades, win rate 19.8% |
| vwap_std_bands | Session VWAP ±1σ/2σ bands (StockCharts VWAP) | Loser: -$8,103 combined, 695 trades. Loses on all three coins despite a 48.9% win rate — losers run larger than winners |
| order_flow_imbalance | Bar-delta footprint proxy (cumulative-delta concept, NordFX explainer) | Loser: -$10,996 combined, 1,424 trades. The OHLCV delta proxy carries no directional information at 1h |
| structure_break_bos | Market-structure BOS/CHoCH (swing-pivot breaks) | Flat: +$283 combined, 433 trades. HYPE +$2,203 carries BTC/ETH losses — noise, not an edge |
| liquidity_sweep | Sweep of prior 20-bar extreme + reclaim (SMC) | DUPLICATE — not merged; first-shipped version kept. Batch-21 build: -$4,761 combined, 516 trades |
| asian_range_breakout | Asian session (00:00–08:00 UTC) range breakout | Loser: -$1,186 combined, 500 trades. ETH +$1,488 only green leg; the session edge does not survive 24/7 crypto |
| point_and_figure | Dorsey P&F, 1% box, 3-box reversal | Loser: -$1,581 combined, 186 trades. Loses on all three coins; 174/186 exits are stops |
| poc_migration | Rolling 50-bar volume-profile POC trend | Loser: -$10,319 combined, 1,387 trades. The rolling POC flips constantly (~1 trade per 12 bars); fees $8,946 nearly equal the loss |
| multi_timeframe_stack | 4h EMA trend + 1h EMA(9/21) cross confluence | Mildly green, not a win: +$1,161 combined, 333 trades, profit factors 1.03–1.15, 78% of exits are stops — breakeven noise |
| dmi_cross | Wilder +DI/-DI cross with ADX(14)>20 filter (StockCharts ADX) | Loser: -$4,709 combined, 552 trades. Loses on all three coins; 303/552 exits are stops |
| aroon_cross | Chande Aroon(25) cross with >70 strength gate (StockCharts Aroon) | Flat: +$119 combined, 588 trades. BTC loses, ETH/HYPE small greens — no edge |
| money_flow_index | MFI(14) oversold/overbought recovery (StockCharts MFI) | Loser: -$3,626 combined, 382 trades. Loses on all three coins, profit factor 0.77–0.80 |

## Empirical direction (batch 21)

The honest-loser streak holds for a fifteenth batch: of the 10 merged
strategies, 7 lose outright and 3 are flat-to-noise (structure_break_bos
+$283, aroon_cross +$119, multi_timeframe_stack +$1,161 on $30k); none is
anywhere near a live gate. The batch's through-line is that the
volume/structure lane fails the same way the oscillator and candle lanes
did: VWAP bands lose on every coin, the bar-delta order-flow proxy is a
heavy loser, and the rolling-POC trend overtrades itself into fees. The
multi-timeframe idea (4h trend gating 1h entries) is the batch's only
mildly green merged print and still cannot clear breakeven once stops
dominate 78% of exits. A process note: the local worktree was stale
relative to main (missing ~50 strategy dirs already on main), which is
how anchored_vwap and liquidity_sweep were rebuilt as duplicates; future
batches must diff candidate slugs against main's tree, not just the
worktree listing. Per-coin detail lives in each strategy's BACKTEST.md /
CALIBRATION.md (merged strategies only; the two duplicate builds' docs
live on the unmerged batch branch).

## Batch 22 — 2026-10-31 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)

| hull_ma_cross | HMA(16)/HMA(64) cross (Alan Hull) | Flat: +$166 combined, 878 trades, PF 1.00 — HYPE +$3,726 offsets BTC/ETH losses, breakeven noise |
| woodie_pivots | Woodie daily pivots, R1/S1 breakout, PP exit | Loser: -$927 combined, 397 trades, 86% of exits are stops |
| linear_regression_channel | Raff regression channel mean reversion (50-bar, 2σ) | Loser: -$3,513 combined, 492 trades, loses on all three coins despite a 44.9% win rate |
| halftrend | Everget HalfTrend trend flips (amplitude 2, ATR(100) channels) | Loser: -$2,518 combined, 741 trades; HYPE +$1,760 only green leg |
| frama_trend | Ehlers FRAMA(16) price cross | Loser: -$19,837 combined, 3,066 trades — FRAMA hugs price and whipsaws |
| vidya_trend | Chande VIDYA (CMO(9), EMA 20) price cross | Loser: -$10,518 combined, 1,303 trades, loses on all three coins |
| choppiness_index | Choppiness(14) < 38.2 + Donchian(20) breakout | Loser: -$2,029 combined, 187 trades; HYPE +$255 only green leg (noise) |
| efficiency_ratio | Kaufman ER(10) > 0.3 gating EMA(9/21) cross | Mildly green, not an edge: +$1,596 combined, 364 trades, PF 1.09, BTC leg -$2,074 |
| chande_momentum_osc | CMO(14) ±50/0 threshold crossings | Loser: -$4,419 combined, 413 trades, loses on all three coins |
| chaikin_money_flow | CMF(20) zero cross | Loser: -$14,061 combined, 1,900 trades, loses on all three coins |
| wyckoff_upthrust | Wyckoff upthrust shorts (20-bar range, short-only) | Loser: -$2,374 combined, 417 trades — least-bad of the batch |
| wilder_accumulative_swing | Wilder ASI cross of its EMA(10) | Loser: -$21,263 combined, 3,299 trades — worst of the batch |

## Empirical direction (batch 22)

The honest-loser streak holds for a sixteenth batch: of the 12 merged
strategies, 10 lose outright and 2 are flat-to-noise (hull_ma_cross +$166,
efficiency_ratio +$1,596 on $30k); none is anywhere near a live gate. The
batch's through-line is that the adaptive-average lane fails by whipsaw
(FRAMA and VIDYA both hug price and churn ~1,000+ trades per coin into
fees) while the volume-price lane fails by overtrading (CMF and ASI
combine for -$35,324 across 5,199 trades). The two near-breakeven prints
are both trend-cross variants whose green legs (HYPE for Hull, ETH/HYPE
for ER-gated EMA) do not survive the other coins. Combined batch print:
-$79,697 across 13,457 trades. Per-coin detail lives in each strategy's
BACKTEST.md / CALIBRATION.md. Process note: all 12 slugs were diffed
against main's live tree via the API before building, so no duplicate
rebuilds this batch — the stale-worktree trap from batch 21 is closed.

## Batch 23 — 2026-11-01 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)

Window t in [1773525600000, 1793538000000] (2026-03-14 22:00 UTC →
2026-11-01 13:00 UTC): local cache extended with the public
candleSnapshot tail to the last completed hour bar; the cache file
itself was not rewritten. All 12 slugs were diffed against main's live
tree via the API before building — six candidates already on main
(mass_index, williams_pct_r, opening_range_breakout, camarilla_pivots,
connors_rsi, inside_bar_breakout) were dropped, not rebuilt.

| guppy_mma | GMMA 12-EMA ribbon cross (Guppy) | Flat: +$2 combined, 582 trades, PF 1.00 — HYPE green leg offsets BTC/ETH losses, breakeven noise |
| dpo_cross | DPO(20) zero cross (displaced SMA) | Loser: -$8,977 combined, 1,267 trades, loses on all three coins |
| rvi_cross | Ehlers RVI vs signal cross | Loser: -$20,988 combined, 3,010 trades — second-worst of the batch, oscillator whipsaw |
| fvg_mitigation | SMC fair value gap first-mitigation entries | Mildly green, not an edge: +$1,173 combined, 696 trades, PF 1.03, green only on HYPE |
| zscore_reversion | Bollinger z-score ±2 entry, 0 exit | Loser: -$11,515 combined, 829 trades, loses on all three coins |
| rsi_bollinger_bands | Bollinger bands on RSI(14) | Loser: -$10,744 combined, 789 trades, loses on all three coins |
| central_pivot_range | Ochoa CPR TC/BC breakout (prior UTC day) | Loser: -$5,973 combined, 1,103 trades; HYPE green leg only |
| nr7_breakout | Crabel NR7 range breakout (24-bar validity) | Loser: -$18,252 combined, 2,177 trades — daily pattern diluted on 1h bars |
| inverse_fisher_rsi | Ehlers IFish on RSI(5), ±0.5 thresholds | Loser: -$3,590 combined, 1,005 trades — least-bad loser of the batch |
| cg_oscillator | Ehlers CG vs trigger cross | Loser: -$20,629 combined, 3,362 trades — worst of the batch, 10-bar centroid flips constantly |
| negative_volume_index | Dysart/Fosback NVI vs EMA(255) | Loser: -$7,702 combined, 552 trades, loses on all three coins |
| volume_price_trend | PVT vs SMA(20) cross | Loser: -$8,719 combined, 1,332 trades, loses on all three coins |

## Empirical direction (batch 23)

The honest-loser streak holds for a seventeenth batch: of the 12
strategies, 10 lose outright and 2 are flat-to-noise (guppy_mma +$2,
fvg_mitigation +$1,173 on $30k); none is anywhere near a live gate.
The batch's through-line is that the oscillator lane fails by
overtrading (RVI and CG combine for -$41,617 across 6,372 trades,
both with MaxDD beyond -70% on the combined curve) while the
mean-reversion lane fails by fading trends (z-score, RSI bands, and
IFish all lose on all three coins or all but HYPE). The two
near-breakeven prints are both trend-ribbon/gap variants whose green
legs are HYPE-only and do not survive BTC or ETH. Combined batch
print: -$115,913 across 16,704 trades. Per-coin detail lives in each
strategy's BACKTEST.md / CALIBRATION.md. Process note: all 12 slugs
were diffed against main's live tree via the API before building, so
no duplicate rebuilds this batch — the stale-worktree trap from batch
21 stays closed.

## Batch 24 — 2026-11-02 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)
Window t in [1773525600000, 1793628000000] (2026-03-14 22:00 UTC →
2026-11-02 14:00 UTC): local cache extended with the public
candleSnapshot tail to the last completed hour bar; the cache file
itself was not committed. All 12 slugs were diffed against main's live
tree via the API before building — four candidates already on main
(qstick, tdi, momentum_pinball, and the lsma_slope-adjacent linreg idea)
were dropped, not rebuilt.
| aroon_oscillator | Chande Aroon oscillator (25) zero cross | Loser: $-1,954 combined, 750 trades, PF 0.94 — green only on ETH |
| gann_hilo | Krausz Hi-Lo Activator SMA(3) state flips | Loser: $-18,135 combined, 2391 trades, PF 0.68 — loses on all three coins, worst of the batch |
| hull_suite | InSilico Hull Suite HMA(16) slope turns | Loser: $-17,050 combined, 2160 trades, PF 0.70 — loses on all three coins, second-worst of the batch |
| kumo_breakout | Ichimoku Kumo cloud-edge breakout | Loser: $-9,118 combined, 896 trades, PF 0.69 — loses on all three coins |
| obv_cross | OBV vs EMA(20) cross (Granville) | Loser: $-16,198 combined, 2102 trades, PF 0.67 — loses on all three coins, BTC win rate just 19.4% |
| ravi | Chande RAVI +/-0.3% reference lines | Loser: $-1,681 combined, 409 trades, PF 0.92 — loses on all three coins, second-smallest loss |
| vhf | White VHF(28) regime trigger + SMA direction | Loser: $-4,366 combined, 415 trades, PF 0.76 — green only on HYPE |
| zigzag_swing | ZigZag 5% confirmed-swing breakout | Loser: $-1,048 combined, 175 trades, PF 0.88 — loses on all three coins, smallest loss of the batch |
| gann_fan | Gann 1x1 fan at 1 ATR/bar from 30-bar anchors | Loser: $-9,657 combined, 1067 trades, PF 0.79 — loses on all three coins |
| keltner_breakout | Keltner EMA(20) +/- 2xATR(10) breakout | Loser: $-2,892 combined, 417 trades, PF 0.85 — loses on all three coins |
| adaptive_rsi | Kaufman ER-adaptive RSI(14), 30/70 entries | Loser: $-1,728 combined, 91 trades, PF 0.62 — loses on all three coins on only 91 trades |
| kijun_cross | Ichimoku Kijun-sen(26) cross alone | Loser: $-10,375 combined, 1552 trades, PF 0.79 — loses on all three coins |

## Empirical direction (batch 24)

The honest-loser streak holds for an eighteenth batch: all 12
strategies lose outright, none green on more than one coin, none
anywhere near a live gate. Combined batch print: -$94,202 across
12,425 trades. The through-line splits two ways: the fast
state/turn/flow lane fails by overtrading (gann_hilo, hull_suite,
and obv_cross combine for -$51,383 across 6,653 trades, all with
combined MaxDD beyond -55%), while the slow regime/level lane fails
by arriving late (kumo, kijun, and keltner_breakout lose on every
coin despite far fewer trades). The least-bad print is zigzag_swing
at -$1,048 on just 175 trades — near-flat, but still negative
everywhere and too thin to be a signal. Per-coin detail lives in
each strategy's BACKTEST.md / CALIBRATION.md. Process note: all 12
slugs were diffed against main's live tree via the API before
building, so no duplicate rebuilds this batch.

## Batch 25 — 2026-11-03 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)
Window t in [1773525600000, 1793714400000] (2026-03-14 22:00 UTC →
2026-11-03 14:00 UTC): local cache extended with the public
candleSnapshot tail to the last completed hour bar; the cache file
itself was not committed. All 12 slugs were diffed against main's live
tree via the API before building — no duplicate rebuilds this batch.
| trend_intensity_index | Pee TII(30) 80/20 crosses | Winner: +$1,468 combined, 27 trades, PF 2.37 — green on all three coins, but only 27 trades: a thin low-frequency print, not a live gate |
| relative_volatility_index | Dorsey RVI(10/10) 50 cross | Loser: $-20,273 combined, 3154 trades, PF 0.66 — worst of the batch, overtrades into noise |
| kairi_index | Kairi (close-SMA25)/SMA25, +/-5% recovery | Loser: $-1,913 combined, 78 trades, PF 0.50 — loses on all three coins |
| pring_special_k | Pring Special K vs its signal line | Mixed: +$542 combined, 934 trades, PF 1.01 — HYPE +$3,805 carries BTC/ETH losses |
| blau_dss | Blau DSS(21,3,3) vs trigger | Loser: $-19,145 combined, 2676 trades, PF 0.69 — second-worst, overtrades |
| cutler_rsi | Cutler simple-average RSI(14) 30/70 | Loser: $-6,713 combined, 780 trades, PF 0.81 — loses on all three coins |
| cardwell_rsi_ranges | Cardwell RSI bull 40-80 / bear 20-60 ranges | Loser: $-1,872 combined, 393 trades, PF 0.90 — BTC near breakeven (-$68), still negative everywhere |
| fibonacci_fan | Rolling 50-bar Fibonacci fan lines | Loser: $-2,103 combined, 440 trades, PF 0.90 — green only on HYPE |
| fibonacci_pivots | Prior-24-bar Fibonacci pivots (R1/S1) | Loser: $-3,946 combined, 632 trades, PF 0.86 — loses on all three coins |
| demark_trendline | DeMark TD trendline breakouts (2-bar pivot lag) | Loser: $-13,118 combined, 1601 trades, PF 0.76 — BTC/ETH MaxDD ~-59% |
| weinstein_stage | Weinstein Stage 2/4 via EMA150/200 | Loser: $-1,169 combined, 476 trades, PF 0.94 — green on ETH/HYPE, BTC drags it negative |
| wyckoff_sos | Wyckoff SOS/SOW, 40-bar range + 1.5x volume | Loser: $-5,358 combined, 576 trades, PF 0.60 — loses on all three coins |

## Empirical direction (batch 25)

The honest-loser streak breaks in form but not in substance: two
combined-green prints appear for the first time in several batches —
trend_intensity_index (+$1,468, green everywhere) and pring_special_k
(+$542, HYPE-carried) — but neither clears a live gate. TII's edge
rests on 27 trades in 7.5 months, far too thin to trust, and Pring's
combined green masks two losing coins. The rest of the batch repeats
the established pattern: the fast cross/oscillator lane fails by
overtrading (RVI, Blau DSS and DeMark combine for -$52,535 across
7,431 trades, all with combined MaxDD beyond -46%), while the slow
level/range lane fails quietly (Fibonacci pivots, Cardwell ranges and
Kairi all lose on every coin at PF 0.50-0.90). Combined batch print:
-$73,599 across 11,767 trades. Per-coin detail lives in each
strategy's BACKTEST.md / CALIBRATION.md. Process note: all 12 slugs
were diffed against main's live tree via the API before building, so
no duplicate rebuilds this batch.

## Batch 26 — 2026-11-04 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)
Window t in [1773525600000, 1793800800000] (2026-03-14 22:00 UTC →
2026-11-04 14:00 UTC): local cache extended with the public
candleSnapshot tail to the last completed hour bar; the cache file
itself was not committed. All 12 slugs were diffed against main's live
tree via the API before building — no duplicate rebuilds this batch.
| elliott_wave_oscillator | Williams EWO(5/35) zero cross + SMA50 slope | Loser: $-2,073 combined, 376 trades, PF 0.74-1.02 — green only on HYPE, wins <30% on BTC/ETH |
| acceleration_bands | Headley bands (20, factor 4), 2 closes outside | Loser: $-5,015 combined, 379 trades, PF 0.48-0.81 — loses on all three coins |
| rainbow_ma | 22-EMA ribbon (9-100) breakout | Loser: $-14,000 combined, 1860 trades, PF 0.59-0.82 — worst of the batch, MaxDD -46.7% |
| percentage_volume_osc | PVO(12,26,9) signal crosses + SMA50 filter | Loser: $-6,239 combined, 1225 trades, PF 0.67-0.93 — loses on all three coins |
| harmonic_butterfly | Butterfly XABCD (B 0.786, D 1.272 XA) | Loser: $-163 combined, 13 trades, PF 0.34-1.04 — thin, fires rarely |
| harmonic_crab | Crab XABCD (B 0.382-0.618, D 1.618 XA) | Near-no-signal: $-146 combined, 2 trades, both on BTC — band too strict for 1h crypto |
| harmonic_shark | Shark XABCD (C 1.13-1.618 AB, D 0.886-1.13 XA) | Marginal green: +$269 combined, 26 trades, PF 0.86-2.16 — only combined-green print, thin, BTC-only |
| episodic_pivot | Bonde/Qullamaggie EP, 1h adaptation (gap >=2%, vol >=3x) | No trades: port failure — 1h crypto has no session gaps (max observed gap 1.43%), trigger can never fire |
| gap_and_go | Gap >=1.5% on >=2x volume, break of gap-bar extreme | No trades: same structural port failure — no 1h bar gaps >=1.5% in the window |
| outside_bar_breakout | Engulfing-range bar, break of its extreme | Loser: $-1,575 combined, 427 trades, PF 0.47-1.34 — HYPE +$2,262 carried, BTC -$3,478 drags it negative |
| stoch_macd_combo | Stoch(14,3) 30/70 cross + MACD confirmation | Loser: $-1,072 combined, 67 trades, PF 0.33-0.81 — loses on all three coins |
| keltner_macd | Keltner(20,10,1.5) breakout + MACD confirmation | Loser: $-8,226 combined, 706 trades, PF 0.67-0.89 — loses on all three coins |

## Empirical direction (batch 26)

The honest-loser streak holds: 10 of 12 strategies lose combined, one
is marginally green on 26 thin trades (harmonic_shark, +$269, BTC-only),
and two print zero trades for a structural reason, not a code reason.
The batch's real finding is the port failure: session-gap setups
(episodic_pivot, gap_and_go) cannot trigger on continuous 1h crypto
candles at all — max hourly gap in the window is 1.43% (HYPE), below
both thresholds — so gap-based equity setups need session-based data
to be testable, and should not be re-ported to 1h bars. Elsewhere the
established pattern repeats: band/ribbon breakouts fail by overtrading
(rainbow_ma -$14,000 on 1,860 trades, keltner_macd -$8,226 on 706),
oscillator crosses fail quietly (PVO, stoch+MACD, EWO all PF < 1.0
combined), and harmonic patterns mostly do not fire (crab: 2 trades;
butterfly: 13). Combined batch print: -$38,242 across 5,081 trades.
Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via
the API before building, so no duplicate rebuilds this batch.

## Batch 27 — 2026-11-05 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)
Window t in [1773525600000, 1793887200000] (2026-03-14 22:00 UTC →
2026-11-05 14:00 UTC): local cache extended with the public
candleSnapshot tail to the last completed hour bar; the cache file
itself was not committed. 5 of the 12 candidate slugs were already on
main (supertrend, guppy_mma, williams_alligator, parabolic_sar,
ttm_squeeze) and were swapped for alternates (kama, zlema,
vwma_crossover, mean_reversion_zscore, adx_trend_system) after a live
API diff — no duplicate rebuilds this batch.
| turtle_trading | Turtle System 1 (20/10) + System 2 (55/20) breakouts, 2N stop | Loser: $-3,069 combined, 633 trades, PF 0.77-1.02 — ETH +$191 breakeven noise, BTC/HYPE lose, 89% of exits are stops |
| ichimoku_cloud | Tenkan/Kijun cross + price vs cloud + Chikou confirmation | Loser: $-1,654 combined, 187 trades, PF 0.67-0.99 — strictest filters in the batch, worst combined win rate (29.9%) |
| heikin_ashi_trend | 2 same-colour HA candles + EMA50 filter, exit on first opposite colour | Loser: $-22,064 combined, 2480 trades, PF 0.44-0.66 — churns to death, $11,102 in fees |
| donchian_channel | Donchian 20-bar breakout, exit through midline | Loser: $-3,116 combined, 663 trades, PF 0.75-1.00 — ETH flat (+$17), BTC/HYPE lose, 79% of exits are stops |
| elder_impulse_system | EMA13 + MACD-hist impulse bars (green/red/blue) | Loser: $-23,143 combined, 3711 trades, PF 0.51-0.60 — worst churn of the batch, $15,462 in fees; Elder built it as a filter, not an entry trigger |
| hull_ma_crossover | HMA(16) vs HMA(32) cross + slope filter | Loser: $-5,383 combined, 1288 trades, PF 0.76-1.06 — HYPE alone green (+$1,060), Hull's anti-crossover warning holds |
| williams_r_oscillator | %R(14) exit-the-extreme + SMA50 filter | Loser: $-6,493 combined, 402 trades, PF 0.44-0.78 — worst per-trade expectancy in the batch (-$16.15) |
| kama | KAMA(10,2,30) price cross + rising/falling KAMA | Big loser: $-15,350 combined, 2351 trades, PF 0.60-0.79 — 22.4% win rate, $13,310 in fees |
| zlema | ZLEMA(20) vs ZLEMA(50) cross | Loser, near breakeven: $-2,151 combined, 831 trades, PF 0.82-1.12 — HYPE green (+$1,703), closest to break-even in the batch |
| vwma_crossover | VWMA(10) vs VWMA(50) cross | Breakeven scratch: $-150 combined, 562 trades, PF 0.68-1.21 — ETH +$1,857 and HYPE +$728 green, BTC -$2,736 gives it all back |
| mean_reversion_zscore | z-score vs SMA20, enter on reversion inside ±2, exit at 0 | Loser: $-2,890 combined, 323 trades, PF 0.72-0.87 — 52.9% win rate but negative expectancy; exits cut winners, stops let losers run |
| adx_trend_system | +DI/-DI cross with ADX(14) > 25 | Loser: $-2,665 combined, 261 trades, PF 0.57-0.88 — DI crosses arrive late, 28.0% win rate |

## Empirical direction (batch 27)

The honest-loser streak extends to 11 of 12 losers and one breakeven
scratch (vwma_crossover, -$150 on 562 trades) — no strategy prints
green combined, the first batch with zero combined winners. It is also
the worst batch by total dollars: -$88,128 across 13,692 trades, driven
by churn: elder_impulse_system (-$23,143 on 3,711 trades) and
heikin_ashi_trend (-$22,064 on 2,480 trades) both exit on the first
opposite-colour/impulse bar, so fees alone ($15,462 and $11,102) eat
more than half of each loss. The pattern is now structural: any system
whose exit is "first sign of weakening" (HA colour flip, impulse-blue
bar) trades itself to death on 1h crypto; any system whose entry is a
cross of two smoothed lines (KAMA, HMA, ZLEMA, VWMA) whipsaws in chop
with PF 0.60-1.12. The only near-misses are the volume-weighted and
de-lagged variants (vwma PF 0.99, zlema PF 0.94) — both still net
negative. Combined batch print: -$88,128 across 13,692 trades.
Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via
the API before building; 5 duplicates were swapped for alternates.
Backtest numbers were re-run by the coordinator on the final shipped
code and the BACKTEST.md files corrected to the verified figures
(builders' pre-fix runs differed by <0.5% of trades).

## Batch 28 — 2026-11-06 (12 strategies, Hyperliquid 1h BTC/ETH/HYPE, $10k, 0.045% fee + 0.01% slip/side, funding off)
Window t in [1773525600000, 1793973600000] (2026-03-14 22:00 UTC →
2026-11-06 14:00 UTC): local cache extended with the public
candleSnapshot tail to the last completed hour bar; the cache file
itself was not committed. All 12 slugs were diffed against main's live
tree via the API before building — none existed on main (319 dirs).
| wilder_volatility_stop | Wilder Volatility System (1978): SIC ± 3x ATR(7) stop-and-reverse | Breakeven scratch: $-0.75 combined, 518 trades, PF 1.00 — HYPE +$894, BTC/ETH lose; 96% of exits are stops |
| ema_pullback | EMA(20) pullback-touch + close-back-above confirmation, EMA(50) trend filter | Worst in batch: $-18,418 combined, 1951 trades, PF 0.65 — 22.0% win rate on all three coins, -$62.0% combined MaxDD; pullback entries fire constantly into chop |
| stochastic_divergence | Slow stoch %K(14,3) regular + hidden divergence vs 5-bar pivots | Loser: $-4,160 combined, 747 trades, PF 0.86 — best win rate in the batch (47.1%) but losers outweigh winners; only HYPE green (+$248, noise) |
| wolfe_wave | Bill Wolfe 5-point wave, entry on close back above the 1-3 line, EPA 1-4 line target | Loser: $-2,075 combined, 163 trades, PF 0.74 — BTC the only green coin (+$296); ETH drives the loss |
| three_drives_pattern | Three Drives harmonic (0.618/0.786 pullbacks, 1.272/1.618 extensions, symmetry-gated) | Zero trades: $0.00 — the full pattern never completed; 5 near-misses all failed the drive-length symmetry check. Untestable as specified |
| five_zero_pattern | Carney 5-0 harmonic (AB 1.13-1.618x XA, BC 1.618-2.24x AB, D = 50% of BC) | Thin winner: +$61.57 combined, 38 trades, PF 1.09 — 65.8% win rate, +$1.62/trade expectancy; more noise than edge |
| megaphone_pattern | Broadening formation: 3 higher highs + 3 lower lows, breakout of the expanding boundary | Zero trades: $0.00 — the full pattern never completed; 9 alternating sequences on BTC failed the 0.5x ATR per-swing expansion bar. Untestable as specified |
| rounding_bottom | 60-bar saucer, neckline breakout + volume confirmation (rounding-top mirror for shorts) | Loser: $-10,429.62 combined, 490 trades, PF 0.50 — all three coins lose, 23.7% win rate, 72% of exits are stops |
| belt_hold_pattern | Nison belt hold (open on the extreme, body >= 60% of range) with trend context | Loser: $-1,184.82 combined, 556 trades, PF 0.95 — ETH wins (+$1,297) but BTC (-$2,316) gives it back; effectively breakeven-to-negative |
| shooting_star_pattern | Shooting star (short) / inverted hammer (long), upper/lower shadow >= 2x body | Breakeven scratch: +$12.45 combined, 120 trades, PF 1.00 — HYPE +$473 offset by BTC/ETH losses; noise around zero |
| volume_weighted_macd | MACD(12,26,9) on 20-bar volume-weighted price + SMA(50) trend filter | Loser: $-1,168.99 combined, 201 trades, PF 0.88 — BTC 19.1% win rate drives the loss; MACD cross fires late |
| fractal_dimension_index | Ehlers FDI(30): trade SMA(20) crosses only while FDI < 1.4 (trending) | Big loser: $-8,840.51 combined, 801 trades, PF 0.61 — worst MaxDD in the batch (-32.3% combined); the FDI filter does not keep the system out of losing crosses |

## Empirical direction (batch 28)

Combined batch print: -$46,204.73 across 5,585 trades. No clean winners:
one thin winner (five_zero_pattern +$61.57 on 38 trades), two breakeven
scratches (wilder_volatility_stop -$0.75, shooting_star_pattern +$12.45),
two zero-trade untestables (three_drives_pattern, megaphone_pattern —
both geometric patterns whose full form never completes on 1h crypto),
and seven losers. The batch's lesson is the mirror of batch 27's: the
failure mode is no longer churn alone — it is pattern rarity plus
pullback-entry failure. Geometric/harmonic patterns either never fire
(three drives, megaphone) or fire so rarely their results are noise
(5-0: 38 trades in 7.5 months). The one big loss, ema_pullback
(-$18,418, -$62.0% combined MaxDD), shows the classic pullback trap:
entries trigger on every dip into chop and the EMA(20) exit comes too
late. The FDI experiment (-$8,841) shows a regime filter that cannot
tell a real trend from a noisy SMA cross is worse than no filter.
Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via
the API before building; no duplicates. Backtest numbers were re-run
by the coordinator on the final shipped code and corrected where
builders had mixed the summed-curve final with the closed-trade sum
(rounding_bottom, belt_hold_pattern) or shipped a geometrically
impossible exit (five_zero_pattern: the brief's 38.2% C-to-D exit sat
below the entry and exited 37/38 positions immediately; corrected to
the standard 38.2% retracement of the BC leg from B, as-specified
numbers -$214.27 preserved in its CALIBRATION.md).
## Batch 29 — 2026-11-07

| Strategy | Mechanism | Combined result |
|---|---|---|
| cyber_cycle | Ehlers Cyber Cycle (alpha 0.07), trade Signal crossing its 1-bar delay | Worst in batch: $-11,891 combined, 1,721 trades, PF 0.79 — the Signal cross fires on nearly every wiggle; 33.0% win rate, -46.3% combined MaxDD |
| rsi2_system | Connors RSI(2) ≤5 / ≥95 with SMA(200) filter, exit on close past SMA(5) | Loser: $-4,409 combined, 377 trades, PF 0.56 — 54.1% win rate but avg loss dwarfs avg win; the daily-bars setup does not transfer to 1h crypto |
| dema_cross | DEMA(12) vs DEMA(26) cross | Near breakeven: $-1,318 combined, 967 trades, PF 0.97 — only strategy with a winning coin (HYPE +$2,934, PF 1.19); 686/967 exits are stops |
| macd_zero_line | MACD(12,26,9) line crossing zero | Loser: $-1,592 combined, 594 trades, PF 0.94 — HYPE green (+$918) but BTC/ETH drag it under; 505/594 exits are stops |
| bollinger_breakout | BB(20,2) squeeze (bandwidth lowest 15% of 50 bars) then close outside band | Loser: $-2,822 combined, 567 trades, PF 0.79 — breakouts snap back inside; the close-back-inside exit cuts 87% of trades at a small loss |
| williams_fractals | 5-bar fractal breakout + Alligator (lips>teeth>jaw) filter | Loser: $-5,153 combined, 582 trades, PF 0.80 — red on all three coins; the Alligator filter does not save fractal breaks on 1h |
| one_two_three_reversal | Joe Ross 1-2-3: close beyond point 2, exit below point 3 | Loser: $-2,678 combined, 665 trades, PF 0.91 — HYPE thin green (+$285); 591/665 exits are stops |
| andrews_pitchfork | Pitchfork lower/upper-parallel bounce, target the median line | Loser: $-7,131 combined, 794 trades, PF 0.78 — worst by Sharpe (-3.16); red on all three coins, -25.1% combined MaxDD |
| fibonacci_retracement | Pullback into the 38.2–61.8% golden zone + signal candle, target old high | Loser: $-6,823 combined, 530 trades, PF 0.70 — worst Sharpe in batch (-3.88); ETH/HYPE both worse than -$2,600 |
| floor_pivots | Classic floor pivots from trailing 24 bars: break R1/S1 on volume, target R2/S2 | Only winner: +$1,134 combined, 273 trades, PF 1.09 — HYPE carries it (+$1,667, Sharpe 1.64); BTC red (-$1,091); 201/273 exits are stops |
| morning_star_pattern | Morning/evening star 3-candle reversal with SMA(50) trend filter | Loser: $-697 combined, 148 trades, PF 0.91 — fewest trades in batch; only 11/148 exits on the opposite star, the pattern rarely follows through at 1h |
| chaikin_oscillator | Chaikin Oscillator EMA(3)−EMA(10) of ADL, zero cross + SMA(50) filter | Heavy loser: $-9,414 combined, 1,003 trades, PF 0.70 — red on all three coins; raw zero crosses whipsaw on 1h noise |

## Empirical direction (batch 29)

Combined batch print: -$52,794 across 8,221 trades. One winner
(floor_pivots +$1,134, HYPE-carried and lopsided), one near-breakeven
(dema_cross -$1,318, PF 0.97), ten losers. The batch's lesson is that
the failure mode has converged: whatever the entry trigger — cycle
cross, oscillator zero cross, fractal break, Fib zone, pitchfork
bounce — 1h crypto hands back the same profile, ~30–35% win rate with
losers outweighing winners and 60–90% of exits landing on the 2xATR
stop. The two exceptions are instructive in opposite directions:
floor_pivots wins with the FEWEST trades of any breakout system (273)
and the tightest MaxDD (-6.4%), while cyber_cycle loses the most with
the MOST trades (1,721) — churn, not selectivity, is what kills these
systems. RSI(2) is the cleanest falsification of a famous rule: 54.1%
win rate, PF 0.56 — the bounce is real and still loses money because
the losers are 2–3x the winners. Per-coin detail lives in each
strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via
the API before building; no duplicates. Backtest numbers were re-run
by the coordinator on the final shipped code on the fixed window
(t in [1773525600000, 1794060000000), last completed bar 13:00 UTC
2026-11-07; BTC/ETH 5,704 bars, HYPE 5,702) and corrected where the
builders' standard-runner numbers included the partial 14:00 UTC bar
(dema_cross HYPE 315→314 trades, bollinger_breakout HYPE 211→210
trades, plus 0.01 Sharpe rounding on four rows). No spec corrections
were needed — all twelve briefs were geometrically implementable as
written. No parameters were tuned to PnL.

## Batch 30 — 2026-11-08

| Strategy | Mechanism | Combined result |
|---|---|---|
| narrow_range_breakout | Toby Crabel NR7: narrowest range of 7 bars, breakout of the setup bar's high/low within 24 bars, SMA50>SMA200 filter | Worst in batch: $-18,467 combined, 1,367 trades, PF 0.56 — setups recur every few bars so levels stay armed almost constantly; 23.3% win rate, -61.9% combined MaxDD, worst Sharpe in batch (-7.14) |
| volume_profile_poc | Rolling 168-bar volume profile POC (24 bins, 70% value area); pullback to POC from above, target VAH | Heavy loser: $-14,063 combined, 982 trades, PF 0.53 — the dip condition (low within 0.5xATR of POC) is nearly always true near POC, so it fires on almost every close back across it; Sharpe -9.20, worst in batch |
| sma_rsi_pullback | Pullback to SMA(50) in a SMA50>SMA200 trend with RSI(14) 40–55, entry on close back above SMA(50) | Near breakeven: $-879 combined, 329 trades, PF 0.94 — closest to breakeven in batch; ETH marginally green (+$102, PF 1.02), HYPE red (-$843); 216/329 exits are stops |
| outside_bar_reversal | Outside bar (h>prev h, l<prev l) closing in the outer third, prior trend + volume above average | Loser: $-1,656 combined, 286 trades, PF 0.86 — HYPE green (+$872, PF 1.21) but BTC/ETH drag it under; 33.9% win rate |
| three_white_soldiers | Three consecutive long-bodied bullish candles (open inside prev body, wick ≤25%, body ≥0.5xATR) after a downtrend | Untestable: 0 trades on all three coins — the four-way conjunction three bars running never occurs in 5,223 bars; 169 qualifying bullish candles exist but zero runs of three |
| dark_cloud_cover | Dark cloud cover (bar 2 opens above bar 1 high, closes below midpoint) + piercing-pattern mirror | Untestable: 1 trade total (HYPE long, +$416) — the gap condition is the binding constraint: bar 2 opening above bar 1's high happened twice in 5,223 BTC bars; 24/7 crypto has no session gaps |
| tweezer_reversal | Tweezer top/bottom: two bars with near-equal highs/lows (within 0.1xATR), second bar reversing | Loser: $-998 combined, 442 trades, PF 0.94 — ETH (+$555) and HYPE (+$238) both green, BTC (-$1,791) drags it under; 30.1% win rate |
| rising_three_methods | Rising/falling three methods: long bar-1 candle, three small inside candles, breakout close past bar-1 extreme | Untestable: 1 trade total (ETH long, +$40) — exactly 1 entry signal in ~15,600 bars; the 5-bar structure essentially never completes on 1h crypto |
| stochastics_fast | Fast %K(14)/%D(3) cross from the 80/20 zones with SMA(200) trend filter | Loser: $-2,055 combined, 273 trades, PF 0.69 — red on all three coins; 238/273 exits are signal exits, the crosses reverse too fast to develop |
| adx_di_cross | Wilder +DI/−DI cross with ADX>25 and rising and DI spread ≥5 | Nominal winner: +$476 combined, 8 trades, PF 2.41 — meaningless at n=8; the filter is extremely restrictive on 1h crypto and all profit is 3 HYPE wins |
| ema_ribbon | EMA 8/13/21/34/55 full alignment on first-alignment bar with spread >0.2% | Loser: $-1,778 combined, 452 trades, PF 0.91 — HYPE green (+$1,245, PF 1.19) but BTC/ETH red; entering on the first-alignment bar buys after the move has run; 320/452 exits are stops |
| bollinger_rsi_combo | Bollinger (20,2) band touch + RSI(2) extreme (<10/>90), entry on recovery close back inside the band | Loser: $-6,130 combined, 581 trades, PF 0.71 — 54.6% win rate everywhere yet red on all three coins; average losers dwarf winners, the 2xATR stop takes full losses while the mid-band exit caps winners |

## Empirical direction (batch 30)

Combined batch print: -$45,095 across 4,722 trades. No genuine winner: the three nominally green rows are adx_di_cross (+$476, 8 trades), dark_cloud_cover (+$416, 1 trade) and rising_three_methods (+$40, 1 trade) — all too thin to be edges. Three strategies are effectively untestable as specified on 1h crypto: three_white_soldiers (0 trades), dark_cloud_cover and rising_three_methods (1 trade each). The pattern is the same one batch 28's geometric patterns showed — multi-bar candle structures with strict conjunctions (three-in-a-row, gap opens, five-bar sequences) essentially never complete on 1h crypto bars, and the gap-based dark cloud cover fails outright because 24/7 crypto has no session gaps. The two heaviest losers share a different failure: narrow_range_breakout (-$18,467) and volume_profile_poc (-$14,063) both fire on conditions that are nearly always true (NR7 setups recur every few bars; any pullback sits within 0.5xATR of POC), so they trade the chop at full frequency with 23–28% win rates and -47% to -62% MaxDD. Bollinger+RSI(2) is the cleanest falsification of a famous combo: 54.6% win rate, PF 0.71 — the bounce is real and still loses money because losers run far past winners. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1792328400000), 2026-03-14 22:00 UTC → 2026-10-18 13:00 UTC; BTC/ETH 5,223 bars, HYPE 5,221) and matched every builder's numbers exactly — no corrections needed. No parameters were tuned to PnL.

## Batch 31 — 2026-11-09

| Strategy | Mechanism | Combined result |
|---|---|---|
| gann_square_nine | Gann Square of Nine: sqrt-price 45° ladder, cross above/below nearest level within 0.5% of prior close | Worst in batch: $-16,193 combined, 3,027 trades, PF 0.60 — ladder spacing ~0.18% on BTC so it churns ~every 3rd bar; a 0.18% target vs 0.11% round-trip fees leaves nothing; -95.1% BTC MaxDD |
| linear_regression_slope | LinReg(20) OLS slope, entry on slope sign flip with R² ≥ 0.5 | Untestable: 0 trades on all three coins — R² ≥ 0.5 demanded on the exact bar the 20-bar slope flips, but a window straddling a reversal has a poor fit by construction (max R² at any BTC turn 0.265); the briefed rule can essentially never fire |
| time_segmented_volume | Worden TSV(18) = Σ (close − close[1]) × volume, cross of zero | Loser: $-5,396 combined, 1,469 trades, PF 0.88 — HYPE nominally green (+$144, PF 1.01) but BTC (-$5,011) drags it under; 30.9% win rate |
| market_profile_tpo | TPO value area (price-time, 168-bar, 24 bins, 70% VA); breakout above VAH / below VAL | Only nominal winner: +$1,789 combined, 368 trades, PF 1.10 — thin (Sharpe 0.71), carried by HYPE/ETH while BTC lost money; all 368 exits hit the ATR stop/trail, so the opposite-VA-break exit never fired |
| chikou_span_cross | Ichimoku Chikou: close crossing close 26 bars ago | Loser: $-10,842 combined, 1,542 trades, PF 0.74 — 26-period momentum cross whipsaws relentlessly on 1h crypto; 28.7% win rate, -39.5% MaxDD |
| jurik_ma_trend | Jurik MA(14, phase 50) public recursive approximation; cross + rising | Loser: $-13,555 combined, 1,815 trades, PF 0.64 — JMA price cross is a whipsaw machine; low-lag smoothing doesn't help; worst Sharpe in batch (-5.50) after gann |
| mesa_adaptive_ma | Ehlers MAMA/FAMA (Hilbert quadrature, instantaneous period) cross | Loser: $-793 combined, 701 trades, PF 0.97 — closest to breakeven in batch; 561/701 exits are stops |
| smma_cross | Wilder SMMA(9) vs SMMA(21) cross | Breakeven: +$144 combined, 422 trades, PF 1.01 — expectancy $0.34/trade, no edge; ETH -$1,759 vs BTC/HYPE gains is inconsistent |
| wma_cross | WMA(9) vs WMA(21) cross | Loser: $-1,877 combined, 1,131 trades, PF 0.96 — 1,131 whipsaw trades, fees $9,346 |
| td_rei | DeMark REI, 5-bar sum with A/B overlap gate; cross above -60 / below +60 | Heavy loser: $-14,474 combined, 1,706 trades, PF 0.71 — REI whipsaws across ±60 ~7×/day across coins on 1h bars; the daily-bar oscillator fires far too often hourly |
| tenkan_kijun_cross | Ichimoku Tenkan(9) crossing Kijun(26) | Loser: $-3,105 combined, 863 trades, PF 0.91 — mild loser everywhere; 74% of exits are stops; HYPE near breakeven (-$229) |
| kumo_twist | Senkou A crossing Senkou B, spans unshifted (causal) | Loser: $-1,381 combined, 480 trades, PF 0.94 — mildest loser of the batch; HYPE nominally green (+$174); 86% of exits are stops |

## Empirical direction (batch 31)

Combined batch print: -$65,682 across 13,524 trades — the worst batch by dollars so far, and the highest trade count. No genuine winner: the two nominally green rows are market_profile_tpo (+$1,789, PF 1.10, thin) and smma_cross (+$144, PF 1.01, breakeven). One strategy is untestable as specified: linear_regression_slope (0 trades — the R² ≥ 0.5 gate on the exact slope-flip bar can essentially never fire). Two spec corrections surfaced: td_rei ships the canonical 5-bar REI summation (the brief's "8-bar window" is the data lookback, not the sum window); gann_square_nine read "level within 0.5% of price" as within 0.5% of the prior close, which makes trade frequency mostly a function of coin price. The pattern across the batch is the same as ever: fast MA/oscillator crosses on 1h crypto (chikou, jurik, td_rei, gann) churn at 500–3,000 trades with 24–40% win rates and -25% to -55% MaxDD, and the ATR stop/trail does most of the exiting — mesa_adaptive_ma, tenkan_kijun_cross and kumo_twist all exit 74–86% of trades on stops, and market_profile_tpo 100%. The two closest-to-breakeven systems (smma_cross, mesa_adaptive_ma) are the slowest ones in the batch. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1794232800000), 2026-03-14 22:00 UTC → 2026-11-09 13:00 UTC; BTC/ETH 5,752 bars, HYPE 5,750) and matched every builder's numbers exactly — no corrections needed. No parameters were tuned to PnL.

## Batch 32 — 2026-11-10

| Strategy | Mechanism | Combined result |
|---|---|---|
| clenow_trend | Clenow trend following: EMA(1200)/EMA(2400) filter, new 1200-bar high/low in trend direction, 3x ATR(720) trail | Loser: $-644 combined, 17 trades, PF 0.33 — slowest system in batch; all 17 trades die on the 3x ATR trail; HYPE 1 win in 11 |
| fisher_acd | Fisher ACD: UTC-day opening range (first 1h bar), A-up/down at ±0.5xATR, C levels at ±1.5xATR, daily-pivot filter | Heavy loser: $-15,495 combined, 1,242 trades, PF 0.66 — single-1h-bar OR is far too narrow; A-points cross on most days, 73.5% of exits are stops; -63.0% BTC MaxDD |
| sperandeo_2b | Sperandeo 2B: new 20-bar high/low, 5–8 bar pullback, breakout bar, close back past the breakout bar's extreme | Loser: $-1,522 combined, 64 trades, PF 0.53 — 63/64 trades die on the ATR stop; the 10x ATR target was never hit on any coin |
| chande_dmi | Chande Dynamic Momentum Index: RSI with volatility-adaptive lookback TD = clamp(14/Vi, 5, 30); 30/70 crosses | Loser: $-7,778 combined, 1,053 trades, PF 0.82 — 30/70 crosses mean-revert into running trends; 64% of exits are stops |
| intraday_momentum_index | Chande IMI(14): RSI on open-to-close moves; 30/70 crosses | Loser: $-5,621 combined, 801 trades, PF 0.84 — 544/801 trades die on the ATR stop; 30/70 crossings mark intraday extremes that keep extending |
| volume_zone_oscillator | Khalil VZO(14): EMA of close-signed volume / EMA of volume; EMA(60) + ADX>18 trend context; -40/+40 and zero crosses | Loser: $-9,567 combined, 919 trades, PF 0.63 — 21.9% win rate, worst in batch; 634/919 exits are signal exits — the VZO cross back through 0 fires almost as soon as the entry cross does |
| bw_market_facilitation_index | Bill Williams BW MFI = (h−l)/v; squat-bar (MFI down, volume up) range breakout within 5 bars + EMA(20) filter | Worst in batch: $-19,687 combined, 3,016 trades, PF 0.65 — squats are ~1/3 of all 1h bars so it fires ~1,000 signals per coin; $13,842 in fees; loses before fees too (-$5,845 gross) |
| polarized_fractal_efficiency | Hannula PFE(10, EMA 5): straight-line vs path efficiency, signed; zero cross after a ±30 extreme | Loser: $-6,265 combined, 1,213 trades, PF 0.84 — 723/1,213 exits are signal exits, so the entries themselves are usually wrong; 30.3% win rate |
| initial_balance_breakout | Steidlmayer Initial Balance: first UTC hour's high/low; closed-bar break, 1x IB extension target, one trade/day | Loser: $-5,606 combined, 712 trades, PF 0.64 — ~1 trade/day; 655/712 exits are signal exits, first-hour breakouts get reclaimed inside the day far more often than they extend |
| connors_double_sevens | Connors Double 7s: daily 7-day-low close above SMA(200), exit on 7-day-high close; long-only, no stop in the original | Loser: $-232 combined, 10 trades, PF 0.46 — the 4800-bar warmup leaves ~40 eligible days; buying 7-day lows in the Oct–Nov downtrend caught falling knives; 4/10 exits were stops (see note) |
| pocket_pivot | Morales/Kacher pocket pivot: up bar whose volume beats every down-day volume of the prior 10 days, EMA(240)>EMA(1200), not extended | Nominal winner, inconclusive: +$263 combined, 5 trades, PF 1.95 — BTC 0 trades (its only signal fired before the 1250-bar warmup); all 5 trades exited on the ATR stop; volume test is the binding constraint (42–58 qualifying bars per coin) |
| weis_wave | David Weis wave: 1.5xATR swing reversal, cumulative volume per wave; new-wave entry when the completed wave's volume < 85% of the prior wave | Loser: $-9,072 combined, 927 trades, PF 0.73 — the 1.5xATR swing flips waves constantly on 1h crypto and the volume filter isn't selective enough |

## Empirical direction (batch 32)

Combined batch print: -$81,225 across 9,979 trades — the worst batch by dollars so far (batch 31: -$65,682) and the second-highest trade count. No genuine winner: the only nominally green row is pocket_pivot (+$263, 5 trades — inconclusive, not an edge). The batch is a tour of published-system ports failing on 1h crypto for three distinct reasons: (1) frequency — bw_market_facilitation_index (3,016 trades) and fisher_acd (1,242) fire on conditions that recur constantly on hourly bars, and the fee bill ($13,842 / $6,887) alone buries them; (2) timeframe mismatch — clenow_trend (17 trades) and connors_double_sevens (10 trades) are daily-scale systems starved by the 8-month window, and initial_balance_breakout's first-hour range is one 1h bar wide; (3) oscillator mean-reversion — chande_dmi, intraday_momentum_index, volume_zone_oscillator and polarized_fractal_efficiency all lose with 22–42% win rates, the 30/70 and zero crosses firing into trends that keep running. The two spec corrections surfaced: clenow_trend's briefed entry (close == the rolling 1200-bar high of `h` including the current bar) is degenerate — close ≤ high on every bar, so it fired 0 times in 17,323 bars; shipped version uses the standard Donchian definition (close above the PRIOR 1200 bars' high). connors_double_sevens' 10x ATR stop was expected to be inert but fired on 4/10 exits — the stop is 10x the *hourly* ATR while positions are held for days, and multi-day drift in the downtrend exceeded it. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1794315600000), 2026-03-14 22:00 UTC → 2026-11-10 13:00 UTC; BTC/ETH 5,775 bars, HYPE 5,773) and matched every builder's numbers exactly — no corrections needed. The first coordinator re-run pass used positional index alignment for the combined equity curve and produced slightly different combined Sharpes; the timestamp-aligned re-run (the batch-31 convention: reindex each coin's curve to the union of timestamps, forward-fill, leading gaps at $10k) reproduced every builder's combined Sharpe and MaxDD exactly.

## Batch 33 — 2026-11-11

| Strategy | Mechanism | Combined result |
|---|---|---|
| rwi | Chande & Kroll Random Walk Index: RWI-high/low(14) vs the 1.0 threshold | Loser: $-6,388 combined, 1,641 trades, PF 0.88 — the 1.0 level fires ~500×/coin on 1h bars; BTC -$5,848 (MaxDD -60.7%), HYPE the only green coin (+$1,475) |
| voss_predictive_filter | Ehlers Voss Predictive Filter (period 20, predict 3) crossing the 2-pole band-pass, ADX(14)<25 gate | Loser: $-6,523 combined, 1,322 trades, PF 0.84 — red on all three coins; the 20-bar cycle doesn't persist on hourly bars and the ADX gate doesn't save it |
| ehlers_early_onset_trend | Ehlers Early Onset Trend / Quotient Transform (K1=0.85, K2=0.40 zero crossings) | Near breakeven: $-502 combined, 399 trades, PF 0.97 — closest to breakeven in batch; HYPE +$2,119 (Sharpe 1.56) vs BTC/ETH red; 352/399 exits are ATR stops, the quotient exit almost never acts |
| ehlers_rsi | Ehlers RSI: Wilder RSI(14) on SuperSmoother(10)-filtered closes, 30/70 crosses | Loser: $-2,783 combined, 613 trades, PF 0.90 — best win rate in batch (42.1%) and still red; smoothed mean-reversion catches falling knives |
| connors_cumulative_rsi | Connors Cumulative RSI: cumsum of RSI(2)-50, long above -100 / short below +100, exit at 0 | Nominal winner, thin: +$539 combined, 89 trades, PF 1.21 — 61.8% win rate but ETH -$398 (PF 0.72); 89 trades is not an edge claim |
| supertrend_ema_filter | Supertrend(10, 3.0) with an EMA(200) regime filter | Nominal winner, HYPE-carried: +$1,205 combined, 246 trades, PF 1.10 — BTC/ETH -$769/-$773, HYPE +$2,748; 243/246 exits are stops, the signal exit is nearly dead |
| macd_vwap_combo | MACD(12,26,9) cross with a UTC-day VWAP regime filter | Loser: $-3,655 combined, 1,054 trades, PF 0.91 — ~350 trades/coin, BTC MaxDD -45.2%; fees $7,676 alone exceed the loss; HYPE +$2,830 is the lone green coin |
| bollinger_w_bottom | Bollinger W-bottom / M-top: %B-divergent second low, entry on close back above the middle band | Loser: $-743 combined, 419 trades, PF 0.95 — BTC -$2,387 (PF 0.61); the pattern fires ~1/41 bars, far too permissive vs Bollinger's discretionary W |
| tema_cross | TEMA(9)/TEMA(21) cross, no regime filter | Worst in batch: $-10,514 combined, 1,731 trades, PF 0.82 — unfiltered 9/21 cross whipsaws ~2–3x/day/coin; fees $11,261; BTC -$6,150 (Sharpe -4.47, MaxDD -63.7%) |
| vortex_squeeze | Vortex VI+/VI- cross gated by a Bollinger BandWidth squeeze (lowest 20% of 120 bars) | Loser: $-1,292 combined, 822 trades, PF 0.95 — the squeeze gate cuts trades but doesn't filter losers; roughly breakeven gross, loses to $7,739 in fees; ETH +$1,705 vs BTC -$3,087 |
| donchian_adx | Donchian 20 breakout with an ADX(14)>25 filter, exit on ADX<20 or the opposite breakout | Loser: $-1,653 combined, 340 trades, PF 0.90 — 311/340 exits on the stop, only 29 on signal; ADX>25 selects late entries and breakouts reverse into the stop |
| wilder_volatility_system | Wilder Volatility System: close beyond the prior high/low ± ATR(7) | Only genuine winner: +$3,758 combined, 490 trades, PF 1.16 — HYPE +$2,804 (Sharpe 1.92), ETH +$1,921, BTC -$967; Sharpe 1.20, MaxDD -8.0%; only 9/490 trades ended on the reverse trigger, the rest on the stop/trail |

## Empirical direction (batch 33)

Combined batch print: -$28,551 across 9,166 trades — the smallest dollar loss of any recent batch (batch 32: -$81,225) because trade count fell by ~800 and two systems printed green, but the pattern is unchanged: three nominally green rows, only one with a real sample. wilder_volatility_system (+$3,758, 490 trades, Sharpe 1.20) is the batch's only genuine winner — the Volatility System's ATR(7) breakout filter is the one entry rule in the batch that isn't a cross firing into chop — though even it is carried by HYPE (+$2,804) and ETH (+$1,921) with BTC red, and only 9/490 trades ever reached the reverse trigger, so the shipped result is entry + stop/trail, not the system's own exit logic. supertrend_ema_filter (+$1,205, 246 trades) and connors_cumulative_rsi (+$539, 89 trades) are both HYPE-carried / thin and not edge claims. The two heaviest losers are both fast crosses that fire constantly: tema_cross (1,731 trades, $11,261 in fees) and voss_predictive_filter (1,322 trades) — TEMA's near-zero lag makes 9/21 hug and flip on noise, and the 20-bar Voss cycle doesn't persist on hourly bars. The filtered variants (donchian_adx, vortex_squeeze, supertrend_ema_filter) all show the same lesson as ever: the filter trims frequency without fixing the entry — donchian_adx still exits 311/340 trades on the stop, and vortex_squeeze is breakeven gross before fees. HYPE is positive in 6 of 12 strategies while BTC/ETH lose in the same systems — the window's HYPE trend regime flatters any long-biased or breakout system, so single-coin green prints are artefacts, not cross-coin edge. Spec corrections surfaced: ehlers_early_onset_trend is Ehlers' August 2014 "Quotient Transform" (not a 2016 trigger-line system — two quotients K1=0.85/K2=0.40 traded on zero crossings); connors_cumulative_rsi as briefed (unbounded cumsum, ±100 entries, exit at 0) differs from the published Connors/Alvarez system (bounded 2-reading sum, long-only above SMA200) — shipped as briefed and documented; wilder_volatility_system's trigger uses the current bar's ATR(7) (causal) rather than the previous bar's; voss_predictive_filter's "band-pass line" is the Filt recursion itself (the Wealth-Lab lagging line is the identical 2-pole form). No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; four first picks (td_sequential, mass_index, qstick, camarilla_pivots) already existed on main and were replaced before any code was written. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1794402000000), 2026-03-14 22:00 UTC → 2026-11-11 13:00 UTC; BTC/ETH 5,776 bars, HYPE 5,774) and matched every builder's numbers exactly — no corrections needed.

## Batch 34 — 2026-11-12

| Strategy | Mechanism | Combined result |
|---|---|---|
| keltner_channel_breakout | Keltner EMA(20) ± 2xATR(10) breakout, exit on close back inside the channel | Loser: $-9,671 combined, 762 trades, PF 0.53 — exit-on-close-back-inside is a hair trigger, 598/762 exits on signal; 21.9% win rate |
| stochastic_momentum_index | Blau SMI: ±40 crosses, exit at 0 | Only genuine winner: +$1,687 combined, 275 trades, PF 1.13 — ETH +$1,189 (Sharpe 1.15), HYPE +$1,283, BTC -$785; Sharpe 0.78, MaxDD -6.7% |
| bull_bear_power | Elder Bull/Bear Power one-bar turns vs EMA(13) | Loser: $-22,710 combined, 3,613 trades, PF 0.60 — turns fire on ~every 5th bar; end equity $7,274 on $30k; BTC MaxDD -86.7% |
| swing_failure_pattern | Larry Williams 20-bar failed breakout, close back within 3 bars | Loser: $-11,294 combined, 1,305 trades, PF 0.78 — a rolling 20-bar high on 1h crypto is breached routinely; most "failures" are ordinary hourly noise |
| mama | Ehlers MAMA/FAMA cross (canonical Hilbert period, alpha = 0.5/DeltaPhase) | Near breakeven: $-325 combined, 747 trades, PF 0.99 — ETH +$1,574 and HYPE +$641, BTC -$2,540 is the whole loss; Sharpe 0.08 |
| sinewave | Ehlers SineWave/LeadSine cross (FIR Hilbert transformer, instantaneous phase) | Worst in batch: $-28,512 combined, 9,298 trades, PF 0.57 — Hilbert phase whipsaws on 1h noise, ~1 trade every 2 bars; end equity $1,491 on $30k; MaxDD -95.0% |
| vortex_adx | Vortex VI+/VI- cross with ADX(14)>25 filter | Loser: $-9,995 combined, 884 trades, PF 0.61 — ADX filter doesn't save it; 596/884 exits on signal |
| ergodic_indicator | Blau ergodic / TSI (25/13/7) signal-line cross | Loser: $-7,508 combined, 1,467 trades, PF 0.86 — HYPE +$502 the only green coin; closest to breakeven of the cross systems |
| adx_rsi_combo | ADX(14)>25 filter + RSI(14) 30/70 crosses, exit at 50 | Loser: $-1,867 combined, 308 trades, PF 0.87 — best win rate in batch (42.9%) and still red; ETH +$438 vs HYPE -$1,890 |
| donchian_rsi | Donchian 20 breakout + RSI(14) 55/45 confirmation | Loser: $-3,059 combined, 641 trades, PF 0.90 — 626/641 exits on the stop; the RSI confirmation doesn't filter the losers |
| regression_channel | 100-bar OLS channel ±2σ, mean-reversion at bands, exit at midline | Loser: $-6,277 combined, 482 trades, PF 0.71 — red on all three coins; the band touch itself is the losing entry |
| price_channel_breakout | Donchian 30 breakout, exit on close back across the midline | Loser: $-3,292 combined, 515 trades, PF 0.86 — 481/515 exits on the stop; the midline exit almost never fires |
| macd_histogram | Appel MACD(12,26,9) histogram zero cross | Loser: $-4,343 combined, 1,282 trades, PF 0.91 — HYPE +$1,955 vs BTC -$4,313 (MaxDD -49.5%); 780/1,282 exits on the stop |
| ehlers_instantaneous_trendline | Ehlers Instantaneous Trendline (alpha 0.07) cross | Loser: $-19,660 combined, 2,687 trades, PF 0.66 — near-zero-lag line churns on its own signal, 1,837/2,687 exits on signal; MaxDD -66.8% |

## Empirical direction (batch 34)

Combined batch print: -$126,826 across 24,266 trades — the worst batch by dollars so far (batch 32: -$81,225) and the highest trade count, driven by two churn machines: sinewave (9,298 trades, -$28,512, MaxDD -95.0%) and bull_bear_power (3,613 trades, -$22,710, end equity $7,274 on $30k). Only one winner: stochastic_momentum_index (+$1,687, 275 trades, PF 1.13, Sharpe 0.78) — the batch's only genuine winner, though ETH/HYPE-carried with BTC red, so a modest edge claim at best; mama is near breakeven (-$325, PF 0.99). The batch loses even before fees: $110,320 in fees against a -$16,505 gross. BTC is red in all 14 strategies — every system lost on BTC — while HYPE is green in only 4 of 14 and ETH in 4 of 14, so there is no coin-regime excuse this time; the entries themselves fail. Three distinct failure modes, same as ever: (1) frequency — sinewave, bull_bear_power and ehlers_instantaneous_trendline fire on conditions that recur constantly on hourly bars (1 trade every 2–7 bars per coin) and the fee bill alone buries them ($21,546 / $15,667 / $12,789); (2) hair-trigger exits — keltner_channel_breakout's exit-on-close-back-inside (598/762 exits on signal) and price_channel_breakout's midline exit (34/515) mean the systems never hold a winner long enough to pay for the losers; (3) filters that trim without fixing — vortex_adx, adx_rsi_combo and donchian_rsi all show the same lesson: the ADX/RSI filter cuts frequency but the entry still loses (donchian_rsi exits 626/641 trades on the stop). The one system that works, stochastic_momentum_index, is the one whose ±40 trigger levels are far enough apart to let a move develop before the exit fires — 251/275 exits on the stop/trail, only 24 on the zero-line cross. Spec corrections surfaced: mama's briefed alpha formulas matched no published MAMA — shipped the canonical Ehlers/TA-Lib alpha = FastLimit/DeltaPhase; ergodic_indicator's 25/13/7 lengths are identical to the existing true_strength_index (differs only in signal rule and risk layer); vortex_adx used the spec's EMA(14) ratios though the published formula uses 14-period sums; ehlers_instantaneous_trendline needed a 1e-9-relative cross tolerance to suppress float-noise crosses on flat data; sinewave is a real FIR Hilbert + instantaneous-phase build, distinct from the existing ehlers_sinewave (Even Better Sinewave approximation). No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 14 shipped slugs were diffed against main's live tree via the API before building; eight first picks already existed on main (schaff_trend_cycle, guppy_mma, hull_ma_cross, mcginley_dynamic, laguerre_rsi, obv_trend, frama, key_reversal) and were replaced — the local worktree lags main, so local ls checks are NOT authoritative and must never be used as the dedup check again. The duplicate obv_trend and frama builds were deleted before committing; key_reversal was dropped mid-build and replaced with price_channel_breakout. Two build bugs were caught before numbers were recorded (donchian_rsi's runner was briefly a copy of the adx runner; regression_channel's bands lagged an extra 100 bars from a rolling-std construction) — both fixed and re-run. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1794488400000), 2026-03-14 22:00 UTC → 2026-11-12 13:00 UTC; BTC/ETH 5,823 bars, HYPE 5,821) and matched every builder's numbers exactly — no corrections needed.

## Batch 35 — 2026-11-13

| Strategy | Mechanism | Combined result |
|---|---|---|
| macd_cross | Appel MACD(12,26,9) signal-line cross, exit on the opposite cross | Loser: $-3,940 combined, 1,280 trades, PF 0.92 — classic cross whipsaw, ~430 trades/coin, $9,099 in fees; HYPE +$2,038 the only green coin |
| atr_trailing_stop | LeBeau Chandelier-style ATR(14) 3x trailing stop, regime flip entries | Winner: +$2,383 combined, 706 trades, PF 1.07 — ETH +$1,723 and HYPE +$1,304, BTC -$644; 664/706 exits on the harness stop, so the regime flip is decorative as an exit |
| hidden_divergence | Wilder RSI(14) hidden divergence on 5-bar pivots, exit at RSI 50 | Loser: $-5,927 combined, 497 trades, PF 0.69 — red on all three coins, 26.8% win rate; the RSI-50 exit genuinely fires (217/497), so it loses on its own terms |
| dual_momentum | Antonacci dual momentum: 240-bar absolute + relative momentum across BTC/ETH/HYPE | Nominal winner, thin: +$731 combined, 371 trades, PF 1.07 — HYPE +$1,254 carries it, ETH -$640; PF within noise of breakeven |
| pairs_spread | Gatev et al. pairs: BTC-ETH log spread, rolling 500-bar beta, z ±2 entries, exit at 0 (single $10k spread book) | Loser: $-1,149 combined, 38 trades, PF 0.49 — only 2/38 exits on the z-cross-0 signal; dislocations kept running against the position |
| markov_regime | Hamilton 2-state Gaussian HMM on 1h log returns (fit on first 1000 bars, causal forward filter); EMA cross in calm state, RSI mean reversion in turbulent state | Loser: $-5,636 combined, 465 trades, PF 0.69 — HMM classifies cleanly (vol-separated states) but the attached EMA/RSI systems have no edge |
| garch_volatility | Bollerslev GARCH(1,1) forecast-vol regime filter on 20-bar breakouts (trade only in the 30th–70th vol band) | Loser: $-1,601 combined, 363 trades, PF 0.82 — 326/363 exits on the range-re-entry signal; normal-vol breakouts don't follow through, worst on HYPE |
| grid_trading | Classic 10-level grid on the trailing 200-bar range; long the bottom 20%, short the top 20%, exit at the midpoint (single-position approximation) | Worst in batch: $-21,422 combined, 963 trades, PF 0.45 — MaxDD -71.5%, end equity $8,657 on $30k; 888/963 trades end on the stop, price almost never returns to the midpoint |
| climax_reversal | Wyckoff buying/selling climax: new 20-bar extreme + volume > 2x mean + close in the far third of the range | Only genuine winner: +$2,583 combined, 264 trades, PF 1.20 — ETH +$3,998 (Sharpe 2.73, PF 1.84) carries it, BTC breakeven, HYPE -$1,246; Sharpe 1.21, MaxDD -8.1% |
| volume_spread_analysis | Tom Williams VSA: no-supply / no-demand bars, stopping volume, upthrusts | Loser: $-8,852 combined, 1,124 trades, PF 0.77 — worst by dollars and drawdown (MaxDD -34.4%); the NS/ND bars fire constantly in ranging 1h crypto |
| breaker_block | ICT SMC breaker block: failed order block flips, short/long on the retest | Loser: $-1,501 combined, 189 trades, PF 0.84 — 174/189 exits on the stop; ETH +$82 is noise-level |
| ict_power_of_three | ICT Power of Three / AMD on UTC days: 8h accumulation range, sweep, reclaim + distribution | Loser: $-3,718 combined, 299 trades, PF 0.63 — 205/299 exits on the day-end signal, so the template was genuinely traded; the UTC-hour-block adaptation is the prime suspect |
| smash_day | Larry Williams Smash Day: wide day (range > 1.5x 20-day mean) then inside day, trade the break of the inside range | Loser: $-953 combined, 39 trades, PF 0.49 — only 39 setups in eight months and all 39 die on the stop; BTC PF 0.14 |

## Empirical direction (batch 35)

Combined batch print: -$49,000 across 6,598 trades — the second-worst batch by dollars (batch 34: -$126,826) but on a third of the trade count, so the per-trade loss is worse: -$7.43/trade vs -$5.23 in batch 34. Three nominal winners, two genuine: climax_reversal (+$2,583, 264 trades, PF 1.20, Sharpe 1.21) and atr_trailing_stop (+$2,383, 706 trades, PF 1.07) — both are entry-selectivity stories where the harness stop/trail does the exiting (climax 232/264 exits on stop, ATR-stop 664/706); dual_momentum (+$731, PF 1.07) is HYPE-carried noise. The rest is a catalogue of the same four failure modes: (1) frequency — macd_cross (1,280 trades, $9,099 fees) and volume_spread_analysis (1,124 trades, $8,912 fees) fire on conditions that recur constantly on hourly bars; (2) trending-window mean reversion — grid_trading (-$21,422, MaxDD -71.5%) and pairs_spread (36/38 exits on stop) both buy dips / fade dislocations that keep running; (3) discretionary-pattern ports — breaker_block, ict_power_of_three and smash_day all lose with the pattern genuinely firing, so the failure is the pattern's 1h transfer, not the implementation; (4) regime machinery that classifies well and trades badly — markov_regime's HMM cleanly separates vol states (BTC sigma 0.0025 vs 0.0064) while the attached systems lose on every coin. BTC is red in 11 of 13 strategies (only atr_trailing_stop's BTC loss is small and dual_momentum's BTC is marginally green); HYPE is green in 5 of 13, ETH in 3 of 13. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 13 slugs were diffed against main's live tree via the API before building; no duplicates. The candle cache was refreshed to the window end before building (BTC/ETH 5848 bars, HYPE 5846 in cache). Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1794574800000), 2026-03-14 22:00 UTC → 2026-11-13 13:00 UTC; BTC/ETH 5847 bars, HYPE 5845) and matched every builder's numbers exactly — no corrections needed. Full new test suite: 169 tests green; full strategies package suite: 4004 tests green.

## Batch 36 — 2026-11-14

| Strategy | Mechanism | Combined result |
|---|---|---|
| gonogo_trend | GoNoGo Trend (Alex Cole) weight-of-evidence reconstruction: 5-leg composite score + momentum oscillator (exact vendor formula is proprietary — labeled reconstruction) | Loser: -$7,505 combined, 1,010 trades, PF 0.79 — HYPE +$590 the only green coin; BTC MaxDD -51.4% |
| kase_peak_oscillator | Cynthia Kase Peak Oscillator: KSDI over 10 lookbacks, KaseCD zero cross, PeakOut exits | Loser: -$22,474 combined, 4,015 trades, PF 0.63 — KCD crosses zero every ~4 bars; $17,790 in fees; BTC MaxDD -87.4% |
| dynamic_zone_rsi | Zamansky & Stendahl Dynamic Zone RSI: percentile (12/88 over 70 bars) zones | Loser: -$12,515 combined, 972 trades, PF 0.65 — red on all three coins; BTC MaxDD -56.6% |
| gaussian_filter_trend | Ehlers 4-pole Gaussian filter crossover (P=30 fast / P=10 slow — alpha rises with period, direction corrected, see CALIBRATION.md) | Loser: -$16,257 combined, 2,153 trades, PF 0.72 — $12,012 in fees; worst trade count after Kase |
| renko_brick_reversal | Renko bricks (1.0x ATR) 2-brick reversal | Loser: -$4,571 combined, 245 trades, PF 0.65 — entry structurally late, 205/245 exits on the stop |
| fibonacci_cluster | Fibonacci retracement confluence clusters (38.2/50/61.8 of last 3 swings) | Loser: -$9,709 combined, 961 trades, PF 0.71 — clusters on ~88% of bars, barely filters; BTC MaxDD -46.0% |
| heikin_ashi_delta | Heikin Ashi delta sign-flip momentum | Worst in batch: -$24,193 combined, 4,009 trades, PF 0.60 — HA delta flips every ~8 bars; $15,130 in fees; BTC -90.8% equity |
| cvd_trend | Cumulative Volume Delta (close-location proxy) slope + EMA(50) filter | Loser: -$6,688 combined, 825 trades, PF 0.77 — red on all three coins, HYPE least bad |
| adaptive_supertrend | Supertrend with Choppiness-adaptive ATR multiplier (k 2/3/4) | Nominal winner, noise: +$110 combined, 442 trades, PF 1.00 — HYPE +$3,379 carries it, BTC/ETH red; adaptation barely engages |
| kase_devstop | Cynthia Kase DevStop: two-bar-range stddev band, ratcheted trailing stop as exit | Loser: -$1,800 combined, 1,121 trades, PF 0.90 — DevStop drives exits as designed but the 1.0-sigma band is too tight (~5 flips/day) |
| sine_weighted_ma_trend | Lafferty Sine-Weighted MA(20/40) crossover | Nominal winner, noise: +$700 combined, 488 trades, PF 1.03 — ETH/HYPE green, BTC -$1,919; expectancy +$1.43 vs ~$7.80/trade in fees |
| laguerre_filter_trend | Ehlers Laguerre filter (gamma=0.8) price crossover | Loser: -$6,462 combined, 492 trades, PF 0.61 — 17.7% win rate, worst in batch; filter hugs price, whipsawed out |

## Empirical direction (batch 36)

Combined batch print: -$111,363 across 16,733 trades — the second-worst batch by dollars (batch 34: -$126,826) and -$6.66/trade, between batch 34 (-$5.23) and batch 35 (-$7.43). Zero genuine winners: the two nominal greens, sine_weighted_ma_trend (+$700, PF 1.03) and adaptive_supertrend (+$110, PF 1.00), are both expectancy-under-$1.50 noise against $5–8/trade in fees. The batch loses even before fees: $86,880 in fees against a -$24,483 gross. BTC is red in all 12 strategies, ETH in 11 of 12 (only sine_weighted_ma green), HYPE in 8 of 12 — no coin-regime excuse, the entries fail everywhere. The same four failure modes as ever, with a new fifth: (1) frequency — heikin_ashi_delta (4,009 trades, $15,130 fees) and kase_peak_oscillator (4,015 trades, $17,790 fees) trade ~6x/day/coin on conditions that recur constantly on hourly bars; (2) late entries — gonogo's 5-leg agreement, renko's 2-brick confirmation and fibonacci clusters all enter after the move is spent (renko: 205/245 exits on the stop); (3) daily-bar tools transplanted to 1h — Kase's KCD, the DevStop band and Zamansky's dynamic zones all whipsaw at hourly resolution; (4) regime machinery that classifies well and trades badly — adaptive_supertrend's choppiness adaptation barely engages (k=3.0 on 76–82% of bars); (5) filter math that inverts the signal — the Gaussian filter's alpha rises with period, so the brief's P=10-fast/P=30-slow crossover would have bought tops and sold bottoms (the literal direction also loses, -$14,853). Spec corrections surfaced: gaussian_filter_trend's crossover direction corrected on filter math, not PnL; sine_weighted_ma_trend's attribution corrected to Patrick Lafferty (1999 TASC), not Ehlers; kase_peak_oscillator's warmup 260 → 310 (the rolling-250 percentile window needs 299 bars) and PeakOsc ≥ 0 by construction makes the short-side filter vacuous — the literal spec was shipped and documented rather than inventing an exit; gonogo_trend is a labeled reconstruction, the exact vendor formula being proprietary. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1792328400000), 2026-03-14 22:00 UTC → 2026-10-18 13:00 UTC; BTC/ETH 5,223 bars, HYPE 5,221) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin. Full new test suite: 181 tests green; full strategies package suite: 4185 tests green.

## Batch 37 — 2026-11-16

| Strategy | Mechanism | Combined result |
|---|---|---|
| mcclellan_oscillator | McClellan breadth oscillator: EMA19−EMA39 of RANA (24-bar up/down counts); thrust from ±50 through zero | Loser: -$3,980 combined, 190 trades, PF 0.68 — red on all three coins; worst per-trade in the batch (-$20.95) |
| arms_index | Arms TRIN: (up/down bars) / (up/down volume), 10-bar window; contrarian washout extremes | Loser: -$11,241 combined, 1,299 trades, PF 0.77 — red on all three coins, BTC MaxDD -46.1% |
| demark_pivots | Tom DeMark conditional pivots (R1/S1 from prior 24-bar day), break-and-hold entries | Loser: -$12,665 combined, 1,420 trades, PF 0.60 — worst Sharpe in batch (BTC -7.31, MaxDD -59.2%) |
| jurik_rsx | Jurik RSX (public reconstruction): RSI on JMA-smoothed deltas, cross 50 | Loser: -$7,171 combined, 1,030 trades, PF 0.86 — least-bad of the breadth/oscillator group, still red everywhere |
| fft_dominant_cycle | Rolling FFT (128 bars, Hann) top-3 dominant frequencies, SMA(50) filter | Loser: -$9,840 combined, 986 trades, PF 0.72 — BTC Sharpe -5.20, MaxDD -56.1% |
| wavelet_trend | db4 DWT level-3 approximation slope (pure-numpy, symmetric extension) | Loser: -$18,401 combined, 1,792 trades, PF 0.52 — BTC -72.1%, Sharpe -8.97, MaxDD -72.4% |
| bayesian_changepoint | Adams & MacKay BOCD, hazard 1/100, trade post-change mean direction | Loser: -$403 combined, 55 trades, PF 0.89 — least-bad in the batch; HYPE +$1,109 on 5 trades is noise |
| volatility_quality_index | Stridsman VQI: WMA14 of 10-bar summed signed true-range efficiency | Worst in batch: -$20,285 combined, 3,742 trades, PF 0.84 — $26,297 in fees; BTC -88.6%, MaxDD -90.3% |
| dow_theory_trend | Dow swing structure (HH/HL, 5-bar pivots) + volume, 33–66% pullback entries | Loser: -$2,009 combined, 262 trades, PF 0.85 — HYPE +$469 the only green coin-leg outside BOCD/elliott |
| elliott_wave_count | Strict 5-wave impulse + ABC count (wave-2 38.2–61.8%, wave-3 never shortest) | Break-even noise: -$44 combined, 34 trades, PF 0.95 — strict rules prune nearly everything; BTC +$58, HYPE +$58 (1 trade) |
| schwager_volatility_ratio | Schwager VR = TR / EMA(TR): fade VR > 2.0 wide bars | Loser: -$8,810 combined, 515 trades, PF 0.62 — -$17.11/trade, second-worst per-trade; wide bars keep running |
| prev_day_high_low | Prior UTC-day high/low breakout + 0.1% filter | Loser: -$7,046 combined, 604 trades, PF 0.75 — 29.6% win rate, red on all three coins |

## Empirical direction (batch 37)

Combined batch print: -$101,897 across 11,929 trades — third-worst batch by dollars (batch 34: -$126,826; batch 36: -$111,363) but the worst per-trade yet at -$8.54/trade (batch 35: -$7.43; batch 36: -$6.66). Zero genuine winners and zero green strategies: the least-bad, elliott_wave_count (-$44, 34 trades) and bayesian_changepoint (-$403, 55 trades), are both break-even noise on tiny samples. The batch loses even before fees: $93,028 in fees against a -$8,869 gross. BTC is red in 11 of 12 (only elliott's +$58 on 20 trades green), ETH red in 12 of 12, HYPE red in 9 of 12 (BOCD's +$1,109 on 5 trades, dow's +$469 and elliott's +$58 on 1 trade are the only greens). The failure modes: (1) frequency — volatility_quality_index (3,742 trades, $26,297 fees) and wavelet_trend (1,792 trades, BTC Sharpe -8.97) trade on conditions that recur constantly on hourly bars; (2) breadth proxies that don't transfer — mcclellan (worst per-trade, -$20.95) and arms_index both lose on every coin, the single-asset candle-count proxy carries no breadth signal; (3) cycle machinery — fft_dominant_cycle and wavelet_trend both assume stationary cycles and lose everywhere (wavelet BTC -72.1%, MaxDD -72.4%); (4) discretionary-pattern ports — demark_pivots (BTC Sharpe -7.31, MaxDD -59.2%) and dow_theory_trend lose with the pattern genuinely firing; (5) fade-the-extreme — schwager_volatility_ratio (-$17.11/trade) fades wide bars that keep running. Spec corrections surfaced: mcclellan/arms "after being beyond" read as a prior-10-bar excursion, not a one-bar jump (a literal jump never occurs on 1h bars); jurik RSX implemented from the exact public-reconstruction formula in the Wickra docs, verified against the source page; wavelet DWT switched from a circular to a symmetric-extension filter bank after the wrap discontinuity contaminated the traded value; BOCD kappa0=5, not 1 — at kappa0=1 the 0.5 threshold never fires, verified numerically; dow pullback range frozen at the leg that formed the last swing extreme (otherwise the pullback's own confirmation resets the range to 100% depth); elliott wave-3-shortest checked at wave-4 confirmation, the only implementable point; schwager entries and the PDH midnight-flat exit execute at the next bar's open per the harness, not at the next close / on the midnight bar. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1794924000000), 2026-03-14 22:00 UTC → 2026-11-17 14:00 UTC; BTC/ETH 5,944 bars, HYPE 5,942) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin. Full new test suite: 227 tests green.

## Batch 38 — 2026-11-17

| Strategy | Mechanism | Combined result |
|---|---|---|
| heikin_ashi_macd | Heikin Ashi candles + MACD(12,26,9) on HA close; histogram zero-cross with HA direction (Raisontgh TradingView) | Loser: -$2,501 combined, 1,168 trades, PF 0.95 — HYPE +$2,591 the only green coin; BTC/ETH red, fees $8,758 |
| cci_macd_combo | CCI(14) ±100 crosses confirmed by MACD line vs signal | Loser: -$899 combined, 87 trades, PF 0.75 — most selective in batch; MACD-agreement filter binds, entries land late |
| triple_rsi | RSI(7/14/21) full agreement (all >55 long / all <45 short), exit on any RSI crossing 50 | Worst by dollars: -$11,465 combined, 1,294 trades, PF 0.73 — BTC Sharpe -3.74, MaxDD -40.4%; buys tops, sells bottoms |
| volume_ma_breakout | 20-bar high/low breakout + volume > 1.5x 20-bar mean | Loser: -$5,922 combined, 824 trades, PF 0.84 — fees $6,140 exceed the net loss; 730/824 exits on the stop |
| swing_high_low_breakout | 5-bar pivot HH/HL structure breakout (ascending lows / descending highs) | Loser: -$10,731 combined, 825 trades, PF 0.70 — worst Sharpe in batch (-3.50); ETH -$4,810, PF 0.57 |
| support_resistance_flip | Break-and-retest role reversal: 50-bar pivot levels (≥2 touches), break then retest-hold within 20 bars | Loser: -$8,363 combined, 1,249 trades, PF 0.77 — lowest win rate (23.8%); signal exits outnumber stops — the retest "hold" fails by the next open |
| trendline_breakout | Demark-style trendlines through last two 10-bar pivots, break = cross | Loser: -$8,054 combined, 959 trades, PF 0.79 — 709/959 exits on the stop; trendline breaks chase spent moves |
| supertrend_rsi | Supertrend(10,3) + RSI(14) 50-cross; exit on Supertrend flip | Loser: -$2,431 combined, 488 trades, PF 0.90 — only 36/488 exits on the Supertrend flip; the exit is decorative |
| ichimoku_macd | Ichimoku (9/26/52) cloud + Tenkan/Kijun cross, MACD histogram agreement | Least-bad: -$254 combined, 293 trades, PF 0.98 — HYPE +$936 (PF 1.22) the only winning coin-leg of note; near breakeven, still red |
| adx_ema_trend | EMA(20/50) cross with ADX(14) > 25 and +DI/-DI agreement | Least-bad by dollars: -$573 combined, 76 trades, PF 0.82 — ADX filter too strict for 1h crypto; 69/76 exits on the stop |
| rsi_volume_confirmation | RSI(14) 50-cross + volume > 1.25x 20-bar mean | Loser: -$2,689 combined, 675 trades, PF 0.89 — 26.2% win rate; ETH +$147 is the batch's only green ETH leg |
| donchian_macd | Donchian(20) breakout (previous 20 bars) + MACD histogram agreement | Loser: -$2,837 combined, 711 trades, PF 0.91 — 20-bar breakouts on 1h are mostly false breakouts; MACD does not filter them |

## Empirical direction (batch 38)

Combined batch print: -$56,719 across 8,649 trades (-$6.56/trade), zero genuine winners and zero green strategies — the least-bad, ichimoku_macd (-$254, PF 0.98) and adx_ema_trend (-$573, PF 0.82), are both break-even noise. Unlike batches 36–37 the batch is gross-positive before fees (+$5,598 gross vs $62,318 in fees): the entries roughly break even and the fee schedule does the killing. BTC is red in 12 of 12 strategies, ETH in 11 of 12 (only rsi_volume_confirmation's +$147 green), HYPE in 9 of 12 (heikin_ashi_macd +$2,591, ichimoku_macd +$936, adx_ema_trend +$328 the only greens). The failure modes: (1) frequency — triple_rsi (1,294 trades), heikin_ashi_macd (1,168) and support_resistance_flip (1,249) trade on conditions that recur constantly on hourly bars; (2) late entries — triple_rsi's full-agreement rule, trendline breaks and cci_macd_combo's MACD-agreement filter all enter after the move is spent; (3) confirmation filters that don't filter — volume (1.25x/1.5x), MACD histogram agreement and ADX > 25 all lose with the filter genuinely engaging; (4) retest entries that fail immediately — support_resistance_flip's signal exits outnumber stops, the one-bar hold does not survive to the next open. Spec corrections surfaced: donchian_macd's close-breakout and volume_ma_breakout's exit must use the *previous* N bars — the literal "incl. current bar" reading can never fire (trailing high incl. current is always ≥ close); swing pivots are recorded at the confirmation bar (centre + 2), not the centre bar; trendline breaks are crosses, not levels; ichimoku uses the plotted (displaced) cloud and excludes the Chikou span, which the shared helper computes 26 bars into the future (lookahead). No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1794924000000), 2026-03-14 22:00 UTC → 2026-11-17 14:00 UTC; BTC/ETH 5,944 bars, HYPE 5,942) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin. Full new test suite: 206 tests green.
## Batch 39 — 2026-11-18

| Strategy | Mechanism | Combined result |
|---|---|---|
| stochastic_rsi | StochRSI(14,3,3) %K/%D cross out of <20 / >80 zones (Chande & Kroll) | Worst by dollars: -$17,715 combined, 2,166 trades, PF 0.62 — %K whipsaws across %D several times a day; BTC Sharpe -6.89, MaxDD -69.1% |
| atr_breakout | 20-bar close-range breakout + 0.25xATR buffer, ATR(14) above its 20-bar mean | Loser: -$1,179 combined, 155 trades, PF 0.72 — most selective in batch; breaks mostly fail immediately |
| london_breakout | London session range (00:00–08:00 UTC) breakout, 08:00–12:00 entry window, 16:00 time exit | Loser: -$1,853 combined, 345 trades, PF 0.87 — ETH +$850 the only green coin; no session open exists in 24/7 crypto |
| sfp | Swing Failure Pattern: sweep of a 5-bar pivot + close back inside, volume > 1.5x | Loser: -$8,569 combined, 617 trades, PF 0.64 — the sweep is continuation, not failure; price keeps going through the level |
| choch | Change of Character: close beyond the protected swing + displacement body > 1.5xATR | Least-bad by win rate: -$1,144 combined, 225 trades, PF 0.80 — 42.2% win rate, best in batch; signal exit cuts trades fast but breaks reverse |
| vcp | Volatility Contraction Pattern (Minervini): shrinking pullbacks, pivot breakout on volume | Loser: -$3,058 combined, 180 trades, PF 0.55 — worst expectancy in batch (-$16.99/trade); breakouts close back below the pivot within a few bars |
| two_b | Sperandeo 2B: new 20-bar extreme, pullback, failed retest, close back through the retest bar | Loser: -$1,024 combined, 39 trades, PF 0.51 — most selective failure; 36/39 exits on the stop |
| quasimodo | Quasimodo: HH, break of last HL, failed retest of the left shoulder, close below the shoulder's low | Nominal winner: +$573 combined, 22 trades, PF 1.62 — entire profit is 4 ETH trades (PF 8.29); BTC and HYPE both red; indistinguishable from luck |
| three_bar_triangle | Raschke 3-bar triangle: inside-bar contraction, breakout on 1.25x volume | Loser: -$10,225 combined, 1,134 trades, PF 0.76 — contractions fire constantly on 1h crypto; volume filter does not separate real breakouts |
| supertrend_parabolic | Supertrend(10,3) + PSAR(0.02, 0.2) agreement (price above/below both) | Loser: -$6,231 combined, 937 trades, PF 0.84 — BTC Sharpe -2.06, MaxDD -41.7%; agreement turns on after the move |
| parabolic_adx | PSAR flip gated by ADX(14) > 25 + DI agreement | Loser: -$3,759 combined, 261 trades, PF 0.68 — worst expectancy per trade among trend filters (-$14.40); ADX gate does not save SAR flips |
| bollinger_macd | Lower/upper band tag + MACD cross within 3 bars | Least-bad: -$933 combined, 221 trades, PF 0.88 — 47.1% win rate, best in batch; HYPE +$209 (PF 1.11) the only green HYPE leg; only strategy where signal exits outnumber stops |

## Empirical direction (batch 39)

Combined batch print: -$55,116 across 6,302 trades (-$8.75/trade) — the worst per-trade batch yet (batch 37: -$8.54) and -$55,116 by dollars, slightly better than batch 38's -$56,719. One nominal winner (quasimodo +$573 on 22 trades, all profit from 4 ETH trades) and zero robust winners. The batch loses even before fees: -$14,071 gross vs $41,045 in fees. BTC is red in 12 of 12 strategies, ETH in 10 of 12 (only london_breakout +$850 and quasimodo +$983 green), HYPE in 11 of 12 (only bollinger_macd +$209 green). Failure modes: (1) oscillator whipsaw — stochastic_rsi's %K crosses %D 2,166 times and three_bar_triangle's contractions fire 1,134 times; (2) failed-breakout logic that buys the failure — sfp (-$8,569) and two_b both trade the failed extreme and lose, because on 1h crypto the sweep is usually continuation; (3) structure breaks that reverse — choch's displacement breaks and quasimodo's shoulders both print and then reverse before follow-through; (4) session structure that doesn't exist — london_breakout's 00:00–08:00 UTC range carries no information in a 24/7 market; (5) confirmation filters that don't filter — ADX > 25, volume 1.25–1.5x, and MACD agreement all lose with the filter genuinely engaging. Spec corrections surfaced: PSAR seeded from bar 0 only (seeding from the first two closes would peek at bar 1); london_breakout uses fixed UTC hours (the winter/GMT reading; BST shifts +1h in summer) and close-based entries with the both-sides-break skip judged on wicks; stochastic_rsi's StochRSI falls back to 50.0 when the RSI range collapses to zero on monotonic moves (the oscillator goes blind in trends); two_b's retest check must run before the new-high re-arm check or the retest bar re-arms the pattern; vcp legs update in place when a later low extends the same swing high (otherwise one high + two lows fakes a two-leg chain). No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795010400000), 2026-03-14 22:00 UTC → 2026-11-18 14:00 UTC; BTC/ETH 5,968 bars, HYPE 5,966) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin. Full new test suite: 228 tests green.
## Batch 40 — 2026-11-19

| Strategy | Mechanism | Combined result |
|---|---|---|
| smt_divergence | ICT SMT divergence: BTC makes a new swing low ETH fails to confirm (and mirror), entry on the structure shift | Loser: -$1,452 combined, 288 trades, PF 0.90 — fees $2,916 exceed the loss, gross roughly breakeven; the ETH/BTC book's +$181 is noise |
| judas_swing | ICT Judas swing: Asian-range sweep at the London open, reclaim + structure shift, fade the fakeout | Loser: -$2,153 combined, 105 trades, PF 0.61 — the sweep more often continues than reverses, on all three coins |
| new_york_open | NY open 13:00 UTC first-hour range breakout, 14:00–17:00 entry window, 21:00 time exit | Loser: -$2,854 combined, 628 trades, PF 0.86 — BTC -$2,949 (MaxDD -33.5%) worst; HYPE +$573 is noise; breaks fade into the time exit |
| hurst_exponent_regime | Rolling R/S Hurst (200 bars): H>0.55 trend mode trades EMA crosses, H<0.45 reversion mode fades RSI extremes | Nominal winner: +$587 combined, 256 trades, PF 1.05 — entirely HYPE-carried (+$1,541); mean H ≈ 0.59, so the reversion leg fires on ~1% of bars — effectively trend-only |
| volatility_regime_switch | ATR(14) percentile: >60 Donchian(20) breakout, <40 Bollinger(20,2) fade | Loser: -$6,544 combined, 785 trades, PF 0.80 — fees $5,631 are 86% of the loss; both legs lose |
| turn_of_month | Calendar long: last day of the month through the 3rd day of the next (Lakonishok & Smidt window) | Loser: -$793 combined, 24 trades, PF 0.37 — worst per-trade in batch (-$33.04); every trade dies on the 2xATR stop before the day-3 calendar exit fires once |
| value_area_breakout | Prior-day volume profile (50 bins, 70% value area): two-close acceptance beyond VAH/VAL | Loser: -$6,286 combined, 947 trades, PF 0.80 — fees $6,675 exceed the loss; two-close acceptance fires ~4 trades/day on noise around a single-day level |
| balanced_price_range | ICT BPR: overlap of opposite FVGs within 60 bars, entry on the return into the zone | Nominal winner: +$387 combined, 509 trades, PF 1.02 — entire profit is HYPE (+$3,337); BTC -$3,198 (PF 0.43); fees $4,117 are >10x the profit |
| mitigation_block | ICT mitigation block: failure swing (no new extreme) + structure break, entry on the return to the block | Loser: -$3,516 combined, 411 trades, PF 0.79 — 255/411 exits on the stop; ETH +$210 is flat noise |
| livermore_pivotal | Livermore Market Key: narrow-range consolidation pivot, volume break + low-volume reaction + resumption | Loser: -$502 combined, 116 trades, PF 0.92 — BTC +$367 and ETH +$693 wiped out by HYPE -$1,562; gross roughly breakeven |
| schiff_pitchfork | Schiff pitchfork median-line pullback (anchor at (A+B)/2, not at A) | Worst by dollars: -$13,889 combined, 1,597 trades, PF 0.73 — the Schiff line sits close to price by design, so touches fire constantly; MaxDD -50.2% |
| fibonacci_time_zones | Fib time zones (8/13/21/34 bars after a swing) gating EMA pullback entries | Nominal winner: +$1,349 combined, 128 trades, PF 1.21 — best PF in batch, but HYPE (+$1,358) supplies all of it; BTC loses, ETH flat |

## Empirical direction (batch 40)

Combined batch print: -$35,666 across 5,794 trades (-$6.16/trade). Three nominal winners (fibonacci_time_zones +$1,349, hurst_exponent_regime +$587, balanced_price_range +$387), all thin, all HYPE-carried, zero robust winners. The batch is gross-positive before fees (+$6,068 gross vs $41,733 in fees): the entries roughly break even and the fee schedule does the killing — the same shape as batch 38. BTC is red in 11 of 12 strategies (only livermore_pivotal's +$367 green), ETH green in 6 of 12, HYPE green in 4 of 11 (smt_divergence has no HYPE book). Failure modes: (1) frequency — schiff_pitchfork (1,597 trades), value_area_breakout (947) and volatility_regime_switch (785) trade on conditions that recur constantly on hourly bars; (2) session structure that doesn't exist — judas_swing and new_york_open both lose, the same verdict batch 39's london_breakout gave for London; (3) sweeps continue — judas_swing and mitigation_block both fade the sweep and lose, because on 1h crypto the sweep is usually continuation; (4) calendar effects don't survive the stop — turn_of_month's 2xATR stop kills all 24 trades before the day-3 exit fires once; (5) regime switches that don't switch — Hurst's mean ≈ 0.59 (R/S small-sample bias) keeps hurst_exponent_regime in trend mode 72–75% of bars, so the reversion leg is untested. Spec corrections surfaced: Hurst hysteresis counts only consecutive bars in the *same* new band (a bar in a third band restarts the count); smt_divergence's combined row pools two $10k books ($20k start); value-area consecutive-close streaks reset at each UTC-day boundary; BPR "traded beyond" is a close beyond the zone, not a wick poke; the mitigation block is the L1/H1 centre-bar candle and "never traded through" is enforced on wicks; schiff_pitchfork and fibonacci_time_zones use 10-bar pivots on the window [j−7, j+2] so confirmation at centre+2 stays causal; judas_swing's London window is bars opening 07:00–09:00 with reclaim/shift allowed to the 12:00 deadline; new_york_open's same-day range is NaN before 13:00 (a lookahead leak found in testing). No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795096800000), 2026-03-14 22:00 UTC → 2026-11-19 14:00 UTC; BTC/ETH 5,992 bars, HYPE 5,990) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin. Full new test suite: 199 tests green.
## Batch 41 — 2026-11-20

| Strategy | Mechanism | Combined result |
|---|---|---|
| bollinger_keltner_squeeze | Carter TTM Squeeze: BB(20,2) inside KC(20,1.5xATR), fire + 20-bar momentum-histogram direction | Nominal winner: +$366 combined, 379 trades, PF 1.02 — ETH +$740 the only green coin-leg of substance; Keltner mid is EMA(20), Bollinger mid SMA(20); shipped win does not survive either calibration alternate |
| adaptive_macd | MACD on Kaufman efficiency-ratio adaptive EMAs (fast 2..12, slow 5..26), cross vs 9-bar signal | Loser: -$5,588 combined, 998 trades, PF 0.87 — HYPE +$331 the only green coin; ER=0 on flat stretches, signal EMA seeded from first MACD value |
| heikin_ashi_ema | Heikin Ashi candle direction + EMA(9/21/50) trend filter | Worst by dollars: -$24,287 combined, 2,895 trades, PF 0.51 — BTC MaxDD -90.9%, combined end equity $5,731; entry is a state, not a transition, so it re-enters every qualifying bar (~1 trade per 6 bars per coin) |
| volume_weighted_rsi | RSI(14) on rolling 14-bar volume-weighted typical price; cross out of 30/70, exit at 50 | Loser: -$4,063 combined, 510 trades, PF 0.84 — best win rate in batch (40.0%) still loses; base.rsi fills pre-valid values with 0, WARMUP=40 suppresses the spurious first-value cross |
| vwap_bollinger_bands | UTC-day session VWAP ±2.0 volume-weighted SD bands, ADX(14) < 25 regime filter, exit at VWAP | Loser: -$11,712 combined, 1,078 trades, PF 0.60 — highest win rate in batch (52.3%) and still the second-worst by dollars; wins are small, losses are full stops; 24/7 crypto has no true session open, the UTC-day anchor is the adaptation |
| donchian_ema_filter | Donchian(20) close breakout (prior 20 bars) + EMA(50) trend filter, Turtle 10-bar exit | Loser: -$3,120 combined, 660 trades, PF 0.90 — ETH +$154 is flat noise; the Turtle 10-bar exit almost never fires at 1h horizon (69/660 signal exits) |
| supertrend_macd | Supertrend(10,3) direction + MACD histogram sign agreement | Loser: -$4,574 combined, 896 trades, PF 0.88 — loses on all three coins; Supertrend seeds at the first bar with a valid ATR (bar 9), not bar 0 |
| psar_macd | PSAR(0.02,0.2) flip + MACD line-vs-signal agreement | Loser: -$2,406 combined, 674 trades, PF 0.92 — HYPE +$3,054 (PF 1.25) is the batch's best single coin-leg; BTC/ETH both ~-$2,700; PSAR seeded from bar 0 only |
| ema_vwap_momentum | EMA(9/21) cross + close vs session VWAP, exit on cross-against or close back through VWAP | Loser: -$5,590 combined, 799 trades, PF 0.79 — HYPE +$1,219 the only green coin; the VWAP leash does most of the exiting (489 signal exits vs 310 stops) |
| bollinger_reversion | Bollinger(20,2) band-tag fade, exit at the middle band | Loser: -$17,012 combined, 1,104 trades, PF 0.58 — worst Sharpe in batch (-6.27), MaxDD -57.4%; the tag is continuation, not reversion, on 1h crypto |
| stochastic_macd | Stochastic(14,3,3) %K/%D cross out of 30/70 + MACD histogram agreement | Loser: -$1,258 combined, 97 trades, PF 0.60 — most selective in batch; the cross and the histogram flip miss each other by a bar on most setups, so it rarely fires |
| weekly_pivot_breakout | Prior completed UTC-week high/low breakout (wick levels, close entries), exit on close back inside | Loser: -$16,032 combined, 704 trades, PF 0.43 — worst win rate in batch (18.3%) and worst PF; per-coin losses near-identical (-$5,338/-$5,358/-$5,336); first partial week excluded (levels appear at bar 194) |

## Empirical direction (batch 41)

Combined batch print: -$95,275 across 10,794 trades (-$8.83/trade) — the worst batch by dollars yet (batch 38: -$56,719) and the worst per-trade since batch 39 (-$8.75). One nominal winner (bollinger_keltner_squeeze +$366 on 379 trades, PF 1.02, does not survive calibration) and zero robust winners. BTC is red in 12 of 12 strategies, ETH in 11 of 12 (only donchian_ema_filter's +$154 green), HYPE in 9 of 12 (psar_macd +$3,054, ema_vwap_momentum +$1,219, adaptive_macd +$331 the only greens). Failure modes: (1) state-not-transition entries — heikin_ashi_ema re-enters every qualifying bar and churns 2,895 trades into a -90.9% BTC MaxDD; (2) band-tag fades that buy continuation — bollinger_reversion (-$17,012) and vwap_bollinger_bands (-$11,712) both lose with the highest win rates in the batch (41.9% and 52.3%), the wins are small and the stops are full-size; (3) agreement filters that agree too late — supertrend_macd, psar_macd, stochastic_macd and ema_vwap_momentum all require two indicators to line up and still lose on BTC/ETH; (4) weekly structure that doesn't hold — weekly_pivot_breakout's 18.3% win rate is the lowest of any batch-41 strategy and its PF (0.43) the worst; (5) exits that never fire — donchian_ema_filter's Turtle 10-bar exit fires on 69/660 trades, so the 2xATR stop does the exiting. Spec corrections surfaced: squeeze momentum is first valid at bar 38 (20 bars of x, then a 20-bar regression), not bar 19; Supertrend seeds at the first valid-ATR bar, not bar 0; PSAR seeds LONG from bar 0 only (SAR = low[0], EP = high[0]); weekly levels require a complete 168-bar week; vwap_bollinger_bands' ADX is a global ewm, not session-reset, and is NaN for ~27 bars from window start; volume_weighted_rsi's first genuine RSI value registers as a cross from base.rsi's 0-fill, suppressed by WARMUP=40. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795183200000), 2026-03-14 22:00 UTC → 2026-11-20 14:00 UTC; BTC/ETH 6,016 bars, HYPE 6,014) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin. Full new test suite: 235 tests green.

## Batch 42 — 2026-11-21

| Strategy | Mechanism | Combined result |
|---|---|---|
| donchian_breakout | Donchian(20) prior-bar channel breakout, Turtle 10-bar exit | Loser: -$2,098 combined, 667 trades, PF 0.93 — ETH +$382 the only green coin-leg; 595/667 exits on the harness stop |
| triple_ema_cross | EMA(5/13/50) full alignment + 5/13 cross, exit on cross back | Loser: -$5,244 combined, 539 trades, PF 0.75 — loses on all three coins; alternate 9/21/55 wins +$2,227 on all three (extreme parameter sensitivity, not adopted) |
| obv_breakout | OBV (Granville) vs its prior-20-bar high/low | Loser: -$1,847 combined, 909 trades, PF 0.96 — near breakeven; fees $6,845 exceed the net loss |
| rsi2_connors | Connors RSI(3) <10 long / >90 short, exit at 50 | Loser: -$4,722 combined, 452 trades, PF 0.61 — best win rate in batch (58.0%) and still loses; average losses ~1.5x average wins |
| stoch_rsi_cross | StochRSI(14,14,3,3) %K/%D cross out of 20/80 | Loser: -$14,864 combined, 1,493 trades, PF 0.48 — worst PF in batch; 1,296/1,493 exits are the opposite cross, churns to death on fees |
| macd_histogram_divergence | MACD histogram divergence on confirmed (±2-bar) pivots | Loser: -$2,214 combined, 475 trades, PF 0.90 — thinnest loser; HYPE +$1,012 the only green coin-leg; 318/475 exits on the stop |
| williams_vix_fix | WVF fear-spike flash long / inverted flash short (Larry Williams) | Loser: -$8,284 combined, 1,313 trades, PF 0.83 — gross ≈ -$210 before fees; fees do the killing |
| center_of_gravity | Ehlers CG vs SMA(3) trigger | Loser: -$20,893 combined, 3,657 trades, PF 0.70 — MaxDD -69.9%; assigned weight convention is the reverse of Ehlers' original (documented, not corrected) |
| relative_vigor_index | Ehlers RVI vs 4-bar weighted signal | Worst by dollars: -$25,796 combined, 5,248 trades, PF 0.61 — MaxDD -86.4%, end equity $4,238; negative even before fees (-$8,669 gross) |
| chande_momentum | CMO(14) cross above -50 / below +50 | Loser: -$5,753 combined, 587 trades, PF 0.80 |
| pivot_camarilla | Prior-day Camarilla R3/S3 breakout (factor 1.055 as assigned) | Loser: -$1,523 combined, 250 trades, PF 0.84 — most selective in batch; HYPE +$673 the only green coin-leg |
| accumulation_distribution | Chaikin A/D line vs SMA(20) | Loser: -$16,977 combined, 2,304 trades, PF 0.68 — ~1 trade per 2.6 bars; BTC MaxDD -74.9% |

## Empirical direction (batch 42)

Combined batch print: -$110,216 across 17,894 trades (-$6.16/trade) — the second-worst batch by dollars (batch 34: -$126,826) and the worst by dollars since batch 34; per-trade is better than batch 41 (-$8.83), which remains the worst per-trade. Zero winners of any kind — 12/12 losers, the first all-loser batch (batch 41 had one nominal +$366 winner). Fees total $93,457, 85% of the loss. BTC is red in 12 of 12 strategies, ETH in 12 of 12, HYPE in 10 of 12 (only macd_histogram_divergence +$1,012 and pivot_camarilla +$673 green). Failure modes: (1) oscillator crosses that whipsaw — relative_vigor_index (5,248 trades), center_of_gravity (3,657), stoch_rsi_cross (1,296 of 1,493 exits are the opposite cross); (2) dip-buying in a downtrend window — rsi2_connors posts the batch's best win rate (58.0%) and still loses with PF 0.61, average losses ~1.5x average wins; (3) divergence that doesn't mark turns — macd_histogram_divergence's entries end on the stop 318/475 times; (4) fear-spike fades — williams_vix_fix is gross ≈ breakeven (-$210) and the fees kill it; (5) volume-flow lines that trade constantly — accumulation_distribution fires ~1 trade per 2.6 bars and its BTC leg draws down -74.9%. Spec corrections surfaced: the assigned Camarilla factor 1.055 is ~3.8x the canonical R3 offset (0.275) and ~1.9x R4 (0.55) — implemented as assigned, canonical run as an alternate (loses far more); center_of_gravity's assigned weights (most recent price weight 10) are the reverse of Ehlers' original, so CG moves opposite to price — documented, not corrected; Connors RSI ships RSI(3) of the streak per the brief vs the canonical RSI(2) (canonical alternate loses more); triple_ema_cross's 9/21/55 alternate wins on all three coins while the shipped 5/13/50 loses on all three — extreme parameter sensitivity, not adopted; pivot crosses are judged against the current bar's level so a UTC-day-boundary level jump cannot fire a signal by itself; the Donchian channel excludes the current bar (prior 20 bars only); the Turtle skip rule was not implemented (spec omitted it); MACD divergence is read at the confirmation bar (pivot+2), not the pivot bar. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795269600000), 2026-03-14 22:00 UTC → 2026-11-21 14:00 UTC; BTC/ETH 6,040 bars, HYPE 6,038) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin. Full new test suite: 192 tests green.

## Batch 43 — 2026-11-22

| Strategy | Mechanism | Combined result |
|---|---|---|
| btc_breakout_trend_climber | QuantConnect BTC Breakout Trend Climber: close above 25-day high or upper BB(50, 2.1σ), ATR-staged exits | Nominal winner: +$2,322 combined, 140 trades, PF 1.25 — 94% of profit is HYPE (+$2,175, PF 2.13); BTC -$527 (PF 0.86), ETH +$673; win rate 30.0% |
| oliver_kell_ema_reclaim | Oliver Kell 20-EMA reclaim: cross back above 20 EMA after a 5–19% pullback on quiet volume, above rising 200 SMA | Loser: -$154 combined, 59 trades, PF 0.90 — BTC 0 trades (the 5–19% pullback band never binds on 1h); HYPE -$169, ETH +$15 |
| squeeze_momentum | LazyBear Squeeze Momentum: BB(20,2) inside KC(20,1.5xATR) release + rising positive linreg momentum at its 100-bar low, close above EMA(100) | No trades: 0 combined, 0 trades — the 100-bar momentum-extreme gate (rising + positive + at 100-bar low) never fires on any coin; rules not relaxed |
| cluchanix | ClucHAnix (Freqtrade): Heikin Ashi + BB(40,2σ) + EMA 3/50 + Fisher RSI + ROCR(28/168) gate, exact hyperopt constants | Nominal winner: +$126 combined, 10 trades, PF 1.64 — inconclusive; a 1m scalper ported unscaled to 1h barely fires |
| multi_timeframe_ema_agreement | BotLab filter: 1h EMA(9/21) cross taken only when the 4h EMA(9/21) pair agrees | Nominal winner: +$1,065 combined, 306 trades, PF 1.07 — HYPE-carried (+$1,849); BTC -$1,100, MaxDD -21.1%; ETH +$317 |
| statoasis_rule4_momentum | StatOasis Rule 4: RSI(14)>55 + Stoch %K>50 + Williams %R>-50 + 120h return>1%, fixed 10-bar exit | Worst by dollars: -$2,663 combined, 1,026 trades, PF 0.94 — fees $7,193 = 2.7x the net loss; win rate collapsed from the source's 69.2% SPY-daily to 41.9% |
| minervini_trend_template | Minervini Trend Template: 8-condition SEPA gate + breakout from a tight base | Nominal winner: +$60 combined, 63 trades, PF 1.04 — breakeven noise; ETH +$435 the only green coin-leg of substance; 52-week gate uses the expanding trailing high/low (window < 52 weeks) |
| statoasis_rule5_short_fade | StatOasis Rule 5: RSI(14)>70 + Williams %R>-10 + falling SMA(100), fixed 5-bar exit | Nominal winner: +$315 combined, 44 trades, PF 1.21 — BTC +$781 (70.6% win, PF 3.43) echoes the source's OOS; ETH/HYPE replay its in-sample loss; fees $443 exceed the net profit |
| buyable_gap_up | Morales & Kacher Buyable Gap-Up: open gaps >=0.75xATR(40) above prior close on >=1.5x average volume | Nominal winner: +$1,317 combined, 10 trades, PF 2.63 — inconclusive, thin sample by design (1h gaps are rare in 24/7 crypto); best per-trade in batch (+$131.67) but n=10 |
| funding_fade | Negative-funding fade: long the moment Hyperliquid funding turns negative, 8h hold | Loser: -$878 combined, 548 trades, PF 0.96 — BTC/ETH both negative (Sharpe < -0.8); HYPE +$1,763 alone positive; funding income not modeled (8h leg ~0.01–0.04% of notional vs 0.11% round-trip fees) |
| weekend_momentum | Weekend effect: 168h momentum long/short gated to Fri 00:00 – Sun 23:59 UTC sessions | Nominal winner: +$1,210 combined, 105 trades, PF 1.30 — 35 trades/coin, modestly positive on all three coins; contested anomaly, thin sample; the stateless variant lost -$16,076 on stop-out churn (documented, not shipped) |
| ict_inducement_sweep | ICT sequence: inducement → sweep into the POI → MSS + displacement/FVG → 70.5% OTE entry | No trades: 0 combined, 0 trades — the full sequence never completes: 4 setups reach MSS+displacement, 0 reach the 70.5% OTE retracement within 24 bars; rules not loosened |

## Empirical direction (batch 43)

Combined batch print: +$2,719 across 2,311 trades (+$1.18/trade, PF 1.03) — the first net-positive batch (batches 34–42 were all combined-negative; batch 42: -$110,216). Read it straight: the print is HYPE-dependent, not a turn in the regime. HYPE legs sum +$6,997 while BTC (-$3,491) and ETH (-$787) are both red; seven nominal winners, three losers, two no-trade — and no robust winner among them. Every winner is thin (<=140 trades except multi_timeframe_ema_agreement), HYPE-carried, or both: btc_breakout_trend_climber's +$2,322 is 94% HYPE, buyable_gap_up's +$1,317 is 10 trades, cluchanix's +$126 is 10 trades, minervini_trend_template's +$60 is breakeven noise. Gross +$19,180 before $16,461 in fees — the fee schedule still takes 86% of the gross. BTC is green in 4 of 12 strategies (rule5 +$781, bgu +$540, weekend +$454, cluchanix +$5), ETH in 7 of 12, HYPE in 7 of 10 traded. Failure modes: (1) timeframe ports that don't port — statoasis_rule4_momentum's daily 10-bar hold becomes 1h churn (1,026 trades, $7,193 in fees) and oliver_kell_ema_reclaim's daily 5–19% pullback band never binds on 1h (BTC 0 trades); (2) gates that never fire — squeeze_momentum's 100-bar momentum extreme and ict_inducement_sweep's 70.5% OTE retracement both produce 0 trades, and both were left unloosened rather than tuned into firing; (3) funding fade loses on the price leg — negative funding is not a buy signal on 1h crypto in this window (BTC/ETH Sharpe < -0.8); (4) the HYPE carry repeats — the batch's only reason for printing green is HYPE legs (+$6,997) outweighing BTC+ETH (-$4,278). Spec corrections surfaced: weekend_momentum ships a one-entry-per-weekend state machine (the stateless re-entry variant churns 786 trades to -$16,076); funding_fade's fundingHistory fetch needs 10-day chunks (the API caps at ~500 rows, 30-day chunks silently left ~220h gaps) and hour-floored timestamps; cluchanix's alternative entry path (`ha_close < 0.00799 x lower band`) can never hold for positive prices — implemented as written, not repaired; the ROCR gate threshold 0.54904 is near-dormant because TA-Lib ROCR is a ratio ~1.0; squeeze_momentum's exit is the first momentum downtick, not a threshold cross. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795269600000), 2026-03-14 22:00 UTC → 2026-11-21 14:00 UTC; BTC/ETH 6,040 bars, HYPE 6,038) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PFs computed independently from the aggregated trade frames. Full new test suite: 180 tests green.

## Batch 44 — 2026-11-23

| Strategy | Mechanism | Combined result |
|---|---|---|
| hull_ma_trend | Hull MA(16) trend + HMA(64) filter (Alan Hull, 2005) | Loser: -$17,329 combined, 2,656 trades, PF 0.68 — worst by dollars; BTC MaxDD -71.8%, HYPE -$4,010 the least-bad leg; HMA's speed just means faster whipsaw entries |
| t3_ma_trend | Tillson T3(10, 0.7) + T3(30) agreement | Loser: -$10,456 combined, 1,383 trades, PF 0.74 — loses on all three coins; the lag-reduced EMA stack still crosses late and exits later |
| fisher_transform_trend | Ehlers Fisher Transform 0-cross (10-bar normalization) | Loser: -$15,322 combined, 1,970 trades, PF 0.67 — BTC -$6,752, Sharpe -6.23; the Gaussianized 0-cross fires on noise, not turns |
| ehlers_instantaneous_trend | Ehlers Instantaneous Trendline, alpha 0.07 | Loser: -$16,412 combined, 2,301 trades, PF 0.72 — second-worst by dollars; BTC MaxDD -71.8%; alpha ported unscaled from the daily book |
| keltner_macd_combo | Keltner(20, 1.5) breakout + MACD histogram agreement | Loser: -$8,795 combined, 1,084 trades, PF 0.69 — ~90% of trades exit on the signal within 1–2 bars (close back inside the channel almost immediately); gross -$1,527 before fees, so it loses even at zero fees |
| adx_dmi_trend | Wilder ADX(14) > 25 gate + DI cross | Loser: -$1,360 combined, 278 trades, PF 0.88 — gross +$794 before fees, a no-edge-after-fees system, not a broken mechanism; BTC +$1,609 (PF 1.40) is a single-coin artifact, not corroborated by ETH/HYPE |
| wilder_parabolic_sar | Raw Wilder PSAR(0.02, 0.2) flips, no MACD filter | Loser: -$6,273 combined, 1,466 trades, PF 0.90 — thinnest loser by PF; HYPE -$608 near breakeven; the raw flip system grinds steadily, no blowout leg |
| rsi_ema_pullback | RSI(14) dip below 40 then reclaim, EMA(50) uptrend filter | Inconclusive: -$158 combined, 3 trades — the reclaim gate almost never fires in an EMA(50) uptrend on 1h (BTC 2, ETH 1, HYPE 0); a 3-trade sample is not a verdict on the method; rules not loosened |
| donchian_turtle_breakout | Turtle System 1: 20-bar breakout, 10-bar exit, 2N stop | Loser: -$838 combined, 510 trades, PF 0.97 — thinnest loser by dollars and the closest to a real edge; ETH +$1,006 and HYPE +$46 green, BTC -$1,889; the skip rule was omitted (documented deviation) |
| macd_rsi_divergence | MACD histogram divergence on confirmed (±2-bar) pivots | Nominal winner: +$50 combined, 402 trades, PF 1.00 — exact breakeven noise (gross win $20,657 vs gross loss $20,607); ETH +$921 and HYPE +$1,189 green, BTC -$2,060; not a robust winner |
| stochastic_bollinger | Stoch(14,3,3) %K/%D cross at Bollinger %b extremes | Loser: -$7,816 combined, 815 trades, PF 0.68 — worst expectancy in batch (-$9.59/trade); the double-oversold gate buys continuation, not the turn |
| vwap_session_breakout | UTC-day session VWAP ±1.0 SD breakout, no ADX filter | Loser: -$7,600 combined, 1,232 trades, PF 0.82 — HYPE +$745 the only green leg; the UTC-midnight session anchor is the adaptation, 24/7 crypto has no true open |

## Empirical direction (batch 44)

Combined batch print: -$92,309 across 14,100 trades (-$6.55/trade, PF 0.78) — the fourth-worst batch by dollars (batch 34: -$126,826; batch 42: -$110,216; batch 41: -$95,275) and the second-worst per-trade (batch 41: -$8.83). Batch 43's first net-positive print (+$2,719) does not carry: this batch is back to all-loser except one exact-breakeven (+$50, PF 1.00) and one 3-trade inconclusive. Gross -$4,884 before $87,425 in fees — the fee schedule is ~18x the gross loss, so this batch is a fee story on top of a no-edge story. BTC is green in 1 of 12 strategies (adx_dmi_trend +$1,609 only), ETH in 3 of 12, HYPE in 3 of 12. Failure modes: (1) lag-reduced MAs still whipsaw — HMA, T3, Fisher and Instantaneous Trendline all lose with 1,383–2,656 trades each; removing lag does not remove the chop, it just enters it faster; (2) agreement filters agree too late — keltner_macd_combo's close is back inside the channel on ~90% of trades within 1–2 bars; (3) gates that never fire — rsi_ema_pullback's RSI-reclaim gate produces 3 trades in eight months and was left unloosened; (4) raw PSAR grinds — PF 0.90 but still -$6,273, the flip is the exit and the exit is the loss; (5) the Turtle is the nearest miss — PF 0.97, ETH/HYPE green, and the omitted skip rule is the one documented deviation that could plausibly matter. Spec corrections surfaced: the ADX gate can never fire on a single sustained ramp — the DI cross happens on the first trending bar, before ADX has built above 25, so entries only occur on later crosses inside an already-established trend (Wilder's rules as specified, not a bug); PSAR seeds LONG from bar 0 (SAR = low[0], EP = high[0]) and emits no entry on bar 0 — the first trade is the first genuine flip; the Turtle skip rule was omitted as specified; Fisher/Ehlers alpha 0.07 is ported unscaled from the daily book; base.rsi's 0-fill on flat stretches is suppressed by WARMUP. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795356000000), 2026-03-14 22:00 UTC → 2026-11-22 14:00 UTC; BTC/ETH 6,064 bars, HYPE 6,062) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PFs computed independently from the aggregated trade frames (two 0.1pp rounding diffs in MaxDD/net% display only). Full new test suite: 230 tests green.

## Batch 45 — 2026-11-24

| Strategy | Mechanism | Combined result |
|---|---|---|
| fakey | Nial Fuller Fakey: false break of an inside bar, close back inside the mother range | Loser: -$9,434 combined, 1,135 trades, PF 0.78 — negative gross of fees (-$2,244), no edge before costs; worst expectancy in batch (-$8.31/trade) |
| livermore | Livermore trend system: close above prior 20-bar high with higher swing lows | Loser: -$764 combined, 424 trades, PF 0.96 — thinnest loser by dollars; gross +$2,444 before fees, so the loss is cost-driven; ETH +$801 the only green leg |
| pi_cycle | Philip Swift Pi Cycle Top: long while SMA(111) < 2.0xSMA(350) | No trades: 0 combined — ratio peaked 1.22 vs the 2.0 trigger; untestable on 1h bars, not a bug |
| premium_discount | ICT premium/discount equilibrium: cross the 48-bar range midpoint after a discount/premium touch | Loser: -$1,987 combined, 816 trades, PF 0.94 — HYPE +$1,553 the only green leg; BTC -$2,966 |
| spinning_top | Nison spinning top reversal at 20-bar swing extremes | Loser: -$4,049 combined, 292 trades, PF 0.76 — a small body at an extreme is a pause in a continuing move, not a reversal |
| super_smoother_trend | Ehlers SuperSmoother(10) cross above SuperSmoother(30) | Loser: -$3,826 combined, 1,486 trades, PF 0.93 — gross +$6,302 before fees; HYPE +$3,237 the only green leg |
| three_bar_reversal | Joe Ross 3-bar reversal (hook) | Loser: -$7,688 combined, 982 trades, PF 0.81 — BTC Sharpe -4.70, MaxDD -59.9% |
| two_bar_reversal | Larry Williams 2-bar key reversal | Loser: -$7,382 combined, 1,175 trades, PF 0.84 — gross +$83 before fees, zero edge; HYPE +$212 is noise |
| ut_bot | QuantNomad UT Bot: ATR(10) trailing-stop trend system | Worst by dollars: -$12,325 combined, 2,008 trades, PF 0.81 — chop machine; BTC MaxDD -66.1% |
| heikin_ashi_stochastic | Heikin Ashi trend + Stochastic(14,3,3) cross at extremes | Loser: -$507 combined, 47 trades, PF 0.55 — tiny sample (~1 trade per coin per 5.5 days); long gate nearly shut by construction |
| ichimoku_stochastic | Ichimoku cloud + Tenkan/Kijun + Stochastic cross | Loser: -$2,471 combined, 223 trades, PF 0.49 — worst PF in batch; 211/223 exits are signal exits with a 2-bar median hold |
| gap_fill_fade | Gap-fill mean reversion: fade 1h gaps >=0.5 ATR toward the prior close | Scratch: -$29 combined, 25 trades, PF 0.98 — 25 trades proves nothing; gaps >=0.5 ATR barely exist on 24/7 1h crypto |

## Empirical direction (batch 45)

Combined batch print: -$50,462 across 8,613 trades (-$5.86/trade, PF 0.84, win rate 32.5%) — mid-pack on dollars (better than batch 44's -$92,309, batch 42's -$110,216, batch 41's -$95,275, batch 37's -$101,897, batch 36's -$111,363 and batch 34's -$126,826; worse than batch 43's +$2,719, batch 40's -$35,666 and batch 35's -$49,000) and mid-pack per-trade (better than batches 41, 37, 35, 36, 44, 42 and 40; worse than batch 34's -$5.23). No single global rank is claimed: the dated logs' ranking claims conflict (batch 37 called itself third-worst while ignoring batches 15/23), so the comparisons above are the verified ones. Gross +$6,370 before $56,832 in fees — the batch is gross-positive in aggregate and the fee schedule does the killing, the same shape as batches 40 and 44. Zero robust winners; 9 of 12 strategies are outright losers, 2 are thin-sample inconclusive (heikin_ashi_stochastic 47 trades, gap_fill_fade 25 trades), 1 is no-trade (pi_cycle). BTC is green in 0 of 12 strategies, ETH in 1 of 12 (livermore +$801), HYPE in 4 of 12 (super_smoother_trend +$3,237, premium_discount +$1,553, two_bar_reversal +$212, gap_fill_fade +$62). Failure modes: (1) reversal patterns that fade momentum lose — fakey, spinning_top, three_bar_reversal and two_bar_reversal all lose on every coin; the 1h tape continues through the pattern more often than it turns; (2) daily-bar regime indicators do not fire on 1h — pi_cycle's 2.0x trigger never approached (max ratio 1.22); (3) cloud-edge entries exit immediately — ichimoku_stochastic's median hold is 2 bars; (4) the fee story again — five strategies are gross-positive before fees (livermore +$2,444, premium_discount +$4,232, super_smoother_trend +$6,302, two_bar_reversal +$83, gap_fill_fade +$130) and still print red after the 0.055%/side round-trip. Spec corrections surfaced: heikin_ashi_stochastic ships Fast Stochastic (%K raw, %D = SMA(3)) — the "14,3,3" label conflicts with the formulas, and the formulas govern; ichimoku_stochastic omits Chikou Span (base.ichimoku's shift(-26) is a 26-bar lookahead — not computed or read); gap_fill_fade's ATR is taken at the gap bar (includes the gap bar's own true range), making the 0.5 ATR threshold slightly harder to clear than prior-bar ATR would; two_bar_reversal's shipped trigger requires a CLOSE above the pattern bar's high, stricter than Williams's original "trade above it"; ut_bot's KeyValue sweep (2.0: +$1,141 in-sample) was not adopted. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: 9 of 12 strategies are complete orphaned builds found in the local worktree (built ~Nov 14 on a stale window, never shipped) — verified, re-backtested on the batch-45 window, docs rewritten; 3 were skipped as near-duplicates of shipped strategies (head_and_shoulders ~ head_shoulders, pvo_percentage_volume ~ percentage_volume_osc, rsi_ema_cross ~ rsi_ma_cross) and replaced by 3 fresh builds. All 12 slugs were diffed against main's live API tree before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795525200000), 2026-03-14 22:00 UTC → 2026-11-24 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,111 bars, HYPE 6,109) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PFs computed independently from the aggregated trade frames. Full new test suite: 192 tests green.

## Batch 46 — 2026-11-25

| Strategy | Mechanism | Combined result |
|---|---|---|
| mesa_sine_wave | Ehlers MESA Sine Wave: Hilbert-transform sine/lead-sine cross | Worst by dollars: -$15,174 combined, 2,834 trades, PF 0.79 — the sine/lead-sine cross fires ~950x/coin on phase noise; BTC -$7,415 (Sharpe -5.95, MaxDD -76.0%) |
| tdi_traders_dynamic | Dean Malone TDI: RSI(13) + SMA(2/7) lines + BB(34, 1.6185) on RSI, 50-level filter | Loser: -$7,322 combined, 707 trades, PF 0.64 — worst win rate tier (28.6%); all three coins red |
| detrended_price_osc | DPO(20): close minus SMA(20) 11 bars back, zero-cross | Loser: -$8,949 combined, 1,398 trades, PF 0.81 — win rate 21.9%, the lowest in the batch; HYPE -$644 near breakeven, BTC -$5,087 |
| ppo_oscillator | Percentage Price Oscillator (12/26/9), signal cross gated on PPO sign | Loser: -$3,545 combined, 497 trades, PF 0.82 — thinnest loser by PF among the mid-pack; all coins red |
| stochastic_macd_combo | Stoch(14,3,3) extreme cross + MACD histogram agreement | Loser: -$1,518 combined, 73 trades, PF 0.42 — worst PF in batch and worst expectancy (-$20.80/trade); most selective (73 trades) yet worst per-trade |
| ichimoku_kumo_breakout | Kumo breakout: close through cloud + Tenkan>Kijun, exit back into cloud | Loser: -$6,846 combined, 540 trades, PF 0.68 — half its exits are 2xATR stops; breakout entries reverse immediately |
| kama_cross | Kaufman KAMA fast (ER 10) vs slow (ER 20) cross | Loser: -$1,302 combined, 696 trades, PF 0.96 — thinnest loser by PF; ETH +$228 and HYPE +$1,788 green, BTC -$3,319 |
| adx_bollinger_squeeze | Bollinger bandwidth squeeze + ADX(14)>20 band-break | Nominal winner: +$670 combined, 194 trades, PF 1.15 — best risk-adjusted in batch (Sharpe +0.59, MaxDD -3.6%, the only MaxDD under 10%); ETH +$820 the driver, BTC +$63 negligible, HYPE -$212 |
| donchian_rsi_combo | Donchian(20) breakout + RSI(14) filter, 10-bar Turtle exit | Nominal winner: +$642 combined, 536 trades, PF 1.02 — ETH +$1,411 and HYPE +$1,166 green, BTC -$1,935; breakeven-grade, not robust |
| ema_ribbon_cross | EMA 8/13/21/34/55 ribbon, full alignment after 20-bar compression | Loser: -$2,608 combined, 364 trades, PF 0.81 — ETH +$667 the only green leg; BTC PF 0.51 |
| coppock_curve_bull | Coppock Curve 1h-scaled (ROC 336+264, WMA 240): below-zero upward hook | Loser: -$1,712 combined, 262 trades, PF 0.84 — slow bleed; HYPE +$163 breakeven-positive, BTC/ETH both red |
| chaikin_vwap_combo | CMF(20) zero-cross + UTC-day VWAP agreement | Second-worst by dollars: -$12,368 combined, 1,350 trades, PF 0.62 — CMF zero-cross chop machine; BTC -$6,704 (Sharpe -7.84, MaxDD -67.4%) |

## Empirical direction (batch 46)

Combined batch print: -$60,032 across 9,451 trades (-$6.35/trade, PF 0.80, win rate 32.4%) — worse by dollars than batch 45 (-$50,462) and batch 40 (-$35,666), better than batch 44 (-$92,309), batch 42 (-$110,216), batch 41 (-$95,275) and batch 34 (-$126,826); worse per-trade than batch 45 (-$5.86) and batch 34 (-$5.23), better than batch 44 (-$6.55) and batch 41 (-$8.83). Gross +$3,720 before $63,752 in fees — the batch is gross-positive in aggregate and the fee schedule does the killing, the same shape as batches 40, 44 and 45. Two marginal nominal winners (adx_bollinger_squeeze +$670, PF 1.15; donchian_rsi_combo +$642, PF 1.02), neither robust — both are coin-dependent (green on ETH+HYPE, red or negligible on BTC) and small against their trade counts. Ten outright losers. BTC is green in 1 of 12 strategies (squeeze +$63, negligible), ETH in 4 of 12, HYPE in 3 of 12. Failure modes: (1) oscillator crosses fire on noise at 1h — MESA sine (2,834 trades), CMF (1,350) and DPO (1,398) all chop, and the MESA cross is the worst loser of the batch; (2) breakout entries reverse immediately — half of ichimoku_kumo_breakout's exits are 2xATR stops; (3) the fee story again — five strategies are gross-positive before fees and still print red after the 0.055%/side round-trip; (4) slow-indicator ports keep bleeding slowly — Coppock's 240h WMA is -$1,712 on 262 trades; (5) selectivity does not save a bad gate — stochastic_macd_combo fires only 73 times and still has the worst PF (0.42) and worst expectancy (-$20.80/trade) in the batch. Spec corrections surfaced: DPO ships the causal reading (close minus the SMA ending 11 bars back — StockCharts' centered plot subtracts an SMA ending 11 bars in the future, which is lookahead); the Donchian 10-bar Turtle exit is judged against the prior bars' channel (the unshifted 10-bar low includes the current bar's own low, so the close can never be below it and the exit could never fire); KAMA's ER-20 fast==slow sweep case is degenerate (0 trades, no cross possible); MESA's homodyne discriminator uses atan2 instead of Ehlers' arctan (same discriminator, correct quadrants); the Coppock WMA was initially weighted backwards and fixed to front-weighted (newest first); donchian signals take entry_n/exit_n parameters after the calibration sweep exposed a hardcoded-20 KeyError. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795615200000), 2026-03-14 22:00 UTC → 2026-11-25 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,136 bars, HYPE 6,134) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PFs computed independently from the aggregated trade frames. Full new test suite: 164 tests green.

## Batch 47 — 2026-11-26

| Strategy | Mechanism | Combined result |
|---|---|---|
| the_strat | Rob Smith The Strat: 1/2/3 bar classification, 2-1-2 / 3-1-2 / 2-2 reversals + continuations, FTFC-gated on completed daily+weekly blocks | Loser: -$11,372 combined, 1,161 trades, PF 0.57 — BTC Sharpe -6.47, MaxDD -57.0%; signal exits outnumber stops ~4:1, positions flip on every counter-setup |
| ehlers_dominant_cycle | Ehlers band-pass filter (period 20, bandwidth 0.7), dominant cycle = 2x zero-crossing spacing, trade BP zero-crosses | Loser: -$11,784 combined, 1,939 trades, PF 0.82 — the cycle measurement validates (sine tests recover periods 20/40 within ±20%); trading its zero crossings is the problem |
| ehlers_universal_osc | Ehlers two-pole band-pass oscillator (period 20, bandwidth 0.3) + AGC, trade BP/trigger crosses | Second-worst by dollars: -$19,996 combined, 2,718 trades, PF 0.66 — BTC -$7,941 (Sharpe -6.50, MaxDD -80.8%); the shipped trigger scale 0.9 is the worst of its own sweep |
| dynamic_momentum_index | Chande & Kroll DMI: TD = clamp(int(14/Vi), 5, 30), simple-mean RSI over TD; cross 30/70, exit 50 | Loser: -$9,873 combined, 1,019 trades, PF 0.71 — BTC -$5,541 (-55.4% of equity); ETH/HYPE both print 336 trades with identical exit splits (verified coincidence, not a data bug) |
| connors_tps | Connors TPS: SMA(200) trend, RSI(2) < 25 / > 75 two bars, exit RSI(2) > 70 / < 30 or 10-bar time exit | Loser: -$7,355 combined, 974 trades, PF 0.69 — 58.0% win rate that still loses (small wins, larger losses); the daily→1h scaling is the prime suspect |
| williams_r_divergence | Williams %R(14) divergence on confirmed (±2-bar) pivots, gates -80/-20, exit -50 cross | Loser: -$4,769 combined, 189 trades, PF 0.41 — worst expectancy in batch (-$25.23/trade) and worst win rate (27.0%); smallest dollar loss only because it trades least |
| ict_ote_entry | ICT OTE: sweep + displacement + MSS, enter on retracement into the 62–79% zone | Nominal winner: +$366 combined, 8 trades, PF 2.03 — meaningless: 8 trades in 8.5 months, all 8 exited on the stop (0 signal exits) |
| ict_killzone | ICT killzones (London 07:00–10:00 UTC, NY 12:00–14:00 UTC): sweep Asian range + displacement, enter at 50% of the leg | Nominal winner: +$10 combined, 2 trades, PF inf — two trades in eight months, both exited on max hold; setups armed on 72 bars but only 2 ever reached the entry |
| rsi_vwap | RSI(14) cross through 30/70 with close on the right side of session VWAP, exit at RSI 50 / VWAP cross | Loser: -$347 combined, 128 trades, PF 0.91 — win rates 24–28% everywhere; HYPE +$638 the only green leg |
| heikin_ashi_adx | Heikin Ashi trend + ADX(14) > 25 + DI agreement (level condition, not a cross) | Loser: -$17,962 combined, 1,624 trades, PF 0.51 — combined equity ends $12,035 on $30k; the level-condition entry re-fires on every bar of a persistent run |
| supertrend_vwap | Supertrend(10, 3) + session VWAP agreement (level condition, not a cross) | Worst by dollars: -$23,112 combined, 2,419 trades, PF 0.54 — combined equity ends $6,887 on $30k; BTC Sharpe -8.23, MaxDD -87.5% |
| donchian_stochastic | Donchian(20) breakout + Stoch(14,3,3) filter (%K > %D, %K < 80), Turtle 10-bar exit | Nominal winner: +$168 combined, 61 trades, PF 1.10 — noise: the entire profit rests on HYPE's 8 trades (+$405); BTC/ETH both lose; the %K gate only passes on wick breakouts, hence 61 trades vs 536 for the RSI combo |

## Empirical direction (batch 47)

Combined batch print: -$106,027 across 12,242 trades (-$8.66/trade, PF 0.66, win rate 32.1%) — third-worst batch by dollars (batch 34: -$126,826; batch 42: -$110,216) and second-worst per-trade (batch 41: -$8.83). Gross -$41,578 before $64,449 in fees — this batch loses even at zero fees, so unlike batches 40, 44, 45 and 46 it is NOT a fee story, it is a no-edge story. Three nominal winners (ict_ote_entry +$366 on 8 trades, ict_killzone +$10 on 2 trades, donchian_stochastic +$168 on 61 trades), none robust — all three are thin-sample artifacts, and the two ICT positives are untestable at 8 and 2 trades. Nine outright losers. BTC is green in 1 of 12 strategies (killzone +$4.49, one trade), ETH in 2 of 12 (ote +$113, killzone +$5.35 — both negligible), HYPE in 3 of 12 (ote +$367, rsi_vwap +$638, donchian_stochastic +$405). Failure modes: (1) level-condition entries re-fire every bar — HA+ADX and Supertrend+VWAP were specified as levels, not crosses, and churn 1,624 / 2,419 trades into -$41,074 combined; (2) Ehlers cycle oscillators fire on phase noise — the two Ehlers builds combine for -$31,780 on 4,657 trades; (3) ICT setups almost never fire on 1h — the killzone's own 4-bar sequence cannot fit inside its 2–3-bar windows, and OTE needs a sweep+displacement+retracement chain that completes 8 times in 8.5 months; (4) selectivity does not save a bad gate — williams_r_divergence fires 189 times with the worst expectancy (-$25.23/trade) and worst win rate (27.0%) in the batch; (5) high win rate is no rescue — connors_tps wins 58.0% of its trades and still loses -$7,355. Spec corrections surfaced: the_strat exits are the opposite setup (the brief specified entries only) and its FTFC gate uses completed 24h/168h blocks; Ehlers' HP detrender cutoff derives as 61.5 bars (one octave below the 30.8-bar lower pass-band edge); the universal oscillator's AGC uses an expanding RMS until 100 bars accumulate; DMI uses simple-mean RS over TD, not Wilder smoothing (no canonical Wilder form exists over a changing window); TPS is scaled to 200 1h bars with the house stop added where the original has none, and max_hold 10 enforces the book's day-11 time exit; Williams' pivot machinery is taken from macd_rsi_divergence; the killzone windows include their end-hour bar and an armed setup's entry may land after the window closes (the sequence cannot fit otherwise); both ICT builds freeze the near swing at the back-inside bar for the MSS break and re-anchor the sweep clock on each new sweep extreme; donchian_stochastic's %K gate only passes on wick breakouts; rsi_vwap's base.rsi 0-fill jump sits inside WARMUP only. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795701600000), 2026-03-14 22:00 UTC → 2026-11-26 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,160 bars, HYPE 6,158) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF computed independently from the aggregated trade frames (12,242 trades, 3,931 wins, 32.1%). Full new test suite: 195 tests green.

## Batch 48 — 2026-11-27

| Strategy | Mechanism | Combined result |
|---|---|---|
| alligator_awesome_combo | Bill Williams Profitunity: Alligator SMMA 13/8/5 (unshifted) + AO + fractal breakouts | Loser: -$7,314 combined, 678 trades, PF 0.70 — fractal breakouts keep failing on 1h crypto; BTC -$3,081 (Sharpe -2.72, MaxDD -33.6%) |
| keltner_mean_reversion | Keltner EMA20 ± 2xATR(10) fade + candle-direction filter | Zero trades: 0 of 381 lower-band crosses are bullish candles and 0 of 363 upper crosses are bearish — on 24/7 crypto the open chains to the prior close, so a cross-below bar is bearish by construction; diagnostic without the filter fires 592 trades and still loses -$5,296 |
| atr_expansion_breakout | Crabel NR7: narrowest range of 7, bracket breakout, 3-bar validity | Worst by dollars: -$17,359 combined, 1,734 trades, PF 0.65 — ~1,050 NR7 bars per coin: the narrowest range of 7 is routine on 1h, not a rare contraction; 1,095 of 1,734 trades die on the signal exit |
| wyckoff_accumulation | Wyckoff accumulation: spring + SOS + LPS, long only | Loser: -$1,998 combined, 118 trades, PF 0.69 — the chain is rare as it should be (29/24/82 springs), but 100 of 118 trades exit on the 2xATR stop; the spring low sits almost on top of the entry |
| mtf_macd_confirmation | Elder Triple Screen: 1h MACD cross gated on 4h MACD histogram sign | Loser: -$3,733 combined, 504 trades, PF 0.82 — all three coins red; HYPE -$465 the least-bad |
| funding_rate_carry | Directional funding carry: short extreme-positive / long extreme-negative 24h avg funding | Loser: -$931 TOTAL combined (price -$980 + funding +$49), 43 trades, PF 0.57 — the carry leg works (funding positive on all three coins) but ~$1/trade of funding is swamped by -$20–35/trade price expectancy; 35 of 43 trades end on the stop |

## Empirical direction (batch 48)

Combined batch print: -$31,335 across 3,077 trades (-$10.18/trade, PF 0.70, win rate 28.4%, Sharpe -4.65, MaxDD -17.6% on the $180k combined curve) — the worst per-trade of batches 11–48 (previously worst was batch 41 at -$8.83/trade, per the parent-verified ranking of batches 11–47); by dollars it is well clear of the worst (batch 34: -$126,826). Gross -$12,652 price PnL before $18,732 in fees, funding adds +$49 — this batch loses even at zero fees, so like batch 47 it is NOT a fee story, it is a no-edge story. Zero robust winners and one zero-trade strategy (keltner); five outright losers. BTC is green in 0 of 6 strategies, ETH in 0 of 6, HYPE in 0 of 6 (on TOTAL PnL; the funding carry leg itself is green on all three coins, +$14/+$9/+$26). Failure modes: (1) volatility-contraction brackets churn — NR7 fires ~1,050 times per coin and the breakout pokes out then falls straight back through the arming level in 1,095 of 1,734 trades; (2) fractal breakouts fail on 1h crypto — the Alligator system loses on all three coins with gross -$2,475 before fees; (3) a canonical filter can be structurally unfireable — the Keltner candle-direction rule never coincides with a band cross because the open chains to the prior close; (4) Wyckoff springs give no room — the spring low sits almost on top of the entry, so 100 of 118 trades hit the 2xATR stop; (5) funding carry is real but tiny — +$49 across 43 trades (~$1/trade) against -$21.64/trade total expectancy. Spec corrections surfaced: the Alligator ships unshifted SMMA (the book's 8/5/3-bar forward displacement is a plotting convention — using it causally would be lookahead); the NR7 armed columns are set on the NR7 bar itself (a close cannot cross its own bar's high, so no added entries); the Wyckoff dip is measured against the range low before the dip bar (the current bar's low is inside the rolling 120-bar window, so low < range_low could never be true otherwise); funding thresholds come from the pooled 90th percentile of positive 24h avg funding (0.0000125/hr) fixed before any PnL was seen; the 4h MACD gate uses completed 4h bars only via the new strategies/timeframes.py helper; funding TOTAL is computed by adding per-trade funding accrual at each trade's exit bar. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 6 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795788000000), 2026-03-14 22:00 UTC → 2026-11-27 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,184 bars, HYPE 6,182) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (3,077 trades, 875 wins, 28.4%). Full new test suite: 105 tests green. Funding cache extension hit Hyperliquid 429 / RemoteDisconnected errors and needed retries (BTC on the first attempt, ETH/HYPE via 1-day chunks); candle cache extended to 1795788000000 with no failures. All 36 commits landed cleanly on the first attempt (no 422/500s this run).

## Batch 49 — 2026-11-28

| Strategy | Mechanism | Combined result |
|---|---|---|
| ao_saucer | Bill Williams AO Saucer: 3-column AO turn above/below zero, exit on AO zero-cross | Loser: -$4,829 combined, 613 trades, PF 0.83 — 76% of trades die on the 2xATR stop before AO ever crosses zero; gross -$547, essentially breakeven gross |
| popgun | Kennedy Popgun: inside bar + outside bar, breakout of the outside bar's range, 5-bar validity | Loser: -$3,457 combined, 425 trades, PF 0.83 — uniform 0.83 PF on all three coins; gross -$273, fees are the loss |
| follow_through_day | O'Neil FTD: rally-attempt day 4–7, ≥1.5% day gain on higher volume, long only | Non-result: +$159 combined, 7 trades — BTC never fired once in 8.5 months; all 7 trades exited on the stop; decided by one HYPE trade (+$520) |
| day_of_week_effect | Bitcoin day-of-week: long Mondays, short Thursdays (UTC) | Winner: +$5,064 combined, 219 trades, PF 1.48, Sharpe +1.80 — all three coins green; Thursday shorts did ~75% of the profit; 77% of exits are stops, so one window's luck until proven otherwise |
| garman_klass_volatility | Garman-Klass (1980) realized vol(20) crosses above SMA(60) + EMA(20) direction | Loser: -$2,463 combined, 424 trades, PF 0.85 — gross +$578 before fees; shorts lose on every coin |
| parkinson_volatility | Parkinson (1980) realized vol(20) crosses above SMA(60) + EMA(20) direction | Least-bad loser: -$606 combined, 424 trades, PF 0.96 — gross +$2,407; HYPE +$1,734 (PF 1.35, Sharpe +1.45) the only green coin leg of the pair |
| wyckoff_distribution | Wyckoff distribution: UTAD + SOW + LPSY, short only (mirror of accumulation) | Loser: -$2,120 combined, 90 trades, PF 0.51 — 64 of 90 trades die on the 2xATR stop; loses even before fees (gross -$1,618) |
| orb_fade | Opening-range (first 4 UTC bars) breakout failure fade, 6-bar failure window | Loser: -$6,279 combined, 783 trades, PF 0.77 — gross only -$306; fees do ~95% of the damage |
| streak_fade | Connors consecutive-days fade: short 4 up closes, long 4 down closes, exit at SMA(10) | Loser: -$7,399 combined, 986 trades, PF 0.76 — wins 60.1% and still loses; small reversion wins vs full-stop losses |
| balance_line_pullback | Bill Williams Balance Line: pullback to the Alligator jaw (SMMA-13) in an open mouth | Worst by dollars: -$11,431 combined, 1,254 trades, PF 0.72 — the jaw is touched constantly on 1h bars; gross -$3,765 |

## Empirical direction (batch 49)

Combined batch print: -$33,361 across 5,225 trades (-$6.38/trade, PF 0.83, win rate 35.3%, Sharpe -2.64, MaxDD -13.1% on the $300k combined curve) — better by dollars than batch 48 (-$31,335 on 3,077 trades) only because it trades more, and better per-trade than batches 47 (-$8.66) and 48 (-$10.18) but still clearly negative. Gross +$3,120 before $36,482 in fees — the batch is gross-positive in aggregate and the fee schedule does the killing, the same shape as batches 40, 44, 45 and 46. Two nominal winners (day_of_week_effect +$5,064, PF 1.48; follow_through_day +$159 on 7 trades), one robust-ish (DOW: all three coins green, 219 trades) and one meaningless (FTD: 7 trades, BTC 0). Eight outright losers. BTC is green in 1 of 10 strategies (DOW +$739), ETH in 1 of 10 (DOW +$2,877), HYPE in 3 of 10 (DOW +$1,448, parkinson +$1,734, FTD +$325). Failure modes: (1) pullback-to-a-line setups fire constantly on 1h crypto — the balance-line jaw is touched on most bars, so the "pullback" is not a rare event (1,254 trades, worst by dollars); (2) a high win rate is no rescue — streak_fade wins 60.1% of its trades and still loses -$7,399, because reversion wins are small and trend-extension losses are full 2xATR stops; (3) ORB failure fades churn — 783 trades, gross -$306, fees $5,974; (4) Wyckoff chains are rare and stop-prone — distribution fires 90 times and 64 die on the stop, the same failure mode as the accumulation mirror; (5) the follow-through day almost never fires on 1h crypto — 7 trades in 8.5 months, BTC zero; (6) vol-expansion entries are gross-positive but fee-negative — GK +$578 and PK +$2,407 gross, both red after fees, and shorts lose on every coin in both. Spec corrections surfaced: the AO Saucer strict-vs-relaxed rules are provably identical (ao[i-1]>0 plus the turn forces ao[i-2]>0, so the dropped condition never binds); the Popgun bracket includes its arming bar like the NR7 bracket; the ORB-fade frozen break level must be written on the break bar itself or crossed_below/crossed_above has no prior-bar level and next-bar failures can never fire; the FTD attempt_low is the day immediately before day 1 (the new-20-day-low day), and the new-low test excludes the current day; day-of-week entries fire on exactly one bar per week by construction; the Balance Line ships unshifted SMMA (the book's 8/5/3-bar forward displacement is a plotting convention — using it causally would be lookahead), the same deviation note as batch 48's Alligator; the GK per-bar variance term is clipped at >=0. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 10 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795874400000), 2026-03-14 22:00 UTC → 2026-11-28 14:00 UTC exclusive; cache binds at 2026-11-27 14:00 UTC, last bar 13:00 UTC; BTC/ETH 6,185 bars, HYPE 6,183) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (5,225 trades, 1,846 wins, 35.3%). Full new test suite: 168 tests green.

## Batch 50 — 2026-11-29

| Strategy | Mechanism | Combined result |
|---|---|---|
| smc | Smart Money Concepts: 5-bar pivot BOS/CHoCH + order-block retest entry | Loser: -$2,751 combined, 426 trades, PF 0.85 — gross +$622, fees flip it; 28.2% win rate |
| pvo | Percentage Volume Oscillator zero-cross + EMA(9) signal-line exits | Loser: -$7,180 combined, 1,525 trades, PF 0.86 — HYPE +$1,293 the only green coin leg; gross +$2,785 entirely HYPE |
| vpt | Volume Price Trend (Granville) vs EMA(9) signal | Loser: -$15,862 combined, 2,341 trades, PF 0.73 — BTC Sharpe -5.41, MaxDD -74.2%; gross -$3,779, loses even at zero fees |
| eom | Arms Ease of Movement EMA(14) zero-cross | Loser: -$18,437 combined, 2,929 trades, PF 0.70 — second-largest dollar loss in the batch; BTC Sharpe -7.24, MaxDD -83.5% |
| bop | Livshin Balance of Power EMA(14) zero-cross | Largest dollar loss in the batch: -$22,049 combined, 3,845 trades, PF 0.64 — BTC Sharpe -9.00, MaxDD -89.5%; most trades in the batch |
| nr4 | Crabel NR4 bracket breakout, next-bar validity only | Loser: -$14,240 combined, 1,662 trades, PF 0.72 — same failure mode as the NR7 sibling: ~1,750 NR4 bars per coin |
| orb_breakout | Crabel Opening Range breakout + Stretch filter | Loser: -$2,063 combined, 502 trades, PF 0.92 — gross +$1,806; HYPE +$935 the only green coin |
| yang_zhang | Yang-Zhang (2000) realized-vol expansion + EMA(20) direction | Loser: -$2,467 combined, 423 trades, PF 0.84 — HYPE +$92; essentially tied with Garman-Klass (-$2,389) and behind Parkinson (-$662) on the same window |
| murrey | Murrey Math octave fade to the 4/8 magnet | Least-bad loser: -$1,343 combined, 494 trades, PF 0.95 — ETH +$1,162; gross +$1,889, a fee story |
| adxr | Wilder ADXR + DI cross with rising-ADXR gate | Loser: -$3,071 combined, 248 trades, PF 0.74 — HYPE +$708; the gate saves ~$5,955 vs ungated but gated BTC expectancy is worse per trade |
| three_black_crows | Strict Three Black Crows short (short only) | Non-result: -$186 combined, 9 trades — the pattern fired 9 times in 8.5 months across three coins; BTC 2 trades |

## Empirical direction (batch 50)

Combined batch print: -$89,648 across 14,404 trades (-$6.22/trade, PF 0.76, win rate 28.3%, Sharpe -5.38, MaxDD -28.0% on the $330k combined curve) — worse by dollars than batches 48 (-$31,335) and 49 (-$33,361) but better than batch 47 (-$106,027), and better per-trade than batches 47 (-$8.66) and 48 (-$10.18) and marginally better than batch 49 (-$6.38). Gross -$12,810 before $76,838 in fees — this batch loses even at zero fees, so like batches 47 and 48 it is NOT a fee story, it is a no-edge story. Zero green strategies (all 11 combined-negative) and five green coin-legs: pvo HYPE +$1,293, murrey ETH +$1,162, orb_breakout HYPE +$935, adxr HYPE +$708, yang_zhang HYPE +$92. BTC is green in 0 of 11 strategies, ETH in 1 of 11, HYPE in 4 of 11. Failure modes: (1) zero-cross oscillators whipsaw on 1h crypto — PVO, VPT, EOM and BOP combine for -$63,528 on 10,640 trades (win rates 21.8–24.8% for VPT/EOM/BOP; PVO wins 44.5% and still prints PF 0.86); BOP flips ~every 4.6 bars, VPT ~9 trades/coin/day; smoothing removes ~60% of the flips and still leaves ~1,300 per coin; (2) volatility-contraction brackets churn like their NR7 sibling — NR4 fires ~1,750 times per coin and half its trades die on the opposite-entry signal exit; (3) the ORB has no edge in either direction — the breakout (-$2,063) bleeds slower than batch 49's fade (-$6,279) but still loses, with 69% of exits on the 2xATR stop; (4) candlestick patterns are nearly untradeable at this horizon — Three Black Crows fires 9 times in 8.5 months and the relaxed variant just finds more losing trades; (5) vol-expansion shorts lose on every coin in all three estimators (GK, Parkinson, Yang-Zhang) — the overnight term's re-timing is a wash. Spec corrections surfaced: the SMC pivots need a 2-bar confirmation lag and BOS/CHoCH must be crosses, not levels (a level condition re-fires a fresh OB every bar); the PVO signal line cannot be a naive ema(PVO, 9) — pandas ewm propagates the leading-NaN seed and returns all-NaN, so it is computed from PVO's first valid value; the Murrey frame must lag one bar (bars i-64..i-1) because a close can never sit outside its own trailing 64-bar range; the ORB Stretch is computed over the 10 bars strictly before the breakout bar; Yang-Zhang k follows the window n (shipped k = 0.13904 at n=20) and the RS term is always >= 0 so its clip is a no-op; ADXR is first valid at bar 40, so WARMUP=40 is exactly sufficient with zero margin; base.adx freezes (rather than decays) on perfectly flat bars — documented, left alone as shared behavior. The SMC source blog is a vendor post promoting the author's paid MT5 indicator — methodology write-up with a sales tail, flagged in its README/CALIBRATION. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 11 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1795960800000), 2026-03-14 22:00 UTC → 2026-11-29 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,232 bars, HYPE 6,230) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (14,404 trades, 4,074 wins, 28.3%). Equity-curve net on the $330k curve is -$89,051; the $597 gap vs the closed-trade sum is open positions' mark-to-market at window end. Full new test suite: 163 tests green. Candle cache extended +48 bars/coin to 2026-11-29 13:00 UTC with no API failures (scripts/extend_cache50.py); the partial 14:00 UTC bar fetched mid-hour was dropped from the cache.

## Batch 51 — 2026-11-30

| Strategy | Mechanism | Combined result |
|---|---|---|
| renko_breakout | Renko 1.0xATR bricks, 20-brick Donchian breakout vs prior-bar levels | Breakeven: +$219.79 combined, 217 trades, PF 1.02 — gross +$1,743 before $1,523 fees; all 217 exits on the 2xATR stop, signal exits never fire |
| intraday_seasonality | Walk-forward hour-of-day seasonality: trailing 30d hourly mean returns, long top-6 / short bottom-6 UTC hours | Worst by dollars: -$25,814.87 combined, 5,559 trades, PF 0.51 — gross -$6,953 before fees; -$4.64/trade, MaxDD -86.2% on its $30k curve; always-in, ~7 trades/day/coin |
| cross_sectional_momentum | Jegadeesh-Titman 1993: 3-asset rotation, 72-bar formation skipping 24 bars, long strongest / short weakest | Loser: -$4,383.26 combined, 616 trades, PF 0.75 — gross -$186, loses even before fees; ETH -$3,046 worst leg, HYPE +$120 the only green leg |
| three_river_bottom | Nison three-river bottom, long only | Non-result: +$76.26 combined, 2 trades — pattern fired twice in 18,766 bars; loosening the body threshold finds more losers |
| stick_sandwich | Nison stick sandwich (matching closes within 0.1 ATR), long only | Nominal winner: +$620.49 combined, 27 trades, PF 1.79 — 6 winners carry 21 losers; BTC +$460 / ETH +$165 / HYPE -$5; thin sample, not an edge claim |
| two_crows | Nison upside-gap two crows, short only | Non-result: $0.00, 0 trades on all three coins — the c2 conjunction occurs 1x/3x/11x per coin and the full pattern never completes; a daily-chart gap pattern, untestable on 24/7 hourly bars |
| breakaway_pattern | Nison 5-candle breakaway, both directions | Non-result: +$270.55 combined, 5 trades, 100% win — 5-for-5 at a coin flip is 1/32; BTC+ETH trades are one correlated event |
| separating_lines | Nison separating lines (same open ±0.1 ATR), both directions | Non-result: -$218.83 combined, 2 trades — both stopped out; the same-open rule passes only when a gap offsets c1's body (~1 in 1,750 bars); effectively untestable on 1h bars |

## Empirical direction (batch 51)

Combined batch print: -$29,229.87 across 6,428 trades (-$4.55/trade, PF 0.65, win rate 38.5%, Sharpe -7.35, MaxDD -13.0% on the $240k combined curve) — better by dollars than batch 50 (-$89,648) but worse per-trade than batch 49 (-$6.38) is not the story; the dollar print is dominated by one strategy (intraday_seasonality, -$25,815, 88% of the loss). Gross -$4,408 before $24,822 in fees — this batch loses even at zero fees, so like batches 47, 48 and 50 it is NOT a fee story, it is a no-edge story. One nominal winner (stick_sandwich +$620 on 27 trades — thin, 6 winners carry 21 losers), one breakeven (renko_breakout +$220, PF 1.02), two non-result positives (three_river_bottom +$76 on 2 trades, breakaway_pattern +$271 on 5 trades), one heavy loser (intraday_seasonality), one outright loser (cross_sectional_momentum -$4,383), and two non-result negatives (two_crows 0 trades, separating_lines -$219 on 2 trades). BTC is green in 3 of 8 strategies (renko +$169, stick_sandwich +$460, breakaway +$134), ETH in 3 of 8 (stick_sandwich +$165, three_river_bottom +$60, breakaway +$32), HYPE in 4 of 8 (renko +$207, cross_sectional_momentum +$120, three_river_bottom +$17, breakaway +$104). Failure modes: (1) walk-forward hour seasonality is always-in churn — 5,559 trades, -$4.64/trade, both sides lose on every coin, and the learned hours disagree across coins (BTC top hours 14:00/11:00/08:00 vs HYPE 00:00/06:00/10:00) while QuantPedia's 22:00/23:00 do not replicate on this window; (2) 3-asset cross-sectional momentum loses before fees — with three assets the rank is too coarse and both legs lose (longs -$3,059, shorts -$1,324); (3) Nison's multi-candle reversal patterns barely exist on 1h crypto — the five patterns combine for 36 trades in 18,766 bars per coin, and two of them (two_crows, separating_lines) are structurally blocked by the absence of session gaps: on continuous bars c2's open ≈ c1's close, so a same-open rule needs a gap that offsets c1's body almost exactly; (4) the Renko breakout is breakeven because the opposite brick extreme is a full range away — the 2xATR stop fires first on all 217 trades, so the signal exit never gets a chance. Spec corrections surfaced: the briefed intraday_seasonality rolling(720, min_periods=240) on hour-masked columns can never produce a value (at most 30 non-NaN observations per hour per window) — shipped min_periods=10, first values at bar ~216, covered by WARMUP=780; the Renko reversal records exactly one brick with the edge moved 2 bricks (standard StockCharts placement, bricks stay contiguous); stick_sandwich matching closes use a 0.1xATR tolerance (exact equality never occurs on 1h crypto); three_river_bottom's trend filter is judged at c1's bar, not the completion bar, so strong white c3 confirmations are not vetoed; the hammer body ≤ 0.35x range leg in three_river_bottom is mathematically redundant given lower-shadow ≥ 2x body (implies body ≤ range/3) — kept as specified. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 8 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796047200000), 2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,256 bars, HYPE 6,254) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (6,428 trades, 2,474 wins, 38.5%). Equity-curve net on the $240k curve is -$29,246; the $16 gap vs the closed-trade sum is open positions' mark-to-market at window end. Full new test suite: 152 tests green. Candle cache extended +24 bars/coin to 2026-11-30 13:00 UTC with no API failures (scripts/extend_cache51.py); the partial 14:00 UTC bar fetched mid-hour was dropped from the cache.

## Batch 52 — 2026-12-01

| Strategy | Mechanism | Combined result |
|---|---|---|
| morning_star | Bulkowski morning star: long red (>= 0.5xATR), small star, long green closing past midpoint of candle 1; EMA(50) downtrend filter, long only | Loser: -$760.08 combined, 81 trades, PF 0.81 — BTC +$262 the only green leg; 74% of trades end on the hard stop; gross -$185, not a fee story |
| evening_star | Bulkowski evening star, exact mirror of morning_star; EMA(50) uptrend filter, short only | Loser: -$1,453.24 combined, 72 trades, PF 0.61 — negative on all three coins; BTC win rate 13.3%, the thinnest in the batch |
| engulfing | Bulkowski bullish/bearish engulfing with EMA(50) trend filter + volume > 1.2x 20-bar avg | Loser: -$3,802.34 combined, 333 trades, PF 0.78 — BTC -$2,639 (Sharpe -2.25, MaxDD -26.5%); filter-off variant is far worse (-$12,291 on 1,060 trades) |
| hammer | Nison hammer / hanging man with next-bar confirmation; long on hammer after decline, short on hanging man after rally | Winner: +$3,665.24 combined, 116 trades, PF 1.60, Sharpe 1.95 — the only real-looking winner; ETH +$2,653 carries it, longs +$4,398 vs shorts -$732; exits are 111 stop / 5 signal, so this is really "buy a hammer, ride the 3xATR trail" |
| shooting_star | Nison shooting star / inverted hammer with next-bar confirmation; short after rally, long after decline | Loser: -$934.80 combined, 58 trades, PF 0.69 — HYPE +$702 the only green leg; 49/58 exits on the hard stop |
| double_top | Bulkowski double top (M-pattern): two fractal swing highs within 2%, trough >= 1.5xATR, short on neckline break; short only | Loser: -$1,054.24 combined, 108 trades, PF 0.83 — HYPE +$279 the only green leg; 83/108 exits on the hard stop |
| double_bottom | Bulkowski double bottom (W-pattern): two fractal swing lows within 2%, peak >= 1.5xATR, long on neckline break; long only | Small loser: -$308.78 combined, 84 trades, PF 0.88 — BTC/ETH flat noise (+$87/+$111), HYPE -$507 carries the loss; all 28 signal exits are target hits |
| outside_bar | Al Brooks / Larry Williams mother-bar breakout: outside bar >= 1.3x median range, long above its high / short below its low, EMA(50) trend filter | Worst by dollars: -$3,904.98 combined, 726 trades, PF 0.89 — 78% of trades exit on the 2xATR stop; gross +$1,573 before $5,478 fees, so fees are most of the story but the gross edge is ~breakeven |
| volume_spike | Bulkowski / Williams VSA volume climax: volume >= 2.5x 20-bar avg + range >= 1.5x median, fade the rejection | Near-breakeven loser: -$195.21 combined, 109 trades, PF 0.97 — gross +$672 before fees, entirely consumed by costs; HYPE +$747 the only green leg |
| volatility_contraction | Minervini VCP: 2-3 contracting pullbacks off a rising EMA(50), long on breakout above base high with volume > 1.3x avg; long only | Loser: -$867.74 combined, 28 trades, PF 0.52 — 28.6% win rate on every coin; HYPE 7 trades / 7 stops (PF 0.02); every sensitivity variant loses |
| vwap_reclaim | Daily-anchored (UTC) VWAP reclaim: long after >= 6 bars below VWAP closes back above it with flat-to-rising VWAP, mirror short | Nominal winner: +$804.26 combined, 144 trades, PF 1.11 — fragile and fee-marginal (expectancy +$5.59 vs $8.23/trade average fee); ETH +$713 carries it, BTC -$185 in every variant |

## Empirical direction (batch 52)

Combined batch print: -$8,811.90 across 1,859 trades (-$4.74/trade, PF 0.91, win rate 34.7%, Sharpe -1.15, MaxDD -3.8% on the $330k combined curve) — the smallest dollar loss since batch 33's neighborhood and the best PF since the batch-43 outlier, but still negative. Gross +$5,475.22 before $14,287.11 in fees — this batch loses ONLY after fees, the first fee-story batch since batch 49 (batches 50 and 51 lost even at zero fees). Two nominal winners (hammer +$3,665, PF 1.60 — the only one that looks like a real edge, and even it is ETH-driven with stop-dominated exits; vwap_reclaim +$804, PF 1.11, fee-marginal), one near-breakeven (volume_spike -$195, PF 0.97, gross-positive), and eight losers led by outside_bar (-$3,905, 726 trades of stop-loss churn) and engulfing (-$3,802). BTC is green in 3 of 11 strategies (morning_star +$262, hammer +$291, double_bottom +$87), ETH in 3 of 11 (hammer +$2,653, vwap_reclaim +$713, double_bottom +$111), HYPE in 5 of 11 (hammer +$721, shooting_star +$702, volume_spike +$747, double_top +$279, vwap_reclaim +$277). Failure modes: (1) candlestick reversals on 1h crypto are stop-loss machines — morning_star, evening_star, engulfing, shooting_star combine for -$6,951 on 644 trades with 70-85% of exits on the 2xATR stop; the pattern legs never get room to work; (2) mother-bar breakouts refresh too fast — outside_bar sees 323-339 qualifying bars per coin and 78% of trades die on the stop; (3) chart patterns need gaps or sessions — double_top/double_bottom fire on fractal swings that are mostly noise on continuous bars; (4) VCP is too rare to matter — 28 trades in 18,838 bars and every one loses on average. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 11 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796133600000), 2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,280 bars, HYPE 6,278) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (1,859 trades, 645 wins, 34.7%). Equity-curve net on the $330k curve is -$8,289.09; the $522.81 gap vs the closed-trade sum is open positions' mark-to-market at window end (engulfing +$350.20, outside_bar +$177.12, double_bottom -$4.50). Full new test suite: 203 tests green. Candle cache extended +24 bars/coin to 2026-12-01 13:00 UTC with no API failures; the partial 14:00 UTC bar was dropped from the cache.

## Batch 53 — 2026-12-02

| Strategy | Mechanism | Combined result |
|---|---|---|
| stochastic_crossover | George Lane slow stochastic (14,3,3): %K crosses %D while %K < 20 (long) / > 80 (short), exit on the opposite cross | Loser: -$10,988.19 combined, 1,058 trades, PF 0.63 — 30.3% win rate, the thinnest in the batch; negative on all three coins, HYPE -$5,159 the worst leg |
| williams_r | Larry Williams %R(14): long on the turn above -80, short on the turn below -20, exit at the opposite extreme | Loser: -$16,851.96 combined, 1,661 trades, PF 0.68 — 45.7% win rate but the average loss dwarfs the average win; BTC -$6,888, MaxDD -69.3% |
| cci_system | Lambert CCI(20) ±100 thrust breakout: long on a cross above +100, short below -100, exit back inside the level | Loser: -$12,396.28 combined, 1,776 trades, PF 0.71 — 27.6% win rate; the push through ±100 usually marks the end of the move, not the start |
| ema_crossover | EMA(9)/EMA(21) cross with EMA(50) trend filter (entries only with the trend, exits on the bare opposite cross) | Scratch: -$185.12 combined, 690 trades, PF 0.99 — essentially breakeven; HYPE +$1,974 the only green leg in the batch, BTC/ETH lose; 546 of 690 exits on the stop |
| vortex_indicator | Botes & Siepman Vortex(14): VI cross plus the crossing line rising vs the prior bar; exit on the plain cross | Loser: -$6,447.69 combined, 1,855 trades, PF 0.89 — closest to breakeven after ema_crossover; ETH -$464 / HYPE -$840 near flat, BTC -$5,143 drags it |
| zscore_mean_reversion | Price z-score vs SMA(20): long below -2σ / short above +2σ, exit at 0 | Loser: -$16,988.80 combined, 1,155 trades, PF 0.59 — the same falling-knife story as Bollinger; 662 of 1,155 trades end on the stop |

## Empirical direction (batch 53)

Combined batch print: -$63,858.04 across 8,195 trades (-$7.79/trade, PF 0.75, win rate 34.9%, Sharpe -7.22, MaxDD -35.6% on the $180k combined curve) — the worst per-trade print since batch 50 and the second-worst dollar print in the recent run, driven by trade count (8,195 — the highest of any batch) rather than any single blow-up. Gross -$12,806.31 before $51,051.73 in fees — this batch loses even at zero fees, so like batches 47, 48, 50 and 51 it is NOT a fee story, it is a no-edge story. No nominal winners at all: the closest thing to breakeven is ema_crossover (-$185, PF 0.99), and the only green coin-leg in the batch is its HYPE leg (+$1,974); BTC is green in 0 of 6 strategies, ETH in 0 of 6, HYPE in 1 of 6. Failure modes: (1) oscillator mean-reversion into extremes is a falling-knife machine — stochastic_crossover, williams_r and zscore_mean_reversion combine for -$44,828 on 3,874 trades with win rates 30–46% and PF 0.59–0.68; the level-based entries keep firing while price keeps trending, and the exits (opposite cross / opposite extreme / zero) are too slow to save them; (2) CCI thrust breakouts fade — cci_system -$12,396 at 27.6% win rate, the push through ±100 is usually exhaustion, and the exit back inside the level gives the move back; (3) cross-based trend systems churn on 1h noise — vortex_indicator runs 1,855 trades at -$3.48/trade even with the rising-line confirmation (the plain-cross variant is worse, -$7,321), and the filtered EMA cross is stop-dominated (546 stops vs 144 signal exits) with only HYPE green. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 6 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796220000000), 2026-03-14 22:00 UTC → 2026-12-02 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,304 bars, HYPE 6,302) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (8,195 trades, 2,857 wins, 34.9%). Equity-curve net on the $180k curve is -$63,829.48; the $28.56 gap vs the closed-trade sum is open positions' mark-to-market at window end. Full new test suite: 155 tests green. Candle cache extended +23 bars/coin to 2026-12-02 13:00 UTC with no API failures (scripts/extend_cache53.py); the partial 14:00 UTC bar was dropped from the cache.

## Batch 54 — 2026-12-03

| Strategy | Mechanism | Combined result |
|---|---|---|
| keltner_channel | Keltner Channel (EMA(20) ± 2x ATR(10)): long on close above the upper band, short below the lower band, exit back inside the channel | Loser: -$2,907.75 combined, 474 trades, PF 0.87 — breakouts mean-revert into the 2xATR stop before the centerline exit triggers; 406 of 474 exits on the stop |
| obv_system | Granville OBV trend system: OBV rising + price above SMA(20) = long, mirror for short, exit when OBV direction flips | Catastrophic loser: -$24,606.85 combined, 4,986 trades, PF 0.55 — OBV direction flips nearly every 1h bar, so the spec churns a trade every ~4 bars; MaxDD -82.8% |
| triple_ema | TEMA(21)/TEMA(50) cross with TEMA(100) trend filter (Mulloy) | Loser: -$1,706.06 combined, 500 trades, PF 0.93 — closest to scratch in its builder group; HYPE +$1,533 the only green leg, coins disagree in sign |
| kst_oscillator | Pring Know Sure Thing: weighted sum of 4 ROCs (10,15,20,30), 9-bar signal SMA; long on cross above signal while KST < 0, short on mirror | Loser: -$12,969.93 combined, 1,732 trades, PF 0.73 — KST/signal cross whipsaws constantly at 1h; BTC -$7,319, MaxDD -73.4% |
| detrended_oscillator | Detrended Price Oscillator: close minus SMA(20) shifted back 11 bars; long/short on zero cross, exit on opposite cross | Loser: -$8,758.10 combined, 1,430 trades, PF 0.81 — 24.1% win rate, the thinnest in the batch; negative on all three coins |
| price_channel | 20-bar price channel (prior-20-bar high/low): long/short on channel break, exit on close back through the channel midpoint | Loser: -$1,679.41 combined, 727 trades, PF 0.95 — near scratch; ETH -$125 and HYPE -$15 essentially flat, BTC -$1,539 drags it |
| ma_ribbon | Moving Average Ribbon: 8 EMAs (10–45 step 5) fully ordered + price beyond fastest EMA; exit when fastest crosses second-fastest | Scratch winner: +$196.69 combined, 600 trades, PF 1.01 — the batch's only nominal winner; HYPE +$2,106 (PF 1.26) vs BTC/ETH losses |
| vwap_bands | 24-bar rolling VWAP ± 1.5σ of (close − VWAP): long/short on band break, exit back at the VWAP line | Loser: -$1,270.21 combined, 843 trades, PF 0.97 — near scratch; ETH +$406 and HYPE +$768 green, BTC -$2,445 drags it |
| williams_fractal | Bill Williams 5-bar fractal breakout: long above the latest up-fractal high, short below the latest down-fractal low | Loser: -$4,941.94 combined, 1,143 trades, PF 0.90 — fractal breaks are mostly false breaks; 927 of 1,143 trades end on the stop |
| hurst_exponent | Hurst exponent (rescaled range, 100-bar) regime filter: EMA(12)/EMA(26) cross traded with the trend when H > 0.55, faded when H < 0.45, flat in between | Loser: -$3,194.99 combined, 570 trades, PF 0.87 — HYPE +$316 the only green leg; R/S Hurst is upward-biased at n=100 (random walk reads ~0.62 median) |
| kalman_filter_trend | 1-D Kalman filter on closes (Q=0.01, R=1.0): long when filtered price crosses above its 20-bar SMA with price above the filter, mirror for short | Loser: -$3,306.48 combined, 645 trades, PF 0.87 — most balanced exit mix in the batch (367 stop / 278 signal), so the loss is in lagging entries, not exit timing |
| relative_vigor | Ehlers Relative Vigor Index (10-bar) vs 4-bar signal: long on cross above signal while RVI < 0, short on mirror | Big loser: -$21,714.49 combined, 3,247 trades, PF 0.58 — RVI crosses its 4-bar signal ~every other bar, positions flip almost immediately; MaxDD -72.8% |

## Empirical direction (batch 54)

Combined batch print: -$86,859.52 across 16,897 trades (-$5.14/trade, PF 0.80, win rate 29.5%, Sharpe -2.87, MaxDD -26.8% on the $360k combined curve) — the worst dollar print in the recent run and the highest trade count of any batch (16,897), driven by two churn machines: obv_system (4,986 trades, -$24,607) and relative_vigor (3,247 trades, -$21,714) combine for -$46,321 on 8,233 trades. Gross +$6,739.99 before $93,599.51 in fees — this batch loses ONLY after fees, the first fee-story batch since batch 52 (batches 53, 50, 51 lost even at zero fees); the gross-positive print is thin though, and the two churn strategies are negative even before fees. One nominal winner (ma_ribbon +$197, PF 1.01, scratch) and two near-scratch (vwap_bands -$1,270, PF 0.97; price_channel -$1,679, PF 0.95). BTC is green in 0 of 12 strategies, ETH in 1 of 12 (vwap_bands +$406), HYPE in 6 of 12 — the HYPE-green-leg pattern from batch 53 repeats (HYPE legs: ma_ribbon +$2,106, triple_ema +$1,533, vwap_bands +$768, williams_fractal +$760, hurst_exponent +$316, kalman_filter_trend +$278). Failure modes: (1) raw flip triggers churn — obv_system and relative_vigor fire on an indicator that reverses nearly every bar, so the signal exit closes trades within bars at a loss and the 2xATR stop never gets a chance to work; (2) oscillator crosses whipsaw at 1h — kst_oscillator and detrended_oscillator combine for -$21,728 on 3,162 trades at 24–28% win rates; (3) breakout entries still mean-revert — keltner_channel, price_channel and williams_fractal combine for -$9,529 with 70–85% of exits on the stop. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 12 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796306400000), 2026-03-14 22:00 UTC → 2026-12-03 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,328 bars, HYPE 6,326) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (16,897 trades, 4,984 wins, 29.5%). Equity-curve net on the $360k curve is -$86,878.66; the $19.15 gap vs the closed-trade sum is open positions' mark-to-market at window end. Full new test suite: 227 tests green. Candle cache extended +24 bars/coin to 2026-12-03 13:00 UTC with no API failures (scripts/extend_cache54.py); the partial 14:00 UTC bar was dropped from the cache.

## Batch 55 — 2026-12-04

| Strategy | Mechanism | Combined result |
|---|---|---|
| vsa | Volume Spread Analysis (Tom Williams / Wyckoff): no-demand / no-supply / stopping-volume / upthrust bars, entries only with next-bar confirmation | Loser: -$3,543.26 combined, 815 trades, PF 0.89 — loses before fees (gross wins $27,285 vs losses $30,828); 536 of 815 exits on the stop |
| williams_accumulation_distribution | Larry Williams WAD (price-only cumulative line) minus SMA(13), cross of zero with EMA(20) trend filter | Big loser: -$16,145.24 combined, 2,204 trades, PF 0.68 — worst in the batch; 23.4% win rate, 1,568 of 2,204 trades end on the signal exit as the oscillator whipsaws across zero; MaxDD -54.9% |
| vpci | Buff Dormeier VPCI (VWMA−SMA × VPR × VM, 20/5) vs VWMA signal line; long on cross above while VPCI > 0, mirror for short | Loser: -$10,847.25 combined, 1,600 trades, PF 0.71 — respectable 39.7% win rate but winners much smaller than losers; 1,147 of 1,600 exits on the signal cross-back |
| swing_index | Wilder Swing Index / ASI (1978) with T = 3× ATR(14): long on ASI break above prior 20-bar swing high with price above EMA(20), mirror for short | Modest winner: +$3,508.96 combined, 901 trades, PF 1.08 — HYPE +$2,561 and ETH +$1,163 carry it, BTC -$215 scratches; stop-heavy exits (819 stop / 82 signal), small positive not a demonstrated robust edge |
| arima_forecast | ARIMA(5,1,0) on log returns (OLS-estimated, refit every 24 bars on a 500-bar window): long on 1-step forecast > +0.05% with price above EMA(50), mirror for short | Loser: -$14,507.66 combined, 2,025 trades, PF 0.61 — loses on price, not fees; the forecast flips within a few bars of entry and 1,743 of 2,025 trades end on the forecast-sign-change exit; confirms the tildalice caveat that ARIMA forecasts track the last value |
| entropy_regime | Permutation entropy (Bandt & Pompe 2002, m=4, 60-bar window) regime gate: EMA(12)/EMA(26) crosses traded only while normalized PE < 0.75 | No trades: $0.00 combined, 0 trades on all three coins — normalized PE on 1h crypto returns never drops below 0.834 (mean 0.936), so the 0.75 gate never opens in 8.7 months; the daily-scale threshold does not transfer to hourly crypto (gate-off EMA-cross-only sweep: 667 trades, -$76.36, PF 1.00) |
| fourier_cycle | Rolling 128-bar FFT dominant cycle (periods 8–64 bars): trade the cycle phase when spectral concentration > 0.25, with EMA(50) filter | Winner: +$3,384.27 combined, 264 trades, PF 1.27 — the batch's best directional result; HYPE +$2,867 (PF 1.56, Sharpe 2.42) and ETH +$1,102 carry it, BTC -$585; effectively long-only in practice (14 short entries vs 299 long, all 14 shorts net-negative) and the mean dominant period clusters at 53–55 bars (spectrum dominated by slow drift) |
| delta_neutral_funding_farm | Delta-neutral funding farm (separate $10k book, custom funding-accrual backtest, not the directional harness): short perp + long spot on the highest 7d-average-funding coin; switch only when (candidate − held) × 720h > 4-leg costs; flat if held 7d avg turns negative | Winner: +$396.04 net on $10,000, APY 5.46% — gross funding $660.04, fees $264.00 (11 switches), 6,206 of 6,352 hours invested (97.7%); HYPE 4,920h / $552.83 dominates (7d avg never negative all window), ETH 1,005h / $78.43, BTC 281h / $28.78; spot-leg borrow/custody costs and basis risk NOT modelled, so $396 is an upper bound |

## Empirical direction (batch 55)

Combined directional print: -$38,150.17 across 7,809 trades (-$4.89/trade, PF 0.82, win rate 34.7%, Sharpe -3.10, MaxDD -20.4% on the $210k combined curve). Gross +$8,765.71 before $46,915.87 in fees — this batch loses ONLY after fees, the second consecutive fee-story batch after 54 (and like 54, the gross-positive print is thin: two churn strategies are negative even before fees). Two directional winners (fourier_cycle +$3,384, PF 1.27; swing_index +$3,509, PF 1.08 — both HYPE-driven) plus the funding farm +$396 on its separate $10k book. Per-coin: BTC -$16,263.29 (2,413 trades), ETH -$12,988.02 (2,638), HYPE -$8,898.86 (2,758). BTC is green in 0 of 7 directional strategies; ETH in 2 of 7 (swing_index +$1,163, fourier_cycle +$1,102); HYPE in 2 of 7 (swing_index +$2,561, fourier_cycle +$2,867) — the HYPE-green-leg pattern persists but narrows to the two winners. Failure modes: (1) oscillator zero-cross whipsaw — williams_accumulation_distribution (23.4% WR, 1,568/2,204 signal exits) and arima_forecast (1,743/2,025 signal exits on forecast sign flips) combine for -$30,653 on 4,229 trades; (2) daily-bar confirmation schemes churn on 1h — vsa and vpci combine for -$14,391 on 2,415 trades with signal exits dominating in vpci (72%); (3) a gate calibrated on daily data never fires on hourly bars — entropy_regime 0 trades in 8.7 months (min PE 0.834 vs 0.75 threshold). No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 8 slugs were diffed against main's live API tree via the API before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796392800000), 2026-03-14 22:00 UTC → 2026-12-04 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,352 bars, HYPE 6,350) and matched every builder's numbers exactly — net PnL, trades, win rate, Sharpe, expectancy, PF and MaxDD cross-checked per coin; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (7,809 trades, 2,708 wins, 34.7%). Equity-curve net on the $210k curve is -$38,174.20; the $24.03 gap vs the closed-trade sum is open positions' mark-to-market at window end. Full new test suite: 144 tests green. Candle cache extended +24 bars/coin to 2026-12-04 13:00 UTC and funding cache +168 rows/coin to the same bar with no API failures (scripts/extend_cache55.py, scripts/extend_funding_cache55.py); the partial 14:00 UTC bar was dropped from the cache.

## Empirical direction (batch 56)

Combined print: -$62,191.95 across 12,516 trades (-$4.97/trade, PF 0.84, win rate 32.2%, Sharpe -2.37, MaxDD -24.5% on the $300k combined curve). Gross +$13,570.68 before $75,762.63 in fees — this batch loses ONLY after fees, the third consecutive fee-story batch (54, 55, 56); the gross-positive print is thin and driven by the two nominal winners plus PMO's gross-positive churn. Two nominal winners (ehlers_mama +$1,551, PF 1.05; ehlers_fisher_transform +$456, PF 1.01 — both HYPE-driven, both thin). Per-coin: BTC -$36,206.95 (4,208 trades), ETH -$24,086.26 (4,223), HYPE -$1,898.74 (4,085). BTC is green in 0 of 10 strategies; ETH in 1 of 10 (ehlers_mama +$612); HYPE in 5 of 10 (pmo +$3,402, ehlers_fisher_transform +$2,796, supertrend_atr +$2,425, ehlers_roofing_filter +$2,069, ehlers_mama +$2,058). Failure modes: (1) slope-flip exits on fast averages churn to death — hma_trend + alma_trend combine for -$38,024 on 5,636 trades at ~29% win rates, MaxDD -62%/-66%; (2) always-in flip systems are stop-dominated — the three Ehlers systems combine for 2,276 stop exits vs 876 signal exits; (3) VWAP fades bleed slowly and MFI squats are mostly quiet hours, not absorption. No parameters were tuned to PnL. Per-coin detail lives in each strategy's BACKTEST.md / CALIBRATION.md.
Process note: all 10 slugs were diffed against main's live API tree before building; no duplicates. Backtest numbers re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796479200000), 2026-03-14 22:00 UTC → 2026-12-05 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,376 bars, HYPE 6,374) and matched every builder's numbers exactly; combined PF/win rate/Sharpe/MaxDD computed independently from the aggregated trade frames (12,516 trades, 4,024 wins, 32.2%). Equity-curve net on the $300k curve is -$61,707.56; the -$484.39 gap vs the closed-trade sum is open positions' mark-to-market at window end. Full new test suite: 171 tests green. Candle cache extended +24 bars/coin to 2026-12-05 13:00 UTC with no API failures (scripts/extend_cache56.py); funding cache not extended (funding OFF for this batch).

## Batch 57 — 2026-12-06

| Strategy | Mechanism | Combined result |
|---|---|---|
| carry_v2 | Maker-executed, persistence-gated funding carry (ledger experiment #1): enter only when trailing-24h mean funding > 0.0025%/hr + predicted funding agrees (live-only leg); ALO both legs (80% maker + 20% IOC-taker fallback), ≥7-day hold, rotate only when replacement beats incumbent by > 2× rotation cost | FAIL: net +$33.65 on $10,000, APR 2.05% vs 4.5% gate — gross funding $55.25, fees $21.60, 0 switches, 290/1,440h invested (20.1%); HYPE only, BTC/ETH gate never fired (funding ran ~0.0006–0.0012%/hr, below the 2×-baseline gate); pure-maker sensitivity 2.39% / all-taker 0.68%, still below gate; spot-leg borrow/custody costs and basis risk NOT modelled, so 2.05% is an upper bound |
| markout_scorer | Zhai (Baruch, Aug 2026) replication (ledger experiment #2): notional-weighted signed markouts per wallet, Spearman ρ across two adjacent 10-day windows, gate ρ > 0.3; 15 vaults via live userFills | INCONCLUSIVE: 60s gate n=0 — 1m candles only reach back ~3.5 days, zero W1 coverage; 10min ρ = 0.309 (n=10, marginal PASS), 15min ρ = 0.261 (n=10, FAIL); W1 3,713 fills / W2 6,345 fills, 58 coins; horizons disagree and neither approaches Zhai's ρ ≈ 0.52 — no robust persistence in this 15-vault sample, do not advance slow-copy on this evidence; no 10s number anywhere (public REST cannot resolve 10s) |
| slow_copy_book | Slow-copy paper book with follower-gap ledger (ledger experiment #3): copy only markout-positive, DD < 30%, median hold ≥ 4h, ≥ 50 trades, no coin > 80% volume; ALO at leader price or better, 0.1% slippage cap, exits mirrored exactly; $1,000/trade | INCONCLUSIVE: 1/15 eligible (69 Jump Street); 78 copied trades, only 5 filled (53 entry-missed + 20 exit-missed, all slippage-cap in the Nov 30–Dec 6 crash); realized −$182.91 on the 5 filled (book +$452.37 only incl. $635.28 unrealized MTM on 20 open lots); median gap −$30.09 vs median leader edge −$5.91 (edge negative — gap share undefined); 78 < 100 trades so the gate is untestable; DD% gate is fragile (peaks of tens of dollars → DD 1,607–5,316%) |
| fade_loser_book | Fade-the-loser paper book (ledger experiment #4): fade ONLY wallets that are BOTH bottom-decile markout AND net-PnL-negative over 90 days (dual gate — a PnL-negative overtrader can be markout-positive); inverted mirror, half size $500/trade, maker fees | FAIL (no book): 0/15 pass the dual gate, 0 faded trades, $0.00; gate-A passers (69 Jump Street, AIQuantPulse) are both net-profitable and gate-B passers (6 wallets) are all markout-positive — the overtrader trap is real (Black Ops −$349,657 net with the most positive markout +0.00164, Ultron −$246,284 at +0.00138); 60s markout ran on a 1h-bar proxy (1m retention) that failed validation vs true 60s markouts (Spearman ρ = −0.15, n=11), so the result is conditional on the proxy; 84,842 fills recovered via time-paged userFillsByTime |
| execution_ab | Execution-layer A/B + cost-model calibration (ledger experiment #5): re-run day_of_week_effect, hammer, pmo_price_momentum under taker 11bp / maker-naive 3bp / maker-with-adverse-selection-haircut 9bp (haircut 3bp/side from Zhai's 3.11bp top-wallet markouts), plus 2bp/side sensitivity and REST latency probe | Calibration: day_of_week_effect +$6,667 and hammer +$3,712 survive the 9bp haircut model (GRADUATE to forward paper); pmo_price_momentum +$42.86 is marginal (PF 1.00, expectancy $0.04/trade, Sharpe 0.15) — a breakeven artifact, not a robust pass; taker → haircut: dow +$6,269 → +$6,667, hammer +$3,505 → +$3,712, pmo −$1,399 → +$43; winners' gross edge ~45–46bp/trade vs pmo's ~9.2bp is why they survive; REST RTT median ~437–480ms, p95 ~532–738ms (WS ack unmeasured — deferred) |
| cascade_standaside | Liquidation-cascade stand-aside overlay (ledger review #6): cascade bar = range > 3× ATR(14) + volume > 2× 20-bar median + \|close−open\| > 1.5× ATR(14); suppress new entries for the next 6 bars, existing positions keep risk exits; applied to day_of_week_effect + hammer | Mixed: day_of_week_effect HELPS (+$595.90, 225 → 199 trades, PF 1.58 → 1.76, Sharpe 2.06 → 2.32); hammer HURTS (−$478.05, 119 → 115 trades, PF 1.55 → 1.48); combined +$117.86 (314 trades, net +$9,892.30, PF 1.64) — strategy-dependent, not a universal filter (overlay fights hammer's own reversal logic); 155 cascades (BTC 61, ETH 73, HYPE 21), 879 stand-aside bars (4.6%); measured 6-bar continuation 41.3% (64/155) vs the review's ~44% |

## Empirical direction (batch 57)

Combined print (closed-trade basis, new-trade logic only): +$9,743.04 across 321 closed trades (+$30.35/trade, PF 1.63, win rate 43.6% = 140/321). Gross +$12,576.36 before $2,833.33 in fees. Read the headline honestly: this is the first net-positive batch print since batch 43, but it is NOT new alpha — $9,892.30 of the $9,743.04 is the cascade overlay applied to the two already-known registry winners (day_of_week_effect, hammer) re-run on the longer window; the four genuinely new experiments produced no edge (carry_v2 FAIL at 2.05% APR, markout INCONCLUSIVE, slow-copy INCONCLUSIVE at 78 < 100 trades, fade FAIL with no eligible wallet). The execution A/B re-runs (1,419 trades) are excluded from the batch totals to avoid double-counting — they graduate day_of_week_effect and hammer to forward paper under the maker-haircut model, while pmo's +$42.86 is a breakeven artifact. No combined Sharpe/MaxDD is reported: the books are heterogeneous ($30k directional overlay + $10k carry + $1,000/trade copy) with no single combined curve. The copy thesis is now on probation: the markout replication could not be evaluated at 60s from public REST data (1m retention ~3.5 days), the 10min/15min horizons disagree (ρ 0.309 vs 0.261), and the slow-copy book filled only 5 of 78 attempts in a crash week. Next: collect 1m candles live (or a 1m archive) before re-running the markout gate, and replace the fragile DD% gate with a dollar-based drawdown. No parameters were tuned to PnL. Per-unit detail lives in each unit's BACKTEST.md / CALIBRATION.md.
Process note: all 6 slugs were diffed against main's live API tree before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code and matched every builder's numbers exactly — directional window t in [1773525600000, 1796565600000), 2026-03-14 22:00 UTC → 2026-12-06 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,400 bars, HYPE 6,398; carry 60-day window 2026-10-07 14:00 → 2026-12-06 14:00 UTC; markout / slow-copy / fade live windows 2026-11-16 14:00 → 2026-12-06 14:00 UTC (two adjacent 10-day windows). Combined PF/win rate computed independently from the aggregated trade frames (321 trades, 140 wins, 43.6%). Full new test suite: 164 tests green. Candle cache extended +24 bars/coin to 2026-12-06 13:00 UTC and funding cache +48 rows/coin to the same bar with no API failures (scripts/extend_cache57.py, scripts/extend_funding_cache57.py); the partial 14:00 UTC bar was dropped from the cache.

## Batch 58 — 2026-12-07

| Strategy | Mechanism | Combined result |
|---|---|---|
| piercing_line | Long-only bullish piercing-line reversal on 1h bars (prior long red body + open below prior low + close above prior body midpoint), 1.5× ATR stop, 24-bar max hold | +$288.55 taker / +$296.90 maker-haircut, 5 trades, PF 2.11 — net-positive dollars but n=5, a frequency failure (~1 per 3,854 bars); do not graduate, do not loosen the definition |
| weekend_effect | Friday 20:00 UTC momentum into the weekend (direction = Friday return), exit Monday 00:00 UTC, volatility filter skips if Friday 19:00 bar range > 2× ATR(14) | FAIL: -$1,996.01 taker / -$1,873.26 maker-haircut, 112 trades, PF 0.64, gross -$1,325.44 — Friday momentum reverses over the weekend; not a fee story; do not flip the sign on this window |
| markout_universe | Markout persistence on a 95-wallet universe (15 vaults + top-80 leaderboard by 30d volume), 10/15/60min markouts via paged 5m candles, gate Spearman ρ > 0.3 | MIXED: 10min ρ = 0.321 PASS (n=15, marginal), 15min ρ = 0.086 FAIL, 60min ρ = -0.136 FAIL; 506,559 fills; only 15 qualify (target ≥50 missed — 28 traded in one window only, 11 zero fills); 5m proxy validated vs 1m (wallet ρ 0.77–0.98); no robust persistence |
| slow_copy_v2 | Slow-copy book v2: dollar-based drawdown gate (≤ 5× median fill) replacing the fragile DD%, 30-day window, batch-57 markout ranking as input | INCONCLUSIVE: 0/15 eligible, 0 copied trades, $0.00 realized — the dollar-DD gate binds (11/13 active wallets fail, incl. all 5 ranking-positive); median-fill anchor is fragile to order-splitting (noted, threshold not re-tuned) |
| fade_v2 | Fade-the-loser v2 on an expanded 55-wallet universe (15 vaults + 40 leaderboard), dual gate (bottom-decile markout AND net-PnL-negative over 90 days), half size $500/trade, maker fees, dir-based fill signing | Technical PASS: +$2,727.13, 1,943 trades, PF 2.27 — but single-wallet-driven (aac091f5 +$4,090.81; ex-it -$1,363.68); 220 open lots, -$1,363.84 unrealized, no open-lot cap; do not graduate |
| forward_paper | Forward-paper harness for graduated day_of_week_effect + hammer: bar-by-bar replay with no lookahead, 9bp maker-haircut costs, daily CLI, idempotent JSON ledger | Harness validated: Dec 1–7 replay, 7 paper trades, +$1,017.75 under the haircut model, exact agreement with the house harness on all 12 pairs; cascade overlay a no-op (0 entries vetoed); OVERLAP DISCLOSED — this week is inside batch 57's selection window, so it is not fresh OOS evidence; needs 4–8 genuinely OOS weeks from Dec 7 |

## Empirical direction (batch 58)

Combined print (closed-trade basis, new-trade logic only): +$1,019.66 across 2,060 trades (+$0.49/trade, PF 1.13, win rate 38.1% = 785/2,060). Gross +$1,783.36 before $763.70 in fees. Read the headline honestly: the third net-positive batch print, but the second in a row that is NOT new alpha — fade_v2's +$2,727.13 is a single-wallet artifact (aac091f5), and the two directional units net -$1,707.46 combined. The copy thesis stays on probation: markout persistence is still not robust at n=15 (10min marginal pass, 15/60min fail), slow-copy has no eligible wallet under the stricter dollar-DD gate, and fade's technical pass does not graduate. The batch's durable contributions are the forward-paper harness (dow + hammer now have a daily out-of-sample runner) and the batch-57 fade correction: fade_loser_book signed Hyperliquid side "A" as a buy — backwards — negating all its markouts, so batch 57's fade FAIL (0 eligible) and its Black Ops/Ultron "most markout-positive" headline do not stand (corrected: Black Ops -0.00239, Ultron -0.00108); its book also reset position to 0.0 after any close, losing remainders on partial closes. Scope-checked: markout_scorer and slow_copy_book sign from dir first with the correct A/B fallback, so batch 57's markout persistence rhos and slow-copy results stand. No combined Sharpe/MaxDD is reported: the books are heterogeneous ($30k directional + $500/trade fade) with no single combined curve. No parameters were tuned to PnL. Per-unit detail lives in each unit's BACKTEST.md / CALIBRATION.md.
Process note: all 6 slugs were diffed against main's live API tree before building; morning_star and turn_of_month were rejected as already shipped. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796652000000), 2026-03-14 22:00 UTC → 2026-12-07 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,424 bars, HYPE 6,422) and matched every builder's numbers exactly; combined PF/win rate computed independently from the aggregated trade frames (scripts/aggregate_batch58.py: directional frames exact, fade win/loss dollar sums derived from its net + PF). forward_paper's 7 paper trades are excluded from batch totals (replay of shipped strategies). Full new test suite: 127 tests green. Candle cache extended +24 bars/coin to 2026-12-07 13:00 UTC with no API failures (scripts/extend_cache58.py); funding cache not extended (funding OFF for this batch). CI fix (2 commits, final count 27): markout_universe's vault-list default pointed outside the repo (~/workspace/copy-trading/paper_targets.json) and failed CI on 2 tests; the 15 public vaults now ship in-repo as strategies/markout_universe/vault_targets.json (byte-identical to the tracker's list), slow_copy_v2's run-script default points at the same file, and all 127 new tests pass with HOME pointed at an empty directory.

## Batch 59 — 2026-12-08

| Strategy | Mechanism | Combined result |
|---|---|---|
| markout_1m | Markout persistence on true 1m candles (ledger experiment #2): 1m retention verified live at 3.47 days (5,000-bar cap); two adjacent 36h windows (Dec 5 12:00 → Dec 7 00:00, Dec 7 00:00 → Dec 8 12:00 UTC), 55 wallets, 329,743 fills; signed markouts at 60s/300s/600s; Spearman gate ρ > 0.3 | MIXED: 60s ρ = +0.500 PASS (n=17, first evaluable 60s gate), 300s ρ = +0.118 FAIL, 600s ρ = −0.061 FAIL — horizons disagree (same pattern as batches 57/58), 60s pass partly "worst stay worst"; do NOT advance slow-copy on this evidence; 5m proxy validated vs true 1m (wallet ρ 0.928); 1m cache seeded (4,998 bars/coin, scripts/collect_1m.py for future batches) |
| slow_copy_v3 | Slow-copy book v3 (ledger experiment #3): new dollar-DD gate anchored at ≤ 2% of 30-day gross fill volume (order-splitting-invariant; replaces v2's median-fill anchor that left 0/15 eligible); 95-wallet universe, 30-day window ending 2026-12-08 14:00 UTC; ALO at leader price or better, 0.1% slippage cap, exits mirrored exactly, $1,000/trade; follower-gap ledger | FAIL: 2/55 eligible (AIQuantPulse, LB#35); 2,095 attempted, 431 filled (20.6%), 1,123 entry-missed + 541 exit-missed (99% slippage-cap); realized −$461.95 (unrealized MTM −$29,468.51 on 541 open lots excluded); median gap $0.47 / median leader edge $4.62 = 10.2% pooled but W1 344.5% / W2 129.8%; filled trades alone lose −$380.80 — the follower fills the losers and misses the winners; hold gate (not DD) now binds (16/22 markout-positive fail it). Endpoint alert: userFillsByTime returns time-varying answers for the same wallet+range (LB#2 W2: 21,195 → 19,295 → 0 on re-query) — fill counts are lower bounds |
| fade_v3 | Fade-the-loser v3 (ledger experiment #4): NON-overlapping windows (90-day screen Aug 20 → Nov 18, 20-day sim Nov 18 → Dec 8); open-lot cap 50 + per-wallet 25% share cap; dual gate (bottom-decile markout AND net-PnL-negative); half size $500/trade, maker fees; dir-first signing with a side-"A" regression test | FAIL: 1 eligible (winning-fortunes, first vault ever to pass the dual gate); 37 trades, net +$37.07, PF 1.23 — a scratch, not a print; ex-top-wallet net $0.00; 1 open lot at end (peak 8, caps never bound live); 15min markout used (5m candles return [] over the screen window — earliest 5m bar ~Nov 21, would reintroduce overlap) |
| forward_graduation | Graduate day_of_week_effect + hammer to forward paper with maker execution (ledger experiment #5 graduation): ALO fill simulation (limit at signal close, fills only on trade-through within 6 bars), 9bp maker-haircut costs, idempotent daily runner + JSON state | HOLDS: replication on the batch-59 window — dow house +$6,565.85 / ALO +$6,919.48 (227 trades), hammer house +$3,712.15 / ALO +$3,712.96 (114 trades); ALO does not erode the edge (dow improves +$354); first OOS day (Dec 7 14:00 onward): 24 bars/coin, 0 fills, 1 open HYPE long (entry $59.99, Dec 8 12:00, MTM −$49.02) — the 4–8 week OOS clock starts today; replication window is 99% the selection window, so this is stability, not new evidence |
| carry_v3 | Funding carry v3 (ledger experiment #1): STRICT gate (trailing-24h mean > 0.0025%/hr AND current hour rate > trailing-24h mean); rotation only when replacement beats incumbent by > 2× rotation cost (11.26 APR points); 60-day window Oct 9 → Dec 8; maker-first legs; spot-leg costs NOT modelled (APR is an upper bound) | FAIL: net +$37.73, APR 2.30% vs 4.5% gate (HYPE only, 338h invested, 0 switches, 2 opens); pure-maker sensitivity 2.64%, all-taker 0.93% — no execution model clears the gate; strict gate cut HYPE gated hours 74 → 25 but both opens fired at the same timestamps as v2 — selectivity without a participation floor is not the fix; the shortfall is the regime (funding ~0.0006–0.0012%/hr), not gate design |
| wallet_flow_gate | Daily cross-sectional top-wallet flow z-score (research review #7) as a gate on dow/hammer entries: longs only when flow z > 0, shorts only when z < 0; 15 vaults, 186,927 fills; tested on the batch-59 window under taker 11bp and maker-haircut 9bp | FAIL: gate vetoes the winning legs — dow +$6,166 → −$288 taker (PF 1.56 → 0.95, 228 → 109 trades, −$6,454), hammer +$3,505 → +$1,858 (PF flat 1.55 → 1.53, frequency halved); sign-vetoes alone still lose (dow −$3,312), so the verdict does not depend on the 31-day warmup; daily top-wallet flow z carries no usable directional information for 1h-bar entries — consistent with flow predicting at seconds horizons; do not tune the threshold |
| execution_ab_v2 | Execution A/B v2 (ledger experiment #5): WebSocket latency measured (no orders placed) + re-run dow/hammer/pmo under taker 11bp / maker-naive 3bp / maker-haircut 9bp + 2bp/side sensitivity on the extended window; haircut calibration vs measured markouts | Calibration: dow GRADUATE (+$6,565.85 haircut), hammer GRADUATE (+$3,712.15 haircut), pmo MARGINAL (+$217.48, PF 1.00 — verdict flips at 2bp haircut); 3bp/side haircut HOLDS (median wallet markout 1.4–2.1bp < 3bp; charging 3bp assumes every fill is toxic-tail, a conservative upper bound); WS subscribe→first message 106–257 ms, ~1% of trades arrive >2s late (max 21.7s); REST RTT median ~518–543 ms (batch 57: ~437–480 ms); VM clock lags the server ~0.5s — discipline NTP before any sub-second work |

## Empirical direction (batch 59)

Combined print (closed-trade basis, new-trade logic only): +$1,183.00 across 638 trades (+$1.85/trade, PF 1.07, win rate 40.6% = 259/638). Gross +$2,865.39 before $1,682.39 in fees. Read the headline honestly: the fourth net-positive batch print, and the third in a row that is NOT new alpha — the print is dominated by the wallet_flow_gate hammer re-run (+$1,857.71, a registry winner through a failed filter) while every genuinely new mechanism failed its gate: carry_v3 FAIL (2.30% APR), slow_copy_v3 FAIL (realized −$461.95, only 20.6% of copies filled), fade_v3 FAIL (37 trades, single-wallet scratch), wallet_flow_gate FAIL (destroys the dow edge), markout_1m MIXED (60s ρ +0.500 technical pass, 300s/600s fail — no robust persistence). The durable contributions are the forward-graduation runner (dow + hammer now run daily OOS with ALO fills from Dec 8), the 1m candle archive collector (future batches accumulate real 1m history), the WS latency measurement (sub-second, effectively real-time; REST remains the binding latency), and the userFillsByTime time-variance alert (same wallet+range re-queried returns different fill counts — treat all fill counts as lower bounds). The copy thesis stays on probation: the hold gate, not the drawdown gate, now binds slow-copy (16 of 22 markout-positive wallets hold < 4h), and the follower fills the leaders' losers while the winners gap past the slippage cap. No combined Sharpe/MaxDD is reported: the books are heterogeneous ($1,000/trade copy, $500/trade fade, $10k carry, $30k directional gated) with no single combined curve. No parameters were tuned to PnL. Per-unit detail lives in each unit's BACKTEST.md / CALIBRATION.md.
Process note: all 7 slugs were diffed against main's live API tree before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796738400000), 2026-03-14 22:00 UTC → 2026-12-08 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,448 bars, HYPE 6,446) and matched every builder's numbers exactly (execution_ab_v2, carry_v3, forward_graduation replication, wallet_flow_gate --use-cache all reproduced to the cent; markout_1m / slow_copy_v3 / fade_v3 are live-fill runs, verified from their result files + code review, not re-fetched — slow_copy_v3's own run documents that userFillsByTime answers change between queries). Combined PF/win rate computed independently from the aggregated trade frames (scripts/aggregate_batch59.py: slow_copy filled-trade frame exact, fade + gated-run win/loss dollar sums derived from net + PF, carry 2 wins). Reconciliation note: slow_copy_v3's realized net −$461.95 vs its filled-trade frame sum −$380.80 — the $81.15 gap is exit fees accrued on the 541 open lots (541 × $0.15), counted as realized cost in the book's ledger split. forward_graduation's replication and execution_ab_v2's re-runs are excluded from batch totals (replays of shipped strategies). Full new test suite: 189 tests green under local pandas 2.1.4 / numpy 1.26.4 AND under a venv with pandas 3.1.2 / numpy 2.5.5 (CI versions). Candle cache extended +24 bars/coin to 2026-12-08 13:00 UTC and funding cache +48 rows/coin to the same bar with no API failures (scripts/extend_cache59.py, scripts/extend_funding_cache59.py). forward_graduation's replication_results.json (346 KB dump) was NOT committed — the numbers live in its BACKTEST.md.

## Batch 60 — 2026-12-09

| Strategy | Mechanism | Combined result |
|---|---|---|
| markout_v2 | Markout persistence v2 (ledger experiment #2): expanded universe (95 wallets, 69 attempted, 665,220 fills), 1m archive (retention 3.472d), two adjacent 10-day windows (Nov 19 → Nov 29, Nov 29 → Dec 9) + replication split R1/R2 (~2.2d halves); signed markouts at 60s/300s/600s, dir-first signing; Spearman gate ρ > 0.3 | FAIL: 10-day 60s INCONCLUSIVE by construction (archive starts Dec 5, W1 has no 60s grid); 300s ρ = +0.045 / 600s ρ = +0.177 FAIL (n=22); replication 60s ρ = +0.191 FAIL (n=16, target n≥30 missed), 300s ρ = +0.503 PASS (thin halves, different horizon), 600s ρ = −0.047 FAIL — batch 59's 60s pass (ρ +0.500, n=17) does NOT replicate; R1 top (Apex +12.29bp) flips negative in R2; a real 10-day 60s test is impossible until the archive spans both windows (~Dec 15); LB#10 returned 2,000 fills then 0 on re-query — time-variance alive at the attempt level |
| slow_copy_v4 | Slow-copy book v4 (ledger experiment #3): wallet-labeled gap ledger + fills-first gating (screen by fill feasibility before markout rank); ALO queue-position fill model (trade-through fills, per Albers et al. + stratmill queue-sim note); exit-fee reconciliation closes (realized = filled-frame + open-lot entry fees); eligibility markout-positive + dollar-DD ≤ 2% of 30d volume + median hold ≥ 4h + ≥ 50 trades; $1,000/trade, maker fees | FAIL: 1/51 eligible (AIQuantPulse only); 2,135 in-scope round trips, 999 filled (46.8% — vs v3's 20.6%), 562 entry-missed + 574 exit-missed; realized −$6,880.81 (filled-frame −$6,794.71, PF 0.745, WR 40.8%, expectancy −$6.80/trade); median gap share 4.3% PASSES the <25% gate — but the book loses anyway; the finding is SELECTION, not the gap: filled trades' leader edge −$6,495.01 (mean −$6.50, WR 41.5%) vs missed trades +$23,937.10 (mean +$21.07, WR 66.2%) — a $27.57/trip selection gap; the ALO queue fills the losers and misses the winners, exactly as Albers predicts for back-of-queue fills; touch vs trade-through fill rates identical (46.79%), so v3's touch rule was not the flaw |
| fade_v4 | Fade-the-loser v4 (ledger experiment #4): widened universe (95 wallets, 545,099 screen fills) to get ≥ 3 eligible; NON-overlapping windows (90-day screen Aug 20 → Nov 18, 20-day sim Nov 18 → Dec 9); dual gate (bottom-decile markout AND net-PnL-negative) with dir-first signing + side-"A" regression test; open-lot cap 50 + per-wallet 25% share cap; half size $500/trade, maker fees | FAIL: 3 eligible (winning-fortunes reproduces v3 exactly, +$37.07 on 37 trades; LB#50 0x524ed67d 34,780 trades, −$40,359.89, PF 0.54 — 75.6% of the book; LB#77 11,209 trades, −$1,282.76); 46,026 trades, net −$41,605.57, gross −$38,074.59, fees $3,530.98, PF 0.60, WR 47.7% — a real negative, not a scratch; it loses on price, not fees; markout validation Spearman ρ = 0.91 over 14 wallets (15m vs 5m grids); NEW BUG FOUND: the inherited fade_v3 book engine decrements open_total on every take including partial takes, so the counter drifts to −21,779 while the book ends with 736 true open lots ($368,000 notional) — the 50-lot cap never actually bound; fix queued, fade_v3/book.py not edited here |
| carry_v4 | Funding carry v4 (ledger experiment #1 — REGIME-TRIGGERED redesign): deploy a coin only when trailing-30d mean funding > 25% APR-equivalent AND > 80% of trailing-720 hours positive (trigger from the independent Dec 4 lzwjava measurement); HONEST spot-leg costs modelled for the first time (spot maker 4.0bp + perp maker 1.5bp = 11bp maker-only RT); 90-day window Sep 10 → Dec 9, BTC/ETH/HYPE/SOL scan; gate any coin clears 4.5% net APR | FAIL: 0 hours deployed on all four coins, funding $0.00, net $0.00 — max trailing-30d-mean APR 12.61% (HYPE), 9.78% BTC, 10.19% ETH, 8.68% SOL, all ~half the 25% band; 0 trigger days standard/reverse on every coin; falsification window (v3 window Oct 9 → Dec 8) identical — 0 trigger days (v3's gate deployed HYPE 338h there for 2.30% APR, so the 30d trigger is stricter than the regime that produced v3's already-failing print); regime shortfall confirmed at the 90-day scale — carry fires only in mania weeks that did not occur in this window |
| forward_paper_v2 | Forward-paper OOS day 2 (ledger experiment #5): replay Dec 8 14:00 → Dec 9 13:00 UTC (144 bars) with the same ALO simulation as forward_graduation but STRICT trade-through fills only (touch no longer fills, per stratmill); 9bp maker-haircut costs; idempotent JSON state; WS ack-latency proxy + NTP clock check | HOLDS: 1 fill, net −$125.72 (the open hammer HYPE long, entry Dec 8 12:00 $59.993, stopped out on the Dec 8 15:00 bar low $57.842, exit limit $57.856 filled Dec 8 16:00 on a genuine trade-through); 0 open positions at Dec 9 13:00; one stop-loss trade is noise, not a falsification; WS trades subscribe→first-trade-message median 302ms (first measurement of this, closest public proxy for order-ack latency); WS allMids 264ms; REST RTT 743–1,013ms with 5/8 attempts failing (IncompleteRead ×4, 429 ×1); VM clock still lags the server ~0.8s median (batch 59: ~0.5s) — discipline NTP before any sub-second work |
| flow_gate_v2 | WEEKLY cross-sectional top-wallet flow z as gate on dow/hammer (research review #7): trailing-7-day flow per coin, z vs trailing 30 weekly observations; longs only when z > 0, shorts only when z < 0; same 15-vault universe, dir-first signing; batch-59 window, taker 11bp + maker-haircut 9bp | FAIL: gated net AND gated PF both below ungated, so the pre-registered gate fails — combined haircut ungated 348 tr, +$10,167.09, PF 1.59 → gated 158 tr, +$3,735.90, PF 1.50 (taker: $9,560.37 / PF 1.55 → $3,477.27 / PF 1.46); per strategy: dow $6,565.85 / PF 1.61 → $2,868.00 / PF 1.69 (130 vetoed), hammer $3,601.24 / PF 1.56 → $867.90 / PF 1.26 (60 vetoed); the gate helps in 2 of 6 cells and destroys the two biggest winners (dow ETH $3,535.59 → $532.60; hammer ETH $2,695.32 → $495.30); weekly aggregation does NOT rescue the gate — confirms the daily verdict that flow predicts at seconds horizons, not 1h-bar horizons; no threshold/window tuning attempted |
| cascade_filter_v2 | Cascade stand-aside refinement (ledger review #6): same cascade definition (range > 3× ATR(14) + volume > 2× 20-bar median + \|close−open\| > 1.5× ATR(14)); measure adverse selection avoided (6-bar post-entry markouts of post-cascade vs other entries); refined rule — stand aside only 3 bars AND only when the cascade closes against the signal (directional) vs batch-57 blanket 6-bar rule vs no filter; dow + hammer, maker-haircut 9bp primary | PASS (on the letter, by $47): combined haircut none $10,167.09 (348 tr, PF 1.59) · blanket6 $10,228.10 (318, PF 1.66) · dir3 $10,275.46 (337, PF 1.62); dir3 beats blanket6 by +$47.36 and none by +$108.37 → gate passes; per strategy it splits: dow blanket6 best ($7,115.57 vs dir3 $6,603.51), hammer dir3 best ($3,671.95 vs blanket6 $3,112.53); markouts: post-cascade entries average −8.4bp (dow) / −22.2bp (hammer) vs +30.0bp / −6.1bp otherwise — standing aside does avoid adverse selection on average — BUT the directional split contradicts the hypothesis: "toxic" entries (cascade against) averaged +26.8bp (dow, n=10) / +53.5bp (hammer, n=1); honest read: PASS per the pre-set gate, but a $47 margin on ~$10k net is noise and the mechanism story is not supported |
| maker_pullback | Maker-first pullback-to-VWAP limit-entry strategy on 1h bars (new 1h strategy, allowed only under the ledger's honest cost hurdle): trend filter = 50-bar EMA; limit posted at daily-reset session VWAP on pullback; fill ONLY on trade-through (never touch-fill, per stratmill/Albers); exits 2× ATR target / 1× ATR stop, 24-bar max hold; maker-haircut 9bp RT primary | FAIL: 1,675 posted, 1,221 filled (72.9% fill rate), 1,221 trades, WR 32.8%, haircut net −$12,426.03, gross −$1,438.33, fees $10,987.70, PF 0.84, Sharpe −1.91, maxDD −54.7%, expectancy −10.2bp (taker −$14,867.74, expectancy −12.2bp; naive 3bp −$5,100.90, PF 0.93); it loses BEFORE fees (gross negative), so no cost model rescues it; target-hit rate 30.8% vs 33.3% break-even for 2:1 R:R; shorts less-bad (+$724 gross) than longs (−$2,162 gross) but both lose after fees; falsification check vacuous at 1h granularity — touch-fill and trade-through give identical results (zero bars have low exactly equal to VWAP), so the failure is on the merits, not a fill artefact |

## Empirical direction (batch 60)

Combined print (closed-trade basis, new-trade logic only): −$50,636.96 across 48,583 trades (−$1.04/trade, PF 0.78, win rate 47.1% = 22,896/48,583). Gross −$33,267.17 before $17,369.78 in fees. Read the headline honestly: the worst batch by dollars since the fee-story era, and the first batch where the loss is NOT a fee story — fade_v4 alone is −$41,605.57 across 46,026 trades with gross −$38,074.59 (it loses on price, not fees), and maker_pullback loses before fees too. Three independent copy-thesis failures land on the same day: markout persistence does not replicate at 60s (ρ +0.191, n=16, vs batch 59's +0.500), slow-copy's gap gate passes (4.3% < 25%) yet the book loses −$6,880.81 because the ALO queue fills the leaders' losers and misses their winners ($27.57/trip selection gap), and fade-the-loser is a real 46k-trade negative driven by one wallet (LB#50 −$40,359.89). Carry's regime trigger never fired in 90 days (max 30d-mean APR 12.61% vs the 25% band), the weekly flow gate confirms the daily verdict (flow predicts at seconds horizons), and the cascade refinement passes its gate by $47 — noise. The durable contributions are the curl transport for live fetches (urllib truncates large Hyperliquid responses in this environment — IncompleteRead on 39MB leaderboard, ~700KB fills, ~500KB candles; curl completes the same requests), the fade open-lot-cap bug (counter drifts to −21,779 while 736 true lots sit open), the forward-paper OOS day-2 ledger (graduation HOLDS after the HYPE stop-out), and the WS trades-latency measurement (302ms median). The copy thesis is now CLOSED, not on probation: persistence fails, selection fails, fade fails — three different mechanisms, same verdict. What remains live is the forward-paper graduation of dow + hammer (OOS clock running) and the carry trigger as a mania-only deployment rule waiting for a regime that has not occurred in 90 days. No combined Sharpe/MaxDD is reported: the books are heterogeneous ($1,000/trade copy, $500/trade fade, $10k directional) with no single combined curve. No parameters were tuned to PnL. Per-unit detail lives in each unit's BACKTEST.md / CALIBRATION.md.
Process note: all 8 slugs were diffed against main's live API tree before building; no duplicates. Backtest numbers were re-run by the coordinator on the final shipped code on the fixed window (t in [1773525600000, 1796824800000), 2026-03-14 22:00 UTC → 2026-12-09 14:00 UTC exclusive, last bar 13:00 UTC; BTC/ETH 6,472 bars, HYPE 6,470) and matched every builder's numbers exactly (maker_pullback, cascade_filter_v2, flow_gate_v2 --use-cache, carry_v4 all reproduced to the cent; forward_paper_v2 re-run was idempotent — 0 new bars, 0 fills, ledger state unchanged, same final numbers; markout_v2 / slow_copy_v4 / fade_v4 are live-fill runs, verified from their result files + code review, not re-fetched — all three units document that userFillsByTime answers change between queries). Combined PF/win rate computed independently from the aggregated trade frames (scripts/aggregate_batch60.py: slow_copy filled-trade frame exact, fade + maker + cascade win/loss dollar sums derived from net + PF). Reconciliation note: slow_copy_v4's realized net −$6,880.81 vs its filled-trade frame sum −$6,794.71 — the $86.10 gap is entry fees accrued on the 574 exit-missed open lots (574 × $0.15), counted as realized cost in the book's ledger split. flow_gate_v2's gated run is excluded from batch totals (it re-runs the same base dow+hammer trades as cascade_filter_v2's dir3 variant — counting both would double-count; its numbers are in its own unit). forward_paper_v2's 1 OOS fill (−$125.72) is excluded from batch totals (replay runner precedent). Full new test suite: 199 tests green under local pandas 2.1.4 / numpy 1.26.4 AND under a venv with pandas 3.1.2 / numpy 2.5.5 (CI versions), all with HOME pointed at an empty directory. Candle cache extended +24 bars/coin to 2026-12-09 13:00 UTC and funding cache +24 rows/coin to the same bar with no API failures (scripts/extend_cache60.py, scripts/extend_funding_cache60.py); 1m cache extended to ~6,597 bars/coin (collect_1m.py retried after transient IncompleteRead errors). The /tmp tmpfs filled during the CI-venv build (pip needs TMPDIR pointed at home storage) — noted for future batches.

## Batch 61 — 2026-12-10

| Strategy | Mechanism | Combined result |
|---|---|---|
| winner_placebo | Falsification of registry winners dow+hammer: 10,000 sign-flip permutation of closed-trade PnLs + 200 seeded entry-shift placebos (k=1..336h excl. multiples of 168), haircut 9bp RT | PASS with caveat: combined sign-flip p=0.0011, real net +$10,167.09 at 100th pct of shift placebos (p95 $5,714.75); hammer alone p=0.054 marginal; neither test corrects for selection from ~670 strategies (Bonferroni p≲7.5e-5) — worth forward paper, not proven edge |
| cascade_placebo | Random-veto placebo for batch-60 dir3: 200 draws vetoing same count (11 entries) at random, matched per underlying/coin/side | FAIL decisively: dir3 improvement +$108.37 at 53.5th pct of random vetoes (p95 $650.90, emp. p=0.47); 55% of random vetoes improve on none — batch-60 margins were noise; do not carry dir3/blanket6 into forward paper |
| cost_breakeven | Round-trip cost sweep 0–60bp for dow/hammer/combined, fee fixed 1.5bp/side, slippage varied | PASS: breakeven RT dow 45.29bp / hammer 45.71bp / combined 45.44bp vs 9bp model (5.05x margin); gross edge +52.2bp/trade; weak leg hammer/BTC +5.3bp/trade; pass = not a cost artifact, selection caveat stands |
| portfolio_overlay | Combined dow+hammer: equal-weight baseline vs inverse-vol (weekly, trailing 30d) vs 10/5% drawdown throttle, daily returns 270d | FAIL: inverse-vol net $9,489.20 maxDD -3.39% vs baseline $10,537.79 / -3.12% (tilts away from profitable ETH books); throttle never triggered 0/270d; dow-hammer daily corr +0.123; hold equal weight. Counted baseline (trade frames): 348 trades, net +$10,167.09, gross $12,721.73, fees $2,554.64, PF 1.59 |
| carry_frontier | Funding-carry trigger frontier: thresholds 5–30% APR x positivity 50/65/80%, trailing-30d, 11bp RT/episode, $10k, full window | Selective triggers FALSIFIED: only 5% threshold cells clear 4.5% total-capital APR (8/54, in-sample near-always-on); always-on beats/ties every triggered cell (BTC 5.85% / ETH 5.62% / HYPE 8.67% total APR, upper bounds); >=15% deploys 0h on ETH/HYPE, >=10% 0h BTC |
| forward_paper_v3 | Forward-paper OOS day 3: strict trade-through ALO, 9bp haircut, seeded read-only from v2 state, idempotent | HOLDS: day-3 slice 144 bars, 0 closed fills, 2 dow shorts opened (ETH $1,509.50 MTM +$92.32, HYPE $64.388 MTM +$40.03); cumulative OOS 1 trade net -$125.72; harness idempotency verified byte-identical |

## Empirical direction (batch 61)

Combined print (counted book only): +$10,167.09 across 348 closed trades (+$29.22/trade, PF 1.59, win rate 43.1% = 150/348). Gross +$12,721.73 before $2,554.64 fees (maker-haircut 9bp RT). Read honestly: this is NOT new alpha and NOT a new trade set — five of six units are diagnostics on the same dow+hammer trades, so only portfolio_overlay's equal-weight baseline is counted (scripts/aggregate_batch61.py) to avoid double-counting; the Dec 9→10 extension closed no new trades, so the print reproduces batch 60's cascade-"none" book exactly. The batch's value is falsification: the winners survive sign-flip (p=0.0011) and entry-shift placebos (100th pct) and clear costs by 5x (breakeven 45.4bp RT), but selection from ~670 strategies is uncorrected and hammer alone is marginal (p=0.054) — forward paper remains the arbiter. Batch 60's cascade dir3 "pass" is now shown to be noise (53.5th pct vs random vetoes). Portfolio overlays do not help (inverse-vol hurts, throttle never fires at 3% maxDD, corr +0.123). Carry's selective trigger is falsified across the frontier — always-on funding collection (5.6–8.7% APR upper bound) beats every triggered cell in-sample; any deployment decision is about basis/margin risk, not trigger timing. Forward OOS day 3: 0 fills, 2 open dow shorts in profit, cumulative -$125.72 on 1 trade.
Process note: all 6 slugs diffed against main's live API tree before building (671 strategy dirs excl. tests, no duplicates). Window t in [1773525600000, 1796911200000), 2026-03-14 22:00 UTC → 2026-12-10 14:00 UTC exclusive; BTC/ETH 6,496 bars, HYPE 6,494. Candle cache +24 bars/coin and funding +24 rows/coin to 2026-12-10 13:00 UTC (scripts/extend_cache61.py, scripts/extend_funding_cache61.py). Full new test suite: 95 tests green, HOME=/tmp/empty, synthetic only. Coordinator re-ran portfolio_overlay runner and reproduced counted numbers to the cent; paper_tracker import smoke OK.

## Batch 62 — 2026-12-11

| Strategy | Mechanism | Combined result |
|---|---|---|
| selection_correction | Multiple-testing audit of batch-61 sign-flip p-values at 100/300/678 trials (Bonferroni/BH/Sidak + best-of-N null sim) | FAIL: combined Bonferroni p=0.7457 at 678 trials (0.11 even at charitable 100); expected false positives 33.9 at α=0.05; P(max t ≥ observed) 0.308 at 678 — significance claim does not survive selection; forward paper is the only arbiter |
| winner_subperiod | Split-half/thirds/monthly/rolling-60d stability of dow+hammer, haircut 9bp | PASS with caveats: both halves positive per underlying (dow +$3,977/+$3,275, hammer +$2,177/+$1,424); hammer T3 −$746 and 60d rolling ends −$397; dow Dec partial = 28.3% of its net |
| winner_leave_one_out | Leave-one-coin/weekday/month-out + top-k concentration | FAIL: no single exclusion flips net (worst minus-Thu +$4,391) but top-10 trades = 59.0% of net; ETH 59.1% and Thursday entries 59.5% of net |
| volatility_regime_gate | ATR%(14) vs expanding median (causal); low-vol-only gated rerun | PASS: gated 215 trades net +$7,620.88 PF 1.77 exp $35.45 vs ungated $30.92, retains 70.2% net/61.3% trades; net+Sharpe lower, PASS ≠ adopt |
| forward_paper_v4 | Forward OOS day 4, strict trade-through, seeded read-only from v3 | Ledger: 2 dow shorts closed (+$105.08 ETH, +$191.15 HYPE, one correlated Thursday episode); cumulative OOS 3 trades +$170.51 PF 2.36, 0 open; idempotent |
| execution_latency | Live HL REST RTT probe (40 samples) + Brownian delay-cost model | PASS: median RTT 283ms, p90 342ms, 0 failures; modelled 1s delay ≤0.90bp vs 9bp budget; REST≠WS/exchange caveat, slow maker book only |
| carry_deployment | Always-on carry deployment risk: spot-drag scenarios, negative-funding episodes, basis/margin stress | PASS: basket net APR 5.18% after 2% spot drag, worst-30d −0.063%; HYPE-dependent (BTC/ETH fail alone), 2.18% at 5% drag, basis unmodelled |
| funding_overlay_winners | Skip winner entries paying >0.001%/hr funding against position | FAIL: expectancy $30.92→$44.20 but net $10,853.60→$8,706.76 (154 skipped trades still +$2,146.84); funding cost is not eating the winners |
| risk_sizing_kelly | Kelly fractions + 5,000-path bootstrap ruin on winner trade returns | FAIL: half-Kelly ruin prob 100% (f*≈9.8–13.5x is selection-inflated); current size ann. vol ~38.6%, 10%-vol size = 0.259x — do not size up |
| drawdown_circuit_breaker | DD-halt grid 2/3/5% × 3/7/14d cooldown on combined stream | PASS fragile: only 2%/14d cell (maxDD −3.15%→−2.02%, net 106.8%) via a single halt episode; 3% cells worsen DD, 5% never triggers — consistent with luck |

## Empirical direction (batch 62)

Counted print (winner book once, scripts/aggregate_batch62.py): +$10,853.60 across 351 trades (PF 1.63, win 43.6%, gross +$13,418.93, fees $2,565.33, maker-haircut 9bp) — re-run registry winners extended one day (dow +3 trades/+$686.51), NOT new alpha; nine units are diagnostics/separate ledgers, not double-counted. The audit splits honestly: temporal stability and low-vol gating pass, always-on carry clears its deployment gate (HYPE-dependent), latency is a non-issue for the slow maker book, and forward OOS turned net-positive (+$170.51, n=3) — but selection correction kills the significance claim (Bonferroni p=0.75 at 678 trials), top-10 trades carry 59% of net, Kelly sizing off in-sample returns is ruinous, and the funding overlay and leave-one-out gates fail. Nothing here justifies sizing up or live capital; forward paper accumulation remains the decision path.
Process note: all 10 slugs diffed against main's live API tree before building (678 strategy dirs, no duplicates). Window t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC → 2026-12-11 14:00 UTC exclusive; BTC/ETH 6,520 bars, HYPE 6,518. Candle + funding caches +24/coin (scripts/extend_cache62.py, scripts/extend_funding_cache62.py). New tests: 111 green, HOME=/tmp/empty, synthetic only; paper_tracker import smoke OK.

## Batch 63 — 2026-12-12

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v5 | Forward OOS day 5, strict trade-through, seeded read-only from v4 | Silent day: 144 bars, 0 fills, 0 open; cumulative OOS unchanged 3 trades +$170.51 PF 2.36 (n=3, one correlated episode); idempotent |
| winner_coin_split | Per-coin + leave-one-coin-out decomposition of dow+hammer, haircut 9bp | PASS: 3/3 coins net-positive (BTC +$1,995 PF 1.34, ETH +$6,419 PF 2.16, HYPE +$2,440 PF 1.42), every LOCO book positive; ETH = 59% of net — broad in sign, concentrated in magnitude |
| winner_entry_delay | Entry-signal delay +1/+2/+4 bars vs baseline | PASS: +2-bar delay retains 78.0% of net ($8,469.62), +4 retains 65.3%; monotone decay, no latency cliff |
| winner_bootstrap | iid + week-block bootstrap on pooled winner trades (seeded) | PASS pooled: exp CI95 [$12.76, $49.85], P(exp<=0)=0.0004 (block [$6.73, $54.93], P=0.0051); hammer alone does NOT clear zero; selection caveat stands |
| trend_regime_gate | EMA200-aligned entries only vs ungated (contrast batch-62 vol gate) | FAIL: gated exp $30.88 vs ungated $30.92, retains 42.4% net; hammer strongly aligned, dow anti-aligned — trend is not a shared axis |
| carry_stress | Stress batch-62 carry basket: funding haircuts, spot drag, rotation shocks | FAIL: replicates 5.18% APR exactly, but funding x0.5 + 5% drag = -1.48% APR; weekly rotation alone -0.54%; survives either single stress |
| winner_exit_ablation | Ablate hard stop / chandelier / ATR target / all risk exits | PASS: every ablation net-positive; no-stop actually +$11,904 (stop subtracts in-sample); chandelier load-bearing for hammer only; signal-only Sharpe 0.78, maxDD -9.2% |
| cost_curve_winners | Fine RT cost sweep 0-30bp + breakeven interpolation | PASS: breakeven 47.47bp RT (dow 48.47, hammer 45.71) vs 15bp hurdle; batch-61 window reproduces 45.438bp to the cent — delta is window extension only |

## Empirical direction (batch 63)

Counted print (winner book once): +$10,853.60 across 351 trades (PF 1.63, gross +$13,418.93, fees $2,565.33, maker-haircut 9bp) — identical to batch 62; the Dec 11→12 extension closed no new winner trades, so this is a re-run, NOT new alpha, and diagnostics are not double-counted. Robustness audit mostly passes: edge is broad across coins in sign (ETH-concentrated in size), survives +2-bar entry delay at 78% retention, pooled bootstrap CI excludes zero, no single exit rule carries the sign, and cost breakeven is 47.5bp. Two honest fails: EMA200 trend gating does not generalize across the two underlyings (hammer aligned, dow anti-aligned — unlike the vol gate), and always-on carry does not survive combined funding-halving + 5% spot drag (-1.48% APR) or weekly rotation. Forward OOS day 5 was silent; cumulative +$170.51 on n=3. Selection correction (batch 62, Bonferroni p=0.75) still stands — nothing here justifies sizing up; forward paper remains the arbiter.
Process note: all 8 slugs diffed against main's live API tree before building (688 strategy dirs, no duplicates). Window t in [1773525600000, 1797084000000), 2026-03-14 22:00 UTC → 2026-12-12 14:00 UTC exclusive; BTC/ETH 6,544 bars, HYPE 6,542. Candle cache +24 bars/coin (scripts/extend_cache63.py); funding cache ends 2026-12-11, carry_stress states its funding window explicitly rather than mixing. New tests: 89 green.

## Batch 64 — 2026-12-13

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v6 | Forward OOS day 6, strict trade-through, seeded read-only from v5 | Silent day 2 in a row: 144 bars, 0 fills, 0 open; cumulative OOS unchanged 3 trades +$170.51 PF 2.36 (n=3); idempotent byte-identical |
| winner_side_split | Long/short decomposition of pooled dow+hammer, haircut 9bp | PASS: longs 212tr +$5,401.64 PF 1.49, shorts 139tr +$5,451.96 PF 1.87 — but compositional: dow carried by Thu shorts (85% of dow net), hammer by longs (119%); hammer shorts -$693 PF 0.51 |
| maker_fill_simulation | ALO limit at signal close, K=4 bars, strict trade-through fills | PASS weak: fill 98.9% (347/351), filled exp $29.67 = 95.9% baseline; all 4 misses are winners (exp $142) — adverse-selection signature present, 1h at-the-market limit near-tautological |
| carry_rebalance_sweep | Always-on carry basket, rotation frequency sweep, 11bp/rotation | PASS: monthly rotation 5.94% APR @2% drag vs never 5.17% (+0.77pp); weekly 3.87%, daily 2.33% — churn; uplift is HYPE concentration (76% occupancy), 9 decisions in-sample |
| dow_weekday_profile | Per-weekday dow profile + hammer control | FAIL: dow enters only Mon (+$1,106.98 PF 1.19) and Thu (+$6,145.38 PF 2.27, 84.7% of dow net) by construction; ex-Thu positive but >=3 positive weekdays structurally unreachable; hammer Sat +$2,145 PF 5.13 = 60% of hammer net |
| winner_mfe_mae | Excursion anatomy of pooled winner trades | FAIL: median capture -0.171 (median trade is a loser at 43.6% win; winners capture 0.523, median winner MAE -46.4bp passes); 70.2% of losers were once +50bp — take-profit overlay is a future experiment, not claimed |
| winner_volume_gate | Trailing-24h volume > expanding median gate | FAIL narrowly: gated exp $34.53 > $30.92 but retains 48.0% net (<50%); volume is a dow-only axis, hammer flat — like trend gate, not shared like vol gate |
| winner_correlation_gate | Mean pairwise rho below expanding median gate | FAIL both legs: gated exp $18.84, retains 27.4% net; high-rho vetoed entries carry BETTER expectancy ($38.09) — opposite the diversification hypothesis, direction not flipped |
| winner_streak_runs | Runs test / lag-1 autocorr on pooled outcomes by exit time | FAIL both legs: runs 125 vs 173.6 expected, z=-5.28, lag-1 +0.378, longest loss streak 17 (perm p=0.008); entirely dow structural clustering (3 coins same signal, ~77 independent weekly bets); hammer iid-clean |
| winner_tail_risk | CVaR / worst-day / skew anatomy | FAIL leg 1: CVaR95 -$131.82/trade = 4.3x expectancy (floor -3x); worst-10 only 7.8% of gross losses, worst day -0.73% — thin edge vs stop-capped losses, not blow-up risk; skew +1.95 |

## Empirical direction (batch 64)

Counted print (winner book once, scripts/aggregate_batch64.py): +$10,853.60 across 351 trades (PF 1.63, gross +$13,418.93, fees $2,565.33, maker-haircut 9bp) — identical to batches 62/63; the Dec 12→13 extension closed no new winner trades, NOT new alpha, diagnostics not double-counted. Anatomy batch: the book is balanced long/short only compositionally (dow = Thursday shorts, 84.7% of dow net; hammer = longs, Saturday-heavy), maker fills at signal-close limits are near-tautological at 1h with the 4 misses all winners, and monthly carry rotation beats never-rotate by +0.77pp APR (HYPE-concentrated, in-sample) while weekly/daily rotation is churn. Honest fails: weekday breadth is structurally absent, median capture is negative by construction at 43.6% win rate (70% of losers saw +50bp first), volume and correlation gates do not generalize, outcomes cluster hard (dow effective n ~77 weekly bets, loss streak 17), and CVaR95 is 4.3x expectancy. Forward OOS day 6 silent, cum +$170.51 n=3. Selection correction (Bonferroni p=0.75) stands; no sizing up.
Process note: all 10 slugs diffed against main's live API tree before building (696 strategy dirs, no duplicates). Window t in [1773525600000, 1797170400000), 2026-03-14 22:00 UTC → 2026-12-13 14:00 UTC exclusive; BTC/ETH 6,568 bars, HYPE 6,566. Candle cache +24 bars/coin and funding +48 rows/coin (scripts/extend_cache64.py, scripts/extend_funding_cache64.py). New tests: 123 green.

## Batch 65 — 2026-12-14

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v7 | Forward OOS day 7, strict trade-through, seeded read-only from v6 | 3 new dow closes; cumulative OOS 6 trades net -$29.05 (was +$170.51 n=3) — first negative print; harness PASS idempotent |
| winner_hold_time | Hold-duration buckets on pooled dow+hammer, haircut 9bp | FAIL: median hold 14.0h but only 2 buckets >=20tr positive; <=4h -$5,174 PF 0.13, 5-12h -$4,348, 13-24h +$13,252 PF 4.82 — short holds bleed, survivors carry (ex-post anatomy, not a filter) |
| winner_entry_hour | Entry-hour UTC blocks on pooled book | FAIL: 00-05Z = 79.3% of net (dow enters 00:00Z by construction, 243/354 entries); only 2 blocks >=30tr positive |
| winner_drawdown_anatomy | Realized DD path, exit-time order, $60k base | PASS: max DD $2,057 (3.43%), recovery 5.13, 27 episodes, longest underwater 51.4d recovered; MTM understated, stated |
| winner_exit_reason | Exit-reason decomposition of pooled book | FAIL: signal exits 100.3% of net (59tr +$10,584 PF 32.11); stop exits 295tr -$28 PF 1.00 breakeven insurance; no target/max-hold exits |
| carry_funding_persistence | Carry-v2 trigger (24h mean funding >0.0025%/hr) vs next-7d funding | FAIL on count: BTC 0 / ETH 0 / HYPE 6 episodes (HYPE cond. APR 16.43%, 6/6 fwd-positive) vs >=30 required — trigger calibrated to a richer regime |

## Empirical direction (batch 65)

Counted print (winner book once, scripts/aggregate_batch65.py): +$10,555.77 across 354 trades (PF 1.60, win 43.2%, gross +$13,144.22, fees $2,588.44, maker-haircut 9bp) — Dec 13->14 extension added 3 dow trades for -$297.83 vs batch 64; re-run, NOT new alpha, diagnostics not double-counted. Anatomy: the book is a slow (median 14h), midnight-UTC calendar bet whose net is harvested entirely on signal-flip exits while stop exits churn at breakeven and sub-13h holds bleed; realized path risk is mild (max DD 3.43%, recovery 5.13) but with a 51-day underwater stretch. Carry trigger almost never fires on BTC/ETH in this regime (HYPE-only, 6 episodes), consistent with always-on beating selective carry. Forward OOS day 7 closed 3 dow trades and turned cumulative negative (-$29.05, n=6) — one correlated Monday cohort; selection correction (Bonferroni p=0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 6 slugs diffed against main's live API tree before building (706 strategy dirs, no duplicates). Window t in [1773525600000, 1797256800000), 2026-03-14 22:00 UTC -> 2026-12-14 14:00 UTC exclusive; BTC/ETH 6,592 bars, HYPE 6,590. Candle + funding caches +24/coin (scripts/extend_cache65.py, scripts/extend_funding_cache65.py). New tests: 34 green.

## Batch 66 — 2026-12-15

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v8 | Forward OOS day 8, strict trade-through, seeded read-only from v7 | Silent day: 144 bars, 0 fills, 0 open; cumulative OOS unchanged 6 trades net -$29.05 PF 0.91 (dow 5tr +$96.67, hammer 1tr -$125.72); idempotent byte-identical |
| winner_take_profit_overlay | Fixed TP overlay 50/75/100/150bp on pooled dow+hammer (bar-walk, conservative same-bar rule) | FAIL decisively: best cell 150bp net +$4,478.82 PF 1.29 vs baseline +$10,555.77 PF 1.60; capping winners costs ~$6-8k — batch-64 MFE finding is not actionable via fixed TP; let winners run |
| winner_atr_stop_sweep | ATR stop multiplier 0.75x/1.0x/1.25x/1.5x/2.0x rerun | FAIL: best non-baseline 0.75x net +$10,942.25 (+3.7%) but PF 1.48 vs 1.60; wider stops gain PF/maxDD, lose net via sizing channel; 2.0xATR near sweet spot, no config change |
| winner_position_overlap | Concurrency/capital anatomy of pooled book | FAIL gate (max concurrency 5 > 4) but informative: flat 55.2% of time, mean concurrency 0.87, mean utilization ~11% of $60k, peak notional $67,552 — over-capitalized on average, peak clusters need all six sub-books; margin pooling, not a position cap |
| carry_coin_concentration | Per-coin always-on carry decomposition + leave-one-out | PASS: basket 5.16% APR @2% spot drag; excl-HYPE still 3.96%; HYPE 44.3% of income, not load-bearing; fragility is spot drag (0.96% @5% excl-HYPE), not coin mix |
| winner_equity_curve_gate | Causal trailing-20-closed-trades equity filter | FAIL: gated exp $28.78 < ungated $29.82, retention 70.3%; skipped trades were profitable (+$3,130.69 PF 1.63) — recent form does not predict; size down uniformly rather than filter |
| dow_hammer_allocation | Capital weights 25/75..100/0 + inverse-vol | FAIL: 25/75 improves net/maxDD +16.0% but cuts net 15.9% (>10% limit); 50/50 stands; inverse-vol informational only |
| winner_funding_cost_audit | Realized funding over winner holds (354/354 trades covered) | PASS: net funding -$101.05 = -0.34bp/trade, -0.77% of gross; funding-adjusted net $10,454.73 PF 1.59 — funding-off backtest assumption is safe |
| winner_trade_size_sensitivity | risk_frac 0.5x/1x/2x linearity check | FAIL favorable: 2x net +$22,457.02 is +6.37% superlinear (equity-relative compounding, mean notional 2.14x); PF stable 1.59-1.61; do not extrapolate net linearly; no market-impact claim |

## Empirical direction (batch 66)

Counted print (winner book once, scripts/aggregate_batch66.py): +$10,555.77 across 354 trades (PF 1.60, win 43.2%, gross +$13,144.22, fees $2,588.44, maker-haircut 9bp) — identical to batch 65; the Dec 14->15 extension closed no new winner trades, NOT new alpha, diagnostics not double-counted. Exit-shape batch: fixed take-profits destroy the book (best cell -$6,077 vs baseline), ATR stop rescaling does not beat baseline on net+PF jointly, equity-curve filtering skips profitable trades, and allocation tilts fail the net-retention leg — the current configuration (let winners run, 2.0xATR, 50/50, always-on) survives every overlay thrown at it, which is weak evidence for the configuration and no evidence for the edge. Two infrastructure PASSes: funding drag is negligible (-0.34bp/trade, funding-off assumption safe) and carry is not HYPE-load-bearing (excl-HYPE 3.96% APR @2% drag). Capital anatomy: book is flat 55% of the time at ~11% mean utilization but peaks at 5 concurrent / $67.5k notional. Forward OOS day 8 silent, cum -$29.05 n=6; selection correction (Bonferroni p=0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 9 slugs diffed against main's live API tree before building (712 strategy dirs, no duplicates). Window t in [1773525600000, 1797343200000), 2026-03-14 22:00 UTC -> 2026-12-15 14:00 UTC exclusive; BTC/ETH 6,616 bars, HYPE 6,614. Candle + funding caches +24/coin (scripts/extend_cache66.py, scripts/extend_funding_cache66.py). New tests: 64 green.

## Batch 67 — 2026-12-16

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v9 | Forward OOS day 9, strict trade-through, seeded read-only from v8 | Silent day: 144 bars, 0 fills, 0 open; cumulative OOS unchanged 6 trades net -$29.05 PF 0.91; harness PASS idempotent, v8 seed untouched |
| winner_monthly_stability | Exit-month partition of pooled dow+hammer, haircut 9bp | PASS: 8/10 months net-positive (80%), max month share 26.6% (Apr +$2,803); losers May -$493, Jul -$32; front-loaded (Mar+Apr+Jun = 60.2% of net), Aug-Nov expectancy thinned |
| winner_rolling_expectancy | 60-trade rolling windows step 10, exit-time order | PASS: 27/30 windows positive (90%), final window exp $33.22 PF 1.62; first window $67.31 — expectancy roughly halved; overlapping windows ~6 independent blocks |
| winner_return_moments | Per-trade net PnL distribution moments/quantiles | PASS narrowly: skew +1.96, excess kurtosis 6.11, worst -$137.07 vs -5x-exp floor -$149.09; median -$27.89, top decile = 143.4% of net — right-tail-carried; bp-denominated kurtosis 15.08 would fail |
| dow_hammer_signal_overlap | Same-coin same-bar entry-signal coincidence + overlapped-trade expectancy | FAIL: overlap 0.27% (1/372 signal bars, Jaccard 0.0027) but 4 overlapped trades exp -$67.31 PF 0.06 (all opposite-side); signals essentially never coincide, no filter justified |
| carry_funding_autocorrelation | Hourly funding autocorr lags 1-168h + 24h sign persistence | PASS: lag-24 autocorr BTC 0.401 / ETH 0.386 / HYPE 0.151 (2/3 > 0.3); sign persistence 0.87-0.91 (3/3); HYPE pays most (9.70% APR), predicts least; persistence decays to ~0.1 by 168h |
| carry_leverage_buffer | Delta-neutral carry liquidation buffer vs worst 7d adverse move | FAIL 0/3: at 2x, distance/worst-move BTC 1.90 / ETH 1.44 / HYPE 0.99 (gate >2); HYPE worst week +50.17% liquidates 2x outright; max leverage for <50% margin consumption ~1.92x/1.46x/1.00x |

## Empirical direction (batch 67)

Counted print (winner book once, scripts/aggregate_batch67.py): +$10,555.77 across 354 trades (PF 1.60, win 43.2%, gross +$13,144.22, fees $2,588.44, maker-haircut 9bp) — identical to batches 65/66; the Dec 15->16 extension closed no new winner trades, NOT new alpha, diagnostics not double-counted. Stability batch: the book is broad across months (8/10 positive, no month >27% of net) and rolling expectancy stays positive in 90% of windows, but both say the edge is decaying — expectancy halved from first to final rolling window and Aug-Nov months thinned. Distribution is right-tail-carried (median trade -$27.89, top decile 143% of net), which is exactly why take-profit overlays failed in batch 66. Signals never coincide (0.27%), so dow+hammer are genuinely independent bets at entry. Carry: funding sign persists at 24h (autocorr ~0.4 BTC/ETH) but leverage is the binding constraint — 2x short-perp carry would have liquidated on HYPE's worst week; carry must run near 1x on HYPE, which caps return on total capital near 5% APR. Forward OOS day 9 silent, cum -$29.05 n=6; selection correction (Bonferroni p=0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 7 slugs diffed against main's live API tree before building (721 strategy dirs, no duplicates). Window t in [1773525600000, 1797429600000), 2026-03-14 22:00 UTC -> 2026-12-16 14:00 UTC exclusive; BTC/ETH 6,640 bars, HYPE 6,638. Candle + funding caches +24/coin (scripts/extend_cache67.py, scripts/extend_funding_cache67.py). New tests: 58 green.

## Batch 68 — 2026-12-17

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v10 | Forward OOS day 10, strict trade-through, seeded read-only from v9 | 3 new dow closes (one/coin, -$334.06 day); cumulative OOS 9 trades net -$363.11 PF 0.45, 0 open; harness PASS idempotent, v9 seed untouched |
| winner_pnl_concentration | Lorenz curve of pooled dow+hammer net, best-first | FAIL both legs: top-10 = 63.0% of net (gate <=50%), 8 trades to half net (gate >=20), 19 to full; ex-top-10 still +$3,768.67, Gini(wins) 0.458 |
| dow_hammer_daily_correlation | Daily realised-PnL correlation dow vs hammer, zero-filled union | PASS: Pearson +0.114 (gate \|rho\|<=0.30), 36 both-active days, diversification ratio 1.31; both-active Pearson +0.321 — calendar non-overlap, not hedging |
| winner_entry_slippage_proxy | Next-bar-open adverse move vs entry close, bp | PASS near-tautological: mean +0.01bp, p90 0.52bp, 0.56% >3bp — HL opens sit on prior closes; proves bar continuity, not fill quality |
| carry_breakeven_drag | Spot-drag APR solving net carry = 0% / 4.5% gate, per coin + basket | PASS: basket drag-at-4.5% 2.67% APR, zero-breakeven 7.17%; BTC/ETH only ~1.5% — basket pass is HYPE-carried (5.05%) |

## Empirical direction (batch 68)

Counted print (winner book once, scripts/aggregate_batch68.py): +$10,173.38 across 357 trades (PF 1.57, win 42.9%, gross +$12,774.67, fees $2,601.29, maker-haircut 9bp) — Dec 16->17 extension closed 3 new dow trades for -$382.39 vs batch 67; re-run, NOT new alpha, diagnostics not double-counted. Concentration batch: the headline net is a 19-trade phenomenon (top-10 63%, 8 trades to half) even though wins are broad (effective wins 82/153, ex-top-10 +$3,769) — fragility is in the head, not the body. Pooling dow+hammer diversifies daily vol (ratio 1.31, rho +0.11) only via non-overlapping exit calendars; conditional on both realising, rho is +0.32. Entry-slippage proxy passes vacuously (HL opens = prior closes; do not cite as haircut validation). Carry clears the 4.5% gate after 2% drag only as a HYPE-inclusive basket; BTC/ETH carry is ~4% APR on notional. Forward OOS day 10 turned materially negative: 3 dow closes, cum -$363.11 n=9 PF 0.45 — no kill at n=9, but "roughly breakeven OOS" no longer holds. Selection correction (Bonferroni p=0.75) stands; no sizing up, forward paper remains arbiter.
Process note: all 5 slugs diffed against main's live API tree before building (728 strategy dirs, no duplicates). Window t in [1773525600000, 1797516000000), 2026-03-14 22:00 UTC -> 2026-12-17 14:00 UTC exclusive; BTC/ETH 6,664 bars, HYPE 6,662. Candle + funding caches +24/coin (scripts/extend_cache68.py, scripts/extend_funding_cache68.py). New tests: 36 green.

## Batch 69 — 2026-12-18

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v11 | Forward OOS day 11, strict trade-through, seeded read-only from v10 | 144 bars, 0 closes, 1 open (hammer HYPE short MTM +$29.30); cumulative OOS unchanged 9 trades net -$363.11 PF 0.45; harness PASS idempotent, v10 seed md5 verified |
| winner_loss_concentration | Worst-first Lorenz curve of gross losses, mirror of batch 68 | PASS decisively: worst-10 = 7.6% of gross losses (gate <=40%), 74 trades to half, worst trade -$141.86 — losses diffuse, wins concentrated; stops cap the tail |
| winner_expectancy_decay | Exit-time trade-count thirds + OLS slope | PASS: exp $41.88 -> $21.75 -> $21.87, last/first 0.52 (gate >=0.40); decay halved then plateaued, slope -$7.72/100 trades t=-0.85 |
| winner_fee_share | Fees vs gross/gross wins, fee multiple to erase net | PASS: fees 8.9% of gross wins, multiple 4.91x, retention 79.6% — fees not binding for this book at haircut or taker |
| winner_payoff_asymmetry | Payoff ratio, breakeven win-rate margin, binary Kelly | PASS: payoff 2.09, win 42.9% vs breakeven 32.4% (margin 10.5pp), Kelly 0.155 upper bound only |
| winner_risk_adjusted_daily | Daily realised PnL Sortino/Calmar/Ulcer on $60k | PASS but flattering: Sortino 6.03, Calmar 7.16 — zero-filled idle days inflate; worst day -$487, best +$2,126; do not cite ratios |
| dow_hammer_lead_lag | Cross-correlation dow vs hammer daily PnL, lags -5..+5 | PASS: max \|lagged rho\| 0.113 (lag+5), contemporaneous +0.120 — no lead-lag factor, no timing overlay justified |
| carry_funding_sign_flip | Hourly funding sign runs, flips/day, run lengths | FAIL: basket 84.8% hours positive but median positive run only 4h (gate >=12h), ~2.3 flips/day — share carried by rare long runs; do not trade the sign |
| carry_weekend_funding | Weekend vs weekday funding APR | PASS: basket weekend 6.94% vs weekday 7.47% APR, ratio 0.93 — no dead weekend, no calendar haircut for carry |

## Empirical direction (batch 69)

Counted print (winner book once, scripts/aggregate_batch69.py): +$10,173.38 across 357 trades (PF 1.57, win 42.9%, gross +$12,774.67, fees $2,601.29, maker-haircut 9bp) — identical to batch 68; the Dec 17->18 extension closed no new winner trades, NOT new alpha, diagnostics not double-counted. Asymmetry batch: the book's shape is now fully mapped — wins head-concentrated (batch 68) but losses diffuse (worst-10 7.6% of gross losses), payoff 2.09 with a 10.5pp margin over breakeven win rate, fees only 8.9% of gross wins (multiple 4.91x), expectancy halved from the first third then plateaued ($21.87 last third), and no lead-lag between the books. Downside ratios (Sortino 6.03) are construction-flattered and discounted. Carry: funding sign flips ~2.3x/day with 4h median positive runs (FAIL) even though 84.8% of hours pay — sign timing is noise, always-on stands; weekends pay 93% of weekday APR, no calendar haircut. Forward OOS day 11: 0 closes, 1 open hammer HYPE short (+$29.30 MTM), cum -$363.11 n=9; selection correction (Bonferroni p=0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 9 slugs new vs local tree (main at batch-68 merge b1e1588b). Window t in [1773525600000, 1797602400000), 2026-03-14 22:00 UTC -> 2026-12-18 14:00 UTC exclusive; BTC/ETH 6,688 bars, HYPE 6,686. Candle + funding caches +24/coin (scripts/extend_cache69.py, scripts/extend_funding_cache69.py). New tests: 47 green.

## Batch 70 — 2026-12-19

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v12 | Forward OOS day 12, strict trade-through, seeded read-only from v11 | 144 bars, 1 close (hammer HYPE short stopped, -$62.50), 0 open; cumulative OOS 10 trades net -$425.61 PF 0.41; harness PASS idempotent, v11 seed md5 verified |
| winner_capital_efficiency | Net bp per $ notional traded + turnover vs $60k book | PASS narrowly: 17.47bp/traded $ (gate >=15bp), turnover 96.5x (gate <=100x); mean concurrent notional 10.7% of book — capital mostly idle, margin thinner than 9bp RT cost |
| winner_drawdown_duration | Daily realised equity underwater time on $60k | FAIL: longest underwater 50d (gate <=60d) but 77.9% of days underwater (gate <=50%); maxDD -3.15% realised, ends window underwater |
| winner_pf_stability | Rolling 60-trade PF windows step 10 + quarters + ex-top-5 | PASS: median rolling PF 1.39, 90% windows PF>1, ex-top-5 PF 1.35; overlapping windows = smoothness not significance |
| carry_funding_dispersion | Cross-coin funding spread + rotation upper bound | FAIL: rotation upper bound +4.61pp APR (gate >=2pp) but spread lag-24h autocorr 0.162 (gate >=0.2) — dispersion reshuffles daily, no rotation overlay |
| carry_negative_funding_episodes | Negative-funding episode duration/depth + worst 7d APR | FAIL: basket negative 9.3% hours (gate <=20%) but worst 7d rolling APR -5.21% (gate >=-2%); ETH worst -12.32%, HYPE never a negative week |

## Empirical direction (batch 70)

Counted print (winner book once, scripts/aggregate_batch70.py): +$10,113.48 across 358 trades (PF 1.56, win 42.7%, gross +$12,718.08, fees $2,604.59, maker-haircut 9bp) — Dec 18->19 extension closed 1 new hammer trade (-$59.90 vs batch 69), re-run NOT new alpha, diagnostics not double-counted. Capital/time anatomy: the book earns 17.47bp per traded dollar at 96.5x turnover (PASS, narrow, definition-sensitive) with only ~11% mean capital utilisation, and rolling PF is stable (median 1.39, 90% windows >1, ex-top-5 1.35) — but the realised equity curve spends 77.9% of days underwater (FAIL), so the lived experience is long shallow drawdowns punctuated by concentrated wins. Carry: cross-coin dispersion offers a +4.61pp rotation upper bound that does not persist to next day (lag-24 autocorr 0.162, FAIL), and negative-funding bleed clusters into negative weeks (worst basket 7d -5.21% APR, FAIL; ETH -12.32%, HYPE defensive). Forward OOS day 12: hammer stop-out, cum -$425.61 n=10 PF 0.41 — deteriorating further; selection correction (Bonferroni p=0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 6 slugs diffed against main's live API tree before building (742 strategy dirs, no duplicates). Window t in [1773525600000, 1797688800000), 2026-03-14 22:00 UTC -> 2026-12-19 14:00 UTC exclusive; BTC/ETH 6,712 bars, HYPE 6,710. Candle + funding caches +24/coin (scripts/extend_cache70.py, scripts/extend_funding_cache70.py). New tests: 40 green.

## Batch 71 — 2026-12-20

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v13 | Forward OOS day 13, strict trade-through, seeded read-only from v12 | 144 bars, 0 closes, 0 open; cumulative OOS unchanged 10 trades net -$425.61 PF 0.41; harness PASS idempotent, v12 seed md5 verified |
| winner_pnl_autocorrelation | Per-trade net PnL serial correlation lags 1-10 + sign runs | FAIL: pooled lag1 rho +0.381 (gate <=0.15), runs z=-5.43; entirely dow (lag1 +0.438, cross-coin weekday clustering), hammer clean — iid SEs invalid for dow, no streak overlay justified |
| winner_win_rate_stability | Rolling 60-trade win rate vs breakeven from payoff | FAIL narrow: min rolling win 31.7% vs breakeven 32.3% (1/30 windows), median 40.0%; all quarters net-positive; ETH 49.2% win = 61% of net |
| winner_weekend_pnl_share | Weekend vs weekday exit PnL share | FAIL: weekend 27 trades (7.5%, gate 15-40%), net $98.57 (1.0%), exp $3.65 vs weekday $30.26; dow weekend = 0 by construction, hammer weekend exp $3.65 vs $36.63 weekday — weekday-only book |
| winner_coin_drawdown | Per-coin realised drawdown vs own net | FAIL: BTC maxDD $1,480.88 = 0.84x its net (gate <=0.50x), underwater 89.7% of exits, May peak unrecovered; ETH 0.15x, HYPE 0.31x; pooled 0.20x hides BTC |
| winner_equity_curve_correlation | Rolling 30d dow-vs-hammer daily PnL correlation | FAIL narrow: median rho +0.094 (gate <=0.30) but 11.0% of windows rho>0.5 (gate <=10%); batch-68 +0.11 is typical, not constant — ~1 month in 9 co-moves |
| carry_funding_tail_events | Funding income concentration, top hours share | PASS: basket top-5% hours = 13.7% of net income (gate <=50%), APR 7.34%; HYPE most concentrated (20.4%), ETH deepest negative tail |
| carry_funding_level_regimes | Trailing-7d funding quintile vs forward-7d APR, causal | FAIL narrow both legs: Q5-Q1 spread 1.87pp (gate >=2.0), Q5 8.3% < Q3 8.4%; BTC/ETH persist (3.5/3.2pp), HYPE mean-reverts (0.29pp) |
| carry_funding_coin_leadlag | Cross-correlation hourly funding changes, lags -24..+24h | FAIL decisive: best lagged rho 0.056 (gate >=0.20); contemporaneous BTC-ETH 0.219 only — no tradeable cross-coin lead |

## Empirical direction (batch 71)

Counted print (winner book once, scripts/aggregate_batch71.py): +$10,113.48 across 358 trades (PF 1.56, win 42.7%, gross +$12,718.08, fees $2,604.59, maker-haircut 9bp) — identical to batch 70; the Dec 19->20 extension closed no new winner trades, NOT new alpha, diagnostics not double-counted. Dependence/heterogeneity batch: the pooled book hides structure — dow trade PnL is strongly serially correlated (lag1 +0.44, mechanical cross-coin weekday clustering; iid standard errors for dow are invalid), the book is weekday-only economically as well as mechanically (weekend exp $3.65 vs $30.26), BTC's drawdown is 0.84x its own net with its May peak still unrecovered while ETH carries 61% of pooled net, rolling win rate dips below breakeven in 1/30 windows, and dow-hammer correlation is usually ~+0.1 but exceeds 0.5 in 11% of rolling months. Carry: funding income is NOT a tail lottery (top-5% hours 13.7% of net, PASS), but level-regime timing fails narrowly (Q5-Q1 1.87pp, HYPE mean-reverts) and there is no cross-coin funding lead-lag (best lagged rho 0.056). Forward OOS day 13 silent, cum -$425.61 n=10 PF 0.41; selection correction (Bonferroni p=0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 9 slugs diffed against main's live API tree before building (748 strategy dirs, no duplicates). Window t in [1773525600000, 1797775200000), 2026-03-14 22:00 UTC -> 2026-12-20 14:00 UTC exclusive; BTC/ETH 6,736 bars, HYPE 6,734. Candle + funding caches +24/coin (scripts/extend_cache71.py, scripts/extend_funding_cache71.py). New tests: 51 green.

## Empirical direction (batch 72)
Counted print (winner book once, scripts/aggregate_batch72.py): +$9,755.16 across 361 trades (PF 1.53, win 42.4%, gross +$12,375.81, fees $2,620.65, maker-haircut 9bp) — dow+hammer re-run extended 1 day, 3 new dow closes lost -$358.32 vs batch 71, NOT new alpha, diagnostics not double-counted. Dependence follow-up batch (batch 71 showed lag1 +0.38 serial correlation): pooled expectancy survives dependence correction — Newey-West HAC t +2.24 (iid +2.91, effective n 215/361; dow alone +1.92, below 2) and moving-block bootstrap block-10 CI [$7.02, $50.92] (width x1.21 vs iid; dow block-20 CI crosses zero), both PASS pre-registered gates. Trade clustering PASS: top-decile days by count contribute 36.3% of net, burstiness +0.05 — not a few burst days. Carry funding hour-of-day PASS: best-4 UTC hours 17.5% of funding income (uniform 16.7%), Kruskal-Wallis p=0.81, basket APR 7.34% — no session effect to harvest or fear. Forward OOS day 14: 3 dow closes, cum -$765.78 n=13 PF 0.28 — in-sample book still not reproducing live. Selection correction (Bonferroni p=0.75) stands; no sizing up; forward paper remains arbiter.
Process note: all 5 slugs diffed against main's live API tree before building (757 strategy dirs, no duplicates). Window t in [1773525600000, 1797861600000), 2026-03-14 22:00 UTC -> 2026-12-21 14:00 UTC exclusive; BTC/ETH 6,760 bars, HYPE 6,758. Candle + funding caches +24/coin (scripts/extend_cache72.py, scripts/extend_funding_cache72.py). New tests: 40 green.

## Batch 73 — 2026-12-22

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v15 | Forward OOS day 15, strict trade-through, seeded read-only from v14 | 144 bars, 0 closes, 0 open; cumulative OOS unchanged 13 trades net -$765.78 PF 0.28; harness PASS idempotent, v14 seed md5 verified |
| winner_heteroskedasticity | Monthly/coin/underlying per-trade variance ratios + Brown-Forsythe | PASS: monthly variance ratio 3.37 (gate <=4.0), BF F=0.44 p=0.913 (gate >=0.01) — means swing, variance doesn't; batch-72 HAC variance not mixing unlike regimes |
| winner_winsorization | Expectancy/PF after clipping tails at 1% and 5% | PASS: 5% winsorized exp +$18.14 PF 1.36 (gates >0 / >=1.10), ~67% of expectancy retained; trimming instead collapses to $7.16/PF 1.15 — right tail still load-bearing |
| winner_trade_duration | Hold-time distribution + duration-vs-PnL correlation | FAIL: Pearson corr +0.466 (gate <=0.20), Spearman +0.627; <=12h half nets -$10,263, >12h +$20,018 — exit-rule endogeneity, expectancy not duration-free |
| winner_var_es | Per-trade + daily historical VaR/ES 95/99 | PASS: per-trade ES95 $133.10 (gate <=$300), daily VaR99 $384.70 (gate <=$600); worst trade -$141.86 stop-capped; 99% tails rest on ~4 trades/3 days |
| winner_max_consecutive_losses | Losing streaks, streak drawdown, recovery | FAIL: longest streak 17 trades / -$1,700.28 (gates <=10 / <=$1,500), recovery 45 trades/39.3d; dow 15, hammer never recovered in-window |
| carry_funding_monthly_seasonality | Funding APR by calendar month, gate on full months Apr-Nov | FAIL: basket spread 8.30pp (gate <=6.0pp), Apr 1.28% -> Aug 9.57%; all coins agree April worst, HYPE kept April positive |
| carry_funding_drawdown | Cumulative funding-income curve DD, 2% spot-drag sensitivity | PASS: basket max DD after drag $42.36 = 0.141% of $30k (gate <=1.0%), longest underwater 600h after drag, ends at peak +$1,241 |
| carry_funding_sharpe | Daily funding income Sharpe/Sortino per coin + basket | PASS trivially: basket Sharpe 32.80 (gate >=1.0), 96.5% positive days — funding-income Sharpe only, NOT portfolio Sharpe; do not size off it |

## Empirical direction (batch 73)
Counted print (winner book once, scripts/aggregate_batch73.py): +$9,755.16 across 361 trades (PF 1.53, win 42.4%, gross +$12,375.81, fees $2,620.65, maker-haircut 9bp) — identical to batch 72; the Dec 21->22 extension closed no new winner trades, NOT new alpha, diagnostics not double-counted. Risk-shape batch: variance is stable across months (ratio 3.37, BF p=0.913) and the edge survives 5% tail clipping (exp $18.14, PF 1.36), with a stop-capped per-trade tail (ES95 $133, worst -$142) — but expectancy is strongly duration-loaded (corr +0.47; the <=12h half loses $10.3k, largely exit-rule mechanics) and losing streaks run long (17 trades, -$1,700, 39d recovery, FAIL). Carry: funding income is seasonal (Apr 1.28% vs Aug 9.57% APR, FAIL) yet its cumulative curve barely draws down ($42 after 2% drag, PASS) and daily income is near-always positive (Sharpe 32.8 — construction-flattered, discounted). Forward OOS day 15 silent, cum -$765.78 n=13 PF 0.28; selection correction (Bonferroni p=0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 9 slugs diffed against main's live API tree before building (762 strategy dirs, no duplicates). Window t in [1773525600000, 1797948000000), 2026-03-14 22:00 UTC -> 2026-12-22 14:00 UTC exclusive; BTC/ETH 6,784 bars, HYPE 6,782. Candle + funding caches +24/coin (scripts/extend_cache73.py, scripts/extend_funding_cache73.py). New tests: 89 green.

## Batch 74 — 2026-12-23

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v16 | Forward OOS day 16, strict trade-through, seeded read-only from v15 | 144 bars, 0 closes, 0 open; cumulative OOS unchanged 13 trades net -$765.78 PF 0.28; harness PASS idempotent, v15 seed md5 verified |
| winner_median_expectancy | Median/quartiles/interquartile mean of per-trade net PnL | FAIL both legs: median -$31.94 (gate >= -$25), interquartile mean -$22.02 (gate > 0), 10% trimmed mean -$2.64 vs mean +$27.02 — typical trade loses, mean is purely right-tail |
| winner_gini_concentration | Gini of wins/losses + effective counts (1/HHI) | PASS: win-Gini 0.458 (gate <= 0.65), effective wins 82.4 (gate >= 40), loss-Gini 0.237, top-decile wins 32.3% of gross wins — wins broad, not a lottery |
| winner_coin_side_matrix | 3 coins x long/short cell matrix | PASS: 5/6 cells net-positive (only BTC/long -$142.93), worst-cell loss 1.5% of pooled net; but ETH/long alone ~44% of net, ETH 62% — broad, not even |
| winner_consecutive_wins | Win streaks vs iid Monte Carlo benchmark | FAIL: longest streak 7 (gate >= 8), iid-expected 6.43 — wins do not cluster; mirror of batch 73 (losses cluster, 17-streak) |
| carry_funding_level_correlation | Pairwise hourly/daily funding-level correlation | FAIL: mean hourly Pearson 0.195 (gate >= 0.30) — not single-factor; BTC-ETH 0.420, ETH-HYPE 0.029, HYPE is the diversifier; daily-mean corr 0.321 |
| carry_funding_acf_decay | Funding ACF lags 1-168h + half-life | FAIL split: basket lag-24 ACF 0.375 (gate >= 0.30) but half-life 5.9h (gate >= 12h); HYPE half-life 2.4h despite highest APR — two-speed decay |

## Empirical direction (batch 74)
Counted print (winner book once, scripts/aggregate_batch74.py): +$9,755.16 across 361 trades (PF 1.53, win 42.4%, gross +$12,375.81, fees $2,620.65, maker-haircut 9bp) — identical to batches 72/73; the Dec 22->23 extension closed no new winner trades, NOT new alpha, diagnostics not double-counted. Central-tendency batch: the typical trade loses (median -$31.94, interquartile mean -$22.02, FAIL) even though wins are broadly distributed (win-Gini 0.458, effective wins 82.4, PASS) and 5/6 coin-side cells are positive (PASS, ETH/long ~44% of net) — the mean is a right-tail phenomenon spread over many moderate wins, and win streaks match iid (longest 7 vs 6.43 expected, FAIL) while loss streaks cluster. Carry: hourly funding levels are not single-factor (mean pairwise Pearson 0.195, FAIL; HYPE near-uncorrelated with ETH) and funding persistence decays in two speeds (half-life 5.9h FAIL, lag-24 ACF 0.375 PASS; HYPE highest APR, shortest half-life 2.4h). Forward OOS day 16 silent, cum -$765.78 n=13 PF 0.28; selection correction (Bonferroni p~0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 7 slugs diffed against main's live API tree before building (771 strategy dirs, no duplicates). Window t in [1773525600000, 1798034400000), 2026-03-14 22:00 UTC -> 2026-12-23 14:00 UTC exclusive; BTC/ETH 6,808 bars, HYPE 6,806. Candle + funding caches +24/coin (scripts/extend_cache74.py, scripts/extend_funding_cache74.py). New tests: 73 green.

## Batch 75 — 2026-12-24

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v17 | Forward OOS day 17, strict trade-through, seeded read-only from v16 | 144 bars, 2 closes, 1 open (dow HYPE short MTM -$49.28); cumulative OOS 15 trades net -$1,077.55 PF 0.22; harness PASS idempotent, v16 seed md5 verified |
| winner_omega_ratio | Omega ratio at $0/$5/$10/$20 per-trade hurdles + gain-to-pain | PASS: Omega5 1.391 (gate >=1.15), Omega20 1.098 (gate >=0.85), Omega0=PF 1.511, gain-to-pain 0.511 — distribution clears positive hurdles in-sample |
| winner_ulcer_index | Ulcer index / pain index / Martin ratio on daily equity curve | PASS: Ulcer 1.115% (gate <=2.0%), Martin 18.86 (gate >=2.0, flattered/discounted), underwater 79.7% of days — shallow but long pain |
| winner_equity_curve_r2 | Cumulative-PnL OLS R^2 + K-ratio vs trade index | PASS pooled: R^2 0.922 (gate >=0.85), K 3.43 (gate >=1.0); dow alone R^2 0.720 would fail — hammer straightens the pooled line |
| carry_funding_rank_stability | Trailing-7d funding-rank persistence + Kendall tau vs next 7d | FAIL: top-coin persistence 0.526 (gate >=0.55), mean tau 0.240 (gate >=0.20); HYPE leader 64.1% of days yet leader flips ~47% next day — rotation chases noise |

## Empirical direction (batch 75)
Counted print (winner book once, scripts/aggregate_batch75.py): +$9,495.55 across 363 trades (PF 1.51, win 42.1%, gross +$12,128.16, fees $2,632.61, maker-haircut 9bp) — dow+hammer re-run extended 1 day, 2 new closes lost -$259.61, NOT new alpha, diagnostics not double-counted. Distribution-shape batch: the in-sample book clears positive per-trade hurdles distributionally (Omega$20 1.098, PASS), its daily-curve pain is shallow-but-long (Ulcer 1.115%, underwater 79.7%, PASS with Martin discounted), and the pooled equity curve is straight (R^2 0.922, PASS) only because hammer carries a bendier dow (R^2 0.720). Carry: funding ranks carry weak signal (tau 0.240) but the leader slot is unstable (persistence 0.526, FAIL) — always-on basket stands, no rotation. Forward OOS day 17: 2 closes, cum -$1,077.55 n=15 PF 0.22, win 13.3% — deteriorating; selection correction (Bonferroni p~0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 5 slugs diffed against main's live API tree before building (778 strategy dirs, no duplicates). Window t in [1773525600000, 1798120800000), 2026-03-14 22:00 UTC -> 2026-12-24 14:00 UTC exclusive; BTC/ETH 6,832 bars, HYPE 6,830. Candle + funding caches +24/coin (scripts/extend_cache75.py, scripts/extend_funding_cache75.py). New tests: 50 green.

## Batch 76 — 2026-12-25

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v18 | Forward OOS day 18, strict trade-through, seeded read-only from v17 | 144 bars, 1 close (-$102.67), 0 open; cumulative OOS 16 trades net -$1,180.22 PF 0.20 win 12.5%; harness PASS idempotent, v17 seed md5 verified |
| winner_forward_power | Bootstrap recovery probability from in-sample per-trade PnL, start -$1,077.55 @ n=15 | FAIL: P(cum>0 by n=20)=0.022, by n=30=0.150 (gate >=0.20), by n=50=0.413; breakeven needs $215.51/trade by n=20 vs in-sample exp $25.76 — n=20 can neither falsify nor vindicate |
| winner_thursday_dependence | dow/pooled PnL by entry weekday, leave-Thursday-out | FAIL: Thursday = 92.3% of dow net (gate <=60%; Thu exp $43.78 PF 1.96, Mon exp $3.76 PF 1.07); ex-Thu pooled still +$3,734.86 PF 1.30 on hammer |
| winner_fee_tier_sensitivity | Pooled net vs RT cost tier 3-30bp from per-trade notional | PASS: 15bp net +$7,619.88 PF 1.39, breakeven 41.02bp RT (batch 63: 47.47bp) — cost-model error is not the binding risk |
| winner_rolling_sharpe_stability | Rolling 60d/90d Sharpe of daily pooled PnL | PASS: 100% of 90d windows Sharpe>0 (gate >=80%, min 0.62, median 2.03); 60d 98.2%, last 90d 1.52 — overlapping-window caveat |
| winner_tail_dependence_coins | Joint worst-decile daily PnL across coins vs independence | FAIL: BTC-ETH joint tail 0.0557 = 5.57x independence (gate <=2x); conditional 55.2% — three coins are ~one bet in the tail |
| winner_intramonth_profile | Pooled PnL by week-of-month / day tercile | PASS: max week share 39.4% (gate <=50%), 4/5 weeks positive; but first two weeks = 77.7% of net, days 1-10 = 56.2%, mid-month dead |
| winner_trade_spacing | Entry inter-arrival CV vs Poisson | FAIL: pooled CV 1.379 (gate <=1.20), median gap 1h, 48.5% gaps <1h — mechanical cross-coin synchronisation; per-coin CV 0.50-0.58, hammer 0.919 |
| carry_funding_volatility_regime | Trailing-7d funding-vol quintile vs forward-7d APR, causal | FAIL wrong sign: Q5-Q1 = -1.65pp (gate >=+2.0pp), corr -0.197 — high funding vol is a left-tail marker, calm weeks pay most |
| carry_funding_extreme_events | Basket funding >0.01%/h events + post-event persistence | FAIL unfireable: zero basket extreme hours in 6,856h (max +0.00687%/h); HYPE alone 21h >0.01%/h — basket averaging dilutes the spiking coin; threshold not retuned |
| carry_funding_beta_market | Daily funding income vs BTC daily returns | PASS: basket corr +0.022 (gate |corr|<=0.30), beta +$0.03/1% BTC, down-day income $6.12 vs up $5.97 — carry does not dry up on down-days |
| carry_funding_weekday_profile | Funding APR by UTC weekday | PASS: basket spread 1.47pp (gate <=3.0pp), Fri 8.12% best Sun 6.65% worst; HYPE spread 3.59pp carries the structure |

## Empirical direction (batch 76)
Counted print (winner book once, scripts/aggregate_batch76.py): +$9,377.23 across 364 trades (PF 1.50, win 42.0%, gross +$12,013.67, fees $2,636.44, maker-haircut 9bp) — dow+hammer re-run extended 1 day, 1 new close lost -$118.32, NOT new alpha, diagnostics not double-counted. Concentration batch: the in-sample book is one correlated Thursday bet wearing three coin tickers — Thursday is 92.3% of dow net (FAIL, rising from ~75% batch 49 as the Monday leg decays to PF 1.07), joint worst-decile days run 5.57x independence (FAIL), entry spacing CV 1.379 with median gap 1h (FAIL, mechanical synchronisation; 364 trades is far fewer independent bets), and the month is front-loaded (days 1-10 = 56.2% of net, PASS only on the loose week-share gate). What still passes in-sample: cost headroom (breakeven 41.02bp, PASS) and rolling-Sharpe sign stability (100% of 90d windows >0, PASS, overlapping caveat). Forward power FAIL is the decision-relevant print: even if the in-sample distribution were true, P(recover to cum>0 by n=30)=0.150 and by the proposed n=20 falsification point just 0.022 — n=20 settles nothing either way. Carry (basket APR 7.36% funding-income): diversifies market risk (corr +0.022, PASS) and has no weekday timing (spread 1.47pp, PASS), but funding-vol timing is wrong-signed (-1.65pp, FAIL) and basket-level extreme events never fire (0/6,856h, FAIL unfireable; HYPE-only spikes dilute away). Forward OOS day 18: cum -$1,180.22 n=16 PF 0.20 — deteriorating; selection correction (Bonferroni p~0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 12 slugs diffed against main's live API tree before building (783 strategy dirs, no duplicates). Window t in [1773525600000, 1798207200000), 2026-03-14 22:00 UTC -> 2026-12-25 14:00 UTC exclusive; BTC/ETH 6,856 bars, HYPE 6,854. Candle + funding caches +24/coin (scripts/extend_cache76.py, scripts/extend_funding_cache76.py). New tests: 121 green.

## Batch 77 — 2026-12-26

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v19 | Forward OOS day 19, strict trade-through, seeded read-only from v18 | 144 bars, 0 closes (silent), 0 open; cumulative OOS 16 trades net -$1,180.22 PF 0.20 win 12.5%; harness PASS idempotent, v18 seed md5 verified |
| winner_sprt_forward | SPRT H0 exp<=0 vs H1 exp=in-sample mu on forward aggregate (n=16) | PASS inconclusive: LLR -1.148 vs B=-2.944/A=+2.944, decision continue; 384 more trades at mu to cross A — sigma/mu 6.8, test underpowered, not support |
| winner_bayesian_posterior | Normal-normal posterior, skeptical prior n0=50, +forward update | PASS arithmetic: P(mu>0)=0.9955 in-sample, 0.9875 after forward (n0=200: 0.9732); 364 selected trades swamp 16 forward — selection unaddressed |
| winner_ruin_probability | Bootstrap ruin, 20k paths x 500 trades, fixed size | PASS: P(ruin)=0.0154 @ $2k, 0.0000 @ $5k/$10k, median maxDD $1,633; iid understates (clustering batches 71/74), conditional on in-sample distribution |
| winner_jarque_bera_normality | JB normality + Hill tail index on per-trade PnL | FAIL: skew +1.979, excess kurt 6.200, JB 820.5 p=6.8e-179; Hill gains 3.70 vs losses 17.81 (stop-truncated); >+2sigma trades = 100.8% of net — right-tail lottery |
| carry_funding_gap_audit | Funding cache integrity: gaps/dupes/stale runs | FAIL stale clause: 0 missing/0 dupes/0 extremes in 6,880h/coin, but longest identical runs at default rate 1.25e-05/hr — ETH 336h, BTC 269h, HYPE 100h; default-rate pinning, prints not independent |
| carry_funding_regime_duration | Run-lengths above carry gate 2.5e-5/hr | FAIL: basket 57 runs, median 1.0h, max 5h, 1.5% of hours, P(>=168h)=0 — gate is 2x default rate and selects 1h spikes, carry-v2 gated-entry + 7d-hold premise false as specified |

## Empirical direction (batch 77)
Counted print (winner book once): +$9,377.23 across 364 trades (PF 1.50, win 42.0%, gross +$12,013.67, fees $2,636.44, maker-haircut 9bp) — identical to batch 76, extension closed no new trades, NOT new alpha, diagnostics not double-counted. Inference batch: every formal test of the forward book is underpowered or arithmetic — SPRT says continue (LLR -1.148, 384 trades at mu to decide for), Bayes says P(mu>0)=0.9875 only because 364 selected in-sample trades swamp the 16 forward ones, ruin probability is ~0 only under the iid in-sample distribution that JB rejects overwhelmingly (p=6.8e-179; >+2sigma trades are 100.8% of net). Carry: the funding cache is structurally clean (0 gaps/dupes) but default-rate pinning makes hourly prints non-independent (ETH 336h identical), and the carry-v2 entry gate (2.5e-5/hr = 2x default) selects 1-hour spikes (basket median run 1.0h, max 5h) — gated entry with a 7-day hold cannot work as specified; always-on or a smoothed-rate gate is the design. Forward OOS day 19 silent: cum -$1,180.22 n=16 PF 0.20; selection correction (Bonferroni p~0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 7 slugs diffed against main's live API tree before building (no duplicates). Window t in [1773525600000, 1798293600000), 2026-03-14 22:00 UTC -> 2026-12-26 14:00 UTC exclusive; BTC/ETH 6,880 bars, HYPE 6,878. Candle + funding caches +24/coin (scripts/extend_cache77.py, scripts/extend_funding_cache77.py). New tests: 80 green.

## Batch 78 — 2026-12-27

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v20 | Forward OOS day 20, strict trade-through, seeded read-only from v19 | 144 bars, 1 close (hammer ETH short -$93.21), 0 open; cumulative OOS 17 trades net -$1,273.43 PF 0.19 win 11.8%; harness PASS idempotent, v19 seed md5 verified |
| carry_smoothed_gate | Basket trailing-72h-mean funding gate >=1.25e-5/hr, run-lengths + forward-7d APR | FAIL median leg: ON 11.2% of hours, median run 34h (gate >=72h), max 148h; ON forward-7d APR 9.44% vs 7.41% unconditional (leg passes); ETH alone clears both (median 197h) |
| carry_always_on_vs_gated | Always-on $30k basket vs smoothed-gated (min hold 168h, exit mean<0), 2% drag, 9bp RT | PASS: always-on net $1,240.47 APR 5.25% (gate >=4.5%); gated $1,017.00 APR 4.30% total / 6.25% deployed, 68.9% deployed — gating loses ~0.95pp to idle time |
| carry_funding_ewma_forecast | EWMA halflife-24h forecast of next-24h basket funding vs naive/constant | PASS: EWMA MAE 2.578e-6 vs naive 2.652e-6 (-2.8%), wins per-coin too; small edge, overlapping targets, no significance claim |
| winner_kelly_fraction_audit | Binary Kelly + empirical growth-optimal fraction | PASS arithmetic: f* 0.1379, growth-optimal 0.11, half-optimal retains 78% of max growth — in-sample selected book, forward contradicts |
| winner_calmar_ratio | Annualized return / maxDD on $30k daily equity | PASS construction: Calmar 6.70 (ann 39.09%, maxDD 5.84%), Sterling 2.47; 78.5% of days underwater is the texture |
| winner_information_ratio | Daily pooled PnL vs $10k BTC buy-hold benchmark | PASS flattered: IR 2.04 (gate >=0.5) but BTC fell -$2,707 over window; durable fact corr -0.083, beta -0.097 |
| winner_effective_bets | 6h single-linkage entry clustering, effective bets 1/HHI | FAIL: 169 clusters/365 trades = 46.3% (gate >=50%), effective bets 80.1, largest cluster 17.0% of net; size-3 clusters = coin triplets |
| winner_exit_hour_profile | Pooled PnL by UTC exit hour | FAIL both legs: exit 00Z $10,570 = 114.4% of pooled net (gate <=25%), 11/24 hours positive (gate >=12); ex-00Z net -$1,329 |

## Empirical direction (batch 78)
Counted print (winner book once, scripts/aggregate_batch78.py): +$9,241.23 across 365 trades (PF 1.49, win 41.9%, gross +$11,886.72, fees $2,645.49, maker-haircut 9bp) — dow+hammer re-run extended 1 day, 1 new close lost -$136.00, NOT new alpha, diagnostics not double-counted. Carry-design batch: the batch-77 prescription (smoothed gate or always-on) was tested head-on — smoothing helps but not enough at basket level (72h-mean gate median run 34h vs 72h gate, FAIL, though ON-state forward APR 9.44% vs 7.41% unconditional and ETH alone clears both legs), and always-on beats gated on total capital (5.25% vs 4.30% APR; gated 6.25% per deployed hour but idle time costs ~0.95pp) — always-on basket remains the carry design, clearing the ledger 4.5% gate. EWMA funding forecasts beat naive by 2.8% MAE (PASS, small). Winner book: Kelly f* 0.138 / Calmar 6.70 / IR 2.04 all PASS as in-sample arithmetic (IR flattered by falling BTC, corr -0.08 is the durable fact), while the concentration audits keep failing — 365 trades are ~80 effective bets (169 clusters, FAIL) and the entire net is one exit hour (00Z = 114.4% of net, ex-00Z negative, FAIL). Forward OOS day 20: 1 close -$93.21, cum -$1,273.43 n=17 PF 0.19 — deteriorating; selection correction (Bonferroni p~0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 9 slugs diffed against main's live API tree before building (802 strategy dirs, no duplicates). Window t in [1773525600000, 1798380000000), 2026-03-14 22:00 UTC -> 2026-12-27 14:00 UTC exclusive; BTC/ETH 6,904 bars, HYPE 6,902. Candle + funding caches +24/coin (scripts/extend_cache78.py, scripts/extend_funding_cache78.py). New tests: 87 green.

## Batch 79 — 2026-12-28

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v21 | Forward OOS day 21, strict trade-through, seeded read-only from v20 | 144 bars, 3 closes (dow longs stopped BTC -$97.97/ETH -$81.20/HYPE -$98.82), 0 open; cumulative OOS 20 trades net -$1,551.43 PF 0.16 win 10.0%; harness PASS idempotent, v20 seed md5 verified |
| carry_always_on_entry_timing | Always-on $30k basket entered daily-stepped, fixed 60d/90d holds, 2% drag, 9bp RT | PASS: 60d median APR 5.60% (gate >=4.5%), p10 2.26% (gate >0), 77.7% of 229 starts >=4.5%, none <=0; 90d median 6.09% — overlapping starts, one climate |
| carry_spot_leg_drag_sweep | Always-on basket, spot-drag sweep 0-5%/yr, breakeven drag vs gate/zero | FAIL: APR at 3% drag 4.25% < 4.5% gate; gate-breakeven drag 2.75%/yr (0.75pp headroom over assumed 2%), zero-breakeven 7.25%; BTC/ETH legs sub-gate at 2% (4.13/4.02%), HYPE 7.60% carries |
| winner_gain_to_pain_ratio | Schwager gain-to-pain on monthly (primary) and daily net PnL | PASS monthly: 12.17 (gate >=1.0; 3/10 losing months -$728.52) but daily only 0.545 — monthly netting hides the pain |
| winner_sterling_burke_ratio | Sterling/Burke on $10k daily equity, drawdown episodes | PASS arithmetic: Sterling 11.25, Burke 4.92, maxDD 13.49%, 19 episodes, ends mid-drawdown 9.54% unrecovered — in-sample selected book |
| winner_conditional_expectancy_after_loss | Next-trade expectancy after win/loss/2L/2W/worst-decile, Welch + permutation | FAIL: after-loss exp -$24.29 (n=214, gate >=$0) vs after-win +$91.50 (n=153), diff -$115.80 p=4e-9 — partly mechanical same-bar sibling clustering, not proof a stand-aside overlay works |

## Empirical direction (batch 79)
Counted print (winner book once, scripts/aggregate_batch79.py): +$8,863.40 across 368 trades (PF 1.46, win 41.6%, gross +$11,528.36, fees $2,664.95, maker-haircut 9bp) — dow+hammer re-run extended 1 day, 3 new dow closes lost -$377.83, NOT new alpha, diagnostics not double-counted. Carry robustness batch: always-on entry timing is not the risk (60d median APR 5.60%, p10 2.26%, zero losing starts, PASS) but spot-leg drag is — gate-breakeven drag is only 2.75%/yr, 0.75pp above the assumed 2%, and BTC/ETH legs are individually sub-gate at 2% while HYPE (7.60%) carries the basket (FAIL at 3% drag); the always-on design stands only if real spot drag stays near 2%. Winner book: monthly gain-to-pain 12.17 and Sterling/Burke 11.25/4.92 PASS as in-sample arithmetic (daily gain-to-pain 0.545 is the honest granularity), while conditional expectancy FAILS hard — after a loss the next pooled trade expects -$24.29 vs +$91.50 after a win (p=4e-9), consistent with the clustering batches, though pooled exit order interleaves six overlapping books so this does not by itself validate a stand-aside overlay. Forward OOS day 21: 3 dow longs stopped (-$278.00), cum -$1,551.43 n=20 PF 0.16 win 10% — deteriorating; selection correction (Bonferroni p~0.75) stands, no sizing up, forward paper remains arbiter.
Process note: all 6 slugs diffed against main's live API tree before building (811 strategy dirs, no duplicates). Window t in [1773525600000, 1798466400000), 2026-03-14 22:00 UTC -> 2026-12-28 14:00 UTC exclusive; BTC/ETH 6,928 bars, HYPE 6,926. Candle + funding caches +24/coin (scripts/extend_cache79.py, scripts/extend_funding_cache79.py). New tests: 74 green.

## Batch 80 — 2026-12-29

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v22 | Forward OOS day 22, strict trade-through, seeded read-only from v21 | 144 bars, 0 fills, 0 open; cumulative OOS 20 trades net -$1,551.43 PF 0.16 win 10.0%; harness PASS idempotent, v21 seed md5 verified |
| carry_basket_weighting_sweep | Always-on basket, equal vs funding-proportional vs inverse-vol weights, monthly rebalance, 2% drag | FAIL close: funding-tilt net APR 5.72% vs equal 5.26% (+0.46pp, gate >0.5pp), inverse-vol 4.95%; tilt gain is HYPE concentration (avg weight 0.47) |
| carry_exit_rule_sweep | Always-on vs exit after k negative-funding days (k=1,3,7), re-enter on positive | FAIL: best exit rule +0.00pp vs always-on 5.26% (gate >0.25pp); k=1 whipsaws (5 round trips, 4.84%), k=7 never triggers |
| carry_entry_cost_amortization | Breakeven hold length by entry day under taker/maker-naive/maker-haircut costs | PASS: haircut median breakeven 5.3d, p90 17.8d (gates <14d/<60d); but 10.4% of entry days have non-positive daily accrual |
| carry_funding_moments | Funding distribution anatomy per coin + basket, income concentration | PASS: basket top-decile hours = 20.9% of income (gate <50%), top-1% 4.7%; BTC/ETH capped at default rate, HYPE skew +3.25 |
| winner_quarterly_stability | Pooled expectancy/PF by calendar quarter of exit | PASS sign-stable: Q2 exp $38.41, Q3 $9.01, Q4 $17.33 (Q1 stub n=17 ungated); magnitude fell ~4x Q2->Q3, Q2 = 51% of net |
| winner_btc_trend_regime_split | Pooled trades by BTC trailing-30d regime at entry | PASS both gated regimes positive: up exp $5.52 (n=122), down $23.63 (n=110); unknown first-30d bucket holds 42% of net, book is counter-trend |
| winner_volatility_at_entry_quintiles | Pooled trades by trailing-72h realized-vol quintile at entry | PASS: 5/5 quintiles positive, top-vol quintile only 18.8% of net; quietest quintile weakest (exp $6.01), quintiles partly a coin proxy |
| winner_funding_at_entry_split | Pooled trades by funding sign/tercile at entry + hypothetical accrual | PASS both signs positive: negative-funding exp $54.21 (n=59, 36% of net) vs positive $18.33 (n=309); hypothetical funding drag -0.332bp/trade, matches batch 66 |
| winner_consecutive_loss_recovery | Recovery trades/days after losing streaks >=5 | FAIL: median recovery 14 trades passes, but terminal 17-loss streak (Dec 14-28, -$1,990.20, deepest in window) unrecovered at window end |

## Empirical direction (batch 80)
Counted print (winner book once, scripts/aggregate_batch80.py): +$8,863.40 across 368 trades (PF 1.46, win 41.6%, gross +$11,528.36, fees $2,664.95, maker-haircut 9bp) — identical to batch 79, the extra day closed no new trades, NOT new alpha, diagnostics not double-counted. Carry design space keeps narrowing to plain always-on equal-weight: funding-proportional tilting adds only +0.46pp (FAIL vs 0.5pp gate, and it is HYPE concentration in disguise), exit rules add nothing (FAIL; trailing-24h basket funding is almost never negative, k=1 whipsaw costs exceed dodged funding), while entry-cost amortization PASSes comfortably (median breakeven 5.3d at haircut costs) and funding income is a drip not spikes (top-decile hours 20.9% of income, PASS) — nothing for gated entry to harvest, consistent with batches 77-79. Winner book: quarterly sign-stability, both BTC-trend regimes, all five vol quintiles, and both funding-sign buckets PASS, but the magnitudes decay (Q2 expectancy 4x Q3) and the recovery audit FAILS on the present tense — the book ends the window in its deepest losing streak (17 straight, -$1,990.20, unrecovered), mirroring forward paper. Forward OOS day 22 silent: cum -$1,551.43 n=20 PF 0.16; selection correction stands, no sizing up, forward paper remains arbiter.
Process note: all 10 slugs checked against local tree + main head 67dd1018 (batch 79 merge) before building, no duplicates. Window t in [1773525600000, 1798552800000), 2026-03-14 22:00 UTC -> 2026-12-29 14:00 UTC exclusive; BTC/ETH 6,952 bars, HYPE 6,950. Candle + funding caches +24/coin (scripts/extend_cache80.py, scripts/extend_funding_cache80.py). New tests: 104 green.

## Batch 81 — 2026-12-30

| Strategy | Mechanism | Combined result |
|---|---|---|
| forward_paper_v23 | Forward OOS day 23, strict trade-through, seeded read-only from v22 | 144 bars, 0 fills, 1 open (hammer ETH long MTM +$189.87 unrealised); cumulative OOS 20 trades net -$1,551.43 PF 0.16 win 10.0%; harness PASS |
| carry_leave_one_coin_out | Always-on basket dropping each leg, 2% drag, 9bp RT | FAIL: drop-HYPE basket APR 4.10% < 4.5% gate (drop-BTC 5.81%, drop-ETH 5.87%, full 5.26%); HYPE leg is load-bearing |
| winner_expectancy_bp_normalized | Per-trade net/gross/fees in bp of entry notional | PASS haircut: pooled 36.57bp (median -46.91bp); BTC 16.27bp marginal (14.27bp taker, below hurdle), ETH 55.19bp carries |
| winner_exit_weekday_profile | Pooled PnL by UTC exit weekday | FAIL both legs: Fri exits 89.4% of net, Tue 47.8%, only 3 gated weekdays positive — mechanical restatement of Thursday-entry dependence |
| winner_fee_drag_by_coin | Fees as share of gross wins by coin/slug | PASS: pooled 9.1%; BTC 13.3% thinnest, ETH 8.2%, HYPE 6.5%; taker pooled 11.1% |

## Empirical direction (batch 81)
Counted print (winner book once): +$8,863.40 across 368 trades (PF 1.46, win 41.6%, gross +$11,528.36, fees $2,664.95, maker-haircut 9bp) — identical to batches 79/80, the extra day closed nothing, NOT new alpha, diagnostics not double-counted. Carry: leave-one-coin-out FAILS — without HYPE the basket earns 4.10% APR, below the 4.5% gate, while dropping BTC or ETH improves APR to ~5.8%; the always-on book is a HYPE carry with diversifiers, and HYPE leg-availability is its binding operational risk. Winner book: bp-normalized expectancy PASSes at haircut costs (36.57bp pooled vs 15bp hurdle) but BTC is marginal (16.27bp, below hurdle at taker) and ETH carries (55.19bp); fee drag PASSes everywhere (BTC thinnest at 13.3% of gross wins); exit-weekday FAILS hard (Fri 89.4% of net) as a mechanical restatement of the calendar concentration. Forward OOS day 23: no closes, one open hammer ETH long MTM +$189.87 unrealised, cum -$1,551.43 n=20 PF 0.16; selection correction stands, no sizing up, forward paper remains arbiter.
Process note: all 5 slugs checked against main head 21ff73af (batch 80 merge) before building, no duplicates. Window t in [1773525600000, 1798639200000), 2026-03-14 22:00 UTC -> 2026-12-30 14:00 UTC exclusive; BTC/ETH 6,976 bars, HYPE 6,974. Candle + funding caches +24/coin. New tests: 39 green.

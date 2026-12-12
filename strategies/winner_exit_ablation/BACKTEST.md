# Backtest — winner_exit_ablation (batch 63)

Window t in [1773525600000, 1797084000000), 2026-03-14 22:00 UTC →
2026-12-12 14:00 UTC excl. (BTC/ETH 6,544 bars, HYPE 6,542).
Hyperliquid 1h, $10k/coin per underlying, funding off, paper only.
Cost model: maker-with-adverse-selection-haircut, 9bp RT
(0.015% fee + 0.03% haircut per side). Gate pre-registered in
CALIBRATION.md before this run. Full rerun per variant —
occupancy/sizing re-compound; variants are alternative books,
never summed. Baseline reproduces the batch-62 ungated book
exactly (351 trades, +$10,853.60): no winner trade closed in the
added Dec 11–12 bars.

**Sizing handling:** the harness sizes off hard-stop distance
(`notional = min(equity·risk_frac/(stop_mult·ATR/entry), 3·equity)`).
No-stop variants set `stop_atr_mult=1000` and scale `risk_frac`
×500 (0.01 → 5.0), leaving notional identical at equal equity
(unit-tested, incl. the leverage-cap region). Deltas below are
exit-rule effects, not sizing effects.

## Combined book by variant

| Variant | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Expectancy | Δnet vs base |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline (stop+trail) | 351 | 43.6 | $10,853.60 | $13,418.93 | $2,565.33 | 1.63 | 2.83 | −3.4% | $30.92 | — |
| (a) No hard stop | 350 | 45.7 | $11,904.11 | $14,470.16 | $2,566.05 | 1.68 | 3.01 | −3.3% | $34.01 | **+$1,050.51** |
| (b) No chandelier | 343 | 37.0 | $10,305.53 | $12,841.60 | $2,536.08 | 1.44 | 2.11 | −4.4% | $30.05 | −$548.07 |
| (c) No ATR target | 351 | 43.6 | $10,853.60 | $13,418.93 | $2,565.33 | 1.63 | 2.83 | −3.4% | $30.92 | $0 (identity) |
| (d) Signal-exit only | 294 | 50.3 | $7,748.94 | $9,850.57 | $2,101.62 | 1.26 | 0.78 | −9.2% | $26.36 | −$3,104.66 |
| Diag: signal+maxhold | 319 | 48.0 | $9,126.48 | $11,467.00 | $2,340.51 | 1.29 | 1.52 | −9.7% | $28.61 | −$1,727.12 |

Exit reasons (combined): baseline stop 292 / signal 59 (harness
labels chandelier exits `stop` — the trail ratchets the stop
price); (a) stop 286 / signal 64; (b) stop 188 / signal 140 /
max-hold 15; (d) signal 294/294, mean hold 62.5h vs 16.2h
baseline, worst trade −$2,389.52 vs −$137.07 baseline.

## Per underlying (net / expectancy)

| Variant | day_of_week_effect | hammer |
|---|---|---|
| Baseline | $7,252.36 / $31.40 (231 tr) | $3,601.24 / $30.01 (120 tr) |
| (a) No hard stop | $7,598.36 / $32.89 | $4,305.75 / $36.18 (119 tr) |
| (b) No chandelier | $8,348.78 / $36.14 | $1,956.74 / $17.47 (112 tr, win% 21.4) |
| (d) Signal-exit only | $4,630.69 / $20.05 | $3,118.25 / $49.50 (63 tr) |
| Diag: signal+maxhold | $4,630.69 / $20.05 | $4,495.80 / $51.09 (88 tr) |

## Gate verdict: PASS — with the component story the gate hides

All four ablations stay net-positive combined, so no single exit
component carries the sign. But attribution is not uniform:

1. **The initial 2xATR hard stop subtracts value in-sample.**
   Removing it (trail kept) adds +$1,050.51 net, +$3.09/trade,
   Sharpe 2.83 → 3.01, on both underlyings. The chandelier
   (peak∓3xATR) is the effective stop from the first bar; the
   tighter initial stop mostly cuts trades that recover. Worst
   trade worsens only −$137 → −$189. This is an in-sample
   attribution on selection-overlapping data — a hypothesis for
   forward-paper A/B, not a config change to ship on this print.
2. **The chandelier is load-bearing for hammer, harmful for
   dow.** Combined −$548 masks dow +$1,096.42 (its timed signal
   exits do the work; trail truncates the 24h legs) vs hammer
   −$1,644.50 with win rate collapsing 41.7% → 21.4% and
   maxDD −3.9% → −9.3%: hammer's edge is harvested by the
   trail converting reversals into locked gains.
3. **(c) is vacuous** — shipped target is already None; identity
   verified exactly. The gate's informative legs are (a),(b),(d).
4. **Signal exits alone keep the sign, wreck the risk.**
   (d) nets +$7,748.94 (PF 1.26) — the entry edge is real
   without risk exits — but Sharpe 0.78, maxDD −9.2%, worst
   trade −$2,389.52 (17× baseline), and hammer collapses to
   63 trades as stuck positions block re-entry (mean hold
   62.5h). The max-hold diagnostic recovers to +$9,126.48 /
   319 trades, so ~$1,378 of (d)'s shortfall is occupancy, the
   rest is genuinely worse exits. Risk exits are risk control
   and occupancy management, not the edge source — except
   hammer's trail, which is both.

Caveats from CALIBRATION.md stand: selection bias, re-compounding
reruns (not repriced baseline trades), in-sample deltas.

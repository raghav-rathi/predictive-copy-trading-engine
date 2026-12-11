# Backtest — volatility_regime_gate (batch 62)

Window t in [1773525600000, 1796997600000), 2026-03-14 22:00 UTC →
2026-12-11 14:00 UTC excl. (BTC/ETH 6,520 bars, HYPE 6,518).
Hyperliquid 1h, $10k/coin per underlying, funding off, paper only.
Primary cost model: maker-with-adverse-selection-haircut, 9bp RT
(0.015% fee + 0.03% haircut per side, `cascade_filter_v2/risk.py`
configs). Taker 11bp RT as sensitivity. Gate pre-registered in
CALIBRATION.md before this run.

Regime: low = ATR%(14) ≤ per-coin EXPANDING median of ATR%(14)
on the signal bar (causal, no lookahead; entry executes next
open). Low-vol bar share: BTC 57.6% (3,753/6,520; median ATR%
0.558%), ETH 55.4% (3,612/6,520; 0.731%), HYPE 53.5%
(3,487/6,518; 1.163%).

**Diagnostic labelling:** the ungated and gated books below are
two alternative versions of the same winners — report one or the
other, never their sum. The low/high split further down
partitions the ungated book's 351 trades (buckets sum to the
ungated net) and is diagnostic only, not a third book and not
double-counted. The gated book is a genuine rerun (215 trades),
not the low-vol slice (212 trades): gating frees occupancy, so
3 replacement trades enter that the ungated book skipped.

## Books (haircut 9bp RT primary; taker 11bp sensitivity)

| Book | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Expectancy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ungated day_of_week_effect | 231 | 44.6 | $7,252.36 | $8,918.79 | $1,666.43 | 1.67 | 2.31 | −5.1% | $31.40 |
| Ungated hammer | 120 | 41.7 | $3,601.24 | $4,500.14 | $898.90 | 1.56 | 1.87 | −3.9% | $30.01 |
| **Ungated combined** | **351** | **43.6** | **$10,853.60** | **$13,418.93** | **$2,565.33** | **1.63** | **2.83** | **−3.4%** | **$30.92** |
| Gated (low-vol) day_of_week_effect | 134 | 47.8 | $5,165.94 | $6,360.10 | $1,194.16 | 1.89 | 2.27 | −4.2% | $38.55 |
| Gated (low-vol) hammer | 81 | 40.7 | $2,454.94 | $3,145.14 | $690.20 | 1.61 | 1.58 | −2.7% | $30.31 |
| **Gated (low-vol) combined** | **215** | **45.1** | **$7,620.88** | **$9,505.24** | **$1,884.36** | **1.77** | **2.60** | **−2.7%** | **$35.45** |
| Ungated combined (taker) | 351 | 43.6 | $10,236.80 | $13,356.58 | $3,119.78 | 1.59 | 2.68 | −3.5% | $29.16 |
| Gated combined (taker) | 215 | 45.1 | $7,189.06 | $9,483.82 | $2,294.76 | 1.72 | 2.45 | −2.7% | $33.44 |

The gate trades total net for per-trade quality: expectancy
+$4.53/trade (+14.6%), PF 1.63 → 1.77, maxDD −3.4% → −2.7%, but
net −$3,232.72 (−29.8%) and Sharpe 2.83 → 2.60. Whether that
trade is worth it depends on capital constraints the backtest
does not model (idle capital in high-vol bars earns nothing
here); the gate as pre-registered only asks the three questions
below. Taker sensitivity agrees in direction (expectancy
$33.44 vs $29.16).

## Diagnostic split: ungated trades by entry regime (haircut)

Buckets partition the ungated 351 trades; nets sum to $10,853.60.
No Sharpe/maxDD — a slice has no equity curve.

| Bucket | Trades | Win% | Net | Gross | Fees | PF | Expectancy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Low-vol entries (combined) | 212 | 45.8 | $7,903.13 | $9,753.79 | $1,850.65 | 1.82 | $37.28 |
| High-vol entries (combined) | 139 | 40.3 | $2,950.47 | $3,665.15 | $714.68 | 1.39 | $21.23 |
| Low-vol, day_of_week_effect | 134 | 48.0 | $5,180.76 | $6,364.81 | $1,184.05 | 1.90 | $38.66 |
| High-vol, day_of_week_effect | 97 | 40.0 | $2,071.60 | $2,553.98 | $482.38 | 1.41 | $21.36 |
| Low-vol, hammer | 78 | 42.0 | $2,722.38 | $3,388.97 | $666.60 | 1.71 | $34.90 |
| High-vol, hammer | 42 | 40.0 | $878.86 | $1,111.16 | $232.30 | 1.34 | $20.93 |

Per coin (combined underlyings): low-vol expectancy beats
high-vol on all three — BTC $20.19 vs $13.79 (66 vs 48 trades),
ETH $64.90 vs $37.38 (73 vs 45), HYPE $25.11 vs $13.18 (73 vs
46). The effect is not one coin or one underlying: both
underlyings and all three coins show low > high expectancy,
roughly 1.5–1.9×. High-vol entries are still profitable
(PF 1.39, +$21.23/trade) — the gate discards real edge to buy
per-trade quality; it does not dodge losses. Two-sided check:
the pre-registered direction (low better) is what the data
shows; there is no high-vol superiority to report.

## Gate verdict: PASS (with the mandatory caveats)

1. Gated expectancy $35.45 > ungated $30.92 ✓
2. Net retention $7,620.88 / $10,853.60 = 70.2% ≥ 50% ✓
3. Trade retention 215 / 351 = 61.3% ≥ 40% ✓

**Honest reading.** Within-sample, low-vol entries are
systematically the better trades for both winners on all three
coins, and a causal expanding-median gate captures that without
gutting the book. But: (a) this is the same overlapping data the
winners were selected from (~670-strategy search, batch 61
caveat) — a regime split found in-sample is a hypothesis, and
the expectancy gap ($37.28 vs $21.23 diagnostic) will likely
shrink OOS; (b) the gated book makes LESS total money and has
lower Sharpe — PASS means "per-trade quality improves with
acceptable retention", not "adopt the gate"; with idle capital
earning nothing, ungated wins on net and Sharpe as measured;
(c) batch 62's leave-one-out audit found the top-10 trades carry
59% of net — if those fat winners sit disproportionately in one
regime, part of this gap is the same concentration wearing a
regime label (not decomposed here). Correct next step is
forward-paper A/B (gated vs ungated shadow), not switching the
live paper book on this print.

# Backtest — drawdown_circuit_breaker (batch 62)

Diagnostic overlay only, not double-counted. Window t in
[1773525600000, 1796997600000) (2026-03-14 22:00 UTC → 2026-12-11
14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin book
($60k combined), funding off. **Cost model: maker-with-haircut,
1.5bp maker fee + 3.0bp adverse-selection haircut per side = 9bp
round trip** (cascade_filter_v2 configs).

## Baseline (no breaker)

Combined book: 351 trades, win rate 43.6%, net **+$10,853.60**,
gross +$13,418.93, fees $2,565.33, PF 1.63, Sharpe 2.83, MTM maxDD
−3.37%. On the breaker's realized-equity basis (gate basis): net
+$10,853.60, maxDD **−3.15%**, end equity $70,853.60.

## Grid (threshold × cooldown, pre-registered)

| Threshold | Cooldown | Net | Net retained | maxDD (realized) | DD cut (rel) | Taken | Skipped | Halts | Days halted |
|---|---|---|---|---|---|---|---|---|---|
| 2% | 3d | $10,774.40 | 99.3% | −3.27% | −3.8% | 345 | 6 | 1 | 3 |
| 2% | 7d | $11,026.34 | 101.6% | −2.89% | 8.4% | 341 | 10 | 1 | 7 |
| **2%** | **14d** | **$11,594.53** | **106.8%** | **−2.02%** | **36.0%** | **332** | **19** | **1** | **14** |
| 3% | 3d | $10,464.33 | 96.4% | −3.73% | −18.2% | 348 | 3 | 1 | 3 |
| 3% | 7d | $10,500.21 | 96.7% | −3.67% | −16.4% | 345 | 6 | 1 | 7 |
| 3% | 14d | $9,406.24 | 86.7% | −3.15% | 0.0% | 338 | 13 | 1 | 14 |
| 5% | 3d | $10,853.60 | 100.0% | −3.15% | 0.0% | 351 | 0 | 0 | 0 |
| 5% | 7d | $10,853.60 | 100.0% | −3.15% | 0.0% | 351 | 0 | 0 | 0 |
| 5% | 14d | $10,853.60 | 100.0% | −3.15% | 0.0% | 351 | 0 | 0 | 0 |

## Verdict

**PASS on the pre-registered gate, fragile**: exactly one cell
(2% / 14d) cuts maxDD 36.0% relative while retaining 106.8% of
net. But every triggering cell fired **exactly one halt** in the
whole ~9-month window — the pass rests on a single episode where
the 19 skipped trades happened to net −$740.93. The 3% cells make
maxDD *worse* (−3.73%/−3.67%), 5% never triggers, and this follows
batch 61's portfolio_overlay FAIL. Read as one lucky episode in a
9-cell grid, not evidence the breaker works; it needs forward-paper
drawdown episodes to mean anything.

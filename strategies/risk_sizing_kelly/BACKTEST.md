# Backtest — risk_sizing_kelly (batch 62)

Diagnostic only, not double-counted. Window t in
[1773525600000, 1796997600000) (2026-03-14 22:00 UTC → 2026-12-11
14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin book,
funding off. **Cost model: maker-with-haircut, 1.5bp maker fee +
3.0bp adverse-selection haircut per side = 9bp round trip**
(cascade_filter_v2 configs).

## Baseline combined book (dow + hammer, re-run winners, not new alpha)

351 trades (dow 231, hammer 120), win rate 43.6%, net **+$10,853.60**,
gross +$13,418.93, fees $2,565.33, PF 1.63, Sharpe 2.83, MTM maxDD
−3.37%, expectancy $30.92/trade.

## Return series and Kelly

Per-trade return r = net PnL / $10k, pooled chronological by exit:
n=351, mean +0.3092%, sd 1.7749%, min −1.3707%, max +11.8280%
(one fat right-tail trade drives the empirical estimate).

- Kelly f* (mean/var): **9.82x** current size
- Kelly f* (empirical log-growth max): **13.52x**; half **6.76x**,
  quarter **3.38x**
- Log growth/trade: full 0.01889, half 0.01455, quarter 0.00875,
  current 1.0x 0.00293

## Bootstrap (5,000 seeded paths, seed 62001, resample 351 trades)

| Size | Median growth | p05 | p95 | P(term<start) | Median maxDD | p95 maxDD | Ruin P(DD>30%) |
|---|---|---|---|---|---|---|---|
| 0.25x current | 1.3079 | 1.1487 | 1.5028 | 0.0000 | 3.27% | 5.46% | 0.0000 |
| 0.5x current | 1.6991 | 1.3123 | 2.2346 | 0.0000 | 6.45% | 10.67% | 0.0000 |
| 1.0x current | 2.8131 | 1.6808 | 4.8422 | 0.0000 | 12.61% | 20.40% | 0.0010 |
| Quarter Kelly (3.38x) | 21.76 | 4.06 | 127.75 | 0.0000 | 37.70% | 55.65% | **0.8284** |
| Half Kelly (6.76x) | 166.85 | 6.80 | 5,010.85 | 0.0026 | 63.55% | 82.63% | **1.0000** |
| Full Kelly (13.52x) | 777.37 | 1.89 | 421,913 | 0.0346 | 90.39% | 98.57% | **1.0000** |

## Vol target

471.9 trades/year; annualized vol at current size 38.56%
(sequential-compounding basis — overstates the $60k book's vol);
size for 10% annualized vol: **0.259x** current.

## Verdict

**FAIL** (see CALIBRATION.md): half-Kelly ruin probability is
100%, not < 1%. Kelly multipliers off this in-sample,
selection-biased series are unusable as sizing guidance; even
quarter-Kelly ruins (DD > 30%) in 82.8% of bootstrap paths. Current
size (ruin 0.10%, median maxDD 12.6% on the sequential basis) is
already aggressive relative to a 10%-vol target (0.26x).

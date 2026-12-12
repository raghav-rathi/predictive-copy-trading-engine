# Backtest — winner_entry_delay (batch 63)

Window t in [1773525600000, 1797084000000) (2026-03-14 22:00 UTC →
2026-12-12 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE
(6,544/6,544/6,542 bars), $10k/coin per underlying, funding off,
paper only. Entry signals shifted +k bars; exits/stops/trails/
max-hold/sizing untouched; full rerun per delay. Primary cost
model maker-haircut 9bp RT; taker 11bp RT sensitivity. Full
numbers in `results.json`.

## Combined book (day_of_week_effect + hammer), haircut

| Delay | Trades | Win% | Net | Gross | Fees | PF | Sharpe | MaxDD | Expectancy | Net retention |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 (baseline) | 351 | 43.6 | $10,853.60 | $13,418.93 | $2,565.33 | 1.63 | 2.83 | −3.4% | $30.92 | 100% |
| +1 bar | 354 | 43.5 | $10,481.87 | $13,004.42 | $2,522.54 | 1.60 | 2.85 | −3.3% | $29.61 | 96.6% |
| +2 bars | 351 | 42.2 | $8,469.62 | $10,872.75 | $2,403.13 | 1.50 | 2.39 | −2.5% | $24.13 | **78.0%** |
| +4 bars | 356 | 40.7 | $7,090.77 | $9,492.94 | $2,402.17 | 1.38 | 2.05 | −3.9% | $19.92 | 65.3% |

## Per underlying, haircut (net / expectancy / trades)

| Delay | day_of_week_effect | hammer |
|---|---|---|
| 0 | $7,252.36 / $31.40 / 231 | $3,601.24 / $30.01 / 120 |
| +1 | $6,821.17 / $29.53 / 231 | $3,660.70 / $29.76 / 123 |
| +2 | $5,698.09 / $24.67 / 231 | $2,771.53 / $23.10 / 120 |
| +4 | $3,823.22 / $16.41 / 233 | $3,267.55 / $26.57 / 123 |

## Taker sensitivity (combined net / retention)

Baseline $10,236.80; +1 $9,872.22 (96.4%); +2 $7,897.80 (77.2%);
+4 $6,522.48 (63.7%). Same decay shape — the result is not an
artifact of the haircut cost model.

## Gate verdict

**PASS** (pre-registered in CALIBRATION.md): +2-bar net retention
78.0% ≥ 50% and +2-bar net $8,469.62 > 0.

## Reading

- Decay is monotone and material but not cliff-like: ~22% of net
  is gone by +2h, ~35% by +4h. A follower polling hourly and
  filling within a couple of bars keeps most of the in-sample
  edge; the edge is a multi-hour drift, not a one-bar print.
- Trade count barely moves (351 → 351 at +2): delayed entries
  rarely collide or get skipped outright; the loss is entry
  price/hold-shortening, not missed trades. Fees fall slightly
  with delay (smaller notionals after weaker compounding).
- Per-underlying asymmetry at +4: hammer retains ~91% of its net
  ($3,267.55 vs $3,601.24) while day_of_week_effect retains
  ~53% — consistent with a weekday drift that decays as entry
  slides deeper into the day vs a reversal pattern with a longer
  fuse. Not gated; noted for forward-paper expectations.
- Caveats (CALIBRATION.md) stand in full: winners selected from
  ~670 strategies on overlapping data, batch 62 Bonferroni
  p = 0.7457. Delay-robustness in-sample does not rehabilitate
  selection and is not OOS evidence; real lag is a distribution
  with adverse maker fills, only approximated here.

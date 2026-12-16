# winner_return_moments (batch 67)

Per-trade net-PnL distribution (USD and bp on entry notional) of
the pooled dow+hammer winner book: moments, quantiles, extremes,
top-decile share of net.

Verdict: **PASS** — pooled haircut skew +1.96 (>= 0), excess
kurtosis 6.11 (<= 10), worst trade -$137.07 vs -5x expectancy
floor -$149.09 (expectancy $29.82, n=354, net $10,555.77,
PF 1.60). But median trade is -$27.89 and the top decile
(36 trades, $15,132.48) is 143% of net — a right-tail-carried
book, and the worst-trade leg passes by only ~$12.
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_return_moments/run_winner_return_moments.py
python3 -m unittest discover -s strategies/winner_return_moments -t .
```

Paper only, no network in tests or runner (local CSVs).

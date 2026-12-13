# winner_tail_risk (batch 64)

Tail anatomy of the pooled registry winners (`day_of_week_effect`
+ `hammer` x BTC/ETH/HYPE), window t in [1773525600000,
1797170400000), maker-haircut 9bp RT primary, taker 11bp
sensitivity: worst-10 share of gross losses, CVaR95/CVaR99 per
trade, max single-day loss, skew/excess kurtosis, downside
deviation/Sortino on daily returns, gain-to-pain. Diagnostic on
one trade set — never double-counted.

Verdict: **FAIL** the pre-registered gate. Worst-10 share is only
7.8% of gross losses (losses are diffuse, stop-capped), but
CVaR95 is -$131.82/trade = 4.3x expectancy ($30.92), breaching
the -3x floor (-$92.77). See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_tail_risk/run_winner_tail_risk.py
HOME=/tmp/empty python3 -m unittest discover -s strategies/winner_tail_risk -t .
```

Paper only, no network in tests or runner (local candle CSVs).

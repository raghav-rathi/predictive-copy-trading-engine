# winner_pnl_concentration (batch 68)

Lorenz-style concentration of the pooled dow+hammer closed
trades: cumulative share of net best-first, trades-to-half/full
net, Gini/HHI over wins, net ex-top-trades. Diagnostic only —
ex-post sort, never a filter.

Verdict: **FAIL** both legs — top-10 trades are 63.0% of the
$10,173.38 pooled haircut net (gate <=50%) and only 8 trades
reach half the net (gate >=20); 19 trades reach 100%. Mitigant:
deleting the top 10 still leaves +$3,768.67, and wins are broad
(Gini 0.458, effective wins 82.4 of 153). Fragile head, real
body. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_pnl_concentration/run_winner_pnl_concentration.py
python3 -m unittest discover -s strategies/winner_pnl_concentration -t .
```

Paper only, no network in tests or runner (local CSVs).

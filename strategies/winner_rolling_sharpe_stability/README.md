# winner_rolling_sharpe_stability (batch 76)

PASS — 198/198 rolling 90d windows have Sharpe > 0 (gate
>=80%); min 0.62, median 2.03. 60d: 224/228 positive (98.2%),
min -0.91, median 2.06. Daily pooled PnL (287 zero-filled UTC
days, $30k book, sqrt(365)); full-sample daily Sharpe 2.19.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_rolling_sharpe_stability/run_winner_rolling_sharpe_stability.py
python3 -m unittest discover -s strategies/winner_rolling_sharpe_stability -t .
```

Paper only, no network in tests or runner (local CSVs).

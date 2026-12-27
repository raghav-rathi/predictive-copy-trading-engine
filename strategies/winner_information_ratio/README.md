# winner_information_ratio (batch 78)

PASS — IR = 2.04 vs gate >= 0.5: daily pooled PnL beat a $10k
BTC buy-and-hold benchmark (benchmark net -$2,707.19 over 289
days, excess +$11,948.41) with tracking error $387.66/day.
Correlation to benchmark is -0.08, beta -0.10 — the book is
essentially uncorrelated to BTC direction at daily frequency.
Caveat: benchmark notional is arbitrary and BTC fell over the
window, flattering excess; in-sample selection caveat stands.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_information_ratio/run_winner_information_ratio.py
python3 -m unittest discover -s strategies/winner_information_ratio -t .
```

Paper only, no network in tests or runner (local CSVs).

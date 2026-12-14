# winner_drawdown_anatomy (batch 65)

Realized drawdown-path anatomy of the pooled dow+hammer book:
trades by exit time, cumulative net on the $60k pooled base
(haircut 9bp primary; pooled 354 trades +$10,555.77 PF 1.60).

Verdict: **PASS** — trade-level max DD $2,057.28 (3.43% of
base), recovery factor 5.13, 27 episodes, longest underwater
51.4 days (recovered). Caveat: exit-time ordering understates
intra-trade MTM drawdown. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_drawdown_anatomy/run_winner_drawdown_anatomy.py
python3 -m unittest strategies.winner_drawdown_anatomy.test_winner_drawdown_anatomy
```

Paper only, no network in tests or runner (local candle CSVs).

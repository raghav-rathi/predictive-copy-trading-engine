# winner_streak_runs (batch 64)

Serial independence of the registry winners (`day_of_week_effect`
+ `hammer` × BTC/ETH/HYPE): reruns the pooled book (window
[1773525600000, 1797170400000), maker-haircut 9bp RT primary,
taker 11bp sensitivity), orders all 351 closed trades by exit
time, and tests win/loss clustering — Wald–Wolfowitz runs test,
lag-1 autocorrelation of net PnL, longest streaks vs a seeded
permutation null (2000 draws), PnL after a win vs after a loss.
One trade set ordered once — never double-counted.

Verdict: **FAIL** the pre-registered gate on both legs (runs
z = −5.28, |z| ≥ 1.96; lag-1 = +0.378 ≥ 0.15). Outcomes cluster:
125 runs vs 173.6 expected iid, longest loss streak 17 vs 9.3
permutation mean (P ≥ obs 0.008), after-win +$92.92/trade vs
after-loss −$16.83. Decomposition: entirely `day_of_week_effect`
(z = −5.36, lag-1 +0.436 — same weekday signal on 3 coins at
once, so exits arrive as correlated triplets); `hammer` is clean
(z = −0.06, lag-1 −0.031). Main bite: effective sample size ≪ 351
and drawdowns cluster. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_streak_runs/run_winner_streak_runs.py
HOME=/tmp/empty python3 -m unittest discover -s strategies/winner_streak_runs -t .
```

Paper only, no network in tests or runner (local candle CSVs).

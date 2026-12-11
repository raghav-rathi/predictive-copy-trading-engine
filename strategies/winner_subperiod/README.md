# winner_subperiod (batch 62)

Temporal-stability diagnostic, not a strategy. Splits the registry
winners' (`day_of_week_effect` + `hammer`) closed trades into
split-half, thirds, and UTC calendar months, plus trailing-60-day
rolling net — per underlying and combined, maker-haircut 9bp RT.
Trades are assigned by exit time (PnL realisation); halves/thirds are
equal time slices of the window.

Gate pre-registered in `CALIBRATION.md`: PASS only if BOTH halves are
net-positive for EACH underlying. **Verdict: PASS** (dow
+$3,977/+$3,275; hammer +$2,177/+$1,424) — but the thirds and monthly
tables show the profit is concentrated, and hammer's last third is
negative. Results in `BACKTEST.md` / `results.json`.

Diagnostic on the same dow+hammer trade set as `winner_placebo` /
`selection_correction` — NOT double-counted as new alpha. Window:
t in [1773525600000, 1796997600000) (2026-03-14 22:00 UTC →
2026-12-11 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin
per underlying, haircut 9bp RT primary (taker 11bp headline
sensitivity), funding off, paper only.

Run: `python3 strategies/winner_subperiod/run_winner_subperiod.py`
Tests: `python3 -m unittest discover -s strategies/winner_subperiod -t .`

# winner_block_bootstrap (batch 72)

PASS — pooled block-10 95% CI [$7.02, $50.92] (gate: lower
bound > 0), vs iid bootstrap [$9.86, $46.06]. Batch 71 showed
per-trade PnL is serially correlated (lag1 +0.381), so iid
resampling understates expectancy uncertainty; moving-block
bootstrap (L=5/10/20, 4000 resamples, seed 72) widens the
pooled CI by 11-30% but it stays above zero at every block
length. Dow alone is marginal (L=20 crosses zero); hammer's
block CIs are narrower than iid (negative autocorrelation).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_block_bootstrap/run_winner_block_bootstrap.py
python3 -m unittest discover -s strategies/winner_block_bootstrap -t .
```

Paper only, no network in tests or runner (local CSVs).

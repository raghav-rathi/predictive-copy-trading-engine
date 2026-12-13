# winner_mfe_mae (batch 64)

Excursion anatomy of the pooled registry winners
(`day_of_week_effect` + `hammer` × BTC/ETH/HYPE): per closed
trade, walk 1h bars entry→exit inclusive and measure MFE/MAE
(bp and $), capture ratio (realised gross / MFE $), give-back
(MFE − realised gross), ever +50bp/−50bp rates, and winner-vs-
loser MAE. Diagnostic of one trade set — counted print is the
winner book once, never double-counted. 1h-bar MFE/MAE is a
lower bound on intrabar excursion.

Headline (haircut 9bp RT, window to 2026-12-13 14:00 UTC excl.):
351 trades, net **+$10,853.60**, gross +$13,418.93, fees
$2,565.33, PF 1.63, win 43.6%, Sharpe 2.82, maxDD −3.4%.
Median MFE 178.6bp, median MAE −99.2bp, median capture **−0.171**,
median winner MAE −46.4bp → pre-registered gate **FAIL**
(capture condition; winner-MAE condition passes). Winners alone
capture a median 0.523 of MFE — the all-trades median is dragged
negative by the 56.4% loser share. See CALIBRATION.md /
BACKTEST.md.

```bash
python3 strategies/winner_mfe_mae/run_winner_mfe_mae.py
python3 -m unittest strategies.winner_mfe_mae.test_winner_mfe_mae
```

Paper only, no network in tests or runner.

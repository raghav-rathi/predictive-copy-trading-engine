# winner_calmar_ratio (batch 78)

PASS — Calmar 6.70 (ann. return 39.09% on $30k capital,
maxDD $2,057.28 = 5.84%, Sterling-style 2.47), but underwater
227/289 days (78.5%). In-sample selected book: the high
Calmar is construction, the underwater share is texture.
Forward paper remains the arbiter.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_calmar_ratio/run_winner_calmar_ratio.py
python3 -m unittest discover -s strategies/winner_calmar_ratio -t .
```

Paper only, no network in tests or runner (local CSVs).

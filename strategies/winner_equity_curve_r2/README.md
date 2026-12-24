# winner_equity_curve_r2 (batch 75)

PASS — pooled haircut equity-curve R^2 0.922 (gate >= 0.85),
K-ratio 3.43 (gate >= 1.0), slope $22.58/trade. But dow alone
is R^2 0.720 / K 1.60 — the pooled straightness is hammer
(R^2 0.896, slope $37.24/trade) carrying a bendier dow curve.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_equity_curve_r2/run_winner_equity_curve_r2.py
python3 -m unittest discover -s strategies/winner_equity_curve_r2 -t .
```

Paper only, no network in tests or runner (local CSVs).

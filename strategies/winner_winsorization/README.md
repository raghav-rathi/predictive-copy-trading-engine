# winner_winsorization (batch 73)

PASS — 5%/95% winsorized expectancy +$18.14/trade (gate > 0)
and winsorized PF 1.36 (gate >= 1.10), vs raw $27.02 / PF 1.53.
Clipping the top and bottom 5% of per-trade net PnL (bounds
[-$127.15, +$361.68], 18+18 trades clipped) keeps ~67% of
expectancy; 1%/99% winsorized expectancy is $24.43, PF 1.48.
The pooled dow+hammer mean is tail-assisted but not purely
tail-carried — though trimming (dropping tails) cuts
expectancy to $7.16, PF 1.15.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_winsorization/run_winner_winsorization.py
python3 -m unittest discover -s strategies/winner_winsorization -t .
```

Paper only, no network in tests or runner (local CSVs).

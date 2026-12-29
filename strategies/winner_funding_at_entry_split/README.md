# winner_funding_at_entry_split (batch 80)

PASS — both funding-sign buckets have positive expectancy
(haircut): positive funding 309 trades, exp $18.33, PF 1.33;
negative funding only 59 trades but exp $54.21, PF 2.42, win
57.6%. The book works in both regimes but earns ~3x expectancy
per trade when funding is negative. Hypothetical funding accrual
over holds is -$98.28 (-0.332bp of entry notional per trade),
matching batch 66's -0.34bp/trade drag — funding is a rounding
error, not the edge or the leak. In-sample selected book;
diagnostic, not new alpha.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_funding_at_entry_split/run_winner_funding_at_entry_split.py
python3 -m unittest discover -s strategies/winner_funding_at_entry_split -t .
```

Paper only, no network in tests or runner (local CSVs).

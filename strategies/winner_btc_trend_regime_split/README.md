# winner_btc_trend_regime_split (batch 80)

PASS — both gated BTC regimes have positive expectancy
(haircut): up (trailing-30d BTC >+5% at entry) $5.52 on 122
trades, down (<-5%) $23.63 on 110. But up-regime expectancy is
barely positive (PF 1.10), and the ungated unknown bucket
(first 30 days, no lookback) holds 42% of net. Diagnostic
counterpart to batch 63's failed trend_regime_gate. In-sample
selected book; diagnostic, not new alpha.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_btc_trend_regime_split/run_winner_btc_trend_regime_split.py
python3 -m unittest discover -s strategies/winner_btc_trend_regime_split -t .
```

Paper only, no network in tests or runner (local CSVs).

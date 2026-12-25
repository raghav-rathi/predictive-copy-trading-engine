# carry_funding_volatility_regime (batch 76)

FAIL — Q5−Q1 forward-7d basket APR spread −1.65pp (gate
>= +2.0pp), 272 causal daily samples. Forward APR falls
monotonically-ish with trailing funding volatility: calmest
quintile (Q1) forwards 8.43% APR, most volatile (Q5) 6.78%
(median 8.12% — mean dragged by a few collapses).
Corr(trailing std, forward APR) −0.20. High funding vol is
not compensated; if anything calm, steady funding is the
better carry regime. No volatility-based sizing.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_volatility_regime/run_carry_funding_volatility_regime.py
python3 -m unittest discover -s strategies/carry_funding_volatility_regime -t .
```

Paper only, no network in tests or runner (local CSVs).

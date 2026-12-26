# carry_funding_regime_duration (batch 77)

FAIL — above-gate funding regimes do not persist. At the
carry v2 gate of 2.5e-5/hr (2x Hyperliquid's 1.25e-05
default rate), the basket had 57 runs in 6,880 hours:
median 1.0h, max 5h, above gate 1.5% of hours,
P(run >= 24h) = P(run >= 168h) = 0%. Per coin max runs:
BTC 7h, ETH 4h, HYPE 13h. The gate catches 1-hour premium
spikes, not regimes; a 7-day minimum hold after such an
entry holds through default/negative funding. Keep carry
always-on or gate on a smoothed rate — not this.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_funding_regime_duration/run_carry_funding_regime_duration.py
python3 -m unittest discover -s strategies/carry_funding_regime_duration -t .
```

Paper only, no network in tests or runner (local CSVs).

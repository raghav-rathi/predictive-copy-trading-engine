# carry_always_on_vs_gated (batch 78)

PASS — always-on carry clears the ledger's 4.5% gate and
beats the smoothed-gated book on total capital. Always-on
(9bp RT): net $1,240.47, APR 5.25% on total capital, 100%
deployed, 1 round trip. Gated (trailing-72h entry >=
1.25e-5, 168h min hold, exit on trailing mean < 0): net
$1,017.00, APR 4.30% total / 6.25% on deployed
capital-time, 68.9% deployed, 2 round trips. Gating raises
yield per deployed hour but leaves capital idle 31% of the
window; idle capital is the bigger term. Taker 11bp barely
moves either book (5.22% / 4.25%).

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_always_on_vs_gated/run_carry_always_on_vs_gated.py
python3 -m unittest discover -s strategies/carry_always_on_vs_gated -t .
```

Paper only, no network in tests or runner (local CSVs).

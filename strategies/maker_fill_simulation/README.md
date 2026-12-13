# maker_fill_simulation (batch 64)

ALO fill realism for the registry winners (`day_of_week_effect` +
`hammer` × BTC/ETH/HYPE): reruns the pooled book (window
[1773525600000, 1797170400000), maker-haircut 9bp RT primary,
taker 11bp sensitivity), then replays every baseline entry as a
post-only limit at the signal-bar close, filling only on strict
trade-through within K=4 bars. Filled/missed partition the same
351 trades — never double-counted.

Verdict: **PASS** the pre-registered gate (fill rate 98.9% ≥ 60%
AND filled expectancy $29.67 = 95.9% of baseline $30.92 ≥ 70%).
Filled book net +$10,294.63 vs baseline +$10,853.60. Qualifier:
the limit sits essentially at-the-market, so 1h strict-through
fills are near-tautological and queue/partials are unmodelled;
the 4 missed trades were all winners (expectancy $142.12) — the
adverse-selection signature, small only because misses are rare
at this limit placement. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/maker_fill_simulation/run_maker_fill_simulation.py
HOME=/tmp/empty python3 -m unittest discover -s strategies/maker_fill_simulation -t .
```

Paper only, no network in tests or runner (local candle CSVs).

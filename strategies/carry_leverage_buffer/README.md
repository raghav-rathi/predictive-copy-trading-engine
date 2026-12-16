# carry_leverage_buffer (batch 67)

Liquidation-buffer analysis for delta-neutral carry
(long spot / short perp): worst observed 7-day adverse
move per coin vs liquidation distance at 1x/2x/3x
(1/leverage - 0.5% maintenance), margin needed to keep
the worst week under 50% of margin, and funding APR
(net at 2% spot drag) as return on margin / total
capital at 2x. Window 6,640h.

Verdict: **FAIL** — at 2x the 49.5% liquidation distance
is only 1.90x / 1.44x / 0.99x the worst 7-day rally
(BTC +26.06%, ETH +34.33%, HYPE +50.17%); gate needed
>2x on all three. HYPE would have liquidated at 2x.
Required margin for <50% consumption: 52.1% / 68.7% /
100.3% of notional. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/carry_leverage_buffer/run_carry_leverage_buffer.py
python3 -m unittest strategies.carry_leverage_buffer.test_carry_leverage_buffer
```

Paper only, no network in tests or runner (local candle/funding CSVs).

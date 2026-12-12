# winner_coin_split (batch 63)

Per-coin decomposition of the registry winners' pooled book
(`day_of_week_effect` + `hammer` × BTC/ETH/HYPE): is the edge
broad-based across coins or single-coin concentration? Reruns the
pooled book exactly as `volatility_regime_gate` (window
[1773525600000, 1797084000000), maker-haircut 9bp RT primary,
taker 11bp sensitivity), then partitions the **same** closed
trades per coin, per (slug, coin), and leave-one-coin-out.
Diagnostic partition — never double-counted.

Verdict: **PASS** the pre-registered gate (≥2/3 coins positive
AND every LOCO book positive) — in fact 3/3 coins positive. But
ETH carries 59% of pooled net: broad in sign, concentrated in
magnitude. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_coin_split/run_winner_coin_split.py
python3 -m unittest strategies.winner_coin_split.test_winner_coin_split
```

Paper only, no network in tests or runner (local candle CSVs).

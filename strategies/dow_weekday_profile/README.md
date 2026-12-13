# dow_weekday_profile (batch 64)

Is `day_of_week_effect` just Thursday? Partitions dow's closed
trades by entry weekday (UTC) — ex-Thursday book, Thursday-only
book, Thursday share of net — with `hammer` per-weekday as the
control. Reruns the pooled winners' book exactly as
`winner_coin_split` (window [1773525600000, 1797170400000),
maker-haircut 9bp RT primary, taker 11bp sensitivity), then
partitions the **same** closed trades. Diagnostic partition —
never double-counted.

Verdict: **FAIL** the pre-registered broad-calendar gate —
ex-Thursday is positive (+$1,106.98, the Monday leg) but only
2/7 weekdays are positive, and dow by construction only
enters Mon/Thu so ≥3 positive weekdays is structurally
unreachable. Substantively: Thursday is 84.7% of dow net
(+$6,145.38, PF 2.27 vs Monday PF 1.19). Hammer control: 5/7
weekdays positive, Saturday 60% of its net. See
CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/dow_weekday_profile/run_dow_weekday_profile.py
python3 -m unittest strategies.dow_weekday_profile.test_dow_weekday_profile
```

Paper only, no network in tests or runner (local candle CSVs).

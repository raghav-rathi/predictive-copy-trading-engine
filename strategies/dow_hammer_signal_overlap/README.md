# dow_hammer_signal_overlap (batch 67)

Do day_of_week_effect and hammer fire entry signals on the same
coin on the same bar, and do trades whose entry coincides with
the other strategy's signal do better or worse?

Verdict: **FAIL** — signal overlap is negligible (1 overlap bar,
0.27% of 372 entry-signal bars, Jaccard 0.0027; gate < 10%
passes easily), but the 4 literal entry_t-overlapped trades
(all opposite-side) net -$269.23, expectancy -$67.31 < $0, so
the expectancy leg fails. Signal-bar-aligned overlap (entry_t-1h)
is 2 same-side trades, +$149.79 — the two definitions disagree
on a handful of trades; neither supports a coincidence effect.
Pooled book: 354 trades, net $10,555.77, PF 1.60 (haircut).
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/dow_hammer_signal_overlap/run_dow_hammer_signal_overlap.py
python3 -m unittest discover -s strategies/dow_hammer_signal_overlap -t .
```

Paper only, no network in tests or runner (local CSVs).

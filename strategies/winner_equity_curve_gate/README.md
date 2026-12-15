# winner_equity_curve_gate (batch 66)

Causal equity-curve filter on the pooled dow+hammer book:
skip entries while trailing-20 shadow realized net < 0
(haircut 9bp primary; ungated 354 trades +$10,555.77,
exp $29.82, PF 1.60).

Verdict: **FAIL** — gated expectancy $28.78 does not beat
ungated $29.82 (retention 70.3% passes >= 50%). The skipped
96 trades were themselves profitable (+$3,130.69, exp
$32.61); the filter halves max DD ($2,057 -> $1,085) only by
trading less, not better. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_equity_curve_gate/run_winner_equity_curve_gate.py
python3 -m unittest strategies.winner_equity_curve_gate.test_winner_equity_curve_gate
```

Paper only, no network in tests or runner (local candle CSVs).

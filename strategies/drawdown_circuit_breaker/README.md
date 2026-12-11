# drawdown_circuit_breaker (batch 62 diagnostic)

Entry-level drawdown circuit breaker overlay on the registry
winners' (`day_of_week_effect` + `hammer` × BTC/ETH/HYPE) pooled
trade stream: halt new entries when realized portfolio drawdown
breaches a threshold, for a cooldown. **Diagnostic overlay only —
not double-counted as a strategy**, no signals of its own. Paper
only. Batch 61's `portfolio_overlay` failed its gate; see
CALIBRATION.md for how this unit relates.

- `breaker.py` — breaker simulation, baseline, gate.
- `risk.py` — maker-haircut 9bp RT configs (cascade_filter_v2).
- `run_drawdown_circuit_breaker.py` — runner (repo-relative data
  paths); writes `results.json`.
- `CALIBRATION.md` — pre-registered gate + grid + verdict.
- `BACKTEST.md` — headline numbers and cost model.

Run from repo root:
`python3 strategies/drawdown_circuit_breaker/run_drawdown_circuit_breaker.py`
Tests: `python3 -m unittest discover -s strategies/drawdown_circuit_breaker -t .`

# risk_sizing_kelly (batch 62 diagnostic)

Kelly position-sizing diagnostic on the registry winners'
(`day_of_week_effect` + `hammer` × BTC/ETH/HYPE) closed-trade return
series. **Diagnostic only — not double-counted as a strategy**, no
signals of its own, changes no sizing by itself. Paper only.

- `kelly.py` — mean/var + empirical Kelly, seeded bootstrap
  growth/ruin, vol-target sizing, gate.
- `risk.py` — maker-haircut 9bp RT configs (cascade_filter_v2).
- `run_risk_sizing_kelly.py` — runner (repo-relative data paths);
  writes `results.json`.
- `CALIBRATION.md` — pre-registered gate + design + verdict.
- `BACKTEST.md` — headline numbers and cost model.

Run from repo root:
`python3 strategies/risk_sizing_kelly/run_risk_sizing_kelly.py`
Tests: `python3 -m unittest discover -s strategies/risk_sizing_kelly -t .`

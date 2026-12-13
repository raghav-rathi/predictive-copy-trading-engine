# winner_correlation_gate (batch 64)

Diversified-regime entry gating of the registry winners
(day_of_week_effect + hammer): entry allowed only when shifted
mean pairwise rolling-168h BTC/ETH/HYPE correlation is below
its expanding median (one global mask; warmup vetoed).

**Verdict: FAIL on both conditions.** Gated expectancy $18.84 vs
ungated $30.92, net retention 27.4% (<50%), trade retention
45.0%, gated trades 158/351. Two-sided: winners earn more in
HIGH-correlation regimes ($38.09 vetoed vs $22.07 allowed
expectancy, both underlyings) — opposite the diversification
hypothesis. Rho is >0.5 on 99.7% of bars (mean 0.702, median
0.696), so the axis has little dynamic range. Gate direction not
flipped; a high-rho gate needs a new pre-registration + OOS data.

Run: `python3 strategies/winner_correlation_gate/run_winner_correlation_gate.py`
Tests: `python3 -m unittest discover -s strategies/winner_correlation_gate -t .`
Paper only. See CALIBRATION.md (pre-registered gate), BACKTEST.md.

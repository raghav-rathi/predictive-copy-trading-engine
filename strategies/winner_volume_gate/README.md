# winner_volume_gate (batch 64)

High-volume-regime entry gating of the registry winners
(day_of_week_effect + hammer): entry allowed only when
trailing-24h mean volume exceeds its expanding median, per coin,
read causally on the signal bar (first 168 bars allowed).
Contrast batch-62 vol gate (PASS) and batch-63 trend gate (FAIL).

**Verdict: FAIL (narrowly).** Gated expectancy $34.53 vs ungated
$30.92 (condition met), but net retention 48.0% (<50%), trade
retention 43.0%, gated trades 151/351. The expectancy lift is
dow-only ($40.49 allowed vs $24.58 vetoed diagnostic); hammer
is volume-flat ($29.78 vs $30.19). Do not deploy a combined
volume gate; a dow-only volume filter is a new pre-registration
needing OOS data.

Run: `python3 strategies/winner_volume_gate/run_winner_volume_gate.py`
Tests: `python3 -m unittest discover -s strategies/winner_volume_gate -t .`
Paper only. See CALIBRATION.md (pre-registered gate), BACKTEST.md.

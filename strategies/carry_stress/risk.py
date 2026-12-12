"""Carry stress parameters (batch 63), fixed a priori in
CALIBRATION.md. Base book/costs inherited from carry_deployment."""

from strategies.carry_deployment import risk as _cr

COINS = _cr.COINS
WINDOW_START_MS = _cr.WINDOW_START_MS
WINDOW_END_MS = _cr.WINDOW_END_MS  # funding through 2026-12-11 13:00Z
NOTIONAL_USD = _cr.NOTIONAL_USD
ROUND_TRIP_BP = _cr.ROUND_TRIP_BP
FUNDING_HAIRCUTS = (0.5, 0.0)
SPOT_DRAG_APR_PCT = (2.0, 5.0)
GATE_FUNDING_SCALE = 0.5
GATE_SPOT_DRAG_APR_PCT = 5.0
BATCH62_BASKET_APR_PCT = 5.18
REPLICATION_TOL_PP = 0.25

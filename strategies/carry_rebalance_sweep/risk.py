"""Carry rebalance-sweep parameters (batch 64), fixed a priori in
CALIBRATION.md. Base book/costs inherited from carry_deployment:
equal-weight BTC/ETH/HYPE basket, $10k notional, 11bp maker RT
once, spot-drag scenarios 0/2/5% APR, gate at 2%."""

from strategies.carry_deployment import risk as _cr

COINS = _cr.COINS
WINDOW_START_MS = 1773525600000   # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797170400000     # 2026-12-13T14:00:00Z (exclusive)
BASELINE_END_MS = _cr.WINDOW_END_MS  # batch-62 window, for replication
HOUR_MS = _cr.HOUR_MS
HOURS_PER_YEAR = _cr.HOURS_PER_YEAR
NOTIONAL_USD = _cr.NOTIONAL_USD
ROUND_TRIP_BP = _cr.ROUND_TRIP_BP        # 11bp, maker both legs
SPOT_DRAG_APR_PCT = _cr.SPOT_DRAG_APR_PCT
GATE_SPOT_DRAG_APR_PCT = 2.0
BATCH62_BASKET_APR_PCT = 5.18            # replication target (drag 2%)

LOOKBACK_H = 168                         # trailing-7d funding pick
FREQUENCIES = {"never": None, "monthly": 720, "weekly": 168, "daily": 24}
GATE_MIN_UPLIFT_PP = 0.5                 # strict > vs never-rotate

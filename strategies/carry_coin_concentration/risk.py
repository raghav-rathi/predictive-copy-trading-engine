"""Carry coin-concentration parameters (batch 66).

Always-on funding carry exactly as carry_deployment (batch 62):
short perp + long spot, maker both-legs 11bp round trip paid
once, spot-leg drag scenarios 0% / 2% / 5% APR, gate at 2%.
Window bound to the batch-66 candle window even though the
funding cache starts earlier. Gate fixed a priori in
CALIBRATION.md. Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797343200000            # 2026-12-15T14:00:00Z (exclusive)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
NOTIONAL_USD = 10_000.0                  # per coin; basket $10k total
ROUND_TRIP_BP = 11.0                     # maker both legs, once
SPOT_DRAG_APR_PCT = (0.0, 2.0, 5.0)
GATE_SPOT_DRAG_APR_PCT = 2.0
GATE_MAX_INCOME_SHARE = 0.60             # no coin > 60% of income
# Gate also requires every leave-one-coin-out basket > 0% net APR
# after the 2% drag (strict).

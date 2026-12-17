"""Carry breakeven-drag parameters (batch 68).

Always-on funding carry exactly as carry_deployment (batch 62):
short perp + long spot, maker both-legs 11bp round trip paid
once. This unit solves for the spot-leg drag (APR) at which net
carry APR hits 0% and the ledger's 4.5% deployment gate, per
coin and for the equal-weight basket. Window bound to the
batch-68 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797516000000            # 2026-12-17T14:00:00Z (exclusive)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
NOTIONAL_USD = 10_000.0                  # per coin; basket $10k total
ROUND_TRIP_BP = 11.0                     # maker both legs, once
DRAG_SWEEP_APR_PCT = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0)
# Ledger carry-v2 deployment gate: net APR > 4.5% after costs.
GATE_TARGET_APR_PCT = 4.5
# Gate (CALIBRATION.md): basket breakeven drag for the 4.5%
# target >= 2% APR (i.e. clears the deployment gate even after
# the standard 2% spot drag) AND every coin's zero-breakeven
# drag > 0 (no coin is carry-negative before drag).
GATE_MIN_BASKET_DRAG_AT_TARGET_PCT = 2.0

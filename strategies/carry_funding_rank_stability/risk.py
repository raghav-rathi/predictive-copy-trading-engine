"""carry_funding_rank_stability parameters (batch 75).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-75 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798120800000            # 2026-12-24T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

ROLL_DAYS = 7  # trailing window for the rotation signal

# Gate (CALIBRATION.md): PASS iff top-coin persistence (trailing-7d
# APR leader still leader next day) >= 0.55 AND mean Kendall tau
# between trailing-7d and next-7d coin APR vectors >= 0.20.
GATE_MIN_TOP_PERSISTENCE = 0.55
GATE_MIN_MEAN_TAU = 0.20

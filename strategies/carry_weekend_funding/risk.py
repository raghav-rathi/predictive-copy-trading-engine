"""carry_weekend_funding parameters (batch 69).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-69 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797602400000            # 2026-12-18T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
NOTIONAL_USD = 10_000.0

# Gate (CALIBRATION.md): basket weekend funding APR > 0 AND
# weekend/weekday APR ratio >= 0.5.
GATE_MIN_WEEKEND_OVER_WEEKDAY = 0.5


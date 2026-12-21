"""carry_funding_hour_of_day parameters (batch 72).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-72 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797861600000            # 2026-12-21T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

# Gate (CALIBRATION.md): basket best-4 UTC hours contribute
# <= 30% of total net funding income (uniform = 16.7%).
BEST_WORST_HOURS = 4
GATE_MAX_BEST4_SHARE = 0.30

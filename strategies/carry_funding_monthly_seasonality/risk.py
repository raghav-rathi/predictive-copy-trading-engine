"""carry_funding_monthly_seasonality parameters (batch 73).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-73 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797948000000            # 2026-12-22T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

# Gate (CALIBRATION.md): basket full-month (Apr-Nov) funding APR
# spread (max - min) <= 6.0pp; partial Mar/Dec excluded.
FULL_MONTHS = (4, 5, 6, 7, 8, 9, 10, 11)
GATE_MAX_FULL_MONTH_APR_SPREAD_PP = 6.0

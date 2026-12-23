"""carry_funding_acf_decay parameters (batch 74).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-74 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798034400000            # 2026-12-23T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

LAGS_H = (1, 6, 12, 24, 48, 72, 168)

# Gate (CALIBRATION.md): basket lag-24h ACF >= 0.30 AND basket
# half-life (first ACF <= 0.5 crossing, interpolated) >= 12h.
GATE_MIN_BASKET_LAG24_ACF = 0.30
GATE_MIN_BASKET_HALF_LIFE_H = 12.0

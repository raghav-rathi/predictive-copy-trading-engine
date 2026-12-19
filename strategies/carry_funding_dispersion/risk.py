"""carry_funding_dispersion parameters (batch 70).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-70 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797688800000            # 2026-12-19T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
NOTIONAL_USD = 10_000.0

# Gate (CALIBRATION.md): rotation-gain UPPER BOUND >= 2.0pp APR
# AND spread lag-24h autocorrelation >= 0.2.
GATE_MIN_ROTATION_GAIN_PP = 2.0
GATE_MIN_SPREAD_LAG24_AUTOCORR = 0.2

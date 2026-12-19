"""carry_negative_funding_episodes parameters (batch 70).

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

# Gate (CALIBRATION.md): basket share of negative-funding hours
# <= 20% AND worst basket 7-day rolling funding APR >= -2%.
GATE_MAX_NEGATIVE_SHARE = 0.20
GATE_MIN_WORST_7D_APR_PCT = -2.0
ROLLING_WINDOW_HOURS = 7 * 24

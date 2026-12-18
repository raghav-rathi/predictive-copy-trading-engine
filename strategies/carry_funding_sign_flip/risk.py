"""carry_funding_sign_flip parameters (batch 69).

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

# Gate (CALIBRATION.md): basket share of positive-funding hours
# >= 60% AND pooled median positive run >= 12h.
GATE_MIN_POSITIVE_SHARE = 0.60
GATE_MIN_MEDIAN_POSITIVE_RUN_H = 12.0


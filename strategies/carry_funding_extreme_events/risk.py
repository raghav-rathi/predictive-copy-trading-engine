"""carry_funding_extreme_events parameters (batch 76).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-76 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798207200000            # 2026-12-25T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

EXTREME_RATE = 0.0001        # 0.01%/h basket-mean, strict > / <
CLUSTER_HOURS = 24           # same-sign neighbour within +/-24h
FORWARD_HOURS = (24, 72)     # post-extreme APR horizons

# Gate (CALIBRATION.md): PASS iff mean basket APR over the 72h
# after a positive extreme retains >= 50% of the mean
# extreme-hour APR (persistence tradeable).
GATE_MIN_RETENTION_72H = 0.50

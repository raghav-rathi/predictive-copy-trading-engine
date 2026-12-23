"""carry_funding_level_correlation parameters (batch 74).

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

# Gate (CALIBRATION.md): mean pairwise hourly Pearson correlation
# of funding-rate levels >= 0.30 (single-factor carry).
GATE_MIN_MEAN_PAIRWISE_PEARSON = 0.30

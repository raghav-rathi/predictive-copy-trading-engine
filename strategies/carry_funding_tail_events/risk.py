"""carry_funding_tail_events parameters (batch 71).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-71 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797775200000            # 2026-12-20T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
NOTIONAL_USD = 10_000.0

# Gate (CALIBRATION.md): basket top-5% hours contribute
# <= 50% of total net funding income.
TAIL_PCTS = (0.01, 0.05, 0.10)
GATE_MAX_BASKET_TOP5_SHARE = 0.50

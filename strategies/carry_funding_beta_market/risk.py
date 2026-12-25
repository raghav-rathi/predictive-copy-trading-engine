"""carry_funding_beta_market parameters (batch 76).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-76 window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798207200000            # 2026-12-25T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
DAY_MS = 86_400_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

MIN_DAY_HOURS = 20  # near-full UTC day (cache edges dropped)

# Gate (CALIBRATION.md): PASS iff |basket daily Pearson corr|
# between basket funding income and BTC daily log return <= 0.30.
GATE_MAX_ABS_BASKET_CORR = 0.30

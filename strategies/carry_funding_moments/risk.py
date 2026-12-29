"""carry_funding_moments parameters (batch 80).

Hourly funding distribution anatomy, basket + per coin.
Thresholds fixed a priori in CALIBRATION.md; do not
retune after seeing results. Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798552800000            # 2026-12-29T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0

NOTIONAL_PER_COIN_USD = 10_000.0
N_COINS = len(COINS)
TOTAL_NOTIONAL_USD = NOTIONAL_PER_COIN_USD * N_COINS   # $30k basket

QUANTILES = (1, 5, 25, 50, 75, 95, 99)
TOP_FRACTIONS = {"top_decile": 0.10, "top_1pct": 0.01}

# Gate (CALIBRATION.md): PASS iff basket top-decile income
# share < 50% (income not spike-dependent).
GATE_MAX_TOP_DECILE_SHARE = 0.50

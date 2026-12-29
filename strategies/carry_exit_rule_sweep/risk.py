"""carry_exit_rule_sweep parameters (batch 80).

Always-on basket carry vs trailing-24h-funding exit rules
(k = 1, 3, 7 consecutive negative days), $30k basket.
Gate fixed a priori in CALIBRATION.md; do not retune after
seeing results. Paper only.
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
SPOT_DRAG_APR = 0.02                     # 2%/yr, only while in market
ROUND_TRIP_BP = 9.0                      # maker-haircut, primary
TAKER_ROUND_TRIP_BP = 11.0               # sensitivity

DAY_HOURS = 24
EXIT_KS = (1, 3, 7)                      # consecutive negative days

# Gate (CALIBRATION.md): PASS iff any exit rule beats always-on
# net APR by > 0.25pp after exit/re-entry costs.
GATE_MIN_EDGE_APR = 0.0025

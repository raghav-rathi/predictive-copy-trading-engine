"""carry_basket_weighting_sweep parameters (batch 80).

Always-on funding-carry basket under three weightings
(equal / trailing-funding-proportional / inverse-volatility),
monthly rebalance, $30k basket. Gate fixed a priori in
CALIBRATION.md; do not retune after seeing results.
Paper only.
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
SPOT_DRAG_APR = 0.02                     # 2%/yr on deployed notional
ROUND_TRIP_BP = 9.0                      # maker-haircut, primary
TAKER_ROUND_TRIP_BP = 11.0               # sensitivity

LOOKBACK_HOURS = 720                     # trailing 30d
REBALANCE_HOURS = 720                    # monthly (30d)
SCHEMES = ("equal", "funding_proportional", "inverse_volatility")

# Gate (CALIBRATION.md): PASS iff the best non-equal weighting
# beats equal-weight net APR (after turnover costs) by > 0.5pp.
GATE_MIN_EDGE_APR = 0.005

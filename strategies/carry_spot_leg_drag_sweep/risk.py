"""carry_spot_leg_drag_sweep parameters (batch 79).

Always-on basket carry, full window, spot-drag sweep,
$10k notional per coin. Thresholds fixed a priori in
CALIBRATION.md; do not retune after seeing results.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798466400000            # 2026-12-28T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0

NOTIONAL_PER_COIN_USD = 10_000.0
N_COINS = len(COINS)
TOTAL_NOTIONAL_USD = NOTIONAL_PER_COIN_USD * N_COINS   # $30k basket
SPOT_DRAG_APR = 0.02                     # assumed 2%/yr baseline
ROUND_TRIP_BP = 9.0                      # maker-haircut, primary
TAKER_ROUND_TRIP_BP = 11.0               # sensitivity

DRAG_SWEEP_APR = (0.0, 0.005, 0.01, 0.015, 0.02, 0.025,
                  0.03, 0.04, 0.05)

# Gate (CALIBRATION.md): PASS iff basket net APR at 3%/yr
# spot drag (1pp above the assumed 2%) still >= 4.5%.
GATE_DRAG_APR = 0.03
GATE_MIN_APR = 0.045

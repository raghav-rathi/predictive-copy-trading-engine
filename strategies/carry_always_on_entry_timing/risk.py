"""carry_always_on_entry_timing parameters (batch 79).

Always-on basket carry entered at every daily start offset,
held fixed 60d / 90d horizons, $10k notional per coin.
Thresholds fixed a priori in CALIBRATION.md; do not retune
after seeing results. Paper only.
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
SPOT_DRAG_APR = 0.02                     # 2%/yr on deployed notional
ROUND_TRIP_BP = 9.0                      # maker-haircut, primary
TAKER_ROUND_TRIP_BP = 11.0               # sensitivity

STEP_HOURS = 24                          # daily start offsets
HORIZONS_DAYS = (60, 90)

# Gate (CALIBRATION.md): PASS iff median 60d net APR >= 4.5%
# (ledger carry gate) AND p10 60d net APR > 0%.
GATE_MIN_MEDIAN_60D_APR = 0.045
GATE_MIN_P10_60D_APR = 0.0              # strictly greater than

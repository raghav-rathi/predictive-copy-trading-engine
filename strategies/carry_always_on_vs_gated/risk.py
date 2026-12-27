"""carry_always_on_vs_gated parameters (batch 78).

Always-on basket carry vs trailing-72h-gated carry, $10k
notional per coin. Thresholds fixed a priori in
CALIBRATION.md; do not retune after seeing results.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798380000000            # 2026-12-27T14:00:00Z (excl.)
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

TRAILING_HOURS = 72
ENTRY_GATE_RATE = 1.25e-5                # trailing-72h mean >= this
EXIT_GATE_RATE = 0.0                     # exit when trailing mean < 0
MIN_HOLD_HOURS = 168

# Gate (CALIBRATION.md): PASS iff always-on net APR on total
# capital >= 4.5% (ledger carry gate).
GATE_MIN_ALWAYS_ON_APR = 0.045

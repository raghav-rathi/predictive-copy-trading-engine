"""carry_entry_cost_amortization parameters (batch 80).

Always-on basket carry, breakeven hold vs entry day,
$10k notional per coin. Thresholds fixed a priori in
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
HOURS_PER_DAY = 24

NOTIONAL_PER_COIN_USD = 10_000.0
N_COINS = len(COINS)
TOTAL_NOTIONAL_USD = NOTIONAL_PER_COIN_USD * N_COINS   # $30k basket
SPOT_DRAG_APR = 0.02                     # assumed 2%/yr (batch 79)

# One-off round-trip entry+exit cost, bp of notional.
COST_MODELS_BP = {
    "taker_11bp": 11.0,
    "maker_naive_3bp": 3.0,
    "maker_haircut_9bp": 9.0,            # primary (gate) model
}
GATE_COST_MODEL = "maker_haircut_9bp"

# Gate (CALIBRATION.md): PASS iff basket median breakeven
# hold under maker-haircut < 14 days AND p90 < 60 days.
GATE_MAX_MEDIAN_DAYS = 14.0
GATE_MAX_P90_DAYS = 60.0

SHARE_THRESHOLDS_DAYS = (30.0, 90.0)

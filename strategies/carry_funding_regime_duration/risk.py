"""carry_funding_regime_duration parameters (batch 77).

Persistence run-lengths of funding above the carry v2
entry gate. Window bound to the batch-77 window (END
extended one day from batch 76). Gate fixed a priori in
CALIBRATION.md. Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798293600000            # 2026-12-26T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
DAY_MS = 86_400_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

# Carry v2 entry threshold: 0.0025%/hr.
GATE_RATE = 2.5e-5
MIN_HOLD_HOURS = 168                     # 7-day minimum hold

# Gate (CALIBRATION.md): PASS iff basket median above-gate
# run length >= 24h.
GATE_MIN_BASKET_MEDIAN_RUN_HOURS = 24.0

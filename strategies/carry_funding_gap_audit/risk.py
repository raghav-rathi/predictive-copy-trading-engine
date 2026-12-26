"""carry_funding_gap_audit parameters (batch 77).

Data-integrity audit of the funding cache every carry
result depends on. Window bound to the batch-77 window
(END extended one day from batch 76). Gate fixed a priori
in CALIBRATION.md. Paper only.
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

# |rate| above this (0.1%/hr) counts as an extreme print.
EXTREME_RATE = 0.001

# Gate (CALIBRATION.md): PASS iff total missing + duplicate
# timestamps across coins = 0 AND no stale run > 12h.
GATE_MAX_MISSING_PLUS_DUPLICATES = 0
GATE_MAX_STALE_RUN_HOURS = 12

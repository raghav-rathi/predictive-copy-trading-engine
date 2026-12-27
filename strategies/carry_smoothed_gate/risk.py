"""carry_smoothed_gate parameters (batch 78).

Trailing-72h-mean funding gate at the Hyperliquid default
rate, the smoothed-gate design batch 77 pointed to after the
hourly-print gate failed. Gate fixed a priori in
CALIBRATION.md. Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798380000000            # 2026-12-27T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0

TRAILING_HOURS = 72                      # causal mean over hours < t
FORWARD_HOURS = 168                      # forward 7d realised funding
GATE_RATE = 1.25e-5                      # HL default rate, per hour

# Gate (CALIBRATION.md): PASS iff median ON run >= 72h AND
# ON-conditional forward-7d APR >= unconditional APR.
GATE_MIN_MEDIAN_ON_RUN_HOURS = 72.0

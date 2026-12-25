"""carry_funding_volatility_regime parameters (batch 76).

Always-on funding carry accounting as carry_deployment (batch 62):
short perp + long spot, $10k notional/coin. Window bound to the
batch-76 candle window. Gate fixed a priori in CALIBRATION.md.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798207200000            # 2026-12-25T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
NOTIONAL_USD = 10_000.0

ROLL_HOURS = 168       # trailing-7d volatility window
FORWARD_HOURS = 168    # forward-7d APR window
SAMPLE_STEP_HOURS = 24  # causal daily sampling
N_QUINTILES = 5

# Gate (CALIBRATION.md): PASS iff Q5-Q1 forward-7d basket APR
# spread >= 2.0 percentage points (high funding vol compensated
# by higher forward carry).
GATE_MIN_Q5_Q1_SPREAD_PP = 2.0

"""carry_funding_ewma_forecast parameters (batch 78).

Causal next-24h funding forecast audit. Halflife and gate fixed
a priori in CALIBRATION.md; halflife NOT tuned after results.
Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1798380000000            # 2026-12-27T14:00:00Z (excl.)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000

EWMA_HALFLIFE_HOURS = 24.0
NAIVE_WINDOW_HOURS = 24
HORIZON_HOURS = 24
# Hyperliquid default funding rate: 0.00125%/hr.
DEFAULT_RATE = 1.25e-5

# Gate (CALIBRATION.md): PASS iff basket EWMA MAE < basket naive MAE.

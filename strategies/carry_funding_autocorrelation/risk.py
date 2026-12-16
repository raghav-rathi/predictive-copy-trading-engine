"""Carry funding-autocorrelation parameters (batch 67).

Question: is hourly funding persistent enough that today's
positive funding predicts funding a day later? That is the
statistical premise behind entering / sizing an always-on
short-perp + long-spot carry book on observed funding rather
than treating each hour as an independent draw.

Window bound to the batch-67 window; funding cache rows
outside it are excluded. Gate fixed a priori in
CALIBRATION.md. Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797429600000            # 2026-12-16T14:00:00Z (exclusive)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
LAGS_H = (1, 6, 24, 72, 168)
SIGN_LAG_H = 24
# Gate (pre-registered): lag-24 autocorrelation > 0.3 for at
# least 2 of 3 coins AND 24h sign persistence
# P(rate>0 at t+24 | rate>0 at t) > 0.6 for at least 2 of 3.
GATE_LAG_H = 24
GATE_MIN_AUTOCORR = 0.3
GATE_MIN_SIGN_PERSISTENCE = 0.6
GATE_MIN_COINS = 2

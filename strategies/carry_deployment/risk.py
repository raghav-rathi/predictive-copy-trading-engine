"""Deployment-risk parameters for always-on funding carry (batch 62).

Fixed a priori (see CALIBRATION.md). Cost model is carry_frontier's
honest maker-only round trip for BOTH legs: spot maker 4.0bp +
perp maker 1.5bp per side = 11bp round trip, paid once for an
always-on deployment held the whole window (entry + exit).
Spot-leg drag scenarios (borrow / custody / spot funding /
opportunity cost of the spot leg, as an APR on notional) are
0% / 2% / 5%; the gate is evaluated at the 2% scenario.
Paper only; no live orders, no leverage recommendation.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1796997600000            # 2026-12-11T14:00:00Z (exclusive)
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
NOTIONAL_USD = 10_000.0                  # per coin; basket = $10k total, 1/3 each
ROUND_TRIP_BP = 11.0                     # maker both legs, entry+exit, once
SPOT_DRAG_APR_PCT = (0.0, 2.0, 5.0)
GATE_SPOT_DRAG_APR_PCT = 2.0
GATE_BASKET_NET_APR_PCT = 4.5            # strict >
GATE_WORST_30D_NET_PCT = -1.0            # strict >, % of capital
BASIS_SHOCKS_PCT = (2.0, 5.0)            # perp-vs-spot basis move, both signs
LEVERAGES = (1.0, 2.0)                   # perp-leg leverage scenarios

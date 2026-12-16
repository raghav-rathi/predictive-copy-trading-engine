"""Carry leverage-buffer parameters (batch 67).

Delta-neutral carry (long spot / short perp) is hedged in
economic terms, but the short perp leg can still be
liquidated if margin cannot be topped up faster than price
rises -- the spot gain sits in a different account/venue.
This unit sizes that liquidation buffer against the worst
observed 7-day adverse (upward) perp move in the window.

Funding APR conventions follow carry_coin_concentration
(batch 66): maker both-legs 11bp round trip paid once,
spot-drag scenarios 0% / 2% / 5% APR, headline net at 2%.
Gate fixed a priori in CALIBRATION.md. Paper only.
"""

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797429600000            # 2026-12-16T14:00:00Z (exclusive)
START_MS = WINDOW_START_MS
END_MS = WINDOW_END_MS
HOUR_MS = 3_600_000
HOURS_PER_YEAR = 8760.0
HORIZON_H = 168                          # 7 days
LEVERAGES = (1.0, 2.0, 3.0)
MAINTENANCE_BUFFER = 0.005               # 0.5% of notional
NOTIONAL_USD = 10_000.0                  # per coin
ROUND_TRIP_BP = 11.0                     # maker both legs, once
SPOT_DRAG_APR_PCT = (0.0, 2.0, 5.0)
GATE_SPOT_DRAG_APR_PCT = 2.0
# Gate (pre-registered): at 2x leverage, liquidation distance
# (1/2 - 0.5% = 49.5%) must exceed 2x the worst observed
# 7-day adverse move for ALL 3 coins. Equivalently the worst
# 7d rally must consume < 50% of the 2x margin buffer... in
# fact < 25% of notional, i.e. half the margin.
GATE_LEVERAGE = 2.0
GATE_SAFETY_MULTIPLE = 2.0
# Margin-buffer sizing target: worst 7d adverse move consumes
# < 50% of posted margin.
MARGIN_CONSUMPTION_LIMIT = 0.50

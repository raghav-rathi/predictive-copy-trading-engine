"""Carry funding-persistence parameters (batch 65), fixed a priori
in CALIBRATION.md. Funding window and coins inherited from
carry_deployment; trigger = trailing-24h mean funding above the
ledger carry-v2 threshold 0.0025%/hr."""

from strategies.carry_deployment import risk as _cr

COINS = _cr.COINS
WINDOW_START_MS = 1773525600000   # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1797256800000     # 2026-12-14T14:00:00Z (exclusive)
HOURS_PER_YEAR = _cr.HOURS_PER_YEAR
NOTIONAL_USD = _cr.NOTIONAL_USD

TRIGGER_RATE_PER_HR = 0.000025    # 0.0025%/hr, ledger carry-v2 gate
LOOKBACK_H = 24
FORWARD_H = 168                   # next 7 days
# Gate (CALIBRATION.md): conditional next-7d funding APR > 4.5%
# (ledger carry gate) on >= 30 trigger episodes pooled, episodes
# counted non-overlapping per coin.
GATE_MIN_CONDITIONAL_APR_PCT = 4.5
GATE_MIN_EPISODES = 30

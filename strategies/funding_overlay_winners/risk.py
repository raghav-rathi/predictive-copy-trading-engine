"""Risk / cost configs for funding_overlay_winners (batch 62).

Primary cost model is the ledger graduation model, reused exactly
as winner_placebo did: maker-with-adverse-selection-haircut,
9bp round trip (cascade_filter_v2/risk.py configs). Funding PnL
over the hold is NOT in the backtest net (use_funding=False, same
as winner_placebo); entry-hour funding is joined afterwards as a
diagnostic only.

Pre-registered gate threshold (fixed BEFORE running, see
CALIBRATION.md): skip an entry when the funding rate paid against
the position at the entry hour exceeds 0.001%/hr
(= 1e-5/hr, ~8.76% APR paid). "Paid against" means long with
positive funding or short with negative funding.
Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

COINS = ("BTC", "ETH", "HYPE")
WINDOW_START_MS = 1773525600000          # 2026-03-14T22:00:00Z
WINDOW_END_MS = 1796997600000            # 2026-12-11T14:00:00Z (exclusive)
HOUR_MS = 3_600_000

# Pre-registered: skip entries paying > 0.001%/hr at entry.
PAID_THRESHOLD_PER_HOUR = 0.001 / 100.0  # 1e-5

RISK_DOWE_HAIRCUT = _filt_risk.RISK_DOWE_HAIRCUT
RISK_HAMMER_HAIRCUT = _filt_risk.RISK_HAMMER_HAIRCUT
WARMUP = {"day_of_week_effect": _dowe_risk.WARMUP, "hammer": _hammer_risk.WARMUP}

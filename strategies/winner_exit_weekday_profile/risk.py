"""winner_exit_weekday_profile configs (batch 81). Diagnostic only; pooled dow+hammer
rerun exactly as batch 80 (cascade_filter_v2 configs, use_funding=False):
haircut 9bp RT primary, taker 11bp sensitivity. Paper only."""
from strategies.cascade_filter_v2 import risk as _f
from strategies.day_of_week_effect import risk as _d
from strategies.hammer import risk as _h
START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798639200000    # exclusive; 2026-12-30 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
RISK_DOWE_HAIRCUT = _f.RISK_DOWE_HAIRCUT
RISK_HAMMER_HAIRCUT = _f.RISK_HAMMER_HAIRCUT
RISK_DOWE_TAKER = _f.RISK_DOWE_TAKER
RISK_HAMMER_TAKER = _f.RISK_HAMMER_TAKER
WARMUP_DOWE = _d.WARMUP
WARMUP_HAMMER = _h.WARMUP
GATE_MAX_WEEKDAY_SHARE = 0.40
GATE_MIN_POSITIVE_WEEKDAYS = 4
GATE_MIN_TRADES = 10

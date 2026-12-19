"""winner_capital_efficiency configs (batch 70).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_loss_concentration (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate thresholds fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1797688800000    # exclusive; 2026-12-19 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")

RISK_DOWE_HAIRCUT = _filt_risk.RISK_DOWE_HAIRCUT
RISK_HAMMER_HAIRCUT = _filt_risk.RISK_HAMMER_HAIRCUT
RISK_DOWE_TAKER = _filt_risk.RISK_DOWE_TAKER
RISK_HAMMER_TAKER = _filt_risk.RISK_HAMMER_TAKER
RISK = RISK_DOWE_HAIRCUT

WARMUP_DOWE = _dowe_risk.WARMUP
WARMUP_HAMMER = _hammer_risk.WARMUP
WARMUP = max(WARMUP_DOWE, WARMUP_HAMMER)

# 6 books (2 underlyings x 3 coins) x $10k start equity each.
BOOK_CAPITAL_USD = 60_000.0
# Gate (CALIBRATION.md): net bp per $ traded notional (entry+exit
# legs) >= 15bp AND turnover (traded notional / $60k) <= 100x.
GATE_MIN_NET_BP_PER_NOTIONAL = 15.0
GATE_MAX_TURNOVER_X = 100.0
# Per-side cost rates, for the fees-implied notional cross-check.
FEE_RATE_PER_SIDE = {"haircut": 0.00045, "taker": 0.00055}


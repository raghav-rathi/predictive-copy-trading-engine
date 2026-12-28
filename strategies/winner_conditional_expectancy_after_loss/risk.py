"""winner_conditional_expectancy_after_loss configs (batch 79).

Diagnostic only — no new trades. Pooled book rerun exactly as
winner_kelly_fraction_audit (cascade_filter_v2 configs verbatim,
use_funding=False): haircut 9bp RT primary, taker 11bp sensitivity.
Gate threshold fixed a priori in CALIBRATION.md. Paper only.
"""

from strategies.cascade_filter_v2 import risk as _filt_risk
from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1798466400000    # exclusive; 2026-12-28 14:00 UTC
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

# Conditional slices (CALIBRATION.md): trades ordered by exit time;
# "worst decile" = previous net PnL <= 10th percentile of all pooled
# net PnLs. Permutation test on the after-loss minus after-win
# expectancy difference, seeded, two-sided.
WORST_DECILE_Q = 0.10
N_PERMUTATIONS = 20000
PERMUTATION_SEED = 20261228

# Gate (CALIBRATION.md): PASS iff after-loss expectancy (haircut)
# >= $0 — i.e. standing aside after losses is not warranted.
GATE_MIN_AFTER_LOSS_N = 30

"""Selection correction config / gate constants (batch 62).

No trading risk of its own: the underlying runs reuse the
cascade_filter_v2 cost-model configs (maker-haircut 9bp RT primary,
taker 11bp RT sensitivity), exactly as in winner_placebo. The
constants here fix the audit design a priori (see CALIBRATION.md).
"""

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1796997600000    # exclusive; 2026-12-11 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")

# Multiple-testing audit design.
ALPHA = 0.05
TRIAL_COUNTS = (100, 300, 678)  # 678 = strategy dirs on main at batch 62
GATE_TRIALS = 678               # gate is evaluated at the full search size
GATE_ALPHA = 0.05               # PASS only if Bonferroni-adj combined p < this

# Best-of-N null simulation (seeded sign flips of pooled |trade PnL|).
SIM_REPS = 2000
SIM_SEED = 62001

# Cost models (labels; configs live in cascade_filter_v2/risk.py).
COST_MODELS = {
    "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
    "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
}

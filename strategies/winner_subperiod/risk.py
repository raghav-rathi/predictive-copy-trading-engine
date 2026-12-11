"""Winner subperiod config / gate constants (batch 62).

No trading risk of its own: the underlying runs reuse the
cascade_filter_v2 cost-model configs (maker-haircut 9bp RT primary,
taker 11bp RT sensitivity for the headline only), exactly as in
winner_placebo. The constants here fix the subperiod design a priori
(see CALIBRATION.md).
"""

START_MS = 1773525600000  # 2026-03-14 22:00 UTC
END_MS = 1796997600000    # exclusive; 2026-12-11 14:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")

# Subperiod design: assignment by exit_t; halves/thirds are equal
# time slices of [START_MS, END_MS); months are UTC calendar months.
ROLLING_WINDOW_DAYS = 60
DAY_MS = 86_400_000

COST_MODELS = {
    "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
    "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
}

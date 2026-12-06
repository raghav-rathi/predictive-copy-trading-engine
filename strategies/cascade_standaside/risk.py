"""Cascade stand-aside overlay risk config.

The overlay introduces NO new risk parameters. It reuses each
underlying strategy's own RiskConfig unchanged, so the with/without
comparison in run_backtest.py differs ONLY in the entry veto:

    RISK_DOWE   -- strategies.day_of_week_effect.risk.RISK
                   (2xATR stop, 3xATR trail, 30-bar max hold)
    RISK_HAMMER -- strategies.hammer.risk.RISK
                   (2xATR stop, 3xATR trail, 120-bar max hold)

Both: 1% risk/trade, 3x leverage cap, taker fee 0.045%/side +
0.01% slippage/side.
"""

from strategies.day_of_week_effect import risk as _dowe_risk
from strategies.hammer import risk as _hammer_risk

RISK_DOWE = _dowe_risk.RISK
RISK_HAMMER = _hammer_risk.RISK

# Default spec risk (day_of_week_effect config); the overlay's
# registered spec uses the Monday-long / Thursday-short stack.
RISK = RISK_DOWE

WARMUP = 60  # max(dowe 30, hammer 60) — covers the hammer EMA(50)

"""Weekend-effect risk config.

House standard: 2xATR hard stop, 3xATR chandelier trail,
no take-profit target, 56-bar max hold (the weekend leg
is 52 bars Friday 20:00 -> Monday 00:00; the hold is a
backstop, not the exit), 1% risk/trade, 3x leverage cap.
Two-sided (long on a positive Friday, short on a
negative one). Default costs are the taker model; the
maker-with-haircut model is applied in run_backtest.py
via strategies.execution_ab.cost_models.
"""

from strategies.base import RiskConfig

RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=2.0,
    trail_atr_mult=3.0,
    target_atr_mult=None,
    max_hold_bars=56,
    risk_frac=0.01,
    max_leverage=3.0,
    fee_rate=0.00045,
    slippage_rate=0.0001,
    allow_longs=True,
    allow_shorts=True,
)

WARMUP = 30

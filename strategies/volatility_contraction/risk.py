"""Volatility Contraction Pattern risk config.

House standard adapted to the brief: the brief's stop
sits below the base low / last contraction low, which
is implemented as a SIGNAL exit (close below the
frozen base low, see signals.py); the harness's hard
stop is the house 2xATR with a 3xATR chandelier trail
behind it. The brief's target of 2x risk is the
harness ATR target at 4xATR -- twice the 2xATR stop
distance. Max hold 240 bars (~10 days: a breakout
that has not worked in 10 days is stale), 1%
risk/trade, 3x leverage cap. Long only.
"""

from strategies.base import RiskConfig

RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=2.0,
    trail_atr_mult=3.0,
    target_atr_mult=4.0,
    max_hold_bars=240,
    risk_frac=0.01,
    max_leverage=3.0,
    fee_rate=0.00045,
    slippage_rate=0.0001,
    allow_longs=True,
    allow_shorts=False,
)

WARMUP = 120

"""Delta-neutral funding farm risk / farm parameters.

The farm is market-neutral (short perp + long spot on ONE coin at a
time), so the directional harness's stop/trail/target config does
not apply. The RiskConfig below exists only so the strategy can
register like every other strategy; the farm's real parameters are
the module constants, all fixed a priori from the research note
(paper/STRATEGY_RESEARCH.md section 3) and the djienne
delta-neutral repo it cites.

Farm parameters
---------------
NOTIONAL            -- $10,000 position notional (1x short perp +
                       1x long spot; delta-neutral by construction)
AVG_HOURS           -- 168h (7-day) rolling mean of the hourly
                       funding rate, the ranking metric
HORIZON_HOURS       -- 720h (30 days): the horizon over which a
                       switch must pay for itself
FEE_RATE/SLIPPAGE   -- Hyperliquid base taker 0.045% + 0.01%
                       slippage per leg
LEGS_PER_SWITCH     -- 4 legs per switch (close short, sell spot,
                       open new short, buy new spot)
SWITCH_COST_USD     -- 4 x $10,000 x (0.00045 + 0.0001) = $22.00
LEGS_PER_OPEN_CLOSE -- 2 legs to open from flat / close to flat
OPEN_CLOSE_COST_USD -- 2 x $10,000 x (0.00045 + 0.0001) = $11.00
SWITCH_THRESHOLD_APY_PTS -- the 4-leg switch cost expressed as an
                       annualised-rate gap: $22/$10,000 x 8760/720
                       x 100 = 2.68 APY points. A switch fires only
                       when (candidate 7d avg - held 7d avg) x 720h
                       x $10,000 > $22, i.e. the candidate beats the
                       held coin by more than 2.68 APY points.
"""

from strategies.base import RiskConfig

NOTIONAL = 10_000.0
AVG_HOURS = 168
HORIZON_HOURS = 720
FEE_RATE = 0.00045
SLIPPAGE_RATE = 0.0001
LEGS_PER_SWITCH = 4
SWITCH_COST_USD = LEGS_PER_SWITCH * NOTIONAL * (FEE_RATE + SLIPPAGE_RATE)
LEGS_PER_OPEN_CLOSE = 2
OPEN_CLOSE_COST_USD = LEGS_PER_OPEN_CLOSE * NOTIONAL * (FEE_RATE + SLIPPAGE_RATE)
SWITCH_THRESHOLD_APY_PTS = (
    SWITCH_COST_USD / NOTIONAL * 8760.0 / HORIZON_HOURS * 100.0
)

# Registration-only config: the farm does not use the directional
# harness, so stops/trail/target are off and sizing is fixed.
RISK = RiskConfig(
    atr_window=14,
    stop_atr_mult=2.0,
    trail_atr_mult=None,
    target_atr_mult=None,
    max_hold_bars=None,
    risk_frac=0.01,
    max_leverage=1.0,
    fee_rate=FEE_RATE,
    slippage_rate=SLIPPAGE_RATE,
    allow_longs=True,
    allow_shorts=False,
)

WARMUP = AVG_HOURS  # one full 7-day averaging window

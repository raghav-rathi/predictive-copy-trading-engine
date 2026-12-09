"""Maker-pullback risk config and cost models.

Fixed rules (no tuning — see CALIBRATION.md):

    notional       $10,000 per trade (fixed, per coin)
    trend filter   close vs EMA(50)
    entry          limit at session VWAP, posted at the setup
                   bar's close, valid 6 bars (bars +1..+6)
    fill           TRADE-THROUGH only: long fills when a bar's
                   low < limit, short when high > limit (never a
                   touch fill — see engine.py)
    target         2 x ATR(14) from the fill price (limit exit)
    stop           1 x ATR(14) from the fill price (limit exit)
    max hold       24 bars (exit at the open of bar entry+24)
    one position per coin at a time; one live order at a time

Cost models (per-side rates; round trip = 2 x per-side rate):

    haircut  -- PRIMARY. Maker 0.015%/side + 0.03%/side
                adverse-selection haircut = 0.045%/side = 9bp RT.
                The haircut is the maker fill's negative drift
                (Albers et al., arXiv 2502.18625) booked as a cost.
    taker    -- 0.045%/side + 0.01% slippage/side = 11bp RT
                (sensitivity; also the basis of the gate's
                expectancy hurdle).
    naive    -- Maker fee only, 0.015%/side = 3bp RT (sensitivity;
                shown to expose how much of the result the haircut
                carries — never the headline number).
"""

from strategies.base import RiskConfig

NOTIONAL_USD = 10_000.0
EMA_N = 50
ATR_N = 14
TARGET_ATR_MULT = 2.0
STOP_ATR_MULT = 1.0
MAX_HOLD_BARS = 24
ORDER_VALID_BARS = 6
WARMUP = 60  # covers EMA(50) + a full VWAP session

# Per-side rates.
COST_MODELS = {
    # name: (fee_rate_per_side, slippage_or_haircut_per_side)
    "haircut": (0.00015, 0.00030),  # 9bp RT — PRIMARY
    "taker": (0.00045, 0.00010),    # 11bp RT
    "naive": (0.00015, 0.0),        # 3bp RT
}

# A RiskConfig documenting the same exits, for the strategy
# registry (the engine in engine.py runs its own loop; the shared
# harness is not used because it cannot model limit fills).
RISK = RiskConfig(
    atr_window=ATR_N,
    stop_atr_mult=STOP_ATR_MULT,
    trail_atr_mult=None,
    target_atr_mult=TARGET_ATR_MULT,
    max_hold_bars=MAX_HOLD_BARS,
    risk_frac=0.01,
    max_leverage=3.0,
    fee_rate=0.00015,
    slippage_rate=0.00030,
    allow_longs=True,
    allow_shorts=True,
)

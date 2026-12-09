"""Maker pullback to session VWAP: registration + re-exports.

The registered spec is the pullback engine with the trade-through
fill rule. The shared harness is NOT used (it executes at next-bar
open and cannot model limit fills); the engine in ``engine.py``
runs the limit-order simulation. run_maker_pullback.py tests both
fill modes (trade-through headline, touch as falsification check)
on BTC/ETH/HYPE under all three cost models.
"""

from strategies.base import StrategySpec
from strategies.maker_pullback import engine, indicators, risk, signals
from strategies.registry import register

SPEC = register(
    StrategySpec(
        name="Maker Pullback to Session VWAP",
        slug="maker_pullback",
        description=(
            "Pullback-to-VWAP limit-entry strategy on 1h bars, "
            "maker-first by design: trend filter close vs EMA(50); "
            "a bar that wicks to the session VWAP and closes back "
            "on the trend side posts a limit at VWAP, valid 6 bars; "
            "fills ONLY on trade-through (bar low < limit for "
            "longs), never on a touch; exits are maker limits at "
            "2x ATR(14) target / 1x ATR(14) stop, 24-bar max hold; "
            "one position per coin. Costed primarily under the "
            "maker-with-adverse-selection-haircut model (9bp RT), "
            "with taker (11bp) and maker-naive (3bp) sensitivities."
        ),
        source_name="StratMill, 'Your limit order didn't fill' (touch-fill backtest inflation); Albers et al., arXiv 2502.18625 (maker adverse selection)",
        source_url="https://stratmill.com/blog/your-limit-order-didnt-fill/",
        warmup_bars=risk.WARMUP,
        add_indicators=indicators.add_indicators,
        add_signals=signals.add_signals,
        risk=risk.RISK,
    )
)

__all__ = ["indicators", "signals", "risk", "engine", "SPEC"]

"""portfolio_overlay -- batch 61 robustness unit (analysis, not a signal).

Combines the two registry winners (day_of_week_effect, hammer) into
one 6-book portfolio and tests two pre-registered risk overlays —
inverse-volatility sizing and a drawdown throttle — against the
equal-weight baseline under the 9bp haircut cost model. The
baseline combined book is batch 61's counted book. Paper only; no
live execution. Not registered as a StrategySpec: it emits no
signals of its own.
"""

__all__ = ["risk", "overlay", "run_portfolio_overlay"]

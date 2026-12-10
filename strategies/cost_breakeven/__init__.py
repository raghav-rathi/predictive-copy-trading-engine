"""cost_breakeven -- batch 61 falsification unit (analysis, not a signal).

Sweeps the round-trip trading cost for the two registry winners
(day_of_week_effect, hammer) and their combined book, and finds the
breakeven cost where net PnL crosses zero. Paper only; no live
execution is wired anywhere. Not registered as a StrategySpec: it
emits no signals of its own.
"""

__all__ = ["risk", "sweep", "run_cost_breakeven"]

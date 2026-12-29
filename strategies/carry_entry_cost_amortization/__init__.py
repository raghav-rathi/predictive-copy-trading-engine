"""carry_entry_cost_amortization (batch 80): breakeven hold
length for always-on carry entry, by entry day and cost model.

Paper only. See CALIBRATION.md for the pre-registered gate."""

from strategies.carry_entry_cost_amortization import entry_amortization

__all__ = ["entry_amortization"]

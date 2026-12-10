"""Cascade placebo (batch 61): random-veto falsification of dir3.

Meta-unit, no signal logic of its own. Batch 60's dir3 margins
(+$108 vs none, +$47 vs blanket6) are noise-sized; this unit tests
whether vetoing dir3's specific entries beats vetoing the same
number of randomly chosen entries. Gate pre-registered in
CALIBRATION.md. Paper only.
"""

from strategies.cascade_placebo import placebo

__all__ = ["placebo"]

"""fade_loser_book -- fade-the-loser paper book (batch 57, ledger #4).

Fade ONLY wallets that are BOTH bottom-decile markout AND net-PnL-negative
over 90 days (dual gate), at half size ($500/trade), maker entries at the
leader's price inverted, exits mirrored-inverted exactly when the leader
exits. See README.md for the mechanism and CALIBRATION.md for every
threshold.
"""

from . import book, eligibility

__all__ = ["book", "eligibility"]

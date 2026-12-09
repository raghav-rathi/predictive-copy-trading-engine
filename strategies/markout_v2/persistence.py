"""Persistence test for markout_v2 (batch 60).

Re-export of ``strategies.markout_1m.persistence`` (batch 59):
same gate as batches 57-59 (ledger experiment #2) — Spearman
rank correlation of the wallets' notional-weighted signed
markout rankings between two adjacent windows, computed with
numpy only (no scipy). Gate: Spearman rho > 0.3 with >= 8
qualifying wallets (>= 10 fills in each window). Below 8
qualifying wallets the result is INCONCLUSIVE — rho and n are
reported, no pass/fail is claimed.

This unit applies the same gate twice: once to the specified
10-day window pair (Nov 19-29 vs Nov 29-Dec 9), and once to
the archive-span replication split (R1 Dec 5 03:28 -> Dec 7
08:44 vs R2 Dec 7 08:44 -> Dec 9 14:00 UTC) that actually has
60s coverage in both windows.
"""

from __future__ import annotations

from strategies.markout_1m.persistence import (  # noqa: F401  (re-exported)
    GATE_RHO,
    HORIZONS_S,
    MIN_FILLS_PER_WINDOW,
    MIN_QUALIFYING_WALLETS,
    persistence,
    persistence_all,
    spearman,
)

__all__ = [
    "GATE_RHO",
    "HORIZONS_S",
    "MIN_FILLS_PER_WINDOW",
    "MIN_QUALIFYING_WALLETS",
    "spearman",
    "persistence",
    "persistence_all",
]

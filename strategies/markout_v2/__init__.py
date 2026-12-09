"""Markout persistence v2 — 60s gate on an expanded universe (batch 60).

Ledger experiment #2, next step after batch 59's ``markout_1m``:
two adjacent 10-day windows (Nov 19 -> Nov 29, Nov 29 -> Dec 9,
ending 2026-12-09 14:00 UTC) over a 95-wallet universe (15 vaults
+ top-80 leaderboard by 30-day volume), scoring signed markouts
at 60s / 300s / 600s. The 60s horizon is scored from the local
1m archive (``data/candles_1m/``, BTC/ETH/HYPE, Dec 5 03:27 ->
Dec 9 14:27 UTC) with a live 1m fallback for other coins, and
the 300s/600s horizons from the live 5m grid.

Data-reality note (see CALIBRATION.md): the 1m archive starts
Dec 5, so the 60s horizon has ZERO coverage in W1 (Nov 19-29)
— 60s persistence across the 10-day pair is INCONCLUSIVE by
construction, not by evidence. The batch-59 60s pass
(rho +0.500, n=17) is therefore replicated on a second,
archive-span split (R1 Dec 5 03:28 -> Dec 7 08:44, R2 Dec 7
08:44 -> Dec 9 14:00 UTC) inside this same run, where the
target is n >= 30 qualifying wallets.
"""

from __future__ import annotations

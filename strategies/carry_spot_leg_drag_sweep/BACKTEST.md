# carry_spot_leg_drag_sweep — backtest (batch 79)

Window t in [1773525600000, 1798466400000)
(2026-03-14T22:00Z to 2026-12-28T14:00Z exclusive); 6,928
aligned funding hours (0.791 years), $30k basket
($10k/coin), always-on, basket funding income $1,746.85.
Cost model: maker-haircut 9bp round trip primary, taker
11bp column; spot drag swept.

Net APR by spot drag (9bp / taker 11bp): 0%/yr 7.25% /
7.22%; 0.5% 6.75% / 6.72%; 1% 6.25% / 6.22%; 1.5% 5.75% /
5.72%; 2% (assumed) 5.25% / 5.22%; 2.5% 4.75% / 4.72%;
3% 4.25% / 4.22%; 4% 3.25% / 3.22%; 5% 2.25% / 2.22%.
Affine check: every segment slope -1.000000 (max
|slope+1| = 2.2e-15), as the accounting requires.

Breakeven drag vs the 4.5% gate: 2.75%/yr (inside the
grid). Breakeven drag vs zero net APR: 7.25%/yr
(extrapolated beyond the 5% grid end; exact under the
affine accounting). Per coin (funding, APR at 2% drag,
gate-breakeven drag, zero-breakeven drag): BTC $493.79,
4.13%, 1.63%/yr, 6.13%/yr; ETH $484.94, 4.02%, 1.52%/yr,
6.02%/yr; HYPE $768.12, 7.60%, 5.10%/yr (extrapolated),
9.60%/yr (extrapolated).

Verdict: **FAIL** the pre-registered gate (net APR at
3%/yr drag 4.25% < 4.5%). Honest read: the carry book's
margin over the gate is thinner than the uncertainty in
its own cost assumption — if the true spot-leg drag is
2.75%/yr rather than 2%, the basket no longer clears the
gate in this climate, and BTC/ETH legs individually fail
the gate even at 2% (HYPE carries the basket). The book
stays profitable up to a 7.25%/yr drag, so this is a
gate-headroom failure, not a viability failure; measuring
the real spot-leg drag is now the binding unknown.

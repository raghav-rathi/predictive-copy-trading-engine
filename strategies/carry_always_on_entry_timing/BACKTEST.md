# carry_always_on_entry_timing — backtest (batch 79)

Window t in [1773525600000, 1798466400000)
(2026-03-14T22:00Z to 2026-12-28T14:00Z exclusive); 6,928
aligned funding hours, $30k basket ($10k/coin). Cost model:
maker-haircut 9bp round trip primary, taker 11bp
sensitivity; spot drag 2%/yr while deployed. Entry at
every daily (24h) start offset, fixed hold, only starts
with the full horizon inside the window.

60d hold (1,440h), n=229 starts (2026-03-14T22:00Z to
2026-10-28T22:00Z): median net APR 5.60%, mean 5.32%,
p10 2.26%, p25 4.88%, p75 6.71%, p90 6.98%, min 0.84%,
max 7.38%; 77.7% of starts >= 4.5% APR, 0.0% <= 0.
Best start 2026-08-09T22:00Z (7.38%), worst start
2026-03-29T22:00Z (0.84%). Taker 11bp median 5.48%.

90d hold (2,160h), n=199 starts (2026-03-14T22:00Z to
2026-09-28T22:00Z): median net APR 6.09%, mean 5.72%,
p10 2.93%, p25 5.39%, p75 6.64%, p90 7.10%, min 2.38%,
max 7.41%; 82.4% of starts >= 4.5% APR, 0.0% <= 0.
Best start 2026-08-10T22:00Z (7.41%), worst start
2026-03-14T22:00Z (2.38%). Taker 11bp median 6.01%.

Verdict: **PASS** the pre-registered gate (median 60d
5.60% >= 4.5% and p10 60d 2.26% > 0%). Honest read:
entry timing is a real risk — the worst 60d start earned
barely a seventh of the best, and ~22% of 60d starts
missed the 4.5% gate — but in this climate no start lost
money and the median start beat the full-window always-on
APR (5.25%), because late-window starts sit in the rich
funding regime. Overlapping starts share most hours, so
these percentiles describe one climate's entry-date
spread, not the odds facing a future entrant.

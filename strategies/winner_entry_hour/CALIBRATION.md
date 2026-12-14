# winner_entry_hour — calibration (batch 65, pre-registered)

Question: is pooled dow+hammer expectancy concentrated in one
UTC session block? Session patterns on a 24/7 market are in the
failure taxonomy (london_breakout, new_york_open); if the winner
book's net lived in one 6h block it would smell like the same
artifact. dow entries are weekday-driven, hammer pattern-driven —
neither is session-gated by construction, so breadth is testable.

Method: pooled book as usual (haircut 9bp primary); entry hour
UTC from entry_t; four 6h blocks partition the same trades;
per-hour counts reported for shape, gate on blocks only.

Gate (fixed before running): PASS only if >= 3 blocks with
>= 30 trades are net-positive AND the largest block contributes
< 60% of pooled net. Diagnostic only.

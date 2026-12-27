# carry_always_on_vs_gated — backtest (batch 78)

Window t in [1773525600000, 1798380000000)
(2026-03-14T22:00Z to 2026-12-27T14:00Z exclusive); 6,904 aligned funding hours, $30k basket
($10k/coin). Cost model: maker-haircut 9bp round trip
primary, taker 11bp sensitivity; spot drag 2%/yr while
deployed.

Always-on (9bp): funding $1,740.35 - drag $472.88 - fees
$27.00 = net $1,240.47; APR 5.25% on total capital and on
deployed capital-time; deployed 100% (6,904h); 1 round
trip. Taker 11bp: net $1,234.47, APR 5.22%.

Gated (9bp): funding $1,396.69 - drag $325.68 - fees $54.00
= net $1,017.00; APR 4.30% on total capital, 6.25% on
deployed capital-time; deployed 68.9% (4,755h); 2 round
trips (entered 2026-06-01T11:00Z, held 626h; re-entered
2026-07-08T13:00Z, still open at window end after 4,129h —
the <0 exit with 168h min hold keeps the book deployed far
beyond the 11.2% ON share in carry_smoothed_gate). Taker
11bp: net $1,005.00, APR 4.25% total / 6.17% deployed.

Verdict: **PASS** the pre-registered gate (always-on 5.25%
>= 4.5%). Honest read: the gate works as a filter — yield
per deployed hour rises from 5.25% to 6.25% APR — but on
total capital it loses to always-on by ~0.95pp APR because
31% idle time costs more than the avoided thin/negative
funding saves, and the first entry only came ~2.5 months
into the window. Unless idle capital has another >=~3% APR
home, always-on is the carry design; gating is a
capital-efficiency overlay, not a return enhancer here.

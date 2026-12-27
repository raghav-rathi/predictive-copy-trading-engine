# carry_smoothed_gate — Calibration (batch 78)

## Question
Batch 77 killed the hourly-print carry gate: funding above
2.5e-5/hr persists a median 1h, so gated entry + 7-day hold
cannot work as specified; the surviving designs were
always-on carry or a smoothed-rate gate. Does a smoothed
gate — trailing-72h mean basket funding at/above the
Hyperliquid default rate — produce ON regimes long enough
to trade, and does ON actually predict richer forward
funding?

## Gate (pre-registered, before running)
Basket = mean hourly funding across BTC/ETH/HYPE. Gate ON
at hour t iff the trailing 72h mean of basket funding over
hours < t (causal) is >= 1.25e-5/hr (the HL default rate).
PASS iff median ON run >= 72h AND ON-conditional forward-7d
(168h) realised basket funding APR >= unconditional APR.
Thresholds fixed before any batch-78 run; not tuned after.

## Method
Hourly funding, window t in [1773525600000, 1798380000000)
(2026-03-14T22:00Z to 2026-12-27T14:00Z exclusive); 6,904 aligned hours, no gaps.
Trailing mean undefined for the first 72h (6,832 defined
hours). Forward-7d APR at hour t = mean basket funding over
hours t..t+167 annualised x8760; conditional mean over ON
hours with a full forward window, unconditional mean over
all eligible hours (gate defined + full forward window).
ON run lengths break on any time gap > 1h. Per-coin
72h-mean gates reported as sensitivity. Diagnostic only;
no trades, spot leg/costs not modelled (carry economics are
carry_always_on_vs_gated's job; nothing double-counted).

## Limitations
ON runs are censored at window edges. Forward windows
overlap heavily, so conditional/unconditional APRs are
descriptive, not independent samples. One ~9.5-month
funding climate; the basket mean can be ON while individual
coins are not. A 1e-9 relative float tolerance is applied
at the >= boundary so a trailing mean mathematically equal
to the default rate is not flipped OFF by cumsum rounding.

Result: FAIL — median ON run 34.0h vs >= 72h (conditional
forward APR leg passed: 9.44% vs 7.41%). See BACKTEST.md
(gate above was fixed first).

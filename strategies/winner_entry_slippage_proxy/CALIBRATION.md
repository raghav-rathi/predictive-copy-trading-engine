# winner_entry_slippage_proxy — Calibration (batch 68)

## Question
The haircut cost model budgets 3bp/side of adverse selection on
top of the 1.5bp maker fee. Is that budget honest at entry?
Proxy: for each pooled trade, the signed move from the entry
bar's close (signal price) to the next bar's open — the price a
one-bar-late taker would pay, and a rough stand-in for how far
price runs away from a resting maker order before it fills.

## Gate (pre-registered, haircut book, before running)
PASS iff BOTH: (1) mean adverse move <= 3.0bp (inside the
per-side haircut budget); (2) p90 adverse move <= 15bp (tail
does not blow the budget on one trade in ten).

## Method
For every closed pooled trade with a next bar in cache:
adverse_bp = side_sign * (next_open / entry_close - 1) * 1e4,
side_sign +1 long / -1 short (positive = price moved against
the entry). Report mean/median/p90/p99, share adverse >3bp and
>9bp, by underlying and coin. Trades whose entry bar is the
last cached bar are excluded and counted. Diagnostic on the
same pooled book. Taker sensitivity reported, gate on haircut.

## Limitations
Next-open is a taker-latency proxy, not a maker fill: a resting
ALO order fills only on trade-through (batch 64: 98.9% fill at
signal close), so this overstates maker slippage and understates
non-fill opportunity cost. It bounds the haircut assumption, it
does not replace the strict-fill forward paper book.

Result: **PASS but near-tautological** — mean +0.01bp, p90
0.52bp; HL opens sit on prior closes, so the proxy measures bar
continuity, not fill quality. See BACKTEST.md.

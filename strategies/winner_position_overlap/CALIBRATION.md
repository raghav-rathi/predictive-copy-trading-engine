# winner_position_overlap — calibration (batch 66, pre-registered)

Question: how concurrent is the pooled dow+hammer book really —
how many positions are open at once, how much gross notional is
deployed over time, and is the $60k base (6 sub-books x $10k)
over- or under-capitalized for the overlap that actually occurs?
Drawdown anatomy (batch 65) measured path risk; this measures
capital occupancy, the other half of sizing the paper book.

Method: pooled closed trades rerun exactly as
winner_drawdown_anatomy (cascade_filter_v2 configs verbatim;
haircut 9bp RT primary, taker 11bp sensitivity), window
t in [1773525600000, 1797343200000). Each trade is the half-open
interval [entry_t, exit_t). Exact time-weighted concurrency via
event sweep over the window (not hourly sampling): share of time
flat / 1 / 2 / 3+ open, max concurrency, gross entry-notional
(entry_px x qty, not mark-to-market) exposure over time
(time-weighted mean/median/p95/max, share of time above $30k and
$60k). Overlap decomposed by coin pair (incl. same-coin
dow+hammer) and underlying pair (dow-dow, hammer-hammer,
dow-hammer): overlapping trade pairs and summed pairwise overlap
hours. Entry-context PnL: each trade bucketed by positions
already open at its entry (other trades with entry_t < this
entry_t < exit_t; simultaneous entries do not count as "already
open" — an inclusive same-timestamp count is reported as
sensitivity, since dow fires 3 coins at once).

Gate (fixed before running, haircut): PASS only if max
concurrency <= 4 AND >= 25% of window time flat. Rationale: 6 is
the structural max (2 underlyings x 3 coins); <= 4 means the
$60k base never needs all six sub-books funded at full size
simultaneously, and >= 25% flat means capital is idle often
enough that the base is not the binding constraint. Diagnostic
only; entry-context PnL is descriptive, not gated.

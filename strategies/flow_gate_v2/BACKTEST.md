# BACKTEST — flow_gate_v2 (weekly flow gate)

## Window

t in [1773525600000, 1796824800000) = **2026-03-14 22:00 UTC →
2026-12-09 14:00 UTC exclusive**. Candle cache:
`data/candles/{BTC,ETH,HYPE}_1h.csv` (BTC/ETH 6,472 bars,
HYPE 6,470). Flow z first non-NaN 2026-04-20 (all coins).
Sizing $10k/coin; house harness (`strategies/backtest.py`),
signals executed at the next bar's open; exits never gated.

## Cost models

* taker_11bp: 0.045% fee + 0.01% slippage per side.
* maker_haircut_9bp: 0.015% maker fee + 0.03%
  adverse-selection haircut per side.

## Results — maker-haircut 9bp (the gate's decision model)

### day_of_week_effect

| coin | ungated tr / net / PF | gated tr / net / PF | vetoed L/S |
|------|----------------------|---------------------|------------|
| BTC | 76 / $1,462.73 / 1.39 | 32 / $506.76 / 1.35 | 23 / 22 |
| ETH | 76 / $3,535.59 / 2.07 | 35 / $532.60 / 1.39 | 21 / 21 |
| HYPE | 76 / $1,567.52 / 1.41 | 31 / $1,828.64 / 2.34 | 25 / 21 |
| **combined** | **228 / $6,565.85 / 1.61** | **98 / $2,868.00 / 1.69** | **130 trades** |

### hammer

| coin | ungated tr / net / PF | gated tr / net / PF | vetoed L/S |
|------|----------------------|---------------------|------------|
| BTC | 37 / $254.66 / 1.12 | 25 / $517.35 / 1.38 | 13 / 2 |
| ETH | 41 / $2,695.32 / 2.20 | 17 / $495.30 / 1.54 | 25 / 5 |
| HYPE | 42 / $651.25 / 1.32 | 18 / −$144.74 / 0.86 | 21 / 5 |
| **combined** | **120 / $3,601.24 / 1.56** | **60 / $867.90 / 1.26** | **60 trades** |

### Combined (both strategies — the gate verdict)

| cost model | ungated | gated |
|------------|---------|-------|
| taker 11bp | 348 tr, net $9,560.37, PF 1.55, WR 43.1% | 158 tr, net $3,477.27, PF 1.46, WR 44.9% |
| **maker haircut 9bp** | **348 tr, net $10,167.09, PF 1.59** | **158 tr, net $3,735.90, PF 1.50** |

## Verdict — FAIL

The gate rule (fixed a priori) required combined gated PF >
ungated PF **AND** combined gated net > ungated net under the
haircut model. Gated net is $6,431.19 lower and gated PF is
0.09 lower. **FAIL.**

What the table says: the weekly gate is not a filter, it is a
blunt veto — it removes 190 of 348 trades (55%) and with them
most of the edge. It helps in 2 of 6 cells (dow HYPE:
$1,567.52 → $1,828.64, PF 1.41 → 2.34; hammer BTC: $254.66 →
$517.35, PF 1.12 → 1.38) but destroys the two biggest
winners (dow ETH $3,535.59 → $532.60; hammer ETH $2,695.32 →
$495.30) and flips hammer HYPE negative. The dow-only
combined PF improves (1.61 → 1.69) while its net collapses
($6,565.85 → $2,868.00) — the gate keeps a higher win rate
on a much smaller, less profitable book. That is not an edge.

Together with batch 59's daily result (dow +$6,166 → −$288),
both cross-sectional variants are now falsified on this
window. The ledger's review #7 hypothesis — flow predicts at
seconds horizons, so the slow aggregate might carry signal —
does not survive contact with 1h-bar entries: the top-15
vaults' weekly flow direction does not discriminate winning
from losing dow/hammer entries. No threshold or window tuning
was attempted; the verdict stands as computed.

## Robustness note

Two earlier runs of this backtest used partial increments
(3 wallets missing under urllib, recovered only in run 3 via
the curl fallback). All three runs produced byte-identical
gated numbers: zero signals fired on Dec 9 in any book, so
the Dec 8–9 flow values could not have changed any gate
decision in-window. Run 3's increment is complete (918 fills,
no errors), and the verdict is identical — the FAIL does not
depend on the fetch gaps.

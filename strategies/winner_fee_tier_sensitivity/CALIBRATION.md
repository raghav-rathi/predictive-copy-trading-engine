# winner_fee_tier_sensitivity — Calibration (batch 76)

## Question
The ledger's binding lesson is fees: ~11bp taker round trip vs
~1-3bp gross edge killed the 1h TA program. Batch 63 put the
pooled dow+hammer cost breakeven at 47.47bp. How does the pooled
book degrade across round-trip cost tiers — 3bp (maker naive),
9bp (haircut base), 11bp (taker), 15bp, 20bp, 30bp — and where
exactly is breakeven on the current window? If real execution
costs land well above the modelled 9bp, does the book survive?

## Gate (pre-registered, haircut 9bp RT base, before running)
PASS iff pooled net > $0 at 15bp round-trip cost (i.e. the book
survives costs ~1.7x the haircut model / ~1.4x taker).
FAIL means the edge is too thin to absorb realistic cost
slippage. Fails closed if <30 pooled trades. Threshold fixed
before any batch-76 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 75 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798207200000). Tier adjustment per trade from
the 9bp base: net(tier) = net_pnl - (tier_bp - 9)/10000 *
qty * entry_px. Report pooled net / PF / expectancy / win rate
per tier and breakeven bp = 9 + 10000 * total_net /
total_notional. Diagnostic only, same trades; counted print is
the dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). The tier sweep is a linear fee overlay:
it does not model fills changing with cost tier (maker adverse
selection, missed fills, queue position) or sizing feedback.
Notional uses entry price only; actual fees also touch exit
notional, so implied base bp is reported for honesty. Breakeven
is a statement about this realised sample, not a guarantee.
The 15bp bar is a judgement call fixed a priori.

Result: PASS — pooled net at 15bp RT +$7,619.88 > $0; breakeven 41.02bp. See BACKTEST.md.

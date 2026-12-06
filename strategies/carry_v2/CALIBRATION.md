# Carry v2 — Calibration

Every threshold, why it is what it is, and what is NOT modelled.
All values were fixed a priori from the research note and the
ledger experiment spec — none were tuned to this window's PnL.

## Thresholds

| Parameter | Value | Why |
|---|---|---|
| Gate: trailing-24h mean funding | > 0.0025%/hr | 2× the Hyperliquid funding baseline interest component (0.00125%/hr ≈ 10.95% APR, per pandabull/underhyper). The carry only enters when funding runs at twice the structural rate — persistence, not a one-hour spike. The 24h mean IS the sustained condition: a single hot hour cannot pass it. |
| Gate window | 24h | One full funding day; short enough to catch a regime, long enough to reject spikes. |
| Ranking metric | 7d (168h) mean funding | Same as the v1 farm; picks the persistently hottest coin among gated candidates and drives rotation. |
| Minimum hold | 168h (7 days) | Ledger exp. #1 spec. Keeps the maker execution honest: a carry that churns daily pays taker costs in practice. Also matches the research review's "~7-day hold" for funding carry. |
| Maker fee / slippage | 0.00015 / 0.00005 per side | Hyperliquid base maker fee 0.015%/side; 0.5bp slippage for a post-only fill near touch. |
| IOC-cap fallback fraction | 20% of leg volume at taker (0.00045 fee + 0.0001 slippage) | ASSUMPTION, not a measurement. Prices adverse selection / non-fill risk of ALO orders instead of pretending every post-only order fills at the maker rate. Blended leg cost = 0.8×0.00020 + 0.2×0.00055 = 0.00027. |
| Open/close cost | $5.40 (2 legs × $10k × 0.00027) | Short perp + long spot. |
| Switch cost | $10.80 (4 legs) | Close old pair + open new pair. |
| Rotation rule | (cand 7d − inc 7d) × 168h × $10k > 2 × $10.80 = $21.60 | The candidate must beat the incumbent by >0.0013%/hr (≈11.26 APY points) over the 7-day horizon. The 2× multiple prices that a switch pays rotation cost twice over (exit + re-entry friction plus the new leg's own adverse selection). No rotation fired in the window — the bar is deliberately high. |
| Exit rule | Held coin's trailing-24h mean < 0 (after min hold) | The short perp now PAYS funding; the carry has inverted. Exit at 0 rather than at the gate level avoids whipsawing out on every dip below 0.0025%/hr while the position still earns. |
| Notional | $10,000 fixed, no compounding | Same as the v1 farm and the batch harness; APR = net/$10k annualised over window hours. |
| Gate (ledger exp. #1) | Net APR > 4.5% after all modelled costs | Result: 2.05% → FAIL. |

## Cost impact of the IOC-fallback assumption

Pure-maker (0% fallback) leg cost would be 0.00020 → open/close
$4.00, switch $8.00. At the realised 2 opens + 2 closes, fees
would be $16.00 instead of $21.60, net $39.25, APR 2.39% — still
below the 4.5% gate. The fallback assumption costs $5.60 in this
window and does not change the verdict. At 100% taker fallback
the same 4 events would cost $44.00 and the carry would be net
+$11.25 (0.68% APR): the execution assumption matters at the
margin, but no plausible execution model rescues this window —
the binding constraint is the gate keeping the book flat 80% of
the time in a compressed-funding regime.

## What is NOT modelled (upper-bound caveats)

- **Predicted-funding agreement.** Implemented in gate.py
  (`check_predicted_agreement`, live `predictedFunding`
  endpoint) and unit-tested on mocked responses, but NO
  historical predicted-funding series exists, so the backtest
  validates persistence + rotation + maker costs WITHOUT it.
  Live paper entries would be stricter; the backtest APR is an
  upper bound on this axis.
- **Spot-leg borrow/custody costs.** Same as batch 55: the long
  spot leg is assumed free to hold. Real financing (borrow,
  custody, exchange withdrawal/deposit friction) reduces the
  APR below 2.05%.
- **Basis risk.** The short perp and long spot can diverge
  (funding is the only modelled cash flow); a basis blowout is
  not in the simulation.
- **Liquidation / ADL risk.** One-leg liquidation or auto-
  deleveraging of the short perp while the spot leg stays open
  is the real tail risk of this trade (research review §5) and
  is not costed here. The ≤2× perp leverage / wide margin
  buffer guidance from the review is a live-paper rule, not a
  backtest input.
- **Maker fill uncertainty beyond the 20% fallback.** The
  fallback is an assumption; real ALO fill rates on HYPE (the
  only coin that fired) are unmeasured here.

## What was NOT tuned

The gate (0.0025%/hr), the 24h/7d windows, the 168h hold, the
2× rotation multiple, and the 20% fallback fraction were all
set before the backtest ran. The gate fired on only 74/1,440
hours and the result is a FAIL — reported as-is, not repaired
by lowering the gate. Lowering the gate to chase this window's
PnL would be per-batch parameter tuning (failure taxonomy).

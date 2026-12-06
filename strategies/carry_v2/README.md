# Carry v2 — Maker-Executed, Persistence-Gated Funding Carry

Batch 57, ledger experiment #1. Market-neutral funding carry
(short perp + long spot, $10,000 fixed notional, no compounding),
built on the batch 55 funding farm
(`strategies/delta_neutral_funding_farm/`) with three new legs:
a persistence gate, maker-first execution with an IOC-cap
fallback, and a minimum 7-day hold.

## Mechanism

Funding is a structural payment, not a prediction: when a perp's
funding rate is positive, longs pay shorts every hour. The carry
holds **short perp + long spot** on ONE coin at a time, so it
earns +notional × funding_rate per hour while its price exposure
is (in theory) delta-neutral. The v1 farm entered whenever a
coin's 7d average funding was positive and ranked top; carry v2
enters only when funding is **persistently high** — the
trailing-24h mean above 0.0025%/hr — so it sits out the long
stretches of thin, sub-baseline funding that dominated the
Dec 2026 crash regime.

## Rules

**Gate (gate.py).** Enter a coin only when its trailing-24h mean
funding rate > **0.0025%/hr** sustained (the 24h mean IS the
sustained condition). If several coins pass, take the one with
the highest 7d average funding. BTC and ETH never passed the
gate once in the 60-day window; HYPE passed for 74 hours.

**Predicted-funding agreement (gate.py, LIVE-ONLY).**
`check_predicted_agreement()` requires the live Hyperliquid
`predictedFunding` rate to be positive (same sign as the
realised rate) before an entry. **There is no historical
predicted-funding series, so the backtest validates persistence
+ rotation + maker costs WITHOUT this leg** — it is implemented,
unit-tested on mocked responses, and never called by the
backtest. Live paper entries would be stricter than the
backtest, so the backtest APR is an upper bound on this axis.

**Execution (execution.py).** ALO (post-only / maker) on both
legs: maker fee 0.00015/side + 0.00005 slippage/side. IOC-cap
fallback: 20% of leg volume is assumed to fall back to taker
(0.00045 fee + 0.0001 slippage). Blended leg cost 0.00027 →
open/close $5.40 (2 legs), switch $10.80 (4 legs).

**Minimum hold.** 7 days (168h) after any open/switch before a
close or switch is allowed — a carry that churns daily is a
taker strategy wearing a maker costume.

**Rotation.** Rotate only when
(candidate 7d avg − incumbent 7d avg) × 168h × $10,000 >
2 × $10.80 = $21.60 (a >0.0013%/hr gap). No rotation fired in
the window.

**Exit.** Close to flat when the held coin's trailing-24h mean
funding turns negative (the short perp now PAYS funding) and
the minimum hold has elapsed.

## Backtest result (60-day window, 2026-10-07 → 2026-12-06)

| Metric | Value |
|---|---|
| Funding earned (gross) | $55.25 |
| Fees | $21.60 |
| Net $ | $33.65 |
| APR | **2.05%** |
| Switches | 0 |
| Opens / closes | 2 / 2 |
| Hours invested | 290 / 1,440 (20.1%) |

**GATE: FAIL** — net APR 2.05% < 4.5% threshold. The gate kept
the book flat 80% of the window (funding simply was not
persistently high in this regime), and the two HYPE holds that
did fire earned $55.25 gross against $21.60 of entry/exit
costs. Full numbers in BACKTEST.md; every threshold and caveat
in CALIBRATION.md.

## Sources

- Pandabull, "Hyperliquid delta-neutral backtest funding strategy":
  https://www.pandabull.io/insights/read/hyperliquid-delta-neutral-backtest-funding-strategy
- UnderHyper funding data:
  https://underhyper.com/data/funding/
- Funding baseline: 10.95% APR ≈ 0.00125%/hr interest component.
  The v2 gate at 0.0025%/hr is **2× that baseline** — the carry
  only enters when funding runs at twice the structural rate.
- Structural pattern: batch 55 `delta_neutral_funding_farm`
  (funding accrues first to the held coin each bar; decisions
  applied end-of-bar; sign: rate > 0 means longs pay shorts).

## Files

- `gate.py` — persistence gate + live-only predicted-funding check
- `execution.py` — ALO cost model, rotation rule, minimum hold
- `backtest.py` — signal state machine + funding-accrual simulation
- `run_backtest.py` — `python3 strategies/carry_v2/run_backtest.py`
- `test_carry_v2.py` — 29 network-free unit tests
- `BACKTEST.md` — real backtest numbers; `CALIBRATION.md` — thresholds

## Upper-bound caveats (same as batch 55)

Spot-leg borrow/custody costs and basis risk are NOT modelled.
The 2.05% APR is an upper bound: a real deployment pays spot
financing, faces liquidation/ADL risk on one leg, and would
additionally filter entries through the predicted-funding leg.

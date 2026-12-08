# Carry v3 — Maker-Executed, Strict-Gated Funding Carry

Batch 59, ledger experiment #1. Market-neutral funding carry
(short perp + long spot, $10,000 fixed notional, no compounding),
built on batch 57's carry_v2 with a STRICTER gate. v2 FAILED:
net +$33.65 on $10,000, APR 2.05% vs the 4.5% gate (HYPE only;
BTC/ETH never fired). v3 tests whether a stricter gate clears
it — it does not just re-run v2.

## Mechanism

Funding is a structural payment, not a prediction: when a perp's
funding rate is positive, longs pay shorts every hour. The carry
holds **short perp + long spot** on ONE coin at a time, so it
earns +notional × funding_rate per hour while its price exposure
is (in theory) delta-neutral. v2 entered whenever a coin's
trailing-24h mean funding was above 0.0025%/hr — even while
funding was falling off a cliff. v3 adds a second leg: the
**current hour's funding rate must exceed the trailing-24h
mean**, so entry waits for the rate to confirm the mean (rising
funding regime, not a decaying one).

## Rules

**Gate (gate.py).** Enter a coin only when BOTH hold: its
trailing-24h mean funding rate > **0.0025%/hr** sustained, AND
its current hour's funding rate > that trailing-24h mean. If
several coins pass, take the one with the highest 7d average
funding. The strict gate fired on only 25 hours in the 60-day
window (v2's mean-only gate: 74) — and both opens still fired
at the same timestamps as v2's, because the first gated hour of
each HYPE regime was already a rising hour.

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

**Rotation.** Switch coins only when the replacement's expected
APR beats the incumbent's by more than **2× the rotation
cost** — the $10.80 switch cost over a 168h hold is a 5.63%
APR drag, so the bar is **11.26 APR points** (numerically the
same bar as v2's dollar rule, restated in APR space). No
rotation fired in the window.

**Exit.** Close to flat when the held coin's trailing-24h mean
funding turns negative (the short perp now PAYS funding) and
the minimum hold has elapsed.

## Backtest result (60-day window, 2026-10-09 → 2026-12-08)

| Metric | Value |
|---|---|
| Funding earned (gross) | $59.33 |
| Fees | $21.60 |
| Net $ | $37.73 |
| APR | **2.30%** |
| Switches | 0 |
| Opens / closes | 2 / 2 |
| Hours invested | 338 / 1,440 (23.5%) |

**GATE: FAIL** — net APR 2.30% < 4.5% threshold. The stricter
gate answered its question: rising-funding confirmation does
not unlock the gate in this regime. Per-coin: HYPE only —
338h, $59.33 gross, 3.61% gross APR; BTC and ETH never fired.

**Sensitivities (same events, re-priced):** pure maker (0%
fallback) → net $43.33, APR 2.64%; all taker (100% fallback)
→ net $15.33, APR 0.93%. No execution model clears the gate —
the shortfall is the regime, not execution. Full numbers in
BACKTEST.md; every threshold and caveat in CALIBRATION.md.

## Sources

- Pandabull, "Hyperliquid delta-neutral backtest funding strategy":
  https://www.pandabull.io/insights/read/hyperliquid-delta-neutral-backtest-funding-strategy
- UnderHyper funding data:
  https://underhyper.com/data/funding/
- Funding baseline: 10.95% APR ≈ 0.00125%/hr interest component.
  The v3 gate at 0.0025%/hr is **2× that baseline** — the carry
  only enters when funding runs at twice the structural rate.
- Structural pattern: batch 55 `delta_neutral_funding_farm`
  (funding accrues first to the held coin each bar; decisions
  applied end-of-bar; sign: rate > 0 means longs pay shorts).

## Files

- `gate.py` — strict gate (24h mean + rising confirmation) + live-only predicted-funding check
- `execution.py` — ALO cost model, APR-space rotation rule, minimum hold, sensitivities
- `backtest.py` — signal state machine + funding-accrual simulation (cost-model parameter for sensitivities)
- `run_backtest.py` — `python3 strategies/carry_v3/run_backtest.py`
- `test_carry_v3.py` — 36 network-free unit tests
- `results.json` — machine-readable backtest results
- `BACKTEST.md` — real backtest numbers; `CALIBRATION.md` — thresholds

## Upper-bound caveats (same as batch 55)

Spot-leg borrow/custody costs and basis risk are NOT modelled.
The 2.30% APR is an upper bound: a real deployment pays spot
financing, faces liquidation/ADL risk on one leg, and would
additionally filter entries through the predicted-funding leg.

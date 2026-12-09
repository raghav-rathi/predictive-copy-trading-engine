# Carry v4 — Regime-Triggered Funding Carry (Honest Spot-Leg Costs)

Batch 60, ledger experiment #1. Carry v2 (2.05% APR) and v3
(2.30% APR) both failed the 4.5% gate because the REGIME, not
the gate, is the shortfall — v3's strict gate sat flat 76.5% of
its window in a compressed-funding regime. v4 stops re-running
stricter gates on the same regime and tests the trigger the
independent Dec 4, 2026 measurement says flips the trade
(https://www.lzwjava.com/funding-carry-trade-analysis-en): HYPE's
30-day mean funding was 8.5% → net 6.2% maker-only, and the
mania/cascade regimes that clear the gate are the ones where the
trailing-30d mean funding runs above 25% APR-equivalent with more
than 80% of hours positive — a few weeks a year.

**Result: FAIL (regime shortfall).** The trigger never fired on
any coin in the 90-day window (or in the 60-day falsification
window): the highest trailing-30d mean funding observed was
HYPE at 12.61% APR — half the 25% band. 0 hours deployed,
$0.00 funding, $0.00 fees, net $0.00. The mania regime the
trigger is built for did not occur in either window.

## Mechanism

Funding is a structural payment, not a prediction: when a perp's
funding rate is positive, longs pay shorts every hour. The carry
holds **short perp + long spot** on a deployed coin, earning
+notional × funding_rate per hour while delta-neutral (in theory).
v4 deploys EACH coin INDEPENDENTLY on its own daily regime
trigger — unlike v2/v3, which held one coin at a time chosen by
7d-average funding.

**Trigger (evaluated daily at 00:00 UTC, on trailing-720h stats
through that bar).** Deploy a coin only when BOTH hold:

* trailing-30d mean funding beyond **±25% APR-equivalent**
  (2.8539e-05/hr), AND
* **> 80%** of the trailing 720 hours on the same side
  (positive for standard, negative for reverse).

Direction follows the sign of the trailing-30d mean: positive →
standard (short perp + long spot, earns +rate); negative →
reverse (long perp + short spot, earns −rate). A live Nov 21,
2026 snapshot (https://hyperliquidguide.com/guides/trading/
hyperliquid-funding-rate-arbitrage) shows most markets resting
at exactly 0.00125%/hr = 10.95% APR (the interest component) and
SOL at −12.39% APR — both far inside the ±25% band, which is
why the trigger is expected to stay flat in ordinary regimes.

## Rules

**Universe.** BTC / ETH / HYPE / SOL. SOL funding is fetched
live from the Hyperliquid `fundingHistory` endpoint (1-day
chunks, floored to hour-open ms) and cached to
`sol_funding_1h.csv` next to this module; BTC/ETH/HYPE come
from the repo's `data/funding/` cache.

**Honest spot-leg cost model (the v4 delta on costs).** v2/v3
APRs were UPPER BOUNDS because spot costs were never modelled.
v4 models both legs at maker rates, from the Nov 21 snapshot:
spot maker **4.0bp** + perp maker **1.5bp** = **5.5bp per leg
change** → open/close **$5.50**, switch **$11.00** (11bp
maker-only round trip). No IOC/taker fallback fraction in the
primary model: a maker order that does not fill is a missed
deployment, not a taker fill. The spot-free sensitivity
(perp-maker only, $1.50 open/close) re-prices the same events
and quantifies exactly what the spot leg costs.

**Minimum hold.** 7 days (168h) after any open/switch before a
close or switch is allowed.

**Exit.** Close to flat when the held coin's trigger turns off
(30d mean back inside the ±25% band, or the same-side share
below 80%) and the minimum hold has elapsed.

**Direction flip.** Switch standard ↔ reverse only when the
opposite trigger is ON and the APR gap clears the 2× rotation
cost bar (11.47 APR points) — in practice the bar always clears
once the trigger flips (the gap is 2 × |mean| APR), so the
trigger is the binding condition.

## Backtest result (90-day window, 2026-09-10 → 2026-12-09)

| Coin | 30d-mean APR max | 30d-mean APR min | max +share | max −share | trigger days | hours deployed | net $ | net APR |
|---|---|---|---|---|---|---|---|---|
| BTC | 9.78% | 6.48% | 0.97 | 0.19 | 0 / 0 | 0 | $0.00 | 0.00% |
| ETH | 10.19% | 3.76% | 0.96 | 0.26 | 0 / 0 | 0 | $0.00 | 0.00% |
| HYPE | 12.61% | 8.35% | 0.94 | 0.12 | 0 / 0 | 0 | $0.00 | 0.00% |
| SOL | 8.68% | 1.28% | 0.93 | 0.38 | 0 / 0 | 0 | $0.00 | 0.00% |

**GATE: FAIL** — no coin clears the 4.5% net-APR gate after all
modelled costs; no coin deployed at all. The falsification
window (v3's window, 2026-10-09 → 2026-12-08) is identical: 0
trigger days on every coin, 0 hours deployed. The trigger is
stricter than the regime that produced v3's (already failing)
2.30% APR — it sacrifices even that small carry and only fires
in mania regimes absent from both windows. Full numbers in
BACKTEST.md; every threshold and caveat in CALIBRATION.md.

## Sources

- LZW Java, "Funding Carry Trade Analysis" (Dec 4, 2026):
  https://www.lzwjava.com/funding-carry-trade-analysis-en —
  HYPE 30d mean funding 8.5% → net 6.2% maker-only; the
  >25% / >80%-positive trigger.
- Hyperliquid Guide, "Funding Rate Arbitrage" (live Nov 21,
  2026 snapshot): https://hyperliquidguide.com/guides/trading/
  hyperliquid-funding-rate-arbitrage — most markets at
  0.00125%/hr = 10.95% APR, SOL −12.39% APR; spot maker 4.0bp
  vs perp maker 1.5bp.
- Funding baseline: 10.95% APR ≈ 0.00125%/hr interest component
  (pandabull / underhyper, as in v3).

## Files

- `funding.py` — fundingHistory fetch (SOL, curl transport,
  1-day chunks) + repo-cache loads + hourly frame + trigger
  columns
- `trigger.py` — the ±25% APR / >80% regime trigger, both
  directions, + trigger stats
- `execution.py` — honest spot+perp maker cost model, min hold,
  flip bar, spot-free sensitivity
- `backtest.py` — per-coin independent deployment state machine
  (daily decisions) + funding-accrual simulation
- `run_backtest.py` — `python3 -m strategies.carry_v4.run_backtest`
  (main 90d window + v3-window falsification check)
- `test_carry_v4.py` — 30 network-free unit tests
- `sol_funding_1h.csv` — cached SOL funding, 2026-08-10 14:00 →
  2026-12-09 13:00 UTC (2,904 rows)
- `results.json` — machine-readable backtest results
- `BACKTEST.md` — the real backtest numbers; `CALIBRATION.md` —
  thresholds

## Upper-bound caveats

Reverse deployments (long perp + short spot) would require
shorting spot, whose borrow cost is NOT modelled — reverse
results are reported as an upper bound and are never
gate-eligible. No reverse deployment occurred in either window,
so the caveat does not affect this run's verdict. Maker fills
are assumed to succeed; a failed maker fill is a missed
deployment (not priced). Basis risk, liquidation/ADL risk on
one leg, and predicted-funding agreement are not modelled.

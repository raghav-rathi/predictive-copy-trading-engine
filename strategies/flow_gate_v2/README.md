# Flow Gate v2 — weekly cross-sectional top-wallet flow gate

Batch 60, 2026-12-09. Batch 59's DAILY flow gate failed: the
daily cross-sectional top-wallet flow z destroyed
`day_of_week_effect` (+$6,166 → −$288) and halved `hammer`.
The ledger's research review #7 proposed "the daily/weekly
cross-sectional version (aggregate top-wallet flow per coin)"
— the daily version is now falsified, so this package tests
the **weekly** version, with nothing else changed: same
15-vault universe, same fill-signing rules (dir-first,
batch-58-corrected), same gate rule (longs only when weekly
flow z > 0, shorts only when z < 0), same window extended by
one day, same cost models.

## How to run it

From the repo root:

```bash
python3 strategies/flow_gate_v2/run_backtest_v2.py
```

This fetches the increment fills [Dec 8 00:00, Dec 9 14:00)
for the 15 vault wallets, rebuilds Dec 8 as a full day,
merges into batch 59's cached daily flows (read-only source),
builds the weekly flows + z-scores, saves
`weekly_flows.json`, and runs gated vs ungated for both
strategies under both cost models. `--use-cache` reuses
`weekly_flows.json` instead of fetching.

## Verdict — FAIL

Gate rule (fixed a priori): PASS only if the COMBINED (both
strategies, all coins) gated book beats the ungated book on
BOTH net PnL and profit factor under the maker-haircut model.

| cost model | ungated net / PF | gated net / PF | verdict |
|------------|------------------|----------------|---------|
| taker 11bp | $9,560.37 / 1.55 (348 tr) | $3,477.27 / 1.46 (158 tr) | FAIL |
| **maker haircut 9bp** | **$10,167.09 / 1.59 (348 tr)** | **$3,735.90 / 1.50 (158 tr)** | **FAIL** |

The weekly aggregation does **not** rescue the gate — it
confirms the daily verdict: top-wallet flow predicts at
seconds horizons, not 1h-bar horizons. The gate vetoes 190
of 348 trades and throws away most of the edge along with the
churn. No threshold or window tuning was attempted; the
verdict stands as computed.

Per-strategy (haircut model): dow gated $2,868.00 / PF 1.69
vs ungated $6,565.85 / PF 1.61 (PF up, net down — fails the
AND rule); hammer gated $867.90 / PF 1.26 vs ungated
$3,601.24 / PF 1.56 (both down). The gate helps in 2 of 6
cells (dow HYPE, hammer BTC) and destroys the two biggest
winners (dow ETH $3,535.59 → $532.60, hammer ETH $2,695.32 →
$495.30). See `BACKTEST.md` for the full table.

## Fetch notes (honest)

The egress proxy truncates large `userFillsByTime` responses
intermittently (urllib `IncompleteRead`, once HTTP 429). The
increment fetch failed for Queen [Bee], AIQuantPulse, Ultron
(and pakhom on one run) under urllib; the runner retries once
via urllib and then falls back to a curl transport
(`flow_weekly.fetch_fills_paged_curl`), which returned the
identical payloads complete. A curl fallback bug found during
this run — a 429 error object parsed as "0 fills, success" —
was fixed (`curl -f` + non-list responses recorded as failed
chunks) and is covered by a regression test. Final increment:
918 fills (256 tracked, 0 unsigned, 662 untracked coins),
all 15 wallets clean, no errors. Two earlier runs with
partial increments produced byte-identical gate numbers —
zero signals fired on Dec 9 in any book, so the increment
gaps could not have changed any gate decision; the verdict
is robust to them.

## Files

* `flow_weekly.py` — weekly aggregation, z-scores, increment
  fetch/merge, curl fallback transport.
* `gate_weekly.py` — the gate (delegates to batch 59's rule).
* `run_backtest_v2.py` — gated-vs-ungated runner + verdict.
* `weekly_flows.json` — daily + weekly flows, z, fetch log.
* `results.json` — full gated/ungated tables + verdict.
* `test_flow_gate_v2.py` — 11 synthetic-data unit tests.

Paper/backtest only. Nothing here touches live execution.

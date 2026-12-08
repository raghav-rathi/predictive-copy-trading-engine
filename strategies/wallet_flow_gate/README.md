# wallet_flow_gate — Daily top-wallet flow as a gate on directional entries

Batch 59. Ledger research review #7: order-flow imbalance predicts at
seconds horizons — the wrong fight for this machine as a taker. The
daily cross-sectional version (aggregate top-wallet flow per coin) is
latency-insensitive, so it is worth testing as a gate on the two
registry winners, `day_of_week_effect` and `hammer`.

## Mechanism

For each coin-day, aggregate signed net flow = Σ `sign × px × sz`
over the 15 vault wallets' fills
(`strategies/markout_universe/vault_targets.json`), normalized as a
z-score against the trailing 30 days:

    z(D) = (F(D−1) − mean(F[D−31:D−2])) / std(F[D−31:D−2])

The last COMPLETED day's flow (D−1), against the 30 days before it —
so the gate value is known at any hour of the signal day, no
lookahead. Sign is dir-first (batch-58-corrected: side "A" = ask /
taker-sell; see `flow.py`).

Gate rule (fixed a priori, threshold 0, never tuned): take
`day_of_week_effect` / `hammer` LONG entries only when the coin's
flow z > 0, SHORT entries only when z < 0; entries vetoed otherwise.
Exits are never gated — open positions keep their risk exits.

## Result: FAIL — do not ship the gate

| strategy | cost | ungated | gated | Δ net |
|----------|------|---------|-------|------:|
| day_of_week_effect | taker 11bp | 228 tr, +$6,166.41, PF 1.56 | 109 tr, −$287.57, PF 0.95 | −$6,453.98 |
| day_of_week_effect | maker 9bp | 228 tr, +$6,565.85, PF 1.61 | 109 tr, −$123.60, PF 0.98 | −$6,689.45 |
| hammer | taker 11bp | 119 tr, +$3,505.18, PF 1.55 | 59 tr, +$1,857.71, PF 1.53 | −$1,647.47 |
| hammer | maker 9bp | 119 tr, +$3,712.15, PF 1.59 | 59 tr, +$1,955.29, PF 1.57 | −$1,756.86 |

The gate vetoes the winning legs on dow (turns +$6,166 negative) and
for hammer only halves frequency with PF unchanged — it cuts
frequency without adding edge. Same conclusion under both cost
models, on all three coins. A warmup-pass decomposition shows the
verdict does not depend on the 31-day NaN-z warmup (see BACKTEST.md).
Do not tune the threshold to rescue it.

Side result: ungated on the extended window (through 2026-12-08),
both registry winners stay green out-of-sample — dow +$6,166 vs
batch 49's +$5,064; hammer +$3,505 vs batch 52's +$3,665.

## Files

* `flow.py` — vault list, live `userFillsByTime` fetch (10-day
  chunks, subdivision at the 2,000-fill cap, 25-min timebox),
  signed-notional aggregation, flow z-scores, JSON persistence.
* `gate.py` — vetoes entries against the flow z; exits untouched.
* `run_backtest.py` — gated vs ungated × 2 strategies × 3 coins ×
  2 cost models. `--use-cache` reuses `daily_flows.json`.
* `test_wallet_flow_gate.py` — 16 unit tests, synthetic data only
  (no network, pass with HOME pointed at an empty dir).
* `daily_flows.json` — fetched daily flows + counts + fetch log
  (186,927 fills, 0 errors, 0 truncations).
* `results.json`, `BACKTEST.md`, `CALIBRATION.md` — numbers, tables,
  and the fixed-a-priori design record.

## Reproduce

    python3 strategies/wallet_flow_gate/run_backtest.py [--use-cache]
    python3 -m unittest discover -s strategies/wallet_flow_gate -t . -v

Paper only. No live orders anywhere in this package.

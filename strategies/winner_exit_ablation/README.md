# winner_exit_ablation (batch 63)

Exit attribution audit of the registry winners
(`day_of_week_effect` + `hammer`): ablate each exit component one
at a time vs the full baseline, maker-haircut 9bp RT costs.

- **(a) no hard stop** — initial 2xATR stop removed
  (`stop_atr_mult=1000`, `risk_frac` scaled ×500 so position
  sizing is numerically identical; the harness sizes off stop
  distance, so unscaled removal would confound exits with
  sizing). Chandelier trail remains.
- **(b) no chandelier** — `trail_atr_mult=None`.
- **(c) no ATR target** — identity check: both winners already
  ship `target_atr_mult=None`, so this must (and does) reproduce
  baseline exactly. It carries no information.
- **(d) signal-exit only** — stop, trail, target and max-hold
  all off; only the strategies' own exit signals close trades.
- Diagnostic `signal_plus_maxhold` (not gated) separates weak
  signal exits from stuck-position occupancy in (d).

Gate pre-registered in `CALIBRATION.md`: PASS (exits not
load-bearing) only if every ablation (a)–(d) stays net-positive
combined. **Result: PASS** — but the splits matter: removing the
hard stop *improves* net, the chandelier is load-bearing for
hammer only, and signal-only exits keep the sign while wrecking
the risk profile. Details in `BACKTEST.md` / `results.json`.

Window: t in [1773525600000, 1797084000000) (2026-03-14 22:00 UTC
→ 2026-12-12 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE,
$10k/coin per underlying, funding off, paper only.

Run: `python3 strategies/winner_exit_ablation/run_winner_exit_ablation.py`
Tests: `python3 -m unittest strategies.winner_exit_ablation.test_winner_exit_ablation`

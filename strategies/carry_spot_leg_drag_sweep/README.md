# carry_spot_leg_drag_sweep (batch 79)

FAIL — the always-on basket carry does not survive spot
drag 1pp above the assumed 2%/yr at the ledger gate. Full
window, 9bp RT: net APR 7.25% at 0% drag, 5.25% at the
assumed 2%, 4.25% at 3%, 2.25% at 5% (taker 11bp ~0.03pp
lower throughout; APR affine in drag, slope -1 verified).
Breakeven drag vs the 4.5% gate: 2.75%/yr — only 0.75pp
of headroom over the unmeasured 2% assumption. Breakeven
vs zero: 7.25%/yr (extrapolated). Per coin at 2% drag:
BTC 4.13% (gate breakeven drag 1.63%), ETH 4.02% (1.52%),
HYPE 7.60% (5.10%) — the basket clears the gate only
because HYPE subsidises two sub-gate legs.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/carry_spot_leg_drag_sweep/run_carry_spot_leg_drag_sweep.py
python3 -m unittest discover -s strategies/carry_spot_leg_drag_sweep -t .
```

Paper only, no network in tests or runner (local CSVs).

# winner_atr_stop_sweep (batch 66)

stop_atr_mult sweep {0.75, 1.0, 1.25, 1.5, 2.0}x of the 2.0xATR
baseline, both underlyings, everything else identical (haircut
9bp primary; baseline 354 trades +$10,555.77 PF 1.60).

Verdict: **FAIL** — no non-baseline cell clears net +10% AND
PF +0.05. Tighter (1.5xATR) nets slightly more (+$10,942.25,
+3.7%) at worse PF (1.48) and deeper maxDD (-4.0%); wider stops
raise PF (1.69 at 2.5xATR) and shallow maxDD but net falls
monotonically (sizing shrinks with stop distance). 2.0xATR sits
near the net/PF sweet spot; keep it. In-sample sweep — best-cell
margins are winner's-curse biased regardless. See
CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_atr_stop_sweep/run_winner_atr_stop_sweep.py
python3 -m unittest strategies.winner_atr_stop_sweep.test_winner_atr_stop_sweep
```

Paper only, no network in tests or runner (local candle CSVs).

# winner_take_profit_overlay (batch 66)

Fixed take-profit overlay (50/75/100/150bp) on the pooled
dow+hammer book (haircut 9bp primary; baseline 354 trades
+$10,555.77 PF 1.60 — unchanged from batch 65, the extra day
closed no new trades). Motivated by batch 64: 70.2% of losers
were once +50bp.

Verdict: **FAIL, decisively** — every TP cell destroys net.
Best cell (150bp): +$4,478.82 PF 1.29, delta -$6,076.95,
194 trades altered, 91 winners truncated vs 47 losers rescued.
50bp rescues 139 losers and lifts win% to 82.5 but truncates
136 winners: net +$2,275.37. The book's edge lives in winners
running far past any fixed TP; rescuing losers at +50bp cannot
pay for capping them. No TP overlay. See CALIBRATION.md /
BACKTEST.md.

```bash
python3 strategies/winner_take_profit_overlay/run_winner_take_profit_overlay.py
python3 -m unittest strategies.winner_take_profit_overlay.test_winner_take_profit_overlay
```

Paper only, no network in tests or runner (local candle CSVs).

# volatility_regime_gate (batch 62)

Regime-conditional audit of the registry winners
(`day_of_week_effect` + `hammer`): do they earn in quiet or in
violent tape, and does standing aside in high volatility improve
the book?

- **Regime** — ATR%(14) = Wilder ATR(14)/close × 100, classified
  per coin against its own EXPANDING median (causal, no
  lookahead). Low = ATR% ≤ expanding median on the signal bar
  (the last completed bar before entry executes at the next
  open); high otherwise.
- **Diagnostic split** — ungated closed trades bucketed by entry
  regime: expectancy / PF / net in low- vs high-vol entries.
  Buckets partition the ungated book; diagnostic only, never
  double-counted.
- **Gated book** — real rerun with entry signals masked to
  low-vol bars (exits untouched). Occupancy and sizing
  re-compound, so it is not identical to the low-vol slice.

Gate pre-registered in `CALIBRATION.md`: PASS only if gated
expectancy > ungated expectancy AND gated retains ≥ 50% of
ungated net with ≥ 40% of ungated trades (maker-haircut 9bp RT).
Reported two-sided: if high-vol entries are actually better,
that is the finding and the gate fails — no flipping the gate
direction after seeing numbers. Results in `BACKTEST.md` /
`results.json`.

Window: t in [1773525600000, 1796997600000) (2026-03-14 22:00 UTC →
2026-12-11 14:00 UTC excl.), Hyperliquid 1h BTC/ETH/HYPE, $10k/coin
per underlying, funding off, paper only.

Run: `python3 strategies/volatility_regime_gate/run_volatility_regime_gate.py`
Tests: `python3 -m unittest discover -s strategies/volatility_regime_gate -t .`

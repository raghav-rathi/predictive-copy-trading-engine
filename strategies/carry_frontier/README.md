# carry_frontier (batch 61)

Frontier/falsification scan for funding carry: trailing-30d mean
funding thresholds 5/10/15/20/25/30% APR-equiv. × positivity
50/65/80%, BTC/ETH/HYPE, full fixed window, $10k notional,
11bp honest maker RT per deployment episode.

Gate: any cell > 4.5% net APR on **total** capital with >= 30
deployed days. Result: PASS only at 5% (near-always-on; in-sample
selection if adopted) — selective triggers fail. See
CALIBRATION.md (gate + caveats) and BACKTEST.md (numbers).
Basis risk unmodelled: APRs are upper bounds.

```bash
python3 strategies/carry_frontier/run_frontier.py   # writes results.json
python3 -m unittest strategies.carry_frontier.test_carry_frontier
```

Paper only; no network in tests; no live orders.

# carry_deployment (batch 62)

Deployment-risk audit of ALWAYS-ON delta-neutral funding carry
(short perp + long spot, $10k/coin), after batch 61's
`carry_frontier` falsified selective triggers and left always-on
as the only deployment shape that cleared in-window.

Per coin (BTC/ETH/HYPE) and equal-weight basket over
t in [1773525600000, 1796997600000) (6,520h): gross funding APR,
11bp maker round trip amortised, net APR under spot-leg drag
0%/2%/5%, negative-funding episodes (longest streak, worst
rolling 7d/30d), ±2%/±5% perp-spot basis-shock PnL on $10k, and
liquidation buffer / APR-on-total-capital at 1x and 2x perp
leverage.

Gate (pre-registered, CALIBRATION.md): PASS only if basket net
APR > 4.5% after 2% spot drag AND worst rolling-30d net funding
> -1% of capital. **Result: PASS** (5.18% and -0.063%) — at
upper-bound accounting; realised spot basis PnL is unmodelled
and APR on total deployed capital (spot + margin) is 2.59% at
1x / 3.45% at 2x. See BACKTEST.md.

Run: `python3 strategies/carry_deployment/run_carry_deployment.py`
(repo-relative paths; writes results.json). Tests:
`python3 -m unittest strategies.carry_deployment.test_carry_deployment`
(synthetic, no network/data). Paper only; no live orders.

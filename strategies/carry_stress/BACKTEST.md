# Backtest — carry_stress (batch 63)

Funding window [1773525600000, 1796997600000) (batch-62 window;
cache ends 2026-12-11 13:00 UTC, stated, not mixed with the
Dec-12 candle window), 6520h, $10k notional, 11bp RT once.
Full numbers in results.json. Net APR %:

## Basket scenarios
| Scenario | Net APR | Net $ |
|---|---|---|
| Base, 2% drag (replication) | 5.18 | $385.64 |
| Base, 5% drag | 2.18 | $162.35 |
| Funding ×0.5, 2% drag | 1.52 | $112.89 |
| **Funding ×0.5, 5% drag (gate)** | **-1.48** | **-$110.40** |
| Funding ×0, 2% drag | -2.15 | -$159.86 |
| Flip positive hours only, 2% | -10.31 | -$767.55 |
| Flip best-30d episode, 2% | 2.86 | $212.80 |
| Full sign flip, 2% | -9.48 | -$705.36 |
| Monthly rotation (+~9 RT), 2% | 3.86 | $287.39 |
| Weekly rotation (+~39 RT), 2% | -0.54 | -$40.09 |
| Taker-exit shock (+11bp), 2% | 5.03 | $374.64 |

## Per coin (base 2% / gate-stressed)
BTC 3.98% / -2.08%; ETH 3.95% / -2.10%; HYPE 7.61% / -0.27%.
Even HYPE fails the combined stress; basket is not saved by
diversification because the stress is common-factor (drag).

## Half split @2% drag (net APR)
Basket first 3.74% → second 6.33%; BTC 1.83→5.84; ETH
2.49→5.12; HYPE 6.89→8.02. Carry strengthened through the
window — the 5.18% is not a decaying early-window artifact,
but it also means the print leans on the recent regime.

## Gate
FAIL: stressed APR -1.48% ≯ 0; replication +0.001pp ✓.

## Reading
The deployment case is thin: ~5% APR on notional (~2.6% on
total capital at 1x, batch 62) with no margin for combined
funding decay + real spot costs, and weekly rotation — the
natural response to funding regime shifts — erases it via the
same fee math that killed the TA program. Deployment, if ever,
must be set-and-forget with genuinely cheap spot leg; any
active rotation needs maker execution proven first. Upper-bound
accounting caveats from batch 62 stand.

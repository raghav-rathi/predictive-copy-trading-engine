# winner_equity_curve_gate — backtest (batch 66)

Window t in [1773525600000, 1797343200000). Pooled dow+hammer,
haircut 9bp RT primary (taker 11bp sensitivity below).
Primary rule pre-registered: at each entry, trailing realized
net of last 20 candidate trades closed before entry (shadow
book, exit_t <= entry_t), skip if < 0, inactive until 20
closed. Diagnostic partition — skipping does not resize later
trades; dow 3-coin clusters share one gate decision.

## Haircut

| Book | Trades | Net | Expectancy | PF | Max DD (trade-level) |
|---|---|---|---|---|---|
| Ungated | 354 | +$10,555.77 | $29.82 | 1.60 | $2,057.28 |
| Gated (trailing-20 shadow) | 258 taken / 96 skipped | +$7,425.09 | $28.78 | 1.59 | $1,084.97 |
| Skipped trades alone | 96 | +$3,130.69 | $32.61 | 1.63 | — |
| Sens. trailing-10 | 230 taken | +$5,288.90 | $23.00 | 1.44 | $1,513.36 |
| Sens. trailing-30 | 286 taken | +$6,507.34 | $22.75 | 1.47 | $1,599.49 |
| Taken-only pool (lockout check) | 81 taken | +$4,210.67 | $51.98 | 2.39 | $1,036.90 |

Retention 70.3%. The filter's premise fails in-sample:
recent realized form does not predict the next trades — the
skipped set has HIGHER expectancy than the taken set. Both
sensitivity windows are worse. Max DD halves, but that is
the mechanical effect of taking 27% fewer trades while
keeping 70% of net, not selection skill; net/DD actually
improves (5.13 -> 6.84) only because DD is path-sensitive
to which cluster losses get skipped.

Taken-only pool: locks out after 81 taken trades and never
reopens (273 candidates skipped) — its flattering exp/PF is
exactly the absorbing-state artefact CALIBRATION.md warned
about; it is not a deployable rule without shadow tracking.

## Taker sensitivity (11bp)

Ungated +$9,937.10 exp $28.07; gated-20 taken 258,
+$7,004.95 exp $27.15, retention 70.5%, max DD $1,104.80.
Same verdict.

## Gate

Pre-registered: gated expectancy > ungated AND retention
>= 50%. **FAIL**: $28.78 < $29.82; retention 70.3% passes.
Do not deploy an equity-curve overlay on this book; if DD
reduction is wanted, size down uniformly instead of
filtering — same DD cut without pretending to select.

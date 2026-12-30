# forward_paper_v23 — Calibration (batch 81)

## Question
Forward OOS day 23: strict trade-through paper continuation seeded read-only from v22.

## Gate (pre-registered, before running)
Harness integrity only: idempotent rerun, watermark monotonic, no lookahead. Thresholds not retuned after seeing results.

## Method
Seeded read-only from v22 state; 24 new bars/book; strict trade-through fills; 9bp maker-haircut RT.

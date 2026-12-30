# forward_paper_v23 — backtest (batch 81)

Day 23 (2026-12-29T14:00Z -> 2026-12-30T14:00Z): 144 bars processed, 0 fills added, 1 open position — hammer ETH long entry $1,534.20 (entry_t 1798578000000), MTM +$189.87 vs last close, not realised. Cumulative OOS: 20 trades, net -$1,551.43, PF 0.16, win 10.0% — unchanged. Harness gate PASS (idempotent, watermark monotonic), v22 seed read-only.
Verdict: silent on closes; the open ETH long is the first live MTM of size in days but counts for nothing until it closes under strict fills. No sizing up.

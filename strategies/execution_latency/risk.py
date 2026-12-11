"""Gate / budget constants for execution_latency (batch 62).

Question: is this VM's Hyperliquid REST latency small enough that
entry delay is a rounding error inside the 9bp maker-haircut
round-trip budget the forward book already charges?

Pre-registered gate: PASS iff median RTT < 500ms AND modelled
1s-delay entry cost < 3bp (worst coin, median 1h range). Paper /
measurement only — nothing here places orders.
"""

from __future__ import annotations

ENDPOINT = "https://api.hyperliquid.xyz/info"
PROBE_PAYLOAD = {"type": "allMids"}
MIN_SAMPLES = 30
DEFAULT_SAMPLES = 40
PROBE_TIMEOUT_S = 10.0
PROBE_PAUSE_S = 0.1

HAIRCUT_BUDGET_BP = 9.0          # maker-haircut round trip (forward book)
DELAYS_S = (0.25, 0.5, 1.0, 2.0)
GATE_MEDIAN_RTT_MS = 500.0
GATE_DELAY_S = 1.0
GATE_DELAY_COST_BP = 3.0

# Candle window for the range proxy (batch-62 common window).
WINDOW_START_MS = 1773525600000
WINDOW_END_MS = 1796997600000    # exclusive
COINS = ("BTC", "ETH", "HYPE")


def evaluate_gate(median_rtt_ms: float | None,
                  delay_cost_1s_bp: float | None) -> dict:
    """PASS/FAIL/PENDING. PENDING when no probe has been run —
    an offline run must never silently claim the gate."""
    if median_rtt_ms is None or delay_cost_1s_bp is None:
        return {"pass": None, "status": "PENDING_NO_PROBE",
                "median_rtt_ms": median_rtt_ms,
                "delay_cost_1s_bp": delay_cost_1s_bp,
                "thresholds": {"median_rtt_ms_lt": GATE_MEDIAN_RTT_MS,
                               "delay_cost_1s_bp_lt": GATE_DELAY_COST_BP}}
    ok = (median_rtt_ms < GATE_MEDIAN_RTT_MS
          and delay_cost_1s_bp < GATE_DELAY_COST_BP)
    return {"pass": bool(ok), "status": "PASS" if ok else "FAIL",
            "median_rtt_ms": median_rtt_ms,
            "delay_cost_1s_bp": delay_cost_1s_bp,
            "thresholds": {"median_rtt_ms_lt": GATE_MEDIAN_RTT_MS,
                           "delay_cost_1s_bp_lt": GATE_DELAY_COST_BP}}

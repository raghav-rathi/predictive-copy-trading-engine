"""Execution latency measurement (batch 62).

This VM's real Hyperliquid REST RTT (opt-in probe only) vs a
conservative Brownian delay-cost model from cached 1h ranges,
gated against the 9bp maker-haircut budget. Measurement only —
no orders, no signing, no credentials."""

from strategies.execution_latency.latency_core import (
    build_results, delay_cost_bp, delay_cost_table, percentile,
    probe_rtt, range_stats_bp, summarize_rtt,
)

__all__ = ["build_results", "delay_cost_bp", "delay_cost_table",
           "percentile", "probe_rtt", "range_stats_bp", "summarize_rtt"]

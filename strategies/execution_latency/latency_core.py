"""Core math + opt-in probe for execution_latency (batch 62).

Two halves:

1. Delay-cost model (offline, from cached 1h candles). Upper-bound
   proxy: assume Brownian price motion. For Brownian motion with
   per-second vol sigma, E[1h high-low range] = sqrt(8/pi)*sigma*
   sqrt(3600) and E|move over d seconds| = sqrt(2/pi)*sigma*sqrt(d),
   so E|move_d| = range_bp * 0.5 * sqrt(d/3600). We charge the FULL
   expected absolute move as entry-delay cost (adverse drift only
   would be ~half) — deliberately conservative. Range is the
   median 1h (h-l)/mid over the batch window, per coin; the gate
   uses the worst coin.

2. REST RTT probe (network, ONLY when explicitly invoked via the
   runner's --probe flag). POST {type: allMids} to
   https://api.hyperliquid.xyz/info on a keep-alive session (how a
   real client behaves; a fresh TLS handshake per request would
   measure handshake cost, not steady-state RTT — the first sample
   is flagged cold). This VM's egress goes through a proxy, so RTT
   includes that hop; it is this machine's real path, not a
   co-located measurement. REST info RTT is also NOT order-entry
   latency: signed /exchange POSTs and WebSocket feeds differ
   (WS would remove per-request HTTP overhead; signing adds local
   CPU). Treat the number as an upper-bound-ish proxy for the
   network leg only.

Paper/measurement only. No orders, no signing, no credentials.
"""

from __future__ import annotations

import csv
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from strategies.execution_latency import risk as RK

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data" / "candles"


# ---------------------------------------------------------------- math

def percentile(sorted_values: list[float], q: float) -> float:
    """Linear-interpolation percentile, q in [0, 100]."""
    if not sorted_values:
        raise ValueError("percentile of empty sample")
    if not 0.0 <= q <= 100.0:
        raise ValueError(f"q out of range: {q}")
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    rank = (q / 100.0) * (len(sorted_values) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return float(sorted_values[int(rank)])
    frac = rank - lo
    return float(sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac)


def summarize_rtt(samples_ms: list[float], failures: int = 0) -> dict:
    """Median/p90/p99 etc. p99 at n~40 is essentially the max —
    reported, but read it as 'worst observed', not a stable tail."""
    if not samples_ms:
        raise ValueError("no successful RTT samples")
    s = sorted(samples_ms)
    return {
        "n_samples": len(s),
        "failures": int(failures),
        "min_ms": s[0],
        "median_ms": percentile(s, 50),
        "mean_ms": statistics.fmean(s),
        "p90_ms": percentile(s, 90),
        "p99_ms": percentile(s, 99),
        "max_ms": s[-1],
        "cold_first_ms": float(samples_ms[0]),
        "median_warm_ms": percentile(sorted(samples_ms[1:]), 50)
        if len(samples_ms) > 1 else float(samples_ms[0]),
    }


def delay_cost_bp(range_bp: float, delay_s: float) -> float:
    """Conservative entry-delay cost: full E|move| over the delay,
    Brownian-scaled from the 1h range (see module docstring)."""
    if range_bp < 0 or delay_s < 0:
        raise ValueError("range_bp and delay_s must be >= 0")
    return range_bp * 0.5 * math.sqrt(delay_s / 3600.0)


def range_stats_bp(rows: list[dict]) -> dict:
    """Median/mean/p90 1h high-low range in bp from candle dicts."""
    ranges = []
    for r in rows:
        h, l = float(r["h"]), float(r["l"])
        mid = (h + l) / 2.0
        if mid > 0:
            ranges.append((h - l) / mid * 1e4)
    if not ranges:
        raise ValueError("no usable candle rows")
    s = sorted(ranges)
    return {"bars": len(s), "median_range_bp": percentile(s, 50),
            "mean_range_bp": statistics.fmean(s),
            "p90_range_bp": percentile(s, 90)}


def load_candles(coin: str, data_dir: str | Path = DATA_DIR,
                 start_ms: int = RK.WINDOW_START_MS,
                 end_ms: int = RK.WINDOW_END_MS) -> list[dict]:
    path = Path(data_dir) / f"{coin}_1h.csv"
    with open(path, newline="", encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh)
                if start_ms <= int(r["t"]) < end_ms]


def delay_cost_table(data_dir: str | Path = DATA_DIR) -> dict:
    """Per-coin range stats + delay costs; worst-coin 1s cost."""
    per_coin = {}
    for coin in RK.COINS:
        stats = range_stats_bp(load_candles(coin, data_dir))
        stats["delay_cost_bp"] = {
            f"{d:g}s": delay_cost_bp(stats["median_range_bp"], d)
            for d in RK.DELAYS_S}
        stats["delay_cost_bp_p90_range"] = {
            f"{d:g}s": delay_cost_bp(stats["p90_range_bp"], d)
            for d in RK.DELAYS_S}
        per_coin[coin] = stats
    worst_coin = max(per_coin,
                     key=lambda c: per_coin[c]["delay_cost_bp"]["1s"])
    return {"per_coin": per_coin, "worst_coin": worst_coin,
            "worst_1s_cost_bp": per_coin[worst_coin]["delay_cost_bp"]["1s"],
            "haircut_budget_bp": RK.HAIRCUT_BUDGET_BP}


# ---------------------------------------------------------------- probe

def probe_rtt(n_samples: int = RK.DEFAULT_SAMPLES,
              timeout_s: float = RK.PROBE_TIMEOUT_S,
              pause_s: float = RK.PROBE_PAUSE_S) -> dict:
    """Measure REST RTT. NETWORK — call only behind --probe.

    Keep-alive session via requests (imported lazily so offline
    runs/tests/CI never need it); falls back to urllib (fresh
    connection per sample, flagged in the result) if unavailable.
    """
    if n_samples < RK.MIN_SAMPLES:
        raise ValueError(f"n_samples {n_samples} < {RK.MIN_SAMPLES}")
    samples: list[float] = []
    failures = 0
    errors: list[str] = []
    transport = "requests_keepalive"
    try:
        import requests
    except ImportError:
        requests = None
        transport = "urllib_fresh_connection"
    session = requests.Session() if requests else None
    for i in range(n_samples):
        t0 = time.perf_counter()
        try:
            if session is not None:
                resp = session.post(RK.ENDPOINT, json=RK.PROBE_PAYLOAD,
                                    timeout=timeout_s)
                resp.raise_for_status()
                _ = resp.content
            else:
                import json as _json
                import urllib.request
                req = urllib.request.Request(
                    RK.ENDPOINT,
                    data=_json.dumps(RK.PROBE_PAYLOAD).encode(),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=timeout_s) as r:
                    _ = r.read()
            samples.append((time.perf_counter() - t0) * 1000.0)
        except Exception as exc:  # count, never crash the measurement
            failures += 1
            if len(errors) < 5:
                errors.append(f"{type(exc).__name__}: {exc}")
        if pause_s and i + 1 < n_samples:
            time.sleep(pause_s)
    summary = summarize_rtt(samples, failures)
    summary.update({
        "endpoint": RK.ENDPOINT,
        "payload": RK.PROBE_PAYLOAD,
        "transport": transport,
        "measured_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "samples_ms": [round(s, 2) for s in samples],
        "errors": errors,
        "caveats": [
            "VM egress is proxied; RTT includes the proxy hop.",
            "REST /info RTT != signed /exchange order latency; "
            "WebSocket would differ (no per-request HTTP overhead).",
            "p99 at this n is ~worst observed, not a stable tail.",
        ],
    })
    return summary


def build_results(probe: dict | None,
                  data_dir: str | Path = DATA_DIR) -> dict:
    """Assemble results.json content. probe=None => offline run,
    gate PENDING (never a silent pass)."""
    table = delay_cost_table(data_dir)
    median_rtt = probe["median_ms"] if probe else None
    gate = RK.evaluate_gate(median_rtt, table["worst_1s_cost_bp"])
    return {
        "unit": "execution_latency",
        "batch": 62,
        "window_ms": [RK.WINDOW_START_MS, RK.WINDOW_END_MS],
        "probe": probe,
        "delay_cost_model": {
            "formula": "cost_bp = median_1h_range_bp * 0.5 * sqrt(delay_s/3600)",
            "basis": "Brownian E|move| from 1h range, full move charged "
                     "(conservative upper-bound proxy)",
            **table,
        },
        "gate": gate,
    }

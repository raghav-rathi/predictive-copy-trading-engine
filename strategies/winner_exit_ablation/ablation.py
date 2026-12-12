"""Exit-component ablation core for the registry winners (batch 63).

Variants ablate one exit component at a time from the shipped
day_of_week_effect / hammer configs under maker-haircut 9bp RT
costs (volatility_regime_gate/risk.py). Gate pre-registered in
CALIBRATION.md: PASS only if every single ablation (a)-(d) stays
net-positive combined; baseline nonpositive fails closed.

Sizing note: the harness sizes off hard-stop distance, so removing
the stop widens stop_atr_mult to NO_STOP_MULT and scales risk_frac
in exact proportion, leaving the notional formula (incl. the
leverage cap) numerically identical at equal equity. Equity paths
diverge only through the exit rule under test. Paper only.
"""

from dataclasses import replace

import numpy as np
import pandas as pd

from strategies.volatility_regime_gate import risk as _gate_risk

START_MS = 1773525600000
END_MS = 1797084000000  # exclusive; last bar 2026-12-12 13:00 UTC
COINS = ["BTC", "ETH", "HYPE"]
UNDERLYINGS = ("day_of_week_effect", "hammer")

BASE_RISKS = {
    "day_of_week_effect": _gate_risk.RISK_DOWE_HAIRCUT,
    "hammer": _gate_risk.RISK_HAMMER_HAIRCUT,
}
WARMUPS = {
    "day_of_week_effect": _gate_risk.WARMUP_DOWE,
    "hammer": _gate_risk.WARMUP_HAMMER,
}

# Stop multiple so wide the initial stop can never print on 1h bars
# (1000xATR); paired with proportional risk_frac scaling (sizing
# identity, see module docstring).
NO_STOP_MULT = 1000.0

VARIANTS = (
    "baseline",
    "no_hard_stop",       # (a)
    "no_chandelier",      # (b)
    "no_atr_target",      # (c) identity: shipped target is already None
    "signal_exit_only",   # (d) stop+trail+target+max_hold all off
    "signal_plus_maxhold",  # diagnostic, not gated
)
GATED_ABLATIONS = ("no_hard_stop", "no_chandelier",
                   "no_atr_target", "signal_exit_only")


def _no_stop(risk):
    """Remove the initial hard stop, sizing held identical."""
    return replace(
        risk,
        stop_atr_mult=NO_STOP_MULT,
        risk_frac=risk.risk_frac * NO_STOP_MULT / risk.stop_atr_mult,
    )


def risk_for(slug: str, variant: str):
    """Underlying's haircut RiskConfig with one exit ablated."""
    base = BASE_RISKS[slug]
    if variant == "baseline":
        return base
    if variant == "no_hard_stop":
        return _no_stop(base)
    if variant == "no_chandelier":
        return replace(base, trail_atr_mult=None)
    if variant == "no_atr_target":
        return replace(base, target_atr_mult=None)
    if variant == "signal_exit_only":
        return replace(_no_stop(base), trail_atr_mult=None,
                       target_atr_mult=None, max_hold_bars=None)
    if variant == "signal_plus_maxhold":
        return replace(_no_stop(base), trail_atr_mult=None,
                       target_atr_mult=None)
    raise ValueError(f"unknown variant {variant!r}")


def notional_usd(risk, equity: float, atr_v: float, entry: float) -> float:
    """Harness sizing formula, for the sizing-identity test."""
    stop_dist = risk.stop_atr_mult * atr_v
    return min(equity * risk.risk_frac / (stop_dist / entry),
               equity * risk.max_leverage)


def trade_diagnostics(trades: pd.DataFrame) -> dict:
    """Exit-reason counts, mean hold, worst trade (may be empty).

    Harness labels chandelier exits "stop" (trail ratchets the stop
    price), so baseline stop counts mix hard-stop and trail exits.
    """
    if trades is None or len(trades) == 0:
        return {"exit_reasons": {}, "mean_hold_hours": 0.0,
                "worst_trade_usd": 0.0, "best_trade_usd": 0.0}
    reasons = trades["exit_reason"].value_counts()
    hold_h = (trades["exit_t"] - trades["entry_t"]) / 3_600_000.0
    return {
        "exit_reasons": {str(k): int(v) for k, v in reasons.items()},
        "mean_hold_hours": float(hold_h.mean()),
        "worst_trade_usd": float(trades["net_pnl"].min()),
        "best_trade_usd": float(trades["net_pnl"].max()),
    }


def evaluate_gate(combined_nets: dict) -> dict:
    """Pre-registered gate on combined net per variant.

    PASS iff baseline > 0 and every gated ablation net > 0.
    Also names the largest net drop vs baseline (load-bearing
    candidate) among the gated ablations.
    """
    baseline = combined_nets.get("baseline", 0.0)
    checks = {v: bool(combined_nets.get(v, 0.0) > 0)
              for v in GATED_ABLATIONS}
    drops = {v: float(baseline - combined_nets.get(v, 0.0))
             for v in GATED_ABLATIONS}
    worst = max(drops, key=drops.get) if drops else None
    return {
        "baseline_positive": bool(baseline > 0),
        "ablation_net_positive": checks,
        "net_drop_vs_baseline_usd": drops,
        "largest_drop_variant": worst,
        "sign_flips": [v for v in GATED_ABLATIONS if not checks[v]],
        "passes": bool(baseline > 0 and all(checks.values())),
    }


# Default spec risk: baseline haircut on day_of_week_effect.
RISK = BASE_RISKS["day_of_week_effect"]
WARMUP = max(WARMUPS.values())

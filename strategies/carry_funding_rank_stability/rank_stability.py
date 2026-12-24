"""Cross-coin funding-rank stability for carry rotation (batch 75).

Monthly rotation added +0.77pp in batch 64 and batch 71 found no
coin lead-lag. Rotation only pays if the coin ranking by funding
APR persists: here, daily mean funding per coin, trailing-7d APR
ranking vs (a) next day's leader (top-coin persistence) and
(b) next-7d APR ranking (Kendall tau over the 3-coin vector,
averaged over days). With 3 coins tau is coarse ({-1,-1/3,1/3,1})
— the mean over ~270 days is the statistic. Funding-income
diagnostic only; spot leg/drag not modelled. Gate in
CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import numpy as np

from strategies.carry_funding_rank_stability import risk as R
from strategies.carry_funding_rank_stability.funding_loader import load_aligned

__all__ = ["daily_means", "kendall_tau", "rank_stats",
           "run_audit", "summary_lines"]


def daily_means(t_ms, rates):
    """(day_starts, daily mean rate[n_days, n_coins]) full days only."""
    day = np.asarray(t_ms, dtype=np.int64) // 86_400_000
    rates = np.asarray(rates, dtype=float)
    days, out = [], []
    for d in np.unique(day):
        m = day == d
        if m.sum() >= 20:  # near-full day (cache edges dropped)
            days.append(int(d))
            out.append(rates[m].mean(axis=0))
    return np.array(days), np.array(out)


def kendall_tau(a, b):
    """Kendall tau between two equal-length vectors (no ties assumed
    beyond exact equality, which scores 0 for that pair)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = len(a)
    if n < 2:
        return None
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            s = np.sign(a[i] - a[j]) * np.sign(b[i] - b[j])
            if s > 0:
                conc += 1
            elif s < 0:
                disc += 1
    total = n * (n - 1) / 2
    return (conc - disc) / total


def rank_stats(daily, roll=R.ROLL_DAYS):
    """Persistence + tau from daily mean rates [n_days, n_coins]."""
    daily = np.asarray(daily, dtype=float)
    n_days = len(daily)
    if n_days < 2 * roll + 1:
        return {"days": int(n_days), "top_persistence": None,
                "mean_tau": None, "observations": 0}
    trail = np.array([daily[i - roll:i].mean(axis=0)
                      for i in range(roll, n_days - roll)])
    nxt_day = daily[roll:n_days - roll]
    nxt_week = np.array([daily[i:i + roll].mean(axis=0)
                         for i in range(roll, n_days - roll)])
    persist = float((trail.argmax(axis=1)
                     == nxt_day.argmax(axis=1)).mean())
    taus = [kendall_tau(trail[i], nxt_week[i])
            for i in range(len(trail))]
    return {"days": int(n_days), "observations": int(len(trail)),
            "top_persistence": persist,
            "mean_tau": float(np.mean(taus)),
            "tau_positive_share": float(np.mean([t > 0 for t in taus])),
            "leader_share": {R.COINS[j]: float(
                (trail.argmax(axis=1) == j).mean())
                for j in range(daily.shape[1])}}


def run_audit(funding_dir=None):
    t, rates = load_aligned(R.COINS, funding_dir)
    days, daily = daily_means(t, rates)
    stats = rank_stats(daily)
    basket_rate = rates.mean(axis=1)
    passes = bool(stats["top_persistence"] is not None
                  and stats["top_persistence"]
                  >= R.GATE_MIN_TOP_PERSISTENCE
                  and stats["mean_tau"] is not None
                  and stats["mean_tau"] >= R.GATE_MIN_MEAN_TAU)
    gate = {"top_persistence": stats["top_persistence"],
            "mean_tau": stats["mean_tau"],
            "min_top_persistence": R.GATE_MIN_TOP_PERSISTENCE,
            "min_mean_tau": R.GATE_MIN_MEAN_TAU,
            "hours": int(len(t)), "passes": passes}
    return {"window": {"start_ms": R.WINDOW_START_MS,
                       "end_ms": R.WINDOW_END_MS},
            "hours": int(len(t)), "roll_days": R.ROLL_DAYS,
            "rank_stats": stats,
            "basket_apr_pct": float(basket_rate.mean()
                                    * R.HOURS_PER_YEAR * 100.0),
            "basket_net_income_usd":
                float(basket_rate.sum() * R.NOTIONAL_USD * len(R.COINS)),
            "gate": gate,
            "verdict": "PASS" if passes else "FAIL"}


def summary_lines(res):
    s = res["rank_stats"]
    def f(v):
        return "n/a" if v is None else f"{v:.3f}"
    leaders = " ".join(f"{c}={v:.1%}"
                       for c, v in s.get("leader_share", {}).items())
    return [f"RANK days={s['days']} obs={s['observations']} "
            f"topPersistence={f(s['top_persistence'])} "
            f"meanTau={f(s['mean_tau'])} "
            f"tauPosShare={f(s.get('tau_positive_share'))} "
            f"leaders[{leaders}] basketAPR={res['basket_apr_pct']:.2f}%"]

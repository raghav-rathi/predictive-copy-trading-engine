"""Entry-signal coincidence between dow and hammer (batch 67).

Signal sets are (coin, t) entry-signal bars (long_entry or
short_entry, counted once per strategy). A pooled trade is
overlapped if its entry_t coincides with the OTHER strategy's
entry signal on the same coin; a signal-bar-aligned variant
(other signal at entry_t - 1h, since the harness executes the
previous bar's signal) is reported alongside. Gate pre-registered
in CALIBRATION.md. Paper only.
"""

from __future__ import annotations

import pandas as pd

from strategies.dow_hammer_signal_overlap import risk as R
from strategies.winner_coin_split.coin_split import profit_factor

__all__ = ["analyze", "signal_sets", "summary_lines"]

HOUR_MS = 3_600_000
A, B = "day_of_week_effect", "hammer"


def signal_sets(frames: dict) -> dict:
    """frames: {(slug, coin): df[t, long_entry, short_entry]}.

    Returns {slug: {"any": {(coin,t)}, "long": ..., "short": ...}}.
    """
    out = {}
    for (slug, coin), df in frames.items():
        s = out.setdefault(slug, {"any": set(), "long": set(),
                                  "short": set()})
        t = df["t"].to_numpy()
        for side in ("long", "short"):
            col = f"{side}_entry"
            if col in df.columns:
                mask = df[col].fillna(False).astype(bool).to_numpy()
                s[side] |= {(coin, int(x)) for x in t[mask]}
        s["any"] |= s["long"] | s["short"]
    return out


def _overlap_stats(sets: dict, coin=None) -> dict:
    def filt(s):
        return {x for x in s if coin is None or x[0] == coin}
    a_any, b_any = filt(sets[A]["any"]), filt(sets[B]["any"])
    inter = a_any & b_any
    union = a_any | b_any
    total = len(a_any) + len(b_any)
    same_side = sum(len(filt(sets[A][side]) & filt(sets[B][side]))
                    for side in ("long", "short"))
    opp_side = (len(filt(sets[A]["long"]) & filt(sets[B]["short"]))
                + len(filt(sets[A]["short"]) & filt(sets[B]["long"])))
    return {
        "dow_entry_signal_bars": len(a_any),
        "hammer_entry_signal_bars": len(b_any),
        "total_entry_signal_bars": total,
        "overlap_bars": len(inter),
        "overlap_pct_of_all_entry_signals": (
            100.0 * len(inter) / total if total else 0.0),
        "same_side_overlap": int(same_side),
        "opposite_side_overlap": int(opp_side),
        "jaccard": len(inter) / len(union) if union else 0.0,
    }


def _trade_split(tr: pd.DataFrame, mask) -> dict:
    out = {}
    for label, g in (("overlapped", tr[mask]),
                     ("non_overlapped", tr[~mask])):
        pnl = g["net_pnl"].to_numpy(float) if len(g) else []
        out[label] = {
            "trades": int(len(g)),
            "net_pnl_usd": float(g["net_pnl"].sum()) if len(g) else 0.0,
            "expectancy_usd": (float(g["net_pnl"].mean())
                               if len(g) else None),
            "win_rate": (float((g["net_pnl"] > 0).mean())
                         if len(g) else None),
            "profit_factor": profit_factor(pnl) if len(g) else None,
        }
    return out


def analyze(frames: dict, trades: pd.DataFrame) -> dict:
    sets = signal_sets(frames)
    if A not in sets or B not in sets:
        return {"gate": {"passes": False, "reason": "missing signals"}}
    overall = _overlap_stats(sets)
    coins = sorted({c for c, _ in sets[A]["any"] | sets[B]["any"]})
    per_coin = {c: _overlap_stats(sets, coin=c) for c in coins}

    tr = trades.copy().reset_index(drop=True)
    other = {A: B, B: A}

    def flags(offset_ms: int):
        any_flag, same_flag = [], []
        for row in tr.itertuples():
            o = sets[other[row.underlying]]
            key = (row.coin, int(row.entry_t) + offset_ms)
            any_flag.append(key in o["any"])
            same_flag.append(key in o[row.side])
        return pd.Series(any_flag, index=tr.index), pd.Series(
            same_flag, index=tr.index)

    if len(tr):
        lit_any, lit_same = flags(0)
        ali_any, ali_same = flags(-HOUR_MS)
    else:
        lit_any = lit_same = ali_any = ali_same = pd.Series(
            [], dtype=bool)
    literal = _trade_split(tr, lit_any) if len(tr) else _trade_split(
        tr.assign(net_pnl=[]), lit_any)
    literal["same_side_overlapped_trades"] = int(lit_same.sum())
    aligned = _trade_split(tr, ali_any)
    aligned["same_side_overlapped_trades"] = int(ali_same.sum())

    ov = literal["overlapped"]
    vacuous = ov["trades"] == 0
    gate = {
        "overlap_pct_of_all_entry_signals":
            overall["overlap_pct_of_all_entry_signals"],
        "max_overlap_pct": R.GATE_MAX_OVERLAP_PCT,
        "overlap_passes": bool(
            overall["overlap_pct_of_all_entry_signals"]
            < R.GATE_MAX_OVERLAP_PCT),
        "overlapped_trades": ov["trades"],
        "overlapped_expectancy_usd": ov["expectancy_usd"],
        "min_overlapped_expectancy_usd":
            R.GATE_MIN_OVERLAPPED_EXPECTANCY_USD,
        "expectancy_vacuous_pass": bool(vacuous),
        "expectancy_passes": bool(
            vacuous or ov["expectancy_usd"]
            >= R.GATE_MIN_OVERLAPPED_EXPECTANCY_USD),
    }
    gate["passes"] = bool(gate["overlap_passes"]
                          and gate["expectancy_passes"])
    return {
        "signals": overall,
        "signals_by_coin": per_coin,
        "trades_total": int(len(tr)),
        "literal_entry_t": literal,
        "signal_bar_aligned_entry_t_minus_1h": aligned,
        "gate": gate,
    }


def summary_lines(a: dict) -> list:
    s = a["signals"]
    lines = [
        f"OVERLAP dow_signals={s['dow_entry_signal_bars']} "
        f"hammer_signals={s['hammer_entry_signal_bars']} "
        f"overlap_bars={s['overlap_bars']} "
        f"overlap_pct={s['overlap_pct_of_all_entry_signals']:.3f}% "
        f"same_side={s['same_side_overlap']} "
        f"opposite_side={s['opposite_side_overlap']} "
        f"jaccard={s['jaccard']:.4f}"]
    for coin, c in a["signals_by_coin"].items():
        lines.append(
            f"OVERLAP {coin}: dow={c['dow_entry_signal_bars']} "
            f"hammer={c['hammer_entry_signal_bars']} "
            f"overlap={c['overlap_bars']} "
            f"({c['overlap_pct_of_all_entry_signals']:.3f}%) "
            f"jaccard={c['jaccard']:.4f}")
    for label in ("literal_entry_t",
                  "signal_bar_aligned_entry_t_minus_1h"):
        for part in ("overlapped", "non_overlapped"):
            g = a[label][part]
            exp = ("n/a" if g["expectancy_usd"] is None
                   else f"${g['expectancy_usd']:.2f}")
            lines.append(
                f"OVERLAP {label} {part}: trades={g['trades']} "
                f"net=${g['net_pnl_usd']:.2f} expectancy={exp} "
                f"PF={g['profit_factor']}")
        lines.append(
            f"OVERLAP {label} same_side_overlapped_trades="
            f"{a[label]['same_side_overlapped_trades']}")
    return lines

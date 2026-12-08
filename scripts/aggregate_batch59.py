#!/usr/bin/env python3
"""Aggregate batch-59 combined print from the units' result files.

Method (same as scripts/aggregate_batch58.py): combined counts only
NEW-trade logic, closed trades, on a realized basis.
- slow_copy_v3: FILLED trades only (431 of 2,095 attempted; missed
  trades have no PnL), follower_net_usd summed from the trade frame.
- fade_v3: win/loss dollar sums derived from its net + PF.
- carry_v3: 2 round trips, both funding-positive (wins only).
- wallet_flow_gate: GATED dow + hammer runs under the taker model
  (new filter logic on shipped strategies, same precedent as batch 57's
  cascade overlay); win/loss sums derived from net + PF.
- markout_1m: a persistence study, 0 trades — excluded.
- forward_graduation: replication of shipped strategies + an OOS day
  with 0 fills — excluded.
- execution_ab_v2: re-runs of shipped strategies — excluded.

No combined Sharpe/MaxDD: the books are heterogeneous ($1,000/trade
copy, $500/trade fade, $10k carry, $30k directional gated) with no
single combined curve.

Usage: python3 scripts/aggregate_batch59.py
"""

import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def _wl_from_net_pf(net, pf):
    """Win/loss dollar sums (net basis) from a unit's net + PF."""
    if pf == 0:
        return 0.0, abs(net)
    if net >= 0:
        losses = net / (pf - 1.0) if pf > 1.0 else 0.0
        wins = losses + net
    else:
        losses = -net / (1.0 - pf) if pf < 1.0 else 0.0
        wins = losses + net
    return wins, losses


def main():
    parts = []

    sc = _load("strategies/slow_copy_v3/backtest_results.json")
    filled = [t for t in sc["trades"] if t["status"] == "filled"]
    sc_wins = sum(t["follower_net_usd"] for t in filled if t["follower_net_usd"] > 0)
    sc_losses = -sum(t["follower_net_usd"] for t in filled if t["follower_net_usd"] < 0)
    # Book headline is the ledger's realized net (-$461.95). The filled
    # trade frame sums to -$380.80; the $81.15 gap is exit fees accrued
    # on the 541 open lots (541 x $0.15), counted as realized cost in
    # the book's ledger split. PF/WR use the filled frame.
    sc_net = sc["ledger_combined"]["realized_net_usd"]
    sc_fees = sc["ledger_combined"]["realized_fees_usd"]
    parts.append(("slow_copy_v3", len(filled), sc_net, sc_net + sc_fees,
                  sc_fees, sc_wins, sc_losses,
                  sum(1 for t in filled if t["follower_net_usd"] > 0)))

    fv = _load("strategies/fade_v3/results.json")["book"]
    fv_w, fv_l = _wl_from_net_pf(fv["net"], fv["profit_factor"])
    parts.append(("fade_v3", fv["n_trades"], fv["net"], fv["gross"],
                  fv["fees"], fv_w, fv_l, fv["wins"]))

    cv = _load("strategies/carry_v3/results.json")["blended_model"]
    parts.append(("carry_v3", cv["opens"], cv["net_usd"],
                  cv["funding_earned_usd"], cv["fees_usd"],
                  cv["net_usd"], 0.0, cv["opens"]))

    wf = _load("strategies/wallet_flow_gate/results.json")["combined"]
    for strat in ("day_of_week_effect", "hammer"):
        g = wf[strat]["taker_11bp"]["gated"]
        w, l = _wl_from_net_pf(g["net_pnl_usd"], g["profit_factor"])
        parts.append((f"wallet_flow_gate:{strat}", g["trades"],
                      g["net_pnl_usd"], g["gross_pnl_usd"],
                      g["total_fees_usd"], w, l,
                      round(g["trades"] * g["win_rate"])))

    trades = sum(p[1] for p in parts)
    net = sum(p[2] for p in parts)
    gross = sum(p[3] for p in parts)
    fees = sum(p[4] for p in parts)
    wins = sum(p[5] for p in parts)
    losses = sum(p[6] for p in parts)
    nwins = sum(p[7] for p in parts)
    pf = wins / losses if losses > 0 else float("inf")
    print("Batch 59 combined (new-trade logic only, closed trades):")
    for p in parts:
        print(f"  {p[0]:<32} tr={p[1]:>4} net=${p[2]:>10.2f} "
              f"gross=${p[3]:>10.2f} fees=${p[4]:>9.2f}")
    print(f"  {'COMBINED':<32} tr={trades:>4} net=${net:>10.2f} "
          f"gross=${gross:>10.2f} fees=${fees:>9.2f}")
    print(f"  PF={pf:.2f} win rate={nwins}/{trades}={100.0 * nwins / trades:.1f}% "
          f"per-trade=${net / trades:.2f}")
    print(json.dumps({
        "trades": trades, "net_usd": round(net, 2),
        "gross_usd": round(gross, 2), "fees_usd": round(fees, 2),
        "pf": round(pf, 2), "win_rate": round(nwins / trades, 4),
        "wins": nwins,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

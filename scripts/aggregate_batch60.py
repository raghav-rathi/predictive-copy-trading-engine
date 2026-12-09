#!/usr/bin/env python3
"""Aggregate batch-60 combined print from the units' result files.

Method (same as scripts/aggregate_batch59.py): combined counts only
NEW-trade logic, closed trades, on a realized basis.
- slow_copy_v4: FILLED trades only (999 of 2,135 in-scope round trips;
  missed trades have no PnL), follower_net_usd summed from the trade
  frame. Book headline is the ledger's realized net (-$6,880.81). The
  filled trade frame sums to -$6,794.71; the $86.10 gap is entry fees
  accrued on the 574 exit-missed open lots (574 x $0.15), counted as
  realized cost in the book's ledger split. PF/WR use the filled frame.
- fade_v4: book block as shipped (46,026 trades).
- maker_pullback: combined haircut model (primary) — new standalone
  strategy, 1,221 trades.
- cascade_filter_v2: dir3 variant (haircut) for dow + hammer — the
  gate-passing overlay on the registry winners (same precedent as
  batch 57's cascade overlay and batch 59's wallet_flow_gate). Only
  ONE overlay is counted: flow_gate_v2's gated run re-runs the SAME
  base dow+hammer trades under a different filter, so counting both
  would double-count them; flow_gate_v2's numbers live in its own
  unit and in the ledger losers.
- carry_v4: 0 deployments, $0.00 — trigger never fired.
- markout_v2: a persistence study, 0 trades — excluded.
- forward_paper_v2: OOS replay runner (1 fill, -$125.72) — excluded,
  same precedent as batch 58/59 (forward-paper fills are not batch
  trades); its outcome is reported separately in the summary.

No combined Sharpe/MaxDD: the books are heterogeneous ($1,000/trade
copy, $500/trade fade, $10k directional) with no single combined curve.

Usage: python3 scripts/aggregate_batch60.py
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

    sc = _load("strategies/slow_copy_v4/results.json")
    filled = [t for t in sc["trades"] if t.get("status") == "filled"]
    sc_wins = sum(t["follower_net_usd"] for t in filled
                  if t["follower_net_usd"] > 0)
    sc_losses = -sum(t["follower_net_usd"] for t in filled
                     if t["follower_net_usd"] < 0)
    sc_net = sc["ledger_combined"]["realized_net_usd"]
    sc_fees = sc["ledger_combined"]["total_fees_usd"]
    parts.append(("slow_copy_v4", len(filled), sc_net, sc_net + sc_fees,
                  sc_fees, sc_wins, sc_losses,
                  sum(1 for t in filled if t["follower_net_usd"] > 0)))

    fv = _load("strategies/fade_v4/results.json")["book"]
    fv_w, fv_l = _wl_from_net_pf(fv["net"], fv["profit_factor"])
    parts.append(("fade_v4", fv["n_trades"], fv["net"], fv["gross"],
                  fv["fees"], fv_w, fv_l, fv["wins"]))

    mp = _load("strategies/maker_pullback/results.json")["results"][
        "trade_through"]["combined"]["haircut"]
    mp_w, mp_l = _wl_from_net_pf(mp["net_pnl_usd"], mp["profit_factor"])
    parts.append(("maker_pullback", mp["trades"], mp["net_pnl_usd"],
                  mp["gross_pnl_usd"], mp["total_fees_usd"], mp_w, mp_l,
                  round(mp["trades"] * mp["win_rate"])))

    cf = _load("strategies/cascade_filter_v2/results.json")["results"][
        "haircut"]
    for strat in ("day_of_week_effect", "hammer"):
        g = cf[strat]["dir3"]["combined"]
        w, l = _wl_from_net_pf(g["net_pnl_usd"], g["profit_factor"])
        parts.append((f"cascade_filter_v2:{strat}", g["trades"],
                      g["net_pnl_usd"], g["gross_pnl_usd"],
                      g["total_fees_usd"], w, l,
                      round(g["trades"] * g["win_rate"])))

    cv = _load("strategies/carry_v4/results.json")
    parts.append(("carry_v4", 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0))

    trades = sum(p[1] for p in parts)
    net = sum(p[2] for p in parts)
    gross = sum(p[3] for p in parts)
    fees = sum(p[4] for p in parts)
    wins = sum(p[5] for p in parts)
    losses = sum(p[6] for p in parts)
    nwins = sum(p[7] for p in parts)
    pf = wins / losses if losses > 0 else float("inf")
    print("Batch 60 combined (new-trade logic only, closed trades):")
    for p in parts:
        print(f"  {p[0]:<32} tr={p[1]:>6} net=${p[2]:>11.2f} "
              f"gross=${p[3]:>11.2f} fees=${p[4]:>9.2f}")
    print(f"  {'COMBINED':<32} tr={trades:>6} net=${net:>11.2f} "
          f"gross=${gross:>11.2f} fees=${fees:>9.2f}")
    print(f"  PF={pf:.2f} win rate={nwins}/{trades}={100.0 * nwins / trades:.1f}% "
          f"per-trade=${net / trades:.2f}")


if __name__ == "__main__":
    main()

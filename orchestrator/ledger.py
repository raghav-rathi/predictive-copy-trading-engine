"""Experiment ledger: parse and append batch records in AGENTS.md.

Records live in the repo-root AGENTS.md as markdown blocks delimited by
HTML comments::

    <!-- experiment:start id=batch-57 -->
    batch: batch-57
    date: 2026-12-06
    commits: 50
    strategies: 8
    trades: 7809
    net_usd: -38150.17
    gross_usd: 8765.71
    fees_usd: 46915.87
    pf: 0.82
    winners: fourier_cycle, swing_index
    losers: williams_accumulation_distribution, arima_forecast
    verdict: Fee-story batch; two HYPE-driven winners.
    <!-- experiment:end -->

New records are inserted immediately before the marker line::

    <!-- experiment:append -->

Pure stdlib; no third-party dependencies.
"""

from __future__ import annotations

import re
from pathlib import Path

START_RE = re.compile(r"<!--\s*experiment:start\s+id=(?P<id>\S+)\s*-->")
END_MARKER = "<!-- experiment:end -->"
APPEND_MARKER = "<!-- experiment:append -->"

INT_KEYS = {"commits", "strategies", "trades"}
FLOAT_KEYS = {"net_usd", "gross_usd", "fees_usd", "pf"}

# Canonical field order used when writing a record block.
FIELD_ORDER = (
    "batch",
    "date",
    "commits",
    "strategies",
    "trades",
    "net_usd",
    "gross_usd",
    "fees_usd",
    "pf",
    "winners",
    "losers",
    "verdict",
)


def _coerce(key: str, value: str):
    """Convert numeric fields to int/float; leave everything else a string."""
    if key in INT_KEYS:
        try:
            return int(value)
        except ValueError:
            return value
    if key in FLOAT_KEYS:
        try:
            return float(value)
        except ValueError:
            return value
    return value


def parse_records(text: str) -> list[dict]:
    """Parse all experiment record blocks out of ledger markdown text.

    Returns a list of dicts in file order. Each dict carries an ``id`` key
    (from the start delimiter) plus every ``key: value`` line in the block,
    with numeric fields coerced to int/float.
    """
    records: list[dict] = []
    current: dict | None = None
    for line in text.splitlines():
        start = START_RE.search(line)
        if start:
            current = {"id": start.group("id")}
            continue
        if current is not None and END_MARKER in line:
            records.append(current)
            current = None
            continue
        if current is not None and ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if key:
                current[key] = _coerce(key, value)
    return records


def load_records(path) -> list[dict]:
    """Read a ledger file and parse its experiment records."""
    return parse_records(Path(path).read_text(encoding="utf-8"))


def format_record(record: dict) -> str:
    """Render a record dict as a delimited markdown block."""
    record_id = record.get("id") or record.get("batch") or "batch"
    lines = [f"<!-- experiment:start id={record_id} -->"]
    keys = [k for k in FIELD_ORDER if k in record]
    keys += [k for k in record if k not in FIELD_ORDER and k != "id"]
    for key in keys:
        lines.append(f"{key}: {record[key]}")
    lines.append(END_MARKER)
    return "\n".join(lines)


def append_record(path, record: dict) -> None:
    """Insert a formatted record block before the append marker in the file.

    The block is placed immediately above the ``<!-- experiment:append -->``
    marker line so records accumulate in chronological order. If the marker
    is absent, the block is appended at the end of the file.
    """
    ledger_path = Path(path)
    text = ledger_path.read_text(encoding="utf-8")
    block = format_record(record)
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if APPEND_MARKER in line:
            lines.insert(idx, block)
            ledger_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return
    if text and not text.endswith("\n"):
        text += "\n"
    ledger_path.write_text(text + block + "\n", encoding="utf-8")


def _split_names(field) -> list[str]:
    """Split a winners/losers field into bare strategy names.

    Entries are comma-separated and may carry annotations such as
    ``hammer +$3,665`` or ``hammer (+$3,665, PF 1.60)``; only the leading
    slug token of each entry is kept.
    """
    if not field:
        return []
    names = []
    for entry in str(field).split(","):
        match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9_\-]*)", entry)
        if match:
            names.append(match.group(1))
    return names


def summarize(records: list[dict]) -> dict:
    """Aggregate statistics over a list of parsed experiment records.

    Returns a dict with total batch count, total net PnL, total trades,
    the count of net-positive batches, the best and worst batch by net and
    by per-trade PnL, and per-strategy win/loss tallies parsed from the
    winners/losers fields.
    """
    total_net = 0.0
    total_trades = 0
    net_positive = 0
    best_net = worst_net = None
    best_pt = worst_pt = None
    tallies: dict[str, dict[str, int]] = {}

    for record in records:
        net = float(record.get("net_usd", 0) or 0)
        trades = int(record.get("trades", 0) or 0)
        total_net += net
        total_trades += trades
        if net > 0:
            net_positive += 1

        label = record.get("batch") or record.get("id")
        net_entry = {"batch": label, "net_usd": net}
        if best_net is None or net > best_net["net_usd"]:
            best_net = net_entry
        if worst_net is None or net < worst_net["net_usd"]:
            worst_net = net_entry

        if trades > 0:
            per_trade = net / trades
            pt_entry = {"batch": label, "per_trade_usd": per_trade}
            if best_pt is None or per_trade > best_pt["per_trade_usd"]:
                best_pt = pt_entry
            if worst_pt is None or per_trade < worst_pt["per_trade_usd"]:
                worst_pt = pt_entry

        for name in _split_names(record.get("winners")):
            tallies.setdefault(name, {"wins": 0, "losses": 0})["wins"] += 1
        for name in _split_names(record.get("losers")):
            tallies.setdefault(name, {"wins": 0, "losses": 0})["losses"] += 1

    return {
        "total_batches": len(records),
        "total_net_usd": total_net,
        "total_trades": total_trades,
        "net_positive_batches": net_positive,
        "best_batch_by_net": best_net,
        "worst_batch_by_net": worst_net,
        "best_batch_by_per_trade": best_pt,
        "worst_batch_by_per_trade": worst_pt,
        "strategy_tallies": tallies,
    }

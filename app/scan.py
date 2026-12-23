"""Scans every company at once with the SEC's frames data: one request returns one
figure for all filers."""
from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "industries.json"
MIN_PROFIT = 5e6
# Banks, insurers, brokers and lenders move customers' money through operating cash flow
LEFT_OUT = {"Financials"}
LEFT_OUT_INDUSTRIES = {"Mortgage REITs"}

ITEMS = {
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "receivables_up": ["IncreaseDecreaseInAccountsReceivable"],
    "inventory_up": ["IncreaseDecreaseInInventories"],
}


@lru_cache
def _industries():
    d = json.loads(DATA.read_text())
    return {int(k): d["names"][v] for k, v in d["companies"].items()}


def industry_of(cik: int) -> tuple[str | None, str | None]:
    return tuple(_industries().get(cik, (None, None)))


def covered(cik: int) -> bool:
    name, sector = industry_of(cik)
    return sector not in LEFT_OUT and name not in LEFT_OUT_INDUSTRIES


def scan_year(today: date | None = None) -> int:
    """The newest year for which nearly all annual reports are in."""
    today = today or date.today()
    return today.year - 1 if today.month >= 5 else today.year - 2


def merge(frames: list[list[dict]]) -> dict[int, dict]:
    """First tag that has the company wins."""
    out: dict[int, dict] = {}
    for rows in frames:
        for r in rows:
            out.setdefault(r["cik"], r)
    return out


def flag(now: dict[str, dict], before: dict[str, dict], tickers: dict[int, tuple[str, str]]) -> dict:
    """Companies that made a profit while operations, or operations after investment, used cash."""
    rows, checked = [], 0
    for cik, ni in now["net_income"].items():
        cfo = now["cfo"].get(cik)
        if cik not in tickers or not cfo or cfo["end"] != ni["end"] or not covered(cik):
            continue
        checked += 1
        if ni["val"] < MIN_PROFIT:
            continue

        def same(k):
            r = now[k].get(cik)
            return r["val"] if r and r["end"] == ni["end"] else None
        capex = same("capex")
        free = cfo["val"] - capex if capex is not None else None
        kind = "operations" if cfo["val"] < 0 else "investment" if free is not None and free < 0 else None
        if not kind:
            continue
        old_ni, old_cfo = before["net_income"].get(cik), before["cfo"].get(cik)
        used = {"Customers owe more": same("receivables_up") or 0, "More money in inventory": same("inventory_up") or 0}
        why, size = max(used.items(), key=lambda x: x[1])
        gap = ni["val"] - cfo["val"]
        reason = "Heavy investment" if kind == "investment" else why if size >= 0.25 * gap else "Other items"
        name, sector = industry_of(cik)
        ticker, title = tickers[cik]
        rows.append({"ticker": ticker, "name": title, "industry": name, "sector": sector, "end": ni["end"], "profit": ni["val"], "cfo": cfo["val"],
                     "free": free, "gap": gap, "kind": kind, "reason": reason,
                     "again": bool(kind == "operations" and old_cfo and old_ni and old_cfo["val"] < 0 < old_ni["val"])})
    rows.sort(key=lambda r: r["cfo"] if r["kind"] == "operations" else r["free"])
    return {"checked": checked, "rows": rows}

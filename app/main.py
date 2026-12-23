from __future__ import annotations

import asyncio
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import cash, scan
from .financials import NoAnnualData, build_years
from .sec import DEMO, ROOT, NotFound, SecClient, SecError, filing_url

sec = SecClient()
TICKER = re.compile(r"^[A-Z0-9][A-Z0-9\-]{0,8}$")


@asynccontextmanager
async def lifespan(_):
    yield
    await sec.close()


app = FastAPI(title="cashgap", lifespan=lifespan)


@app.middleware("http")
async def always_fresh(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache"
    return response


def http_error(e: Exception) -> HTTPException:
    return HTTPException(404 if isinstance(e, (NotFound, NoAnnualData)) else 502, str(e))


@app.get("/api/search")
async def search(q: str = ""):
    q = q.strip().upper()
    if not q:
        return []
    try:
        names = await sec.tickers()
    except SecError as e:
        raise http_error(e)
    hits = []
    for i, (t, row) in enumerate(names.items()):
        name = row["name"].upper()
        rank = 0 if t == q else 1 if t.startswith(q) else 2 if name.startswith(q) else 3 if f" {q}" in name else None
        if rank is not None:
            hits.append((rank, i, t, row))
    seen, out = set(), []
    for _, _, t, row in sorted(hits, key=lambda x: x[:2]):
        if row["cik"] not in seen:
            seen.add(row["cik"])
            out.append({"ticker": t, "name": row["name"]})
    return out[:8]


@app.get("/api/company/{ticker}")
async def company(ticker: str):
    ticker = ticker.strip().upper().replace(".", "-")
    if not TICKER.match(ticker):
        raise HTTPException(400, "That doesn't look like a ticker. Try something like LULU.")
    try:
        entry = (await sec.tickers()).get(ticker)
        if not entry:
            raise NotFound(f"{ticker} is not in the SEC's current ticker list.")
        facts = await sec.facts(entry["cik"])
        years = build_years(facts, 6)
    except (SecError, NoAnnualData) as e:
        raise http_error(e)
    name, sector = scan.industry_of(entry["cik"])
    y = years[-1]
    newest = y.items.get("net_income") or y.items.get("cfo")
    base = {"ticker": ticker, "name": facts.get("entityName") or entry["name"], "industry": name, "sector": sector, "demo": DEMO,
            "currency": y.currency, "label": y.label, "end": y.end.isoformat(),
            "filing": {"url": None if DEMO else filing_url(entry["cik"], newest.accn), "filed": newest.filed} if newest else None}
    if not scan.covered(entry["cik"]):
        return {**base, "covered": False}
    found = cash.signs(years)
    return {**base, "covered": True, "verdict": cash.verdict(years, found), "signs": found, "bridge": cash.bridge(y, years[-2] if len(years) > 1 else None),
            "ahead": cash.ahead(y), "levers": cash.levers(y),
            "years": [{"label": x.label, "profit": x.get("net_income"), "cfo": x.get("cfo"), "free": cash.fcf(x), "cash": cash.liquid(x), "cycle": cash.cycle(x)} for x in years]}


@app.get("/api/scan")
async def market():
    year = 2025 if DEMO else scan.scan_year()

    async def item(tags, y):
        return scan.merge(await asyncio.gather(*(sec.frame(t, f"CY{y}") for t in tags)))
    try:
        names = await sec.tickers()
        keys = list(scan.ITEMS)
        now = dict(zip(keys, await asyncio.gather(*(item(scan.ITEMS[k], year) for k in keys))))
        before = dict(zip(("net_income", "cfo"), await asyncio.gather(*(item(scan.ITEMS[k], year - 1) for k in ("net_income", "cfo")))))
    except SecError as e:
        raise http_error(e)
    tickers: dict[int, tuple[str, str]] = {}
    for t, row in names.items():
        tickers.setdefault(row["cik"], (t, row["name"]))
    if not now["cfo"]:
        raise HTTPException(502, "The SEC returned no figures for this year. Try again later.")
    return {"year": year, "demo": DEMO, "min_profit": scan.MIN_PROFIT, **scan.flag(now, before, tickers)}


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

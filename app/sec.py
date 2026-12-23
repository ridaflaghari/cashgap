"""SEC EDGAR client: free, no key, but it asks for a contact and limits request speed."""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
from pathlib import Path

import httpx

from .concepts import ALL_TAGS
from .financials import TAXONOMIES

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SETTINGS = Path.home() / ".cashgap" / "settings.env"  # outside the app folder, so updates keep it
SHARED = Path.home() / ".10k-lens" / "settings.env"  # reuses the contact saved by financetoday
DEMO = os.getenv("DEMO") == "1"
DAY = 86400
TAGS_ID = hashlib.sha1(",".join(sorted(ALL_TAGS)).encode()).hexdigest()[:8]  # new tags refresh old cache files
GAP = 0.13  # seconds between requests, under the SEC's 10 per second


def setting(name: str) -> str:
    """A setting from the environment, the user's settings file, or a sister app's."""
    value = os.getenv(name, "")
    for path in (SETTINGS, SHARED, ROOT / ".env"):
        if not value and path.exists():
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                if line.startswith(name + "="):
                    value = line.split("=", 1)[1].strip().strip('"')
    return value


def save_setting(name: str, value: str) -> None:
    lines = SETTINGS.read_text(encoding="utf-8-sig").splitlines() if SETTINGS.exists() else []
    lines = [x for x in lines if not x.startswith(name + "=")] + [f"{name}={value}"]
    SETTINGS.parent.mkdir(exist_ok=True)
    SETTINGS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    SETTINGS.chmod(0o600)


def contact() -> str:
    """Name and email for the SEC."""
    return setting("SEC_USER_AGENT")


class SecError(Exception):
    pass


class NotFound(SecError):
    pass


class SecClient:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._last = 0.0
        self._names: tuple[float, dict] | None = None
        self._http: httpx.AsyncClient | None = None

    async def close(self):
        if self._http:
            await self._http.aclose()

    async def _get(self, url: str) -> dict:
        agent = contact()
        if "@" not in agent:
            raise SecError("Your name and email are not set yet. Run start.bat (or python start.py) and it will ask for them. The SEC asks every tool to identify itself.")
        if self._http is None:
            self._http = httpx.AsyncClient(headers={"User-Agent": agent}, timeout=60)
        for attempt in range(3):
            async with self._lock:
                wait = GAP - (time.monotonic() - self._last)
                if wait > 0:
                    await asyncio.sleep(wait)
                self._last = time.monotonic()
            try:
                res = await self._http.get(url)
            except httpx.HTTPError as e:
                if attempt == 2:
                    raise SecError("Could not reach the SEC. Check your connection and try again.") from e
                await asyncio.sleep(1 + attempt)
                continue
            if res.status_code == 404:
                raise NotFound("The SEC has no data at this address.")
            if res.status_code in (429, 500, 502, 503) and attempt < 2:
                await asyncio.sleep(2 + attempt * 2)
                continue
            if res.status_code == 403:
                raise SecError("The SEC refused the request. Check SEC_USER_AGENT, or wait 10 minutes if you sent many requests.")
            if res.status_code != 200:
                raise SecError(f"The SEC returned an error ({res.status_code}). Try again shortly.")
            return res.json()
        raise SecError("The SEC is busy. Try again shortly.")

    async def _cached(self, name: str, url: str, trim, max_age=DAY) -> dict:
        if DEMO:
            path = ROOT / "demo" / "data" / f"{name}.json"
            if not path.exists():
                raise NotFound("Demo mode includes only two companies.")
            return json.loads(path.read_text())
        path = CACHE / (f"{name}-{TAGS_ID}.json" if name.startswith("facts") else f"{name}.json")
        if path.exists() and time.time() - path.stat().st_mtime < max_age:
            return json.loads(path.read_text())
        data = trim(await self._get(url))
        CACHE.mkdir(exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        tmp.replace(path)
        return data

    async def tickers(self) -> dict[str, dict]:
        if self._names is None or time.time() - self._names[0] > DAY:
            self._names = (time.time(), await self._tickers())
        return self._names[1]

    async def by_cik(self) -> dict[int, str]:
        """The main ticker for each company. The SEC lists it first."""
        out: dict[int, str] = {}
        for t, row in (await self.tickers()).items():
            out.setdefault(row["cik"], t)
        return out

    async def _tickers(self) -> dict[str, dict]:
        return await self._cached("tickers", "https://www.sec.gov/files/company_tickers.json",
                                  lambda d: {r["ticker"]: {"cik": r["cik_str"], "name": r["title"]} for r in d.values()})

    async def facts(self, cik: int) -> dict:
        def trim(d):  # full files run to several MB; keep only the tags used
            return {"entityName": d.get("entityName"),
                    "facts": {x: {t: body for t, body in d.get("facts", {}).get(x, {}).items() if t in ALL_TAGS}
                              for x in TAXONOMIES if x in d.get("facts", {})}}
        return await self._cached(f"facts-{cik}", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", trim)

    async def similar_tags(self, cik: int, words: tuple[str, ...], end: str) -> list[tuple[str, float]]:
        """Tags a company used for one year end whose name contains any of `words`."""
        raw = await self._get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
        out = []
        for taxonomy, tags in raw.get("facts", {}).items():
            for tag, body in tags.items():
                if any(w in tag for w in words):
                    vals = [r["val"] for r in body.get("units", {}).get("USD", [])
                            if r["end"] == end and r.get("form", "").startswith("10-K")]
                    if vals:
                        out.append((f"{taxonomy}:{tag}", max(vals, key=abs)))
        return sorted(out)

    async def frame(self, tag: str, period: str) -> list[dict]:
        """One figure for every company that reported it in a period."""
        def trim(d):
            return [{"cik": r["cik"], "end": r["end"], "val": r["val"]} for r in d.get("data", [])]
        try:
            return await self._cached(f"frame-{tag}-{period}", f"https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/{period}.json", trim, max_age=7 * DAY)
        except NotFound:
            return []


def filing_url(cik: int, accn: str | None) -> str | None:
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/{accn}-index.htm" if accn else None

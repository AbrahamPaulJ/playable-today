"""Historical Steam and GOG listing periods (eval run 4: past PC sales were missing; Alpha Protocol, System Shock 2).

    python -I -m playable.harvest.pchistory            # fetch what is missing (cached, resumable), write the CSVs
    python -I -m playable.harvest.pchistory --offline  # rewrite from the caches only
    python -I -m playable.harvest.pchistory --prune    # also remove the replaced rows from their sources

Items: every QID in any works.csv and every QID-keyed release (as `pcstores`). Their Steam app IDs (Wikidata P1733)
and GOG IDs (P2725 slug, P12727 product id) come from one batched SPARQL query (chunks of 250). A sale is recorded on
the release Steam/GOG sells, as in `pcstores`: the item's own QID when it is a release key, else `<QID>@pc`; a work
with a store ID and no PC release gets a new `<QID>@pc` release (kind `re-release`, as in `pcplus`).

For each Steam app / GOG product the listing periods come from:
- the live store: Steam appdetails (US; results `pcstores` cached on 2026-12-07 are reused), the GOG US catalogue
  `pcstores` cached; a live product's open period starts on the store's own release date when that date is plausible
  (see `plausible_store_date`);
- the Wayback Machine CDX API on the store page (exact URLs: `store.steampowered.com/app/<id>/`,
  `www.gog.com/game/<slug>` and `www.gog.com/en/game/<slug>`; one capture per month with HTTP 200). A period starts on
  the first capture whose page offers the game (a purchase block, read from the archived page) and ends the day after
  the last such capture ("listed until no earlier than"); a later redirect / 404 / delisting is the end. A gap of 4+
  months with captures but no 200 splits a period only when a capture inside it shows the page gone (404, or a
  redirect that is not Steam's age check); then both edges come from captures that offer the game.
- `from` is never earlier than the game's PC release day (Wikidata P577 qualified P400 = Microsoft Windows, as
  tools/date_epic.py), the release's year, or the store's launch (Steam 2003-09-12, GOG 2008-09-23).

Rows another source already has are not repeated: new periods are cut by the (store, release) intervals of every
other source's rows. Rows that are wrong and can be dated better are replaced (listed in
`_state/<source>.replaced.tsv`; `--prune` removes them from `pcstores`, `storecheck`, `pcplus`): a delisting dated only
by our check day with no start, an open row for an app that is gone today, an open row across a confirmed gap, a
Steam `from` before Steam existed. Caches: data/raw/pchistory/ (gitignored).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from pathlib import Path

import requests

from .common import RAW, SOURCES, write_csv
from .legacy import prune, save_replaced, source_rows
from .wikidata import entities, pub_dates


def _nt(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (t or "").lower().replace("&", "and"))


def relistings() -> dict[tuple[str, str], dict]:
    """(store, normalised title) -> a delistedgames.com [RELISTED] entry with dated Delisting / Relisting lines for
    that store (parsed by harvest/fixes2.py from its cache; read only)."""
    try:
        from .fixes2 import relisted_events
        evs = relisted_events()
    except Exception:  # cache missing: no relisting data
        return {}
    out = {}
    for e in evs:
        for store in e["stores"]:
            for name, _ in e["members"]:
                out[(store, _nt(name))] = e
    return out


def listed_intervals(events: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Listed spans implied by dated events ('-' delisted, '+' relisted); listed before the first event."""
    out, start, open_ = [], "0000-01-01", True
    for d, k in sorted(events):
        if k == "-" and open_:
            out.append((start, d))
            open_ = False
        elif k == "+" and not open_:
            start, open_ = d, True
    if open_:
        out.append((start, "9999-12-31"))
    return out

HARVESTER = "pchistory"
OUT = SOURCES / HARVESTER
STATE = OUT / "_state"
CACHE = RAW / "pchistory"
UA = "Mozilla/5.0 (compatible; data-research/0.1)"
TODAY = "2026-12-08"
STEAM_LAUNCH, GOG_LAUNCH = "2003-09-12", "2008-09-23"
WINDOWS = "Q1406"
PRUNABLE = ("pcstores", "storecheck", "pcplus")  # store snapshots whose rows we may replace with dated ones
HDR = ["store", "release", "from", "until", "source", "from_is_harvest_day", "until_is_harvest_day"]
GAP_MONTHS = 4
# Store IDs that Wikidata puts on the wrong one of our works (store_match_reviewed.csv: verdict wrong).
WRONG_IDS = {("steam", "1577350"): "Q97275692 is the 1982 The Black Hole; app 1577350 is a 2021 third-person shooter"}

_s = requests.Session()
_s.headers["User-Agent"] = UA
_last: dict[str, float] = {}


# ------------------------------------------------------------------------------------------------ caches + HTTP
class Cache:
    def __init__(self, name: str):
        self.path = CACHE / name
        self.d = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.dirty = 0
        self.lock = threading.Lock()

    def get(self, k):
        return self.d.get(k)

    def put(self, k, v):
        with self.lock:
            self.d[k] = v
            self.dirty += 1
        if self.dirty >= 20:
            self.save()

    def save(self):
        with self.lock:
            self._save()

    def _save(self):
        if self.dirty:
            CACHE.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.d, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)
            self.dirty = 0


_LOCK = threading.Lock()


def _pace(host: str, interval: float):
    """Requests to a host start at most once per `interval` seconds, across threads."""
    with _LOCK:
        now = time.monotonic()
        t = max(now, _last.get(host, 0) + interval)
        _last[host] = t
    if t > now:
        time.sleep(t - now)


def http(url: str, params: dict | None = None, *, interval: float = 1.0, redirects: bool = True,
         tries: int = 8) -> requests.Response | None:
    """GET with pacing and backoff on 429 / 5xx / network errors. None when it keeps failing."""
    host = url.split("/")[2]
    for attempt in range(tries):
        _pace(host, interval)
        try:
            r = _s.get(url, params=params, timeout=120, allow_redirects=redirects)
        except requests.RequestException:
            time.sleep(min(300, 15 * 2 ** attempt))
            continue
        if r.status_code in (429, 500, 502, 503, 504, 520, 522, 524):
            time.sleep(min(300, 10 * 2 ** attempt))
            continue
        return r
    return None


# ------------------------------------------------------------------------------------------------ inputs
def read_inputs():
    items: dict[str, None] = {}
    works: set[str] = set()
    release_keys: set[str] = set()
    years: dict[str, int] = {}
    titles: dict[str, str] = {}
    for p in sorted(SOURCES.glob("*/works.csv")):
        if p.parent.name == HARVESTER:
            continue
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if re.fullmatch(r"Q\d+", r["work"]):
                items[r["work"]] = None
                works.add(r["work"])
                titles.setdefault(r["work"], r.get("title", ""))
                if (r.get("year") or "").isdigit():
                    years.setdefault(r["work"], int(r["year"]))
    for p in sorted(SOURCES.glob("*/releases.csv")):
        if p.parent.name == HARVESTER:
            continue
        for r in csv.DictReader(open(p, encoding="utf-8")):
            release_keys.add(r["release"])
            y = (r.get("year") or "").strip()
            if y.isdigit():
                years[r["release"]] = min(int(y), years.get(r["release"], 9999))
            if re.fullmatch(r"Q\d+", r["release"]):
                items[r["release"]] = None
                titles.setdefault(r["release"], r.get("title", ""))
    return list(items), works, release_keys, years, titles


def store_ids(qids: list[str], offline: bool) -> dict[str, dict]:
    """{qid: {"steam": [...], "gog": [slugs], "gogid": [...]}} from Wikidata SPARQL (chunks of 250, cached)."""
    c = Cache("store_ids.json")
    todo = [q for q in qids if q not in c.d]
    if todo and not offline:
        for i in range(0, len(todo), 250):
            chunk = todo[i:i + 250]
            vals = " ".join("wd:" + q for q in chunk)
            q = (f"SELECT ?item ?p ?v WHERE {{ VALUES ?item {{ {vals} }} VALUES ?p {{ wdt:P1733 wdt:P2725 wdt:P12727 }} "
                 f"?item ?p ?v. }}")
            data = None
            for attempt in range(8):
                try:
                    r = _s.post("https://query.wikidata.org/sparql", data={"query": q}, timeout=120,
                                headers={"Accept": "application/sparql-results+json"})
                    if r.status_code == 200:
                        data = r.json()
                        break
                except (requests.RequestException, ValueError):
                    pass
                time.sleep(min(240, 15 * 2 ** attempt))
            if data is None:
                print(f"  SPARQL chunk {i} failed; will retry next run", flush=True)
                continue
            got = {k: {"steam": [], "gog": [], "gogid": []} for k in chunk}
            for b in data["results"]["bindings"]:
                k = b["item"]["value"].rsplit("/", 1)[1]
                p = b["p"]["value"].rsplit("/", 1)[1]
                key = {"P1733": "steam", "P2725": "gog", "P12727": "gogid"}[p]
                if k in got and b["v"]["value"] not in got[k][key]:
                    got[k][key].append(b["v"]["value"])
            for k, v in got.items():
                c.d[k] = v
            c.dirty += 1
            c.save()
            time.sleep(2)
            if (i // 250) % 10 == 0:
                print(f"  SPARQL {i + len(chunk)}/{len(todo)}", flush=True)
    c.save()
    return c.d


def existing_rows() -> list[dict]:
    """Every steam / gog SELLS row of every other source (with replaced rows of earlier runs added back)."""
    out = []
    for p in sorted(SOURCES.glob("*/sells.csv")):
        h = p.parent.name
        if h == HARVESTER:
            continue
        rows = source_rows(h, h, STATE) if h in PRUNABLE else list(csv.DictReader(open(p, encoding="utf-8")))
        for r in rows:
            if r["store"] in ("steam", "gog"):
                out.append({**r, "_src": h})
    return out


def _flag(r, k):
    return (r.get(k) or "").strip().lower() in ("true", "1", "yes")


def harvest_until(r) -> bool:
    return bool(r.get("until")) and (r["until"] in ("2026-12-07", "2026-12-08") or _flag(r, "until_is_harvest_day"))


# ------------------------------------------------------------------------------------------------ live stores
def _pt_day(ts) -> str:
    """A Steam unix time as a day in Pacific time (Steam's own calendar), '' for none."""
    if not ts:
        return ""
    return (dt.datetime.fromtimestamp(int(ts), dt.timezone.utc) - dt.timedelta(hours=8)).date().isoformat()


def steam_live(appids: list[str], offline: bool, stats: Counter) -> dict[str, dict]:
    """Steam's store-browse API (IStoreBrowseService/GetItems, US, 100 apps a call): visible, type, purchasable,
    unlisted, coming soon, and `steam_release_date` (the day the app went on sale on Steam, kept apart from the game's
    original date, unlike appdetails' `release_date`)."""
    own = Cache("steam_items.json")
    todo = [a for a in dict.fromkeys(appids) if a not in own.d]
    if todo and not offline:
        for i in range(0, len(todo), 100):
            chunk = todo[i:i + 100]
            inp = {"ids": [{"appid": int(a)} for a in chunk], "context": {"language": "english", "country_code": "US"},
                   "data_request": {"include_release": True}}
            r = http("https://api.steampowered.com/IStoreBrowseService/GetItems/v1/",
                     {"input_json": json.dumps(inp)}, interval=1.5)
            if r is None or r.status_code != 200:
                print(f"  GetItems failed at {i}", flush=True)
                continue
            got = {str(x.get("id")): x for x in r.json().get("response", {}).get("store_items", [])}
            for a in chunk:
                x = got.get(a) or {}
                rel = x.get("release") or {}
                own.d[a] = {"success": x.get("success", 0), "type": x.get("type"), "name": x.get("name", ""),
                            "visible": bool(x.get("visible")), "free": bool(x.get("is_free")),
                            "buy": bool(x.get("best_purchase_option")), "unlisted": bool(x.get("unlisted")),
                            "soon": bool(rel.get("is_coming_soon")), "early": bool(rel.get("is_early_access")),
                            "sdate": _pt_day(rel.get("steam_release_date")),
                            "odate": _pt_day(rel.get("original_release_date")), "checked": TODAY}
            own.dirty += 1
            stats["steam GetItems calls"] += 1
            if (i // 100) % 10 == 0:
                own.save()
                print(f"  steam GetItems {i + len(chunk)}/{len(todo)}", flush=True)
    own.save()
    return {a: own.d[a] for a in appids if a in own.d}


def steam_status(i: dict) -> str:
    if i.get("success") != 1:
        return "gone"
    if i.get("type") not in (0, None):
        return "not a game"
    if i.get("soon"):
        return "soon"
    if i.get("unlisted") or not i.get("visible"):
        return "gone"
    return "live" if (i.get("free") or i.get("buy")) else "gone"


def gog_product_date(gid: str, offline: bool) -> str:
    """GOG's own release date of a product (api.gog.com/products/<id>), for products no longer in the catalogue."""
    c = GOGP
    if gid not in c.d and not offline:
        r = http(f"https://api.gog.com/products/{gid}", interval=1.0)
        c.put(gid, {"status": r.status_code if r is not None else 0,
                    "release_date": (r.json().get("release_date") or "") if r is not None and r.status_code == 200
                    else "", "slug": r.json().get("slug", "") if r is not None and r.status_code == 200 else ""})
    return iso((c.d.get(gid) or {}).get("release_date", ""))


def iso(text: str) -> str:
    for fmt in ("%d %b, %Y", "%b %d, %Y", "%Y.%m.%d", "%d %B, %Y", "%B %d, %Y", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return dt.datetime.strptime((text or "").strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return ""


# ------------------------------------------------------------------------------------------------ Wayback
CDX = Cache("cdx.json")
PAGE = Cache("pages.json")  # "<ts> <url>" -> "buy" | "nobuy" | "gone" | "error"
LOC = Cache("redirects.json")  # "<ts> <url>" -> Location of a redirect capture ("" when none)
GOGP = Cache("gog_products.json")  # GOG product id -> {status, release_date, slug}


def cdx(url: str, offline: bool, **kw) -> list[list[str]] | None:
    params = {"url": url, "fl": "timestamp,statuscode,original", **kw}
    key = json.dumps(params, sort_keys=True)
    if key in CDX.d:
        return CDX.d[key]
    if offline:
        return None
    r = http("https://web.archive.org/cdx/search/cdx", params, interval=1.0)
    if r is None or r.status_code != 200:
        return None
    rows = [ln.split(" ") for ln in r.text.splitlines() if ln.strip()]
    rows = [x for x in rows if len(x) == 3]
    CDX.put(key, rows)
    return rows


STEAM_BUY = re.compile(r"game_area_purchase_game")
GONE_TEXT = re.compile(r"is no longer available on the Steam store|no longer available for (purchase|sale)|"
                       r"not available for (purchase|sale)|no longer (sold|available) on GOG", re.I)
GOG_BUY = re.compile(r"add to cart|buy now|addToCart|cart-button|\"buyable\"\s*:\s*true|product-actions|"
                     r"class=\"price|data-price|buy-btn|buy_button|ng-click=\"buy|productcard-basics", re.I)


def page_verdict(ts: str, url: str, store: str, offline: bool) -> str:
    key = f"{ts} {url}"
    if key in PAGE.d:
        return PAGE.d[key]
    if offline:
        return "error"
    r = http(f"https://web.archive.org/web/{ts}id_/{url}", interval=1.0)
    if r is None or r.status_code != 200:
        v = "error"
    else:
        t = r.text
        if GONE_TEXT.search(t):
            v = "nobuy"
        elif store == "steam":
            v = "buy" if STEAM_BUY.search(t) else "nobuy"
        elif re.search(r'"isAvailableForSale"\s*:\s*false|"isComingSoon"\s*:\s*true', t):
            v = "nobuy"
        else:
            v = "buy" if GOG_BUY.search(t) else "nobuy"
    PAGE.put(key, v)
    return v


def redirect_target(ts: str, url: str, offline: bool) -> str | None:
    key = f"{ts} {url}"
    if key in LOC.d:
        return LOC.d[key]
    if offline:
        return None
    r = http(f"https://web.archive.org/web/{ts}id_/{url}", interval=1.0, redirects=False)
    if r is None:
        return None
    loc = r.headers.get("Location", "") if r.status_code in (301, 302, 303, 307, 308) else ""
    if not loc and r.status_code >= 400:
        loc = f"HTTP {r.status_code}"
    LOC.put(key, loc)
    return loc


def day(ts: str) -> str:
    return f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"


def next_day(d: str) -> str:
    return (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()


def months_between(a: str, b: str) -> int:
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[4:6]) - int(a[4:6])


def steam_gone_at(cap: list[str], offline: bool) -> bool | None:
    """Does a non-200 capture show the Steam page gone (404, or a redirect that is not the age check)?"""
    ts, st, orig = cap
    if st in ("404", "410"):
        return True
    if not st.startswith("3"):
        return None
    loc = redirect_target(ts, orig, offline)
    if loc is None:
        return None
    if "agecheck" in loc or f"/app/" in loc and re.search(r"/app/\d+", loc):
        return False
    tail = re.sub(r"^.*?store\.steampowered\.com", "", loc)
    return tail in ("", "/") or tail.startswith(("/?", "/search", "/explore", "/home"))


def gog_redirect(cap: list[str], offline: bool) -> str | None:
    """Where a GOG page capture redirects: a GOG game slug, 'gone' (catalogue / home / 404), or None (unknown)."""
    ts, st, orig = cap
    if st in ("404", "410"):
        return "gone"
    if not st.startswith("3"):
        return None
    loc = redirect_target(ts, orig, offline)
    if loc is None:
        return None
    m = re.search(r"gog\.com/(?:[a-z]{2}/)?game/([a-z0-9_]+)", loc)
    if m:
        return "slug:" + m.group(1)
    return "gone" if "gog.com" in loc else None


def periods_from_wayback(urls: list[str], store: str, live: bool, offline: bool, stats: Counter):
    """Listing periods [(from_day, until_day or '', evidence)] from monthly 200 captures of the store page URLs.

    Returns (periods, note) where note says why there is none. `until` is the day after the last capture offering
    the game; the last period is open when the product is live today."""
    caps = []  # monthly first 200 capture of any URL form: (ts, url)
    for u in urls:
        rows = cdx(u, offline, filter="statuscode:200", collapse="timestamp:6")
        if rows is None:
            return None, "cdx error"
        caps += [(ts, orig) for ts, st, orig in rows]
    if not caps:
        return [], "no 200 capture"
    caps.sort()
    bymonth = {}
    for ts, orig in caps:
        bymonth.setdefault(ts[:6], (ts, orig))
    months = sorted(bymonth)
    # split into runs at confirmed gaps
    runs, cur = [], [months[0]]
    for a, b in zip(months, months[1:]):
        if months_between(a, b) > GAP_MONTHS:
            gone = None
            for u in urls:
                mid = cdx(u, offline, collapse="timestamp:6", **{"from": a, "to": b})
                if mid is None:
                    return None, "cdx error"
                inside = [c for c in mid if a < c[0][:6] < b and c[1] != "200"]
                if inside:
                    probe = inside[len(inside) // 2]
                    g = steam_gone_at(probe, offline) if store == "steam" else (
                        (gog_redirect(probe, offline) or "") == "gone")
                    if g:
                        gone = True
                        break
            if gone:
                stats[f"{store}: gap confirmed by a gone capture"] += 1
                runs.append(cur)
                cur = []
        cur.append(b)
    runs.append(cur)
    out = []
    for i, run in enumerate(runs):
        # first capture offering the game
        start = None
        for m in run[:6]:
            ts, orig = bymonth[m]
            v = page_verdict(ts, orig, store, offline)
            if v == "buy":
                start = (ts, orig)
                break
            if v == "error":
                return None, "page error"
        last_run = i == len(runs) - 1
        if start is None:
            continue
        if last_run and live:
            out.append((day(start[0]), "", f"https://web.archive.org/web/{start[0]}/{start[1]}", ""))
            continue
        # last capture offering the game. Steam has served 200 pages for delisted apps since about 2021 ("no longer
        # available"), so the run's monthly captures are read by binary search for the last month that still offers
        # the game (offering, then not, is assumed once inside a run), then that month's later captures.
        mlist = [m for m in run if m >= start[0][:6]]
        verdict = {}

        def offers(k):
            if k not in verdict:
                ts, orig = bymonth[mlist[k]]
                verdict[k] = page_verdict(ts, orig, store, offline)
            return verdict[k]
        verdict[0] = "buy" if bymonth[mlist[0]] == start else offers(0)
        lo, hi = 0, len(mlist) - 1
        if offers(hi) == "error":
            return None, "page error"
        if offers(hi) == "buy":
            lo = hi
        else:
            while hi - lo > 1:  # offers(lo) == buy, offers(hi) != buy
                mid = (lo + hi) // 2
                v = offers(mid)
                if v == "error":
                    return None, "page error"
                if v == "buy":
                    lo = mid
                else:
                    hi = mid
        m = mlist[lo]
        end = bymonth[m]
        month_caps = []
        for u in urls:
            rows = cdx(u, offline, filter="statuscode:200", **{"from": m, "to": m})
            if rows is None:
                return None, "cdx error"
            month_caps += [(ts, orig) for ts, st, orig in rows]
        for ts, orig in sorted(month_caps, reverse=True)[:3]:
            if ts <= end[0]:
                break
            v = page_verdict(ts, orig, store, offline)
            if v == "buy":
                end = (ts, orig)
                break
        if end is None:
            continue
        out.append((day(start[0]), next_day(day(end[0])), f"https://web.archive.org/web/{start[0]}/{start[1]}",
                    f"https://web.archive.org/web/{end[0]}/{end[1]}"))
    return out, "" if out else "no capture offering the game"


# ------------------------------------------------------------------------------------------------ dates
def pc_release_day(item: str, rk: str, years: dict, ents: dict) -> str:
    """Never-earlier-than bound: the Windows release day (P577 qualified P400 = Windows), else the release's year."""
    e = ents.get(item) or {}
    win = sorted(d for d, prec, plats in pub_dates(e) if prec >= 11 and WINDOWS in plats)
    if win:
        return win[0]
    if "@" not in rk:
        own = sorted(d for d, prec, _ in pub_dates(e) if prec >= 11)
        y = years.get(rk)
        own = [d for d in own if not y or d >= f"{y}-01-01"]
        if own:
            return own[0]
    y = years.get(rk) or years.get(item)
    return f"{y}-01-01" if y else ""


def plausible_store_date(d: str, floor: str, first_capture: str | None) -> bool:
    """A store's own release date is used as `from` only if it is not before the store existed or the PC release,
    and not more than two years before the page's first capture (old games carry their original date: System Shock 2
    on Steam says 1999)."""
    if not d or d < floor:
        return False
    if first_capture and d < (dt.date.fromisoformat(first_capture) - dt.timedelta(days=730)).isoformat():
        return False
    return True


# ------------------------------------------------------------------------------------------------ intervals
def _iv(r) -> tuple[str, str]:
    return (r.get("from") or "0000-01-01", r.get("until") or "9999-12-31")


def subtract(p: tuple[str, str], cover: list[tuple[str, str]]) -> list[tuple[str, str]]:
    pieces = [p]
    for a, b in cover:
        nxt = []
        for x, y in pieces:
            if b <= x or a >= y:
                nxt.append((x, y))
                continue
            if x < a:
                nxt.append((x, a))
            if b < y:
                nxt.append((b, y))
        pieces = nxt
    return [(x, y) for x, y in pieces if (dt.date.fromisoformat(y[:10] if y != "9999-12-31" else "9999-12-31")
                                          - dt.date.fromisoformat(x)).days >= 30]


# ------------------------------------------------------------------------------------------------ main
def harvest(offline: bool, limit: int | None, gaps: bool = False, only: str = "") -> dict:
    stats: Counter = Counter()
    items, works, release_keys, years, titles = read_inputs()
    ids = store_ids(items, offline)
    have = {q: v for q, v in ids.items() if q in set(items) and (v["steam"] or v["gog"] or v["gogid"])}
    stats["items checked on Wikidata"] = len(items)
    stats["items with a Steam or GOG ID"] = len(have)
    ents = entities(list(have)) if not offline else entities([q for q in have])

    def rk_of(q):
        if q in release_keys:
            return q, False
        if f"{q}@pc" in release_keys:
            return f"{q}@pc", False
        if q in works:
            return f"{q}@pc", True
        return None, False

    ex = existing_rows()
    RELIST = relistings()
    by_app = defaultdict(list)
    by_slug = defaultdict(list)
    by_key = defaultdict(list)
    for r in ex:
        by_key[(r["store"], r["release"])].append(r)
        m = re.search(r"store\.steampowered\.com/app/(\d+)", r["source"])
        if r["store"] == "steam" and m:
            by_app[m.group(1)].append(r)
        m = re.search(r"gog\.com/(?:[a-z]{2}/)?game/([a-z0-9_]+)", r["source"])
        if r["store"] == "gog" and m:
            by_slug[m.group(1)].append(r)

    # targets: (store, store id, item, release key, new release?)
    app_items = defaultdict(set)
    slug_items = defaultdict(set)
    gcat_p = RAW / "pcstores" / "gog_catalog.json"
    gcat = json.loads(gcat_p.read_text(encoding="utf-8"))["products"] if gcat_p.exists() else {}
    cat_slug = {p["slug"]: (pid, p) for pid, p in gcat.items()}
    for q, v in have.items():
        for a in v["steam"]:
            if a.isdigit():
                app_items[a].add(q)
        slugs = {s.split("/")[-1] for s in v["gog"]}
        for g in v["gogid"]:
            if g in gcat:
                slugs.add(gcat[g]["slug"])
        for s in slugs:
            if re.fullmatch(r"[a-z0-9_]+", s):
                slug_items[s].add(q)

    def pick(store, sid, qs, cited):
        """One target (item, rk, new) per store id; ambiguous ids are skipped unless rows already cite them."""
        if (store, sid) in WRONG_IDS:
            stats[f"{store}: id reviewed as another game (skipped)"] += 1
            return None
        cand = []
        for q in sorted(qs):
            rk, new = rk_of(q)
            if rk:
                cand.append((q, rk, new))
        if not cand:
            stats[f"{store}: id on an item with no PC release key"] += 1
            return None
        if len({c[1] for c in cand}) > 1:
            cited_rks = {r["release"] for r in cited}
            c2 = [c for c in cand if c[1] in cited_rks]
            if len({c[1] for c in c2}) == 1:
                return c2[0]
            stats[f"{store}: id on several of our items (skipped)"] += 1
            return None
        return cand[0]

    targets = []
    for a, qs in app_items.items():
        t = pick("steam", a, qs, by_app.get(a, []))
        if t:
            targets.append(("steam", a, *t))
    for s, qs in slug_items.items():
        t = pick("gog", s, qs, by_slug.get(s, []))
        if t:
            targets.append(("gog", s, *t))
    stats["steam apps"] = sum(1 for t in targets if t[0] == "steam")
    stats["gog products"] = sum(1 for t in targets if t[0] == "gog")

    live_steam = steam_live([t[1] for t in targets if t[0] == "steam"], offline, stats)
    gid_of = {}
    for q, v in have.items():
        for g in v["gogid"]:
            if g in gcat:
                gid_of[gcat[g]["slug"]] = g
            elif g.isdigit():
                gid_of.setdefault("?" + q, g)

    def week_before(d):
        return (dt.date.fromisoformat(d) - dt.timedelta(days=7)).isoformat()

    # What does each target need? 0: no row / wrong rows / rows only on another product; 1: gap scan (--gaps)
    work = []
    for t in targets:
        store, sid, q, rk, new = t
        cited = (by_app if store == "steam" else by_slug).get(sid, [])
        rows = cited + [r for r in by_key.get((store, rk), []) if r not in cited]
        info = live_steam.get(sid, {}) if store == "steam" else {}
        if store == "steam":
            st = steam_status(info) if info else "unchecked"
            sdate = info.get("sdate", "")
        else:
            st = "live" if sid in cat_slug else "gone"
            sdate = iso(cat_slug[sid][1]["store"]) if st == "live" else ""
        if st in ("not a game", "soon", "unchecked"):
            stats[f"{store}: {st} (skipped)"] += 1
            continue
        wrong = []
        for r in cited:
            if not r["from"] and harvest_until(r):
                wrong.append((r, "undated delisting"))
            elif not r["until"] and st == "gone":
                wrong.append((r, "open but gone today"))
            elif store == "steam" and r["from"] and (r["from"] < STEAM_LAUNCH or
                                                     (sdate and r["from"] < week_before(sdate))):
                wrong.append((r, "from before the Steam listing"))
        if not rows:
            pri, why = 0, "no row"
        elif wrong:
            pri, why = 0, wrong[0][1]
        elif not cited:
            pri, why = 0, "rows on the release cite another product"
        elif store == "steam" and st == "live" and gaps:
            pri, why = 1, "gap scan"
        else:
            stats[f"{store}: rows already dated"] += 1
            continue
        stats[f"{store}: {why}"] += 1
        work.append((pri, t, st, sdate, cited, rows, why, [w[0] for w in wrong]))
    work.sort(key=lambda w: w[0])
    if only:
        work = [w for w in work if w[1][0] == only]
    if limit:
        work = work[:limit]

    out_rows, replaced = [], defaultdict(list)
    new_releases = {}
    report = defaultdict(list)
    n = 0
    def fetch(w, offline, stats):
        pri, (store, sid, q, rk, new), st, sdate, cited, rows, why, wrong = w
        if store == "steam":
            urls = [f"store.steampowered.com/app/{sid}/"]
            page = f"https://store.steampowered.com/app/{sid}/"
        else:
            urls = [f"www.gog.com/game/{sid}", f"www.gog.com/en/game/{sid}"]
            page = f"https://www.gog.com/en/game/{sid}"
        live = st == "live"
        if store == "gog" and not live:
            # a redirect to another live GOG page that no row cites is a rename: the game is still sold there
            last = None
            for u in urls:
                rr = cdx(u, offline, limit="-1", fastLatest="true")
                if rr:
                    last = max(last or rr[-1], rr[-1])
            tgt = gog_redirect(last, offline) if last and last[1] != "200" else None
            if tgt and tgt.startswith("slug:") and tgt[5:] in cat_slug and tgt[5:] != sid:
                if not by_slug.get(tgt[5:]):
                    stats["gog: slug renamed to a live product (treated as live)"] += 1
                    live = True
                    page = f"https://www.gog.com/en/game/{tgt[5:]}"
                    sdate = ""
                else:
                    stats["gog: page now redirects to another product our rows sell"] += 1
            gid = gid_of.get(sid) or gid_of.get("?" + q)
            if not live and gid:
                sdate = gog_product_date(gid, offline)
        need_wb = (not live) or pri == 1 or not sdate
        per, note = (periods_from_wayback(urls, store, live, offline, stats) if need_wb else ([], ""))
        return urls, page, live, sdate, per, note

    if not offline:  # fill the caches with 4 requests in flight (Wayback answers slowly; starts stay ~1/s)
        done = [0]

        def pre(w):
            try:
                fetch(w, False, Counter())
            except Exception as e:  # noqa: BLE001 - one failure must not stop the prefetch
                print(f"  prefetch error {w[1][:2]}: {e!r}", flush=True)
            done[0] += 1
            if done[0] % 100 == 0:
                print(f"  prefetched {done[0]}/{len(work)}", flush=True)
                CDX.save(), PAGE.save(), LOC.save(), GOGP.save()
        with ThreadPoolExecutor(4) as ex_:
            list(ex_.map(pre, work))
        CDX.save(), PAGE.save(), LOC.save(), GOGP.save()

    for pri, (store, sid, q, rk, new), st, sdate, cited, rows, why, wrong in work:
        n += 1
        if n % 100 == 0:
            print(f"  {n}/{len(work)} {store} {sid}", flush=True)
            CDX.save(), PAGE.save(), LOC.save(), GOGP.save()
        urls, page, live, sdate, per, note = fetch((pri, (store, sid, q, rk, new), st, sdate, cited, rows, why, wrong), offline, stats)
        launch = STEAM_LAUNCH if store == "steam" else GOG_LAUNCH
        pcr = pc_release_day(q, rk, years, ents) or "0"
        floor = max(launch, pcr)
        floor_why = (f"the PC release {pcr} (Wikidata P577: https://www.wikidata.org/wiki/{q}#P577)" if pcr > launch
                     else f"the store's launch {launch}")
        if per is None:
            stats[f"{store}: wayback error (retry next run)"] += 1
            report["error"].append(f"{store} {sid} {q}: {note}")
            continue
        final = []
        for i, (f, u, ev1, ev2) in enumerate(per):
            ff, src_note = f, f"listed no later than {f}: page captured {ev1}"
            if i == 0 and sdate and sdate <= (dt.date.fromisoformat(f) + dt.timedelta(days=120)).isoformat() \
                    and (not u or sdate < u):
                ff, src_note = sdate, f"from = the store's own release date {sdate}; first capture offering it {ev1}"
            if ff < floor:
                src_note += f"; raised to {floor_why}"
                ff = floor
            if u and u <= ff:
                continue
            note2 = src_note + (f"; last capture offering it {ev2} (listed until no earlier than the day before "
                                f"{u})" if u else "")
            final.append((ff, u, note2))
        if not per and live:
            if sdate:
                ff, nt = (sdate, f"from = the store's own release date {sdate}")
                if ff < floor:
                    ff, nt = floor, nt + f"; raised to {floor_why}"
                final.append((ff, "", nt))
            elif not rows:
                final.append((TODAY, "", "on sale when we checked; no capture or store date before that"))
        ev = None
        for nm in (titles.get(q, ""), (live_steam.get(sid) or {}).get("name", "") if store == "steam" else ""):
            ev = ev or RELIST.get((store, _nt(re.sub(r"[™®]", "", nm)))) if nm else ev
        if ev and final:
            split = []
            for ff, u, nt in final:
                for a, b in listed_intervals(ev["events"]):
                    x, y = max(ff, a), min(u or "9999-12-31", b)
                    if x < y:
                        if x != ff:  # starts at a dated relisting
                            nt2 = f"relisted {x}, delisted before that: {ev['source']}"
                        elif y != (u or "9999-12-31"):
                            nt2 = nt + f"; delisted {y}: {ev['source']}"
                        else:
                            nt2 = nt
                        split.append((x, "" if y == "9999-12-31" else y, nt2))
            if split != final:
                stats[f"{store}: periods split by a dated delisting / relisting"] += 1
            final = split
        if not final:
            report["no period"].append(f"{store} {sid} {q} {titles.get(q, '')} ({why}; {note})")
            stats[f"{store}: no datable period ({note or 'empty'})"] += 1
            continue
        repl = [r for r in wrong if r["_src"] in PRUNABLE]
        if not live:
            repl += [r for r in cited if r not in repl and not r["until"] and r["_src"] in PRUNABLE]
        if len(final) > 1:
            repl += [r for r in cited if r not in repl and not r["until"] and r["release"] == rk
                     and r["_src"] in PRUNABLE]  # an open row across a confirmed gap
        for r in wrong:
            if r not in repl:
                report["wrong row, not ours to replace"].append(
                    f"{r['_src']}: {r['store']} {r['release']} {r['from']}..{r['until']} ({why})")
        keep = [r for r in rows if r not in repl and r["release"] == rk]
        cover = [_iv(r) for r in keep]
        wrote = 0
        for ff, u, note2 in final:
            for x, y in subtract((ff, u or "9999-12-31"), cover):
                fh = "true" if x == TODAY and not u else ""
                out_rows.append({"store": store, "release": rk, "from": x, "until": "" if y == "9999-12-31" else y,
                                 "source": f"{page} ({note2})", "from_is_harvest_day": fh, "until_is_harvest_day": "",
                                 "_why": why, "_title": titles.get(q, ""), "_live": live})
                wrote += 1
        for r in repl:
            replaced[r["_src"]].append(r)
        if new and wrote:
            new_releases[rk] = (q, titles.get(q, ""), page, min(x["from"] for x in out_rows if x["release"] == rk))
        stats[f"{store}: periods written"] += wrote
        if wrote and why == "no row":
            stats[f"{store}: new product rows ({'live' if live else 'past only'})"] += 1
        if repl:
            stats[f"{store}: rows replaced"] += len(repl)
        if wrote and why == "gap scan":
            stats["steam: live apps with a confirmed past gap"] += 1
    CDX.save(), PAGE.save(), LOC.save(), GOGP.save()

    # one row per (store, release, from)
    seen, uniq = set(), []
    for r in out_rows:
        k = (r["store"], r["release"], r["from"])
        if k in seen:
            stats["duplicate period dropped"] += 1
            continue
        seen.add(k)
        uniq.append(r)
    write_csv(HARVESTER, "sells.csv", HDR, [{k: r[k] for k in HDR} for r in uniq])
    rel = [{"release": rk, "title": t, "kind": "re-release", "year": f[:4], "source": f"https://www.wikidata.org/wiki/{q}"}
           for rk, (q, t, p, f) in sorted(new_releases.items())]
    write_csv(HARVESTER, "releases.csv", ["release", "title", "kind", "year", "source"], rel)
    write_csv(HARVESTER, "release_of.csv", ["release", "work", "via", "source"],
              [{"release": rk, "work": q, "via": "direct", "source": p} for rk, (q, t, p, f) in sorted(new_releases.items())])
    write_csv(HARVESTER, "runs_on.csv", ["release", "platform", "mode", "from", "until", "source"],
              [{"release": rk, "platform": "pc", "mode": "native", "from": "", "until": "", "source": p}
               for rk, (q, t, p, f) in sorted(new_releases.items())])
    for h in PRUNABLE:
        save_replaced(h, [{k: r[k] for k in ("store", "release", "from", "until", "source")} for r in replaced.get(h, [])],
                      STATE)
    stats["new <QID>@pc releases"] = len(new_releases)
    log = OUT / "_state" / "run_log.json"
    log.write_text(json.dumps({"stats": stats, "report": report,
                               "rows": [{k: r[k] for k in ("store", "release", "from", "until", "_why", "_title")}
                                        for r in uniq]}, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"stats": dict(sorted(stats.items())), "rows": len(uniq)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--prune", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", default="", help="steam or gog (testing)")
    ap.add_argument("--gaps", action="store_true", help="also scan live Steam apps for past delisting gaps")
    a = ap.parse_args(argv)
    out = harvest(a.offline, a.limit, a.gaps, a.only)
    for k, v in out["stats"].items():
        print(f"{k}: {v}")
    print("rows:", out["rows"])
    if a.prune:
        print(prune(STATE, tuple((h, h) for h in PRUNABLE)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

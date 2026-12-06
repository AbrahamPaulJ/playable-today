"""PC stores harvester: is a work or release with a Steam (P1733) or GOG (P2725/P12727) ID sold now?

Items checked: every QID in any harvester's works.csv and every QID-keyed release in any releases.csv. A store sale is
recorded against the release that Steam/GOG actually sells: the item's own QID when it is a release (a remaster or
compilation), else `<QID>@pc` when that release exists. Items with an ID but no such release are skipped and counted.

- Steam: store.steampowered.com/api/appdetails (cc=us, paced 1.6 s; at most STEAM_CAP new calls per run). Sold now
  = success and not coming soon and (free, priced or in a package). Compact results are kept in
  data/raw/pcstores/steam_appdetails.json.
- GOG: the US catalog of games and packs (catalog.gog.com/v1/catalog, ~86 pages), compacted to
  data/raw/pcstores/gog_catalog.json; IDs not in it get one title query before being called delisted.

Output (data/sources/pcstores/): sells.csv, report.md.

    python -m playable.harvest.pcstores
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import time
from collections import Counter

import requests

from .common import RAW, SOURCES, UA, write_csv
from .wikidata import HEADERS, claim_strs, entities, label

HARVESTER = "pcstores"
STEAM_CAP = 1500
TODAY = dt.date.today().isoformat()
CACHE = RAW / "pcstores"

_s = requests.Session()
_s.headers["User-Agent"] = UA
_last = [0.0]


def _get(url: str, params: dict, interval: float):
    wait = interval - (time.monotonic() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for attempt in range(6):
        r = _s.get(url, params=params, timeout=60)
        _last[0] = time.monotonic()
        if r.status_code in (429, 502, 503):
            time.sleep(min(120, 10 * 2 ** attempt))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


def _load(name: str) -> dict:
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _save(name: str, data: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / name).write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def _iso(text: str) -> str:
    for fmt in ("%d %b, %Y", "%b %d, %Y", "%Y.%m.%d", "%d %B, %Y", "%B %d, %Y"):
        try:
            return dt.datetime.strptime(text.strip(), fmt).date().isoformat()
        except (ValueError, AttributeError):
            pass
    return ""


# --------------------------------------------------------------------------------------------- Steam
def steam_details(appids: list[str], stats: Counter) -> dict[str, dict]:
    cache = _load("steam_appdetails.json")
    calls = 0
    for a in appids:
        if a in cache:
            continue
        if calls >= STEAM_CAP:
            stats["steam apps not checked (call cap)"] += 1
            continue
        d = _get("https://store.steampowered.com/api/appdetails",
                 {"appids": a, "filters": "basic,price_overview,packages,release_date", "cc": "us", "l": "en"}, 1.6)
        calls += 1
        x = (d or {}).get(a) or {}
        data = x.get("data") if isinstance(x.get("data"), dict) else {}
        rd = data.get("release_date") or {}
        cache[a] = {"success": bool(x.get("success")), "type": data.get("type", ""), "name": data.get("name", ""),
                    "is_free": bool(data.get("is_free")), "has_price": "price_overview" in data,
                    "packages": len(data.get("packages") or []), "coming_soon": bool(rd.get("coming_soon")),
                    "release_date": rd.get("date", ""), "checked": TODAY}
        if calls % 50 == 0:
            _save("steam_appdetails.json", cache)
            print(f"  steam {calls} calls", flush=True)
    _save("steam_appdetails.json", cache)
    stats["steam appdetails calls this run"] = calls
    stats["steam apps checked in total (cached results)"] = len(cache)
    return cache


def steam_status(info: dict) -> str:
    if not info["success"]:
        return "delisted"
    if info["coming_soon"]:
        return "coming soon"
    if info["is_free"] or info["has_price"] or info["packages"]:
        return "sold"
    return "delisted"


# --------------------------------------------------------------------------------------------- GOG
def gog_catalog() -> dict:
    cat = _load("gog_catalog.json")
    if cat.get("checked") == TODAY:
        return cat
    prods = {}
    page, pages = 1, 1
    while page <= pages:
        d = _get("https://catalog.gog.com/v1/catalog",
                 {"limit": 100, "page": page, "countryCode": "US", "order": "asc:title",
                  "productType": "in:game,pack"}, 1.5)
        pages = d["pages"]
        for p in d["products"]:
            prods[p["id"]] = {"slug": p["slug"], "title": p["title"], "store": p.get("storeReleaseDate") or "",
                              "state": p.get("productState", "")}
        page += 1
    cat = {"checked": TODAY, "count": len(prods), "products": prods}
    _save("gog_catalog.json", cat)
    return cat


def _norm(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", t.lower().replace("&", "and"))


def gog_title_query(title: str) -> list[dict]:
    d = _get("https://catalog.gog.com/v1/catalog",
             {"limit": 20, "query": f"like:{title}", "countryCode": "US", "productType": "in:game,pack"}, 1.5)
    return [{"id": p["id"], "slug": p["slug"], "title": p["title"], "store": p.get("storeReleaseDate") or ""}
            for p in d.get("products", [])]


# --------------------------------------------------------------------------------------------- main
def _read_keys() -> tuple[list[str], set[str]]:
    items: dict[str, None] = {}
    release_keys: set[str] = set()
    # our own Wikidata seeds first (test set, then best-sellers), so the Steam call cap cuts the long tail
    paths = sorted(SOURCES.glob("*/works.csv"), key=lambda p: (p.parent.name != "wikidata", p.parent.name))
    for path in paths:
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if re.fullmatch(r"Q\d+", r["work"]):
                    items[r["work"]] = None
    for path in sorted(SOURCES.glob("*/releases.csv")):
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                release_keys.add(r["release"])
                if re.fullmatch(r"Q\d+", r["release"]):
                    items[r["release"]] = None
    return list(items), release_keys


def harvest() -> dict:
    stats: Counter = Counter()
    items, release_keys = _read_keys()
    ents = entities(items)
    targets = []  # (item, release key, steam ids, gog slugs, gog ids)
    for q in items:
        e = ents.get(q)
        if not e:
            continue
        steam, slugs, gids = claim_strs(e, "P1733"), claim_strs(e, "P2725"), claim_strs(e, "P12727")
        if not (steam or slugs or gids):
            continue
        stats["items with a Steam or GOG ID"] += 1
        if q in release_keys:
            rk = q
        elif f"{q}@pc" in release_keys:
            rk = f"{q}@pc"
        else:
            stats["skipped: store ID but no QID or <QID>@pc release"] += 1
            continue
        targets.append((q, rk, steam, slugs, gids))

    # QID-keyed releases (compilations, remasters) first: they are the routes the graph adds
    targets.sort(key=lambda t: 0 if t[1] == t[0] else 1)
    appids = list(dict.fromkeys(a for t in targets for a in t[2] if a.isdigit()))
    stats["steam app IDs"] = len(appids)
    steam = steam_details(appids, stats)
    cat = gog_catalog() if any(t[3] or t[4] for t in targets) else {"products": {}}
    by_slug = {p["slug"]: (pid, p) for pid, p in cat["products"].items()}
    stats["GOG catalog products (US, games and packs)"] = len(cat["products"])

    rows = []
    for q, rk, sids, slugs, gids in targets:
        title = label(ents[q])
        # Steam
        checked = [(a, steam[a]) for a in sids if a in steam]
        other = [(a, i) for a, i in checked if i["success"] and i["type"] not in ("game", "")]
        if other:  # an advertising page, DLC, mod or soundtrack is not a standalone sale of this release
            stats["steam: app is not a game (advertising/dlc/mod), ignored"] += len(other)
            checked = [x for x in checked if x not in other]
        if checked:
            sold = [(a, i) for a, i in checked if steam_status(i) == "sold"]
            soon = [(a, i) for a, i in checked if steam_status(i) == "coming soon"]
            if sold:
                a, i = sold[0]
                rows.append({"store": "steam", "release": rk, "from": _iso(i["release_date"]), "until": "",
                             "source": f"https://store.steampowered.com/app/{a}/"})
                stats["steam: sold now"] += 1
            elif soon:
                stats["steam: coming soon (no row)"] += 1
            else:
                a, i = checked[0]
                why = "appdetails success=false" if not i["success"] else "no price, package or free flag"
                rows.append({"store": "steam", "release": rk, "from": "", "until": TODAY,
                             "source": f"https://store.steampowered.com/app/{a}/ (delisted: {why} on {TODAY}, US store)"})
                stats["steam: not sold now (delisted row)"] += 1
        elif any(a not in steam for a in sids):
            stats["steam: not checked (call cap)"] += 1
        # GOG
        if slugs or gids:
            hit = None
            for g in gids:
                if g in cat["products"]:
                    hit = (g, cat["products"][g])
            for s in slugs:
                s2 = s.split("/")[-1]
                if not hit and s2 in by_slug:
                    hit = by_slug[s2]
            if not hit and title:
                for p in gog_title_query(title):
                    if p["id"] in gids or p["slug"] in [s.split("/")[-1] for s in slugs] or _norm(p["title"]) == _norm(title):
                        hit = (p["id"], p)
                        stats["gog: matched by title query"] += 1
                        break
            if hit:
                pid, p = hit
                rows.append({"store": "gog", "release": rk, "from": _iso(p["store"]), "until": "",
                             "source": f"https://www.gog.com/en/game/{p['slug']}"})
                stats["gog: sold now"] += 1
            else:
                ref = f"https://www.gogdb.org/product/{gids[0]}" if gids else f"https://www.gog.com/{slugs[0]}"
                rows.append({"store": "gog", "release": rk, "from": "", "until": TODAY,
                             "source": f"{ref} (delisted: not in the GOG US catalog on {TODAY})"})
                stats["gog: not sold now (delisted row)"] += 1

    # one row per (store, release): several items can map to the same release key
    seen, uniq = set(), []
    for r in rows:
        k = (r["store"], r["release"])
        if k in seen:
            stats["duplicate (store, release) dropped"] += 1
            continue
        seen.add(k)
        uniq.append(r)
    write_csv(HARVESTER, "sells.csv", HEADERS["sells.csv"], uniq)
    write_report(stats, uniq)
    return {"counts": {"sells.csv": len(uniq)}, "stats": stats}


def write_report(stats, rows):
    c = Counter((r["store"], "sold now" if not r["until"] else "delisted") for r in rows)
    lines = ["# PC stores harvester report", "",
             f"Run: {TODAY}. Steam appdetails (US store) and the GOG US catalog; Steam/GOG data are unofficial "
             "endpoints, so only facts (IDs, dates, availability) are stored.", "",
             "## Rows written", "", f"- `sells.csv`: {len(rows)}"]
    lines += [f"  - {s} {k}: {v}" for (s, k), v in sorted(c.items())]
    lines += ["", "## Rows read and skipped", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(stats.items())]
    lines += ["", "## Notes", "",
              "- `from` is the store's own release date (Steam `release_date`, GOG `storeReleaseDate`) when given. "
              "Steam reuses an app ID when a game is re-released (Quake II, app 2320, now sells the 2023 version).",
              "- A delisted row has `until` = the check date and the reason in `source`; when the item lists several "
              "Steam apps, it is sold now if any one of them is.", ""]
    (SOURCES / HARVESTER / "report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    res = harvest()
    print("rows:", res["counts"])
    for k, v in sorted(res["stats"].items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()

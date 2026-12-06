"""Shared helpers for harvesters: polite HTTP with a disk cache, Wikipedia/Wikidata access, CSV writing."""
from __future__ import annotations

import csv
import hashlib
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw"
SOURCES = ROOT / "data" / "sources"
UA = "PlayableToday/0.1 (Relate hackathon entry; data research)"
_session = requests.Session()
_session.headers["User-Agent"] = UA
_last: dict[str, float] = {}


def get(url: str, params: dict | None = None, *, cache: bool = True, min_interval: float = 1.0, as_json: bool = True):
    """GET with a per-host minimum interval and an on-disk cache under data/raw/http/."""
    key = hashlib.sha1((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    path = RAW / "http" / key
    if cache and path.exists():
        text = path.read_text(encoding="utf-8")
        return json.loads(text) if as_json else text
    host = url.split("/")[2]
    wait = min_interval - (time.monotonic() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    for attempt in range(5):
        r = _session.get(url, params=params, timeout=60)
        _last[host] = time.monotonic()
        if r.status_code in (429, 503):
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        r.raise_for_status()
        break
    else:
        r.raise_for_status()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(r.text, encoding="utf-8")
    return r.json() if as_json else r.text


def wikitext(title: str) -> tuple[str, int]:
    """Current wikitext of an enwiki page and its revision id."""
    d = get("https://en.wikipedia.org/w/api.php", {
        "action": "query", "prop": "revisions", "rvprop": "content|ids", "rvslots": "main",
        "titles": title, "format": "json", "formatversion": "2", "redirects": "1"})
    page = d["query"]["pages"][0]
    rev = page["revisions"][0]
    return rev["slots"]["main"]["content"], rev["revid"]


def qids_for_titles(titles: list[str]) -> dict[str, str]:
    """enwiki title -> Wikidata QID via pageprops (follows redirects). Missing titles are left out."""
    out: dict[str, str] = {}
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        d = get("https://en.wikipedia.org/w/api.php", {
            "action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "redirects": "1",
            "titles": "|".join(batch), "format": "json", "formatversion": "2"})
        q = d["query"]
        alias = {}
        for kind in ("normalized", "redirects"):
            for x in q.get(kind, []):
                alias[x["to"]] = alias.get(x["from"], x["from"])
        for p in q.get("pages", []):
            item = p.get("pageprops", {}).get("wikibase_item")
            if item:
                orig = alias.get(p["title"], p["title"])
                out[orig] = item
                out[p["title"]] = item
    return out


def entities(qids: list[str], props: str = "labels|claims|sitelinks") -> dict[str, dict]:
    """Wikidata entity JSON for many QIDs, 50 per request."""
    out: dict[str, dict] = {}
    for i in range(0, len(qids), 50):
        d = get("https://www.wikidata.org/w/api.php", {
            "action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": props,
            "languages": "en|mul", "sitefilter": "enwiki", "format": "json"})
        out.update(d.get("entities", {}))
    return out


def write_csv(harvester: str, name: str, header: list[str], rows: list[dict]) -> Path:
    path = SOURCES / harvester / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="raise", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return path

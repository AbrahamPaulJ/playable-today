"""Dated subscription-catalogue history: Xbox Game Pass since 2017, PlayStation Plus Extra/Premium since June 2022.

The live feeds (data/sources/xbox, the nightly job) only know what each catalogue holds from our first harvest
(2026-12-07) on. This harvester adds the years before it, so `--asof 2023-03-01` can answer "was X on Game Pass then?".

Game Pass: the "Complete Game Pass Master List" Google Sheet (u/ABattleVet, kept since 2017), read through its public
gviz JSON so every date is the exact cell value (the sheet only *displays* "Mar 2023"). Per row: the date it joined
and left, which systems (Xbox / PC), when it joined the 2024 Standard tier (now Premium) and the 2023 Core tier (now
Essential), and the owner's notes, which carry earlier stints of returning titles ("Returning title: Joined 2/25/21,
left 8/31/22") and platform-specific join dates ("Joined PC 1/21/26").

PlayStation Plus: the official catalogue page https://www.playstation.com/en-us/ps-plus/games/ lists every Game
Catalog (Extra) and Classics Catalog (Premium) title A-Z. Its Wayback Machine snapshots (about one a month since the
US launch on 2022-06-13) give when each title was listed; a PlayStation.Blog monthly post that announces the title
between two snapshots gives the exact day it joined.

Every row ends where the live feed takes over: an offer still running at our first harvest gets `until` = 2026-12-07
(the build flags that as a harvest day, so it is never reported as a departure), and the feed's own row starts that
day. That keeps src/playable/live.py's open-offer diff and the nightly "rebuild equals live store" check unchanged.

Run:  python -I -m playable.harvest.subs_history [--part gamepass|psplus|all]
"""
from __future__ import annotations

import argparse
import csv
import html
import io
import json
import subprocess
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

from playable.harvest import common
from playable.harvest.common import RAW, SOURCES
from playable.harvest.xbox import (claim_ids, entities, first_year, fold, get, is_game, label, resolve, slug)

H = "subs_history"
OUT = SOURCES / H
CACHE = RAW / "http" / H
FIRST_HARVEST = "2026-12-07"  # = playable.build.FIRST_HARVEST: the live feeds' rows start here

HEADERS = {
    "works.csv": ["work", "title", "year", "orig_platforms", "mobygames_id", "source"],
    "releases.csv": ["release", "title", "kind", "year", "source"],
    "release_of.csv": ["release", "work", "via", "source"],
    "runs_on.csv": ["release", "platform", "mode", "from", "until", "source"],
    # from_is_harvest_day / until_is_harvest_day = "true": the date is only when an archive saw the list (a Wayback
    # capture), not the day the game joined or left; build.harvest_day() reads these optional columns.
    "offers.csv": ["service", "release", "from", "until", "source", "from_is_harvest_day", "until_is_harvest_day"],
}

# ---------------------------------------------------------------- Game Pass constants
SHEET_ID = "1kspw-4paT-eE5-mrCrc4R9tg70lH2ZTFrJOUmOtOytg"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit"
SHEET_GVIZ = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
# Tier history (Xbox Wire posts, read Dec 8, 2026):
GP_LAUNCH = "2017-06-01"        # Xbox Game Pass opened to everyone (Gold members from May 24)
PC_GP_LAUNCH = "2019-06-09"     # Xbox Game Pass for PC (Beta) opened at the E3 2019 briefing
PC_GP_SRC = "https://news.xbox.com/en-us/2019/06/09/how-to-experience-xbox-game-pass-for-pc/"
ULTIMATE_SRC = "https://news.xbox.com/en-us/2019/06/09/xbox-game-pass-ultimate-now-available/"
CORE_LAUNCH = "2023-09-14"      # Xbox Live Gold became Game Pass Core (console only)
STANDARD_LAUNCH = "2024-09-12"  # Game Pass Standard (console only)
RENAME = "2025-10-01"           # Core -> Essential, Standard -> Premium; both gained PC
RENAME_SRC = "https://news.xbox.com/en-us/2025/10/01/xbox-game-pass-ultimate-premium-essential-plans"

WD_XBOX = {"Q13361286": "xboxone", "Q98973368": "xboxseries", "Q48263": "xbox360", "Q132020": "xbox"}
WD_PC = {"Q1406", "Q18168774"}  # Microsoft Windows, Windows 10
WD_PS = {"Q10677": "ps1", "Q10680": "ps2", "Q10683": "ps3", "Q5014725": "ps4", "Q63184502": "ps5",
         "Q170325": "psp", "Q188808": "vita"}

stats: Counter = Counter()
skipped: Counter = Counter()
notes: list[str] = []


# ---------------------------------------------------------------- shared helpers

def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(name: str, rows: list[dict]) -> int:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    seen, out = set(), []
    for r in rows:
        k = tuple(r.get(h, "") for h in HEADERS[name])
        if k not in seen:
            seen.add(k)
            out.append(r)
    with path.open("w", newline="\n", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEADERS[name], extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    return len(out)


def fetch_text(url: str, params: dict | None = None, min_interval: float = 3.0) -> str:
    """GET decoded as UTF-8 (Wayback raw captures often carry no charset), cached under data/raw/http/subs_history."""
    key = re.sub(r"[^A-Za-z0-9]+", "_", url + json.dumps(params or {}, sort_keys=True))[-180:]
    path = CACHE / key
    if path.exists():
        return path.read_text(encoding="utf-8")
    for attempt in range(5):
        time.sleep(min_interval)
        r = common._session.get(url, params=params, timeout=90)
        if r.status_code in (429, 503, 504):
            time.sleep(min(120, 10 * 2 ** attempt))
            continue
        r.raise_for_status()
        break
    else:
        r.raise_for_status()
    text = r.content.decode("utf-8", errors="replace")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def tfold(t: str) -> str:
    t = re.sub(r"[™®©]", "", t or "").replace("’", "'").replace("–", "-")
    return fold(t.replace("'", "")).replace("-", "")  # "Marvel's"/"MARVELS", "TEKKEN2"/"Tekken 2" are one key


EDITION_SUFFIX = re.compile(
    r"\s*[-:–(]?\s*(\((Game Preview|Early Access|PC|Windows|Xbox One|Xbox Series X\|S)\)|Game Preview"
    r"|(Digital |Standard |Deluxe |Ultimate |Definitive |Complete |Gold |Enhanced |Special |Anniversary |"
    r"Game of the Year |GOTY |Director's |Remastered |Legendary |Premium |Royal )Edition"
    r"|\(PlayStation Plus\)|Director'?s Cut|PS4 & PS5|PS5 & PS4|PS4 and PS5|PS5|PS4)\)?\s*$", re.I)


def title_variants(t: str) -> list[str]:
    t = re.sub(r"[™®©]", "", t).replace("’", "'").strip()
    out = [t]
    cur = t
    for _ in range(3):
        nxt = EDITION_SUFFIX.sub("", cur).strip(" -:–")
        if nxt and nxt != cur:
            out.append(nxt)
            cur = nxt
    m = re.match(r"^(.*?)\s*\((\d{4})\)$", t)
    if m:
        out.append(m[1])
    return list(dict.fromkeys(out))


def extra_variants(t: str) -> list[str]:
    """Spellings tried last: shouty capitals in normal case, and a trailing '<words> Edition' / 'Cut' dropped."""
    out = []
    for v in title_variants(t):
        for w in (v, re.sub(r"\s*[:\-–]\s*[^:\-–]{2,40}?\s(Edition|Cut)$", "", v),
                  re.sub(r"\s*[-:–]?\s+(Remastered|Enhanced|Complete|Director's Cut)$", "", v)):
            w = w.strip(" :-–")
            if w:
                out += [w, " ".join(x.capitalize() if x.isupper() and len(x) > 1 and not re.fullmatch(r"[IVX]+:?", x)
                                  else x for x in w.split())]
    seen = set(title_variants(t))
    return [v for v in dict.fromkeys(out) if v not in seen]


class Repo:
    """What the other sources already hold: works, releases and the release -> work map (my folder excluded)."""

    def __init__(self) -> None:
        self.work_title: dict[str, str] = {}
        self.work_year: dict[str, str] = {}
        self.by_fold: dict[str, set[str]] = defaultdict(set)
        self.releases: dict[str, dict] = {}
        self.rel_work: dict[str, str] = {}
        self.work_rels: dict[str, set[str]] = defaultdict(set)
        # Committed files only (git HEAD): other harvesters' work in progress must not decide what this folder holds,
        # since a release or work found only there would vanish if that work is never committed.
        def read_rows(path: Path) -> list[dict]:
            rel = path.relative_to(common.ROOT).as_posix()
            p = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=common.ROOT, capture_output=True)
            return list(csv.DictReader(io.StringIO(p.stdout.decode("utf-8")))) if p.returncode == 0 else []
        for d in sorted(SOURCES.iterdir()):
            if not d.is_dir() or d.name == H:
                continue
            for r in read_rows(d / "works.csv"):
                self.work_title.setdefault(r["work"], r.get("title", ""))
                self.work_year.setdefault(r["work"], r.get("year", ""))
                if r["work"].startswith(("Q", "local:")):
                    self.by_fold[tfold(r.get("title", ""))].add(r["work"])
            for r in read_rows(d / "releases.csv"):
                self.releases.setdefault(r["release"], r)
            for r in read_rows(d / "release_of.csv"):
                if r.get("via", "direct") == "direct":
                    self.rel_work.setdefault(r["release"], r["work"])
                    self.work_rels[r["work"]].add(r["release"])
        # store titles of releases too ("Mass Effect Legendary Edition" -> its work)
        for rel, r in self.releases.items():
            w = self.rel_work.get(rel)
            if w and w.startswith(("Q", "local:")):
                self.by_fold[tfold(r.get("title", ""))].add(w)


def label_lookup(names: list[str], cands: dict[str, set[str]]) -> None:
    """Wikidata items whose English label or alias is exactly one of `names` (SPARQL, 80 a query; a query that
    times out is split in two)."""
    def run(batch: list[str]) -> None:
        vals = " ".join(f'"{n}"@en' for n in batch)
        q = ("SELECT ?item ?l WHERE { VALUES ?l { " + vals + " } "
             "{ ?item rdfs:label ?l } UNION { ?item skos:altLabel ?l } ?item wdt:P31 ?c }")
        try:
            d = get("https://query.wikidata.org/sparql", {"query": q, "format": "json"}, min_interval=3.0)
        except (requests.Timeout, requests.ConnectionError, requests.HTTPError):  # 502/504 on a heavy query
            if len(batch) == 1:
                skipped["Wikidata label lookup timed out (title left unmatched)"] += 1
                return
            run(batch[:len(batch) // 2])
            run(batch[len(batch) // 2:])
            return
        for b_ in d["results"]["bindings"]:
            cands[b_["l"]["value"]].add(b_["item"]["value"].rsplit("/", 1)[1])
    for i in range(0, len(names), 80):
        run(names[i:i + 80])


class Matcher:
    """Title (+ year) -> work key: existing works first, then enwiki titles, then Wikidata search, all checked."""

    def __init__(self, repo: Repo, platform_qids: set[str], family: set[str] | None = None, rel_ok=None):
        self.repo = repo
        self.plat = platform_qids
        # an item that names platforms of this family but none of ours is another game (Demon's Souls 2009 on PS3
        # is not the PS5 Demon's Souls); `rel_ok` vets a work already in the graph by its releases
        self.family = family or platform_qids
        self.rel_ok = rel_ok
        self.ents: dict[str, dict] = {}
        self.how: Counter = Counter()

    def year_ok(self, wy: str, y: str) -> bool:
        return not wy or not y or abs(int(wy) - int(y)) <= 1

    def ent_ok(self, ent: dict, t: str, y: str, need_label: bool = True) -> bool:
        if not ent or not is_game(ent) or not (set(claim_ids(ent, "P400")) & self.plat):
            return False
        if need_label:
            names = {tfold(label(ent))} | {tfold(a["value"]) for a in ent.get("aliases", {}).get("en", [])}
            if tfold(t) not in names:
                return False
        fy = first_year(ent)
        return not y or not fy or int(fy) <= int(y) + 1

    def match_all(self, items: list[tuple[str, str]]) -> dict[tuple[str, str], str | None]:
        """items: (title, year) -> QID / local: key / None."""
        out: dict[tuple[str, str], str | None] = {}
        todo = []
        for t, y in items:
            hit = None
            for v in title_variants(t):
                c = [w for w in self.repo.by_fold.get(tfold(v), set())
                     if self.year_ok(self.repo.work_year.get(w, ""), y) and (not self.rel_ok or self.rel_ok(w))]
                qc = [w for w in c if w.startswith("Q")] or c
                if len(qc) == 1:
                    hit = qc[0]
                    break
            if hit:
                out[(t, y)] = hit
                self.how["existing work, same title"] += 1
            else:
                todo.append((t, y))
        # enwiki: the title, "<title> (video game)", "<title> (<year> video game)"
        tries = {}
        for t, y in todo:
            ts = []
            for v in title_variants(t):
                ts += [v, f"{v} (video game)"] + ([f"{v} ({y} video game)"] if y else [])
            tries[(t, y)] = ts
        res = resolve(sorted({x for ts in tries.values() for x in ts}))
        qs = sorted({r["qid"] for r in res.values() if r.get("qid")})
        self.ents.update(entities([q for q in qs if q not in self.ents], props="labels|claims|aliases"))
        left = []
        for t, y in todo:
            hit = None
            for x in tries[(t, y)]:
                r = res.get(x, {})
                q = r.get("qid")
                ent = self.ents.get(q, {})
                # an article titled exactly like the game counts even when Wikidata lacks the platform (P400)
                exact = bool(q) and tfold(r.get("final", "")) in {tfold(v) for v in title_variants(t)} \
                    and is_game(ent) and (not y or not first_year(ent) or int(first_year(ent)) <= int(y) + 1) \
                    and not (set(claim_ids(ent, "P400")) & self.family and not set(claim_ids(ent, "P400")) & self.plat)
                if q and not r.get("fragment") and (self.ent_ok(ent, t, y, need_label=False) or exact):
                    # the article title (minus a disambiguator) or the label must be the title itself
                    names = {tfold(r["final"]), tfold(label(self.ents[q]))}
                    if any(tfold(v) in names for v in title_variants(t)):
                        hit = q
                        break
            if hit:
                out[(t, y)] = hit
                self.how["enwiki title + Wikidata checks"] += 1
            else:
                left.append((t, y))
        # Leftovers: exact English label or alias on Wikidata (SPARQL, 80 titles a query), then the same checks
        cands: dict[str, set[str]] = defaultdict(set)
        names = sorted({v for t, _ in left for v in title_variants(t)[:2] if '"' not in v and "\\" not in v})
        label_lookup(names, cands)
        need = sorted({q for v in cands.values() for q in v} - set(self.ents))
        self.ents.update(entities(need, props="labels|claims|aliases"))
        for t, y in left:
            hit = None
            for v in title_variants(t)[:2]:
                ok = sorted(q for q in cands.get(v, ()) if self.ent_ok(self.ents.get(q, {}), v, y))
                if len(ok) == 1:
                    hit = ok[0]
                    break
            out[(t, y)] = hit
            if hit:
                self.how["Wikidata label/alias + checks"] += 1
        # Last pass on what is still open: capitalisation ("DEATH STRANDING") and any "...: <words> Edition / Cut"
        still = [(t, y) for t, y in left if not out[(t, y)]]
        xv = {k: extra_variants(k[0]) for k in still}
        allv = sorted({v for vs in xv.values() for v in vs if '"' not in v and "\\" not in v})
        res = resolve(sorted({x for v in allv for x in (v, f"{v} (video game)")})) if allv else {}
        cands = defaultdict(set)
        label_lookup(allv, cands)
        need = sorted(({r["qid"] for r in res.values() if r.get("qid")} | {q for v in cands.values() for q in v})
                      - set(self.ents))
        self.ents.update(entities(need, props="labels|claims|aliases"))
        for t, y in still:
            hit = None
            for v in xv[(t, y)]:
                for x in (v, f"{v} (video game)"):
                    r = res.get(x, {})
                    q = r.get("qid")
                    if (q and not r.get("fragment") and self.ent_ok(self.ents.get(q, {}), v, y, need_label=False)
                            and tfold(v) in {tfold(r["final"]), tfold(label(self.ents[q]))}):
                        hit = q
                        break
                if not hit:
                    ok = sorted(q for q in cands.get(v, ()) if self.ent_ok(self.ents.get(q, {}), v, y))
                    hit = ok[0] if len(ok) == 1 else None
                if hit:
                    break
            out[(t, y)] = hit
            self.how["capitalisation / edition variant + checks" if hit else "no safe match"] += 1
        return out


# ---------------------------------------------------------------- Game Pass

def gviz(sheet: str | None = None) -> list[list]:
    params = {"tqx": "out:json"} | ({"sheet": sheet} if sheet else {})
    t = fetch_text(SHEET_GVIZ, params, min_interval=2.0)
    d = json.loads(t[t.index("(") + 1:t.rindex(")")])
    return [[None if c is None else c.get("v") for c in r["c"]] for r in d["table"]["rows"]]


def gdate(v) -> str | None:
    m = re.match(r"Date\((\d+),(\d+),(\d+)", v or "")
    return f"{int(m[1]):04d}-{int(m[2]) + 1:02d}-{int(m[3]):02d}" if m else None


def us_date(s: str) -> str | None:
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", s)
    if not m:
        return None
    y = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
    try:
        return date(y, int(m[1]), int(m[2])).isoformat()
    except ValueError:
        return None


STINT = re.compile(r"(?:originally\s+)?(?:joined|added)\s+(?:on\s+)?(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(?:and\s+)?left\s+"
                   r"(?:on\s+)?(\d{1,2}/\d{1,2}/\d{2,4})(\s*\((console and PC|PC|console)\))?", re.I)
JOINED_PC = re.compile(r"joined PC\s+(?:on\s+)?(\d{1,2}/\d{1,2}/\d{2,4})", re.I)
JOINED_CONSOLE = re.compile(r"join(?:ed|s) (?:cloud and )?console(?: and cloud)?\s+(?:on\s+)?(\d{1,2}/\d{1,2}/\d{2,4})",
                            re.I)


def cap(until: str | None) -> str:
    """A stint still running (or ending after) our first harvest ends there: the live feed's row starts that day."""
    return until if until and until < FIRST_HARVEST else FIRST_HARVEST


def harvest_gamepass(repo: Repo, out: dict, report: list[str]) -> None:
    rows = gviz()
    hdr = rows[1]
    assert hdr[0] == "Game" and hdr[1] == "System" and hdr[3] == "Status", hdr
    games = []
    for r in rows[2:]:
        r = (r + [None] * 22)[:22]
        if r[3] not in ("Active", "Removed", "Leaving Soon", "Coming Soon") or not r[0]:
            if r[3]:
                skipped[f"Game Pass sheet: status {r[3]!r} (Games with Gold, not Game Pass)"] += 1
            continue
        games.append({"title": str(r[0]).strip(), "system": r[1] or "", "status": r[3], "added": gdate(r[4]),
                      "removed": gdate(r[5]), "released": gdate(r[7]), "seriesxs": r[12] or "",
                      "notes": r[13] or "", "prem_status": r[17], "prem_added": gdate(r[18]),
                      "ess_added": gdate(r[20])})
    stats["Game Pass sheet rows (Game Pass only)"] = len(games)
    m = Matcher(repo, set(WD_XBOX) | WD_PC)
    items = sorted({(g["title"], (g["released"] or "")[:4]) for g in games})
    keys = m.match_all(items)
    # live-feed releases already used for each work (so history lands on the same release node)
    feed_rel: dict[str, dict[str, str]] = defaultdict(dict)
    for r in read_rows(SOURCES / "xbox" / "offers.csv"):
        w = repo.rel_work.get(r["release"])
        if w:
            pl = r["release"].rsplit("@", 1)[-1]
            feed_rel[w]["pc" if pl == "pc" else "console"] = r["release"]

    def console_release(key: str, g: dict) -> str | None:
        if feed_rel[key].get("console"):
            return feed_rel[key]["console"]
        for pl in ("xboxone", "xboxseries", "xbox360", "xbox"):
            if f"{key}@{pl}" in repo.releases:
                return f"{key}@{pl}"
        ent = m.ents.get(key, {})
        p400 = {WD_XBOX[q] for q in claim_ids(ent, "P400") if q in WD_XBOX}
        if "xboxone" in p400:
            pl = "xboxone"
        elif "xboxseries" in p400:
            pl = "xboxseries"
        elif p400 & {"xbox360", "xbox"}:
            skipped["Game Pass: Xbox 360 / original Xbox game with no backward-compatibility release on file"] += 1
            return None
        else:
            pl = "xboxseries" if "Exclusive" in g["seriesxs"] else "xboxone"
        rel = f"{key}@{pl}"
        new_release(rel, key, g, pl)
        return rel

    def pc_release(key: str, g: dict) -> str:
        rel = feed_rel[key].get("pc") or f"{key}@pc"
        if rel not in repo.releases:
            new_release(rel, key, g, "pc")
        return rel

    def new_release(rel: str, key: str, g: dict, pl: str) -> None:
        if rel in out["releases"]:
            return
        out["releases"][rel] = {"release": rel, "title": g["title"], "kind": "", "year": (g["released"] or "")[:4],
                                "source": SHEET_URL}
        out["release_of"].append({"release": rel, "work": key, "via": "direct", "source": SHEET_URL})
        out["runs_on"].append({"release": rel, "platform": pl, "mode": "native", "from": "", "until": "",
                               "source": SHEET_URL})
        add_work(key, g["title"], (g["released"] or "")[:4], SHEET_URL)

    def add_work(key: str, title: str, year: str, src: str) -> None:
        if key in repo.work_title or key in out["works"]:
            return
        ent = m.ents.get(key, {})
        out["works"][key] = {"work": key, "title": label(ent) or title, "year": (first_year(ent) if ent else "") or year,
                             "orig_platforms": "", "mobygames_id": (claim_ids(ent, "P11688") or [""])[0] if ent else "",
                             "source": key if key.startswith("Q") else src}

    retro = 0
    unmatched = []
    per = Counter()
    for g in games:
        y = (g["released"] or "")[:4]
        key = keys.get((g["title"], y))
        is_retro = g["notes"].startswith("Retro Classics")
        if not key:
            key = f"local:{slug(title_variants(g['title'])[-1])}"
            unmatched.append(g["title"])
        if not g["added"]:
            skipped["Game Pass: row with no join date"] += 1
            continue
        if g["added"] < GP_LAUNCH:  # NHL 17 and NBA Live 16 carry EA Access dates from before Game Pass existed
            skipped["Game Pass: join date before Game Pass launched (June 1, 2017): not a Game Pass date"] += 1
            continue
        on_console = "Xbox" in g["system"] or "XB1" in g["system"]
        on_pc = "PC" in g["system"]
        con_from, pc_from = g["added"], g["added"]
        if (mm := JOINED_PC.search(g["notes"])):
            pc_from = us_date(mm[1]) or pc_from
        if (mm := JOINED_CONSOLE.search(g["notes"])):
            con_from = us_date(mm[1]) or con_from
        stints = [(con_from, pc_from, g["removed"], "both")]
        for s in STINT.finditer(g["notes"]):
            a, b = us_date(s[1]), us_date(s[2])
            if not a or not b or b <= a:
                skipped["Game Pass: earlier stint in the notes with its end before its start"] += 1
                continue
            where = (s[4] or "both").lower()
            stints.append((a, a, b, {"console and pc": "both"}.get(where, where)))
            stats["Game Pass: earlier stints read from the owner's notes"] += 1
        if is_retro:
            retro += 1
            rel = f"emu:retro-classics:{key}"
            if rel not in out["releases"]:
                out["releases"][rel] = {"release": rel, "title": g["title"], "kind": "emulated", "year": y,
                                        "source": SHEET_URL}
                out["release_of"].append({"release": rel, "work": key, "via": "direct", "source": SHEET_URL})
                for pl in (["xboxone"] if on_console else []) + (["pc"] if on_pc else []):
                    out["runs_on"].append({"release": rel, "platform": pl, "mode": "native", "from": "", "until": "",
                                           "source": SHEET_URL})
                add_work(key, g["title"], y, SHEET_URL)
            crel = prel = rel
        else:
            crel = console_release(key, g) if on_console else None
            prel = pc_release(key, g) if on_pc else None

        def offer(svc, rel, frm, until, src=SHEET_URL):
            if not rel:
                return
            if not frm:  # e.g. a console-era join date on a game that is now also on PC
                skipped[f"Game Pass: {svc} on PC, joined before PC Game Pass existed (PC date unknown)"] += 1
                return
            u = cap(until)
            if frm >= u:
                if frm >= FIRST_HARVEST:
                    skipped["Game Pass: joined on or after our first harvest (the live feed has it)"] += 1
                return
            out["offers"].append({"service": svc, "release": rel, "from": frm, "until": u, "source": src})
            per[(svc, frm[:4])] += 1

        for i, (cf, pf, until, where) in enumerate(stints):
            if on_console and where in ("both", "console"):
                offer("gamepass-ultimate", crel, cf, until)
            if on_pc and where in ("both", "pc"):
                # Before June 9, 2019 there was no PC Game Pass: an earlier date is the console date
                offer("pc-gamepass", prel, pf if pf >= PC_GP_LAUNCH else None, until)
                offer("gamepass-ultimate", prel, pf if pf >= PC_GP_LAUNCH else None, until)
            if i == 0:
                # Standard (2024, console) -> Premium (Oct 2025, + PC); Core (2023, console) -> Essential (Oct 2025, + PC)
                for svc, frm in (("gamepass-premium", g["prem_added"]), ("gamepass-essential", g["ess_added"])):
                    if not frm or g["prem_status"] == "TBD" and svc == "gamepass-premium":
                        continue
                    if on_console:
                        offer(svc, crel, frm, until)
                    if on_pc:
                        # not before the tier reached PC, nor before the game itself reached PC Game Pass
                        offer(svc, prel, max(frm, RENAME, pf), until)
    stats["Game Pass: Retro Classics titles (one emulated release per game)"] = retro
    report += ["## Xbox Game Pass", "",
               f"Source: the Complete Game Pass Master List (u/ABattleVet) {SHEET_URL}, read {date.today()} through "
               f"its public gviz JSON (exact cell dates). Rows: {len(games)} Game Pass rows "
               f"({sum(v for k, v in skipped.items() if 'Games with Gold' in k)} Games with Gold rows skipped).", "",
               "Title matching: " + ", ".join(f"{k} {v}" for k, v in m.how.items()) + ".", ""]
    report += ["| service | year joined | offers |", "|---|---|---|"]
    report += [f"| {s} | {y} | {n} |" for (s, y), n in sorted(per.items())]
    report += ["", f"Unmatched titles (kept under a `local:` key, {len(set(unmatched))}): "
               + "; ".join(sorted(set(unmatched))), ""]


# ---------------------------------------------------------------- PlayStation Plus

PS_PAGE = "https://www.playstation.com/en-us/ps-plus/games/"
PS_LAUNCH = "2022-06-13"  # Extra/Premium opened in North America (PlayStation.Blog, May 16 2022)
PS_LAUNCH_SRC = "https://blog.playstation.com/2022/05/16/20220516-psplus/"
PS_FEED = "https://blog.playstation.com/tag/playstation-plus/feed/"
PS_FEED_PAGES = 15
P_ITEM = re.compile(r'<p class="txt-style-base">(.*?)</p>', re.S)
PS_HINT = re.compile(r"\s*\((PS1|PS2|PS3|PSP|PS4|PS5)(?:\s*/\s*(PS4|PS5))?\)\s*$")
PS_SUFFIX = re.compile(r"\s*(\(?\s*PS[45]\s*(?:&|and|/)\s*PS[45]\s*\)?|\(PS[45]\)|for PS[45]"
                       r"|-?\s*PlayStation\s?[45] Edition|PS[45])\s*$", re.I)


PS_LIST = "https://www.playstation.com/bin/imagic/gameslist"
PS_LISTS = {"catalog": "plus-games-list", "classics": "plus-classics-list"}
CLASSICS_HTML_STALE = "2023-08-01"  # last change of the HTML Classics list (same 464 entries to Sept 2024)
HTML_UNTIL = "2024-09-05"  # the page stopped carrying the A-Z lists in its HTML; its JSON lists are archived from 2024-09-10


def html_snapshots() -> list[dict]:
    """Monthly Wayback captures of the catalogue page (to Sept 2024), reduced to its two A-Z lists (cached as JSON)."""
    cdx = get("https://web.archive.org/cdx/search/cdx", {
        "url": "playstation.com/en-us/ps-plus/games/", "output": "json", "filter": "statuscode:200",
        "collapse": "timestamp:6", "fl": "timestamp,length"}, min_interval=2)
    out = []
    for ts, _ in cdx[1:]:
        d8 = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
        if d8 >= HTML_UNTIL:
            continue
        path = CACHE / f"ps-plus-games-{ts}.json"
        if not path.exists():
            raw = f"https://web.archive.org/web/{ts}id_/{PS_PAGE}"
            t = fetch_text(raw, min_interval=4)
            gi, ci = t.find(">Game Catalog</h3>"), t.find(">Classics Catalog</h3>")

            def end(start: int, marks: tuple[str, ...]) -> int:  # the next section (Game trials, plans, FAQ)
                return min([j for j in (t.find(mk, start + 1) for mk in marks) if j > start] or [len(t)])

            def items(seg):
                return [x for x in (html.unescape(re.sub(r"<[^>]+>", "", y)).strip() for y in P_ITEM.findall(seg))
                        if x and len(x) < 120]
            stops = (">Game trials</h3>", ">Game Trials</h3>", "Choose your membership plan", "Frequently asked questions")
            path.write_text(json.dumps({
                "ts": ts, "catalog": items(t[gi:min(ci, end(gi, stops))]) if 0 <= gi < ci else [],
                "classics": items(t[ci:end(ci, stops)]) if ci >= 0 else []}), encoding="utf-8")
            (CACHE / re.sub(r"[^A-Za-z0-9]+", "_", raw + "{}")[-180:]).unlink(missing_ok=True)  # lists only
        d = json.loads(path.read_text(encoding="utf-8"))
        out.append({"date": d8, "url": f"https://web.archive.org/web/{ts}/{PS_PAGE}",
                    "catalog": [{"name": x, "device": []} for x in d["catalog"]],
                    "classics": [{"name": x, "device": []} for x in d["classics"]]})
    return out


def reduce_list(text: str) -> list[dict]:
    return [{"name": g.get("name") or g.get("nameEn") or "", "device": g.get("device") or [],
             "concept": g.get("conceptId")} for grp in json.loads(text) for g in grp.get("games", [])]


def json_snapshots(kind: str, today: str) -> list[dict]:
    """The page's own JSON list (Sept 2024 on): one Wayback capture a month (the first on or after the 22nd, just
    after the monthly update on the third Tuesday), then today's live list."""
    url = f"{PS_LIST}?locale=en-us&categoryList={PS_LISTS[kind]}"
    cdx = get("https://web.archive.org/cdx/search/cdx", {
        "url": url, "output": "json", "fl": "timestamp,length", "filter": "statuscode:200"}, min_interval=2)
    by_month: dict[str, list[str]] = defaultdict(list)
    lens = sorted(int(x[1]) for x in cdx[1:])
    for ts, ln in cdx[1:]:
        if int(ln) >= 0.5 * lens[len(lens) // 2]:  # a capture a fraction of the usual size is an error page
            by_month[ts[:6]].append(ts)
    out = []
    for mon, tss in sorted(by_month.items()):
        ts = next((t for t in tss if int(t[6:8]) >= 22), tss[-1])
        path = CACHE / f"ps-{PS_LISTS[kind]}-{ts}.json"
        if not path.exists():
            raw = f"https://web.archive.org/web/{ts}id_/{url}"
            t = fetch_text(raw, min_interval=4)
            path.write_text(json.dumps(reduce_list(t)), encoding="utf-8")
            (CACHE / re.sub(r"[^A-Za-z0-9]+", "_", raw + "{}")[-180:]).unlink(missing_ok=True)
        out.append({"date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", "url": f"https://web.archive.org/web/{ts}/{url}",
                    kind: json.loads(path.read_text(encoding="utf-8"))})
    path = CACHE / f"ps-{PS_LISTS[kind]}-live-{today}.json"
    if not path.exists():
        path.write_text(json.dumps(reduce_list(fetch_text(url, min_interval=5))), encoding="utf-8")
    out.append({"date": today, "url": url, "live": True, kind: json.loads(path.read_text(encoding="utf-8"))})
    return out


def ps_key(t: str) -> tuple[str, str, set[str]]:
    """(display title, fold key, platform hints) of one list entry."""
    # undecodable trademark signs (Wayback captures) go; one inside a word was an apostrophe ("Marvel?s")
    t = re.sub(r"PlayStation[\ufffd\u2122\u00ae]?\s?([45])", r"PlayStation\1", t)
    t = re.sub(r"[\ufffd\u2122\u00ae\u00a9](?=[\s:,)&]|$)", "", t).replace("\ufffd", "'").strip()
    hints: set[str] = {"stream"} if t.endswith("*") else set()  # "*": streamed (in Classics: PS3 games)
    t = t.rstrip("*").strip()
    # the JSON lists (2024 on) spell some classics differently: "Worms Armageddon [PS1 Emulation]",
    # "Summoner PS2 Emulation (2000)", "STAR WARS: Bounty Hunter (Classic, 2002)", "Disney•Pixar Up"
    if (m := re.search(r"\s*[\(\[]\s*(PS[12]|PSP)\s+Emulation\s*[\)\]]\s*$|\s+(PS[12]|PSP) Emulation(\s*\(\d{4}\))?\s*$", t)):
        hints.add((m.group(1) or m.group(2)).lower())
        t = t[:m.start()]
    t = re.sub(r"\s*\(Classic(, \d{4})?\)\s*$", "", t)
    t = re.sub(r"^Disney\W{0,2}Pixar\s+", "", t, flags=re.I)
    if (m := PS_HINT.search(t)):
        hints |= {x.lower() for x in m.groups() if x}
        t = t[:m.start()]
    if (m := PS_SUFFIX.search(t)):
        hints |= {x.lower() for x in re.findall(r"PS[45]", m.group(0), re.I)}
        t = t[:m.start()]
    t = t.strip().rstrip("*").strip()
    return t, tfold(t), hints


def blog_lines() -> list[dict]:
    """'Title | PS5, PS4' lines of PlayStation.Blog PS Plus posts (cached feed pages), with section and date."""
    from playable.harvest.playstation import avail_date  # the same availability-date rule as the Classics harvest
    out, seen = [], set()
    for p in range(1, PS_FEED_PAGES + 1):
        t = get(PS_FEED, {"paged": p} if p > 1 else None, as_json=False, min_interval=2.0)
        for item in re.findall(r"<item>(.*?)</item>", t, re.S):
            title = html.unescape(re.search(r"<title>(.*?)</title>", item, re.S).group(1))
            link = re.search(r"<link>(.*?)</link>", item).group(1).strip()
            if "Southeast Asia" in title or link in seen:
                continue
            seen.add(link)
            pub = parsedate_to_datetime(re.search(r"<pubDate>(.*?)</pubDate>", item).group(1)).date()
            m = re.search(r"<content:encoded><!\[CDATA\[(.*?)\]\]></content:encoded>", item, re.S)
            if not m:
                continue
            lines = [ln.strip() for ln in html.unescape(re.sub(r"<[^>]+>", "\n", m.group(1))).split("\n") if ln.strip()]
            when = avail_date(lines, pub)
            section = None
            for ln in lines:
                if re.search(r"\|\s*Game Catalog\s*$", ln):
                    section = "catalog"
                elif re.search(r"\|\s*(Classics|Classics Catalog)\s*$", ln):
                    section = "classics"
                elif re.search(r"\|\s*(Monthly Games|Game Trials?)\s*$", ln) or ln.startswith("PlayStation Plus Essential"):
                    section = None
                elif section and (e := re.match(r"^(.+?)\s*\|\s*((?:PS\s?VR2|PS[1-5]|PSP)(?:\s*[,/]\s*(?:PS\s?VR2|PS[1-5]|PSP))*)"
                                                r"(?:\s*\((PS1|PS2|PSP|PS)\))?\**\s*$", ln)):
                    plats = {x.lower().replace(" ", "") for x in re.findall(r"PS\s?VR2|PS[1-5]|PSP", e.group(2))}
                    out.append({"title": e.group(1).strip(), "key": tfold(e.group(1).strip()), "section": section,
                                "plats": plats, "orig": (e.group(3) or "").lower(), "date": when.isoformat(),
                                "link": link})
    return out


def harvest_psplus(repo: Repo, out: dict, report: list[str]) -> None:
    today = date.today().isoformat()
    html_snaps = html_snapshots()
    sizes = {k: sorted(len(s[k]) for s in html_snaps) for k in PS_LISTS}
    good = []
    for s in html_snaps:
        bad = [k for k in PS_LISTS if len(s[k]) < 0.6 * sizes[k][len(sizes[k]) // 2]]
        if bad:
            skipped[f"PS Plus: page capture {s['date']} without a full {'/'.join(bad)} list (not used)"] += 1
            notes.append(f"capture {s['url']} not used: {', '.join(f'{k} {len(s[k])} entries' for k in bad)}")
            continue
        good.append(s)
    timeline = {k: good + json_snapshots(k, today) for k in PS_LISTS}
    for k in PS_LISTS:
        stats[f"PS Plus {k}: captures used (page to {good[-1]['date']}, then JSON list, then live {today})"] = \
            len(timeline[k])
    blog = blog_lines()
    stats["PS Plus: blog Game Catalog / Classics lines read"] = len(blog)

    # every title seen, matched once
    seen: dict[tuple[str, str], dict] = {}
    for kind, snaps in timeline.items():
        for s in snaps:
            for e in s[kind]:
                t, k, h = ps_key(e["name"])
                if not k or len(k) < 2:
                    continue
                x = seen.setdefault((kind, t), {"hints": set()})
                x["hints"] |= h | {d.lower() for d in e["device"]}
    # Game Catalog entries are PS4/PS5 games: a work already in the graph must have a PS4/PS5 release, an item must
    # list PS4 or PS5. Classics may be any PlayStation generation.
    ps45 = {"Q5014725", "Q63184502"}

    def has_ps45(w: str) -> bool:
        return any(r.rsplit("@", 1)[-1] in ("ps4", "ps5") for r in repo.work_rels.get(w, ()))
    matchers = {"catalog": Matcher(repo, ps45, family=set(WD_PS), rel_ok=has_ps45),
                "classics": Matcher(repo, set(WD_PS))}
    keys: dict[tuple[str, str], str | None] = {}
    for kind, mk in matchers.items():
        for (t, _), q in mk.match_all(sorted({(t, "") for k, t in seen if k == kind})).items():
            keys[(kind, t)] = q
    ents = {**matchers["classics"].ents, **matchers["catalog"].ents}
    how = matchers["catalog"].how + matchers["classics"].how
    # a spelling that found no work borrows the work of another spelling (same list) with the same folded title
    by_fold: dict[tuple[str, str], set[str]] = defaultdict(set)
    for (kind, t), q in keys.items():
        if q:
            for v in title_variants(t):
                by_fold[(kind, tfold(v))].add(q)
    for kind, t in sorted(seen):
        if not keys.get((kind, t)):
            c = set().union(*(by_fold.get((kind, tfold(v)), set()) for v in title_variants(t)))
            if len(c) == 1:
                keys[(kind, t)] = c.pop()
                how["same folded title as a matched spelling"] += 1
    unmatched = sorted({f"{t} ({kind})" for kind, t in seen if not keys.get((kind, t))})

    def wkey(kind: str, t: str) -> str:
        return keys.get((kind, t)) or f"local:{slug(title_variants(t)[-1].replace(chr(39), ''))}"

    pres: dict[tuple[str, str], list[int]] = defaultdict(list)
    disp: dict[tuple[str, str], str] = {}
    hints: dict[tuple[str, str], set[str]] = defaultdict(set)
    folds: dict[tuple[str, str], set[str]] = defaultdict(set)
    for kind, snaps in timeline.items():
        for i, s in enumerate(snaps):
            for e in s[kind]:
                t, k, _ = ps_key(e["name"])
                if (kind, t) not in seen:
                    continue
                kk = (kind, wkey(kind, t))
                if not pres[kk] or pres[kk][-1] != i:
                    pres[kk].append(i)
                disp.setdefault(kk, t)
                hints[kk] |= seen[(kind, t)]["hints"]
                folds[kk] |= {k} | {tfold(v) for v in title_variants(t)}  # the blog may drop "Standard Edition"
    stats["PS Plus: distinct Game Catalog games"] = sum(1 for k in pres if k[0] == "catalog")
    stats["PS Plus: distinct Classics games"] = sum(1 for k in pres if k[0] == "classics")
    by_blog: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for b in blog:
        by_blog[(b["section"], b["key"])].append(b)

    def releases_for(kind: str, key: str, title: str, h: set[str], bl: list[dict]) -> list[str]:
        ent = ents.get(key, {})
        p400 = {WD_PS[q] for q in claim_ids(ent, "P400") if q in WD_PS}
        if kind == "classics":
            for pre in ("emu:ps-store:", "stream:psplus-premium:"):
                if pre + key in repo.releases or pre + key in out["releases"]:
                    return [pre + key]
            orig = (h | {b["orig"] for b in bl}) & {"ps1", "ps2", "psp", "ps"}
            if orig or (p400 & {"ps1", "ps2", "psp"} and not p400 & {"ps4", "ps5"}):
                rel, mode, plats = f"emu:ps-store:{key}", "native", ["ps4"] + (["ps5"] if "ps5" in h else [])
            elif "ps3" in p400 and not p400 & {"ps4", "ps5"}:
                rel, mode, plats = f"stream:psplus-premium:{key}", "stream", ["ps4", "ps5", "pc"]
            elif p400 & {"ps4", "ps5"} or h & {"ps4", "ps5"}:
                return native(key, title, sorted((h & {"ps4", "ps5"}) or (p400 & {"ps4", "ps5"})))
            elif "stream" in h:  # a starred Classics entry with no PS4/PS5 version known: a PS3 game
                rel, mode, plats = f"stream:psplus-premium:{key}", "stream", ["ps4", "ps5", "pc"]
            else:
                skipped["PS Plus: Classics title whose original platform is unknown (no row)"] += 1
                return []
            if rel not in repo.releases and rel not in out["releases"]:
                out["releases"][rel] = {"release": rel, "title": title, "kind": "emulated" if mode == "native" else "",
                                        "year": first_year(ent) if ent else "", "source": PS_PAGE}
                out["release_of"].append({"release": rel, "work": key, "via": "direct", "source": PS_PAGE})
                for pl in plats:
                    out["runs_on"].append({"release": rel, "platform": pl, "mode": mode, "from": "", "until": "",
                                           "source": PS_LAUNCH_SRC if mode == "stream" else PS_PAGE})
                add_ps_work(key, title, ent)
            return [rel]
        plats = (h & {"ps4", "ps5"}) or {p for b in bl for p in b["plats"] if p in ("ps4", "ps5")}
        if not plats:
            have = {pl for pl in ("ps4", "ps5") if f"{key}@{pl}" in repo.releases}
            plats = have or ({"ps4"} if "ps4" in p400 else {"ps5"} if "ps5" in p400 else {"ps4"})
        return native(key, title, sorted(plats))

    def native(key: str, title: str, plats: list[str]) -> list[str]:
        rels = []
        for pl in plats:
            rel = f"{key}@{pl}"
            if rel not in repo.releases and rel not in out["releases"]:
                out["releases"][rel] = {"release": rel, "title": title, "kind": "", "year": "", "source": PS_PAGE}
                out["release_of"].append({"release": rel, "work": key, "via": "direct", "source": PS_PAGE})
                out["runs_on"].append({"release": rel, "platform": pl, "mode": "native", "from": "", "until": "",
                                       "source": PS_PAGE})
                add_ps_work(key, title, ents.get(key, {}))
            rels.append(rel)
        return rels

    def add_ps_work(key: str, title: str, ent: dict) -> None:
        if key in repo.work_title or key in out["works"]:
            return
        out["works"][key] = {"work": key, "title": label(ent) or title, "year": first_year(ent) if ent else "",
                             "orig_platforms": "", "mobygames_id": (claim_ids(ent, "P11688") or [""])[0] if ent else "",
                             "source": key if key.startswith("Q") else PS_PAGE}

    per, bridged = Counter(), 0
    for kk, idx in sorted(pres.items()):
        kind, key = kk
        snaps = timeline[kind]
        title = disp[kk]
        bl = [b for f in folds[kk] for b in by_blog.get((kind, f), [])]
        rels = releases_for(kind, key, title, hints[kk], bl)
        if not rels:
            continue
        if rels[0].startswith("stream:"):
            # PS3 games (cloud streaming only) are on the page's HTML lists but not in the JSON list that replaced
            # them in Sept 2024: their history stops at the last HTML capture, and a game still listed there stays
            # open (not "gone": the later lists cannot see it either way).
            snaps = snaps[:len(good)]
            idx = [i for i in idx if i < len(good)]
            if not idx:
                continue
        # runs of consecutive captures; one missing capture between two that list it is bridged
        runs, start, prev = [], idx[0], idx[0]
        for i in idx[1:]:
            if i <= prev + 2:
                bridged += i == prev + 2
                prev = i
                continue
            runs.append((start, prev))
            start = prev = i
        runs.append((start, prev))
        svc = "psplus-extra" if kind == "catalog" else "psplus-premium"
        for a, b in runs:
            fh = ""
            if a == 0:
                frm, src = PS_LAUNCH, snaps[0]["url"]
                stats["PS Plus: stints from launch day (in the 2022-06-13 capture)"] += 1
            else:
                lo, hi = snaps[a - 1]["date"], snaps[a]["date"]
                if kind == "classics" and a == len(good):
                    # The page's HTML Classics list stopped changing after Aug 2023 (464 entries in every capture to
                    # Sept 2024): a classic first seen in the JSON list may have joined any time since then.
                    lo = min(lo, CLASSICS_HTML_STALE)
                cands = [x for x in bl if lo < x["date"] <= hi]
                if cands:
                    x = min(cands, key=lambda x: x["date"])
                    frm, src = x["date"], x["link"]
                    stats["PS Plus: join day from a PlayStation.Blog post"] += 1
                else:
                    frm, src, fh = hi, snaps[a]["url"], "true"
                    stats["PS Plus: join = first capture listing it (no blog post found; flagged)"] += 1
            until = snaps[b + 1]["date"] if b + 1 < len(snaps) else ""
            if until:
                stats["PS Plus: stints that ended (until = first capture without it; flagged)"] += 1
            for rel in rels:
                out["offers"].append({"service": svc, "release": rel, "from": frm, "until": until, "source": src,
                                      "from_is_harvest_day": fh, "until_is_harvest_day": "true" if until else ""})
                per[(svc, frm[:4])] += 1
    stats["PS Plus: one-capture gaps bridged"] = bridged
    report += ["## PlayStation Plus Extra (Game Catalog) and Premium (Classics)", "",
               f"Sources: {len(good)} monthly Wayback captures of {PS_PAGE} (A-Z lists in the HTML, "
               f"{good[0]['date']} to {good[-1]['date']}); then the JSON list that page loads "
               f"({PS_LIST}?locale=en-us&categoryList=plus-games-list / plus-classics-list), one Wayback capture a "
               f"month, and the live list on {today}; PlayStation.Blog posts ({PS_FEED}, pages 1-{PS_FEED_PAGES}) "
               "for exact join days.", "",
               "Title matching: " + ", ".join(f"{k} {v}" for k, v in how.items()) + ".", "",
               "| service | year joined | offers |", "|---|---|---|"]
    report += [f"| {s} | {y} | {n} |" for (s, y), n in sorted(per.items())]
    report += ["", f"Unmatched titles (kept under a `local:` key, {len(unmatched)}): " + "; ".join(unmatched), ""]
    report += [f"- {n}" for n in notes] + [""]


# ---------------------------------------------------------------- report text (method, and the hand spot checks)

METHOD = """\
# Subscription catalogue history: Xbox Game Pass 2017-2026, PlayStation Plus Extra/Premium 2022-2026

Written by `src/playable/harvest/subs_history.py` (`python -I -m playable.harvest.subs_history [--part gamepass|psplus|all]`):
the method text and the hand spot checks are kept in the module, the counts are generated. Raw responses are cached
under `data/raw/http/subs_history/` (the PlayStation page captures only as their extracted lists).

## Why

The live feeds start on our first harvest (2026-12-07): before this folder every Game Pass offer began that day, and
PlayStation Plus Extra (Game Catalog) had no rows at all. The graph could not answer "could I play X on Game Pass in
March 2023?" or "was X in PS Plus Extra in 2024?".

## Sources

| part | source | gives |
|---|---|---|
| Game Pass | "Complete Game Pass Master List" Google Sheet by u/ABattleVet (r/XboxGamePass), kept since 2017: https://docs.google.com/spreadsheets/d/1kspw-4paT-eE5-mrCrc4R9tg70lH2ZTFrJOUmOtOytg/edit , read Dec 8, 2026 through its public gviz JSON | per game: the day it joined and left (the sheet *shows* "Mar 2023", the cells hold the day), systems (Xbox / PC), the day it joined Standard (now Premium) and Core (now Essential), and owner's notes with earlier stints ("Returning title: Joined 2/25/21, left 8/31/22") and platform days ("Joined PC 1/21/26") |
| Game Pass tiers | Xbox Wire: PC Game Pass (beta) and Ultimate opened June 9, 2019 (https://news.xbox.com/en-us/2019/06/09/how-to-experience-xbox-game-pass-for-pc/ , https://news.xbox.com/en-us/2019/06/09/xbox-game-pass-ultimate-now-available/); Core became Essential and Standard became Premium, both gaining PC, on Oct 1, 2025 (https://news.xbox.com/en-us/2025/10/01/xbox-game-pass-ultimate-premium-essential-plans) | tier boundaries |
| PS Plus, Jun 2022 - Sep 2024 | monthly Wayback captures of the official page https://www.playstation.com/en-us/ps-plus/games/ , whose HTML then carried the full A-Z Game Catalog and Classics Catalog lists | which games were listed each month |
| PS Plus, Sep 2024 - today | the JSON lists that page has loaded since Sept 2024, https://www.playstation.com/bin/imagic/gameslist?locale=en-us&categoryList=plus-games-list (and `plus-classics-list`): one Wayback capture a month (the first on or after the 22nd, just after the monthly update on the third Tuesday) plus the live list of Dec 8, 2026 | which games were listed, with PS4/PS5 device flags |
| PS Plus join days | PlayStation.Blog monthly Game Catalog posts (tag feed https://blog.playstation.com/tag/playstation-plus/feed/ pages 1-15, cached by the PlayStation harvester; its availability-date rule) | the day a game joined, when a post announcing it falls between the last capture without it and the first with it |

The Game Pass sheet is a community source, not Microsoft's. It is the only source found with a dated join *and* leave
for every title since 2017 (enwiki has no Game Pass list; Xbox Wire announces joins and leaves in ~400 differently
written posts). The spot checks at the end test it against Xbox Wire and news posts.

## Tier mapping (Game Pass)

Our service ids model today's tiers (`data/curated/services.yaml`); no service id was added. History maps like this:

| historical tier | dates | our service id | why |
|---|---|---|---|
| Xbox Game Pass (console; the only tier) | Jun 1, 2017 - Jun 8, 2019 | `gamepass-ultimate` (console releases) | It is the full console catalogue that every later full-catalogue tier (Game Pass for Console 2019-2024, Ultimate) kept. "With Game Pass in March 2018" means this catalogue. The node is named Ultimate, which did not exist yet: a naming compromise instead of a new id whose catalogue would be identical. |
| Xbox Game Pass for Console | Jun 2019 - Sep 2024 | `gamepass-ultimate` (console) | the same catalogue as Ultimate on console |
| Xbox Game Pass Ultimate | Jun 9, 2019 - | `gamepass-ultimate` (console and `@pc`) | same tier |
| (Xbox) PC Game Pass | Jun 9, 2019 - | `pc-gamepass`, and `gamepass-ultimate` on the `@pc` release | Ultimate includes the PC catalogue; the live feed writes both, so history does too |
| Game Pass Core | Sep 14, 2023 - Sep 30, 2025, console only | `gamepass-essential` (console) | renamed Essential on Oct 1, 2025 |
| Game Pass Standard | Sep 12, 2024 - Sep 30, 2025, console only | `gamepass-premium` (console) | renamed Premium on Oct 1, 2025 |
| Essential / Premium on PC | Oct 1, 2025 - | `gamepass-essential` / `gamepass-premium` on `@pc` | so a PC row of these tiers never starts before Oct 1, 2025 |

A PC row never starts before June 9, 2019: a game marked "Xbox / PC" whose only day is earlier (console first, PC day
unknown) gets no PC row rather than a made-up day. Retro Classics games (Atari 2600, DOS, Amiga, ... inside the
Retro Classics app) get one emulated release each, `emu:retro-classics:<work>`.

## How the rows meet the live feed (build.py, live.py)

`build.py` does not merge offers: every CSV row becomes its own `OFFERS` edge, and the route query takes any edge with
`from <= asof < until`. History and the live feed therefore sit side by side on the same `(service, release)`, and
**no builder change was needed**. One rule keeps the nightly job unchanged: every Game Pass history row is closed by
2026-12-07, the day the live feed's rows start. A stint still running then gets `until = 2026-12-07`, which
`build.harvest_day()` flags (`until_is_harvest_day`), so the "left a subscription" query never shows it as a departure.

- `live.py` diffs only *open* Game Pass edges against `data/sources/xbox/offers.csv`; history adds none. Checked:
  `python -I -m playable.live --dry-run` on a store built with this folder reports the same 2,762 open offers and
  0 joins / 0 leaves as a store without it.
- The nightly "live store answers like a rebuild" check is unaffected for the same reason.
- History lands on the release the live feed uses when the work is in the feed (the edge continues on the same node),
  else on an existing `<QID>@xboxone` / `@xboxseries` / `@xbox360` / `@pc` release, else on a release created here.

PlayStation has no live feed: its rows end where the lists end (no `until` = still listed on Dec 8, 2026).

## Dates: exact, and "seen by"

- Game Pass: every date is a sheet day value; a stint still running at our first harvest ends 2026-12-07 (flagged).
- PS Plus joins: June 13, 2022 (North American launch) for games in the launch-day capture; the PlayStation.Blog
  availability day when a post announcing the game falls between the captures; otherwise the first capture that
  lists it, with `from_is_harvest_day = true` (only when the archive saw it).
- PS Plus leaves: the first capture that no longer lists it, always `until_is_harvest_day = true` (Sony does not post
  removals; the real day lies between the two captures, usually the third Tuesday of that month). Saved "joined" /
  "left" queries leave flagged dates out; as-of routes use them (the Antstream convention). The two optional columns
  are read by `build.harvest_day()`.
- One missing capture between two that list a game is bridged (a re-spelt title or a page glitch, not a leave).
- PS3 games (cloud streaming only) are on the HTML lists but not in the JSON lists that replaced them: their history
  stops at the last HTML capture (Sept 1, 2024), and a game still listed there stays open.

## Matching titles to works

In order, each accepted only if unambiguous: (1) an existing work or release with the same folded title (and a year
within one of the game's release year when both are known), preferring Wikidata keys; (2) the enwiki article of the
title, "<title> (video game)" or "<title> (<year> video game)", accepted for a game item (P31) with an Xbox/PC (or
PlayStation) platform (P400) whose label or article title is the title and whose first release is not after the
game's; (3) an exact Wikidata English label or alias (SPARQL, 80 titles a query) with the same checks; (4) the same
with shouty capitals normalised and a trailing "...: <words> Edition / Cut" dropped. Anything else keeps a
`local:<slug>` key (the scheme the Xbox live feed uses, so the two meet on the same node).
"""
CHECKS = """\
## Spot checks (by hand, Dec 8, 2026)

Each row below was compared with a source outside the one it came from (Xbox Wire, PlayStation.Blog, or a news post
quoting Microsoft's or Sony's "leaving soon" lists). "Bracket" means our flagged `until` is the first capture without
the game and the real day falls between that capture and the one before it, as designed.

| # | row (service, release, from -> until) | checked against | result |
|---|---|---|---|
| 1 | gamepass-ultimate, Red Dead Redemption 2 @xboxone, 2020-05-07 -> 2020-09-07 (console only) | GameSpot "Red Dead Redemption 2 Out Now On Xbox Game Pass" (May 7, 2020, console only); Pure Xbox "Reminder: Red Dead Redemption 2 leaves Xbox Game Pass today" (Sept 7, 2020) | match |
| 2 | gamepass-ultimate, Final Fantasy XV, until 2021-01-29 | Pure Xbox "These 8 games are leaving Xbox Game Pass today (Jan 29)" (2021) | match (some outlets first said Jan 31) |
| 3 | gamepass-ultimate, Life is Strange: True Colors, from 2022-04-12, until 2023-04-15 | Twinfinite "Xbox Game Pass adds MLB The Show 22, Life is Strange: True Colors ... in April" (2022); Pure Xbox "Seven Games Are Leaving Xbox Game Pass Today (April 15)" (2023) | match |
| 4 | gamepass-ultimate / pc-gamepass, Stellaris, until 2026-07-15 | Xbox Wire, July 7, 2026 wave 1 post, "Leaving July 15" (https://news.xbox.com/en-us/2026/07/07/xbox-game-pass-july-2026-wave-1/) | match |
| 5 | gamepass-essential, Stellaris, from 2025-12-03 | Pure Xbox "Three Games Are Available Today With Xbox Game Pass Essential (December 3)" (2025) | match |
| 6 | pc-gamepass, Galactic Civilizations III @pc, until 2024-02-15 (PC only) | Pure Xbox "Reminder: Xbox Game Pass is losing two games this week (February 15)" (2024): PC | match |
| 7 | gamepass-ultimate, Elite Dangerous, earlier stint 2021-02-25 -> 2022-08-31 (from the owner's note), console only | Pure Xbox "10 major games are leaving Xbox Game Pass today (August 31)" (2022): console + cloud, no PC | leave day and console-only match; join day not found in the results |
| 8 | pc-gamepass, RoadCraft @pc, from 2026-01-21 (owner's note "Joined PC 1/21/26") | Xbox Wire Jan 20, 2026 wave 2 post; XboxEra Jan 21, 2026 "RoadCraft ... joins PC Game Pass" | match |
| 9 | gamepass-ultimate, LEGO City Undercover, 2019-07-11 -> 2020-01-01 | Windows Central "Just Cause 3 and Lego City Undercover leave Xbox Game Pass soon" | not confirmed: leaving at the turn of 2019/2020, no day found |
| 10 | gamepass-ultimate, DOOM (2016 sheet row), until 2024-08-20 | Microsoft Store: DOOM + DOOM II replaced the separate releases on Aug 8, 2024 | not confirmed (sheet day unverified) |
| 11 | gamepass-ultimate, Farming Simulator 19, 2021-07-15 -> 2022-05-31 | Pure Xbox (June 2021) "heading to Xbox Game Pass" in July 2021; reports of an end-of-May 2022 exit | months match, days not confirmed |
| 12 | psplus-extra / psplus-premium, launch-day rows from 2022-06-13 | PlayStation.Blog May 16, 2022 (https://blog.playstation.com/2022/05/16/20220516-psplus/): North and South America on June 13 | match |
| 13 | psplus-extra, Red Dead Redemption 2 @ps4, 2022-06-13 -> 2022-10-02 (flagged) | Push Square "Reminder: Red Dead Redemption 2 is removed from PS Plus Extra tomorrow" (Sept 2022), GameRant: Sept 20, 2022 | bracket (Sept 12 capture lists it, Oct 2 does not) |
| 14 | psplus-extra, Grand Theft Auto V, 2023-12-19 -> 2024-07-01 (flagged) | PlayStation.Blog Dec 13, 2023 post (available Dec 19); Push Square / GTA BOOM: left June 18, 2024 | join match; leave bracket |
| 15 | psplus-extra, Red Dead Redemption 2, 2024-05-21 -> 2024-11-26 (flagged) | PlayStation.Blog May 15, 2024 post; Digital Trends: removal Nov 19, 2024 | join match; leave bracket |
| 16 | psplus-extra, Grand Theft Auto V and Red Dead Redemption 2, until 2026-11-22 (flagged) | Push Square "11 PS Plus Extra game removals for November 2026 confirmed": Nov 17, 2026 | bracket |
| 17 | psplus-extra, Horizon Forbidden West, from 2023-02-21 | PlayStation.Blog Feb 15, 2023 post: "All games will be available on Tuesday February 21" | match |
| 18 | psplus-premium, Jak and Daxter: The Precursor Legacy and Ape Escape 2 (emu:ps-store), from 2022-06-13 | the 2022-06-13 capture of the official page lists both in the Classics Catalog (they replace undated rows, see below) | match |
| 19 | psplus-extra, Back 4 Blood, from 2023-01-17 | PlayStation.Blog Jan 11, 2023 Game Catalog post (available Jan 17) | match |
| 20 | psplus-extra, Horizon Forbidden West, second stint from 2026-10-27 | PlayStation.Blog Oct 14, 2026 post | posts with staggered days get the latest day named in the intro (the PlayStation harvester's rule): may be up to a week late for the post's other games |

Result: of 11 Game Pass rows, 8 match an outside source, 3 could not be confirmed to the day, none is contradicted.
All 9 PS Plus rows match (joins) or bracket the reported day (leaves). One PS Plus row is doubtful: the PS3 streaming
Demon's Souls leaves the HTML Classics list in June 2023, but no report of a removal was found (see below).

## Known errors and gaps

- **EA Play** (inside Ultimate since Nov 10, 2020 on console, Dec 15, 2020 on PC) is not covered: the sheet keeps it on
  a separate tab with no leave dates. Two master-list rows with EA Access dates from before Game Pass existed (NHL 17,
  NBA Live 16) are skipped.
- **Re-runs on Game Pass** are only known where the sheet's owner noted the earlier stint (64 stints); a game that
  left and came back without a note has only its latest stint.
- **PC before June 9, 2019**: 82 "Xbox / PC" games joined on console before PC Game Pass existed; their PC day is
  unknown, so they have no PC history row (the live feed has them from 2026-12-07 if still offered).
- **Game Pass on Xbox 360 / original Xbox**: 10 backward-compatible games have no BC release in the graph to hang the
  offer on; they are skipped.
- **PS Plus leave days** are "gone by" the first capture without the game (flagged); with roughly monthly captures the
  real day is up to a month earlier. Join days without a blog post are "listed by" the first capture (flagged).
- **PS Plus blog days**: a post naming several days ("one game today, the rest on the 21st") gives every game the latest
  day in its intro (the PlayStation harvester's rule), so a few joins are up to a week late.
- **PS3 streaming games** are not in the JSON lists the page has used since Sept 2024: their history stops at the
  last HTML capture (Sept 1, 2024) and a game still listed then stays open.
- **117 Classics entries** whose original platform could not be told (no Wikidata platform, no "(PS1/PS4)" hint, no
  streaming star) have no row.
- **US lists only**: the Game Pass sheet and the PlayStation page are the US catalogues; other regions differ.
- The Game Pass sheet is a community list; Xbox Wire was used only to check it (spot checks above).
- **The HTML Classics list went stale**: from Aug 2023 to Sept 2024 every capture shows the same 464 Classics entries,
  while the Game Catalog list kept changing. A classic added in that window is first seen in the Sept 25, 2024 JSON
  list (its join day then comes from a PlayStation.Blog post since Aug 2023 when there is one, else it is flagged);
  a classic removed in that window keeps a flagged `until` of 2024-09-25, so it may be overstated by up to a year.

- **PS3 leaves are weak evidence**: a PS3 title missing from one HTML list may be a page edit, not a removal (Demon's
  Souls, gone from the list in June 2023, has no removal report). Rows from other sources that keep such a game open
  are left alone.
- **Remakes**: a Game Catalog title is matched only to a work with a PS4/PS5 release or platform, so the PS5 Demon's
  Souls is not filed under the 2009 PS3 game; a remake whose Wikidata item lacks PS4/PS5 stays `local:`.

## Rows removed from another source: data/sources/playstation/offers.csv (38 of 147)

Allowed by the coverage brief (rule 4: remove rows that are wrong). The PlayStation harvester is not changed, so a
re-run of it would bring these rows back; drop them again or have it read this folder.

- 33 `psplus-premium` rows with **no start date** (PS2 classics from the undated enwiki list): an empty `from` means
  "always", but Premium opened on June 13, 2022. Each now has dated rows here from the official lists: Q1166163,
  Q1166169, Q1265969, Q1584849, Q1605942, Q1619582, Q1784103, Q1909600, Q2058722, Q2059122, Q2109752, Q2135987,
  Q2336501, Q2441816, Q2471974, Q2500418, Q2711226, Q3542870, Q3735513, Q3888350, Q40627, Q4117112, Q526700, Q55219,
  Q55229, Q55232, Q618121, Q644793, Q665785, Q7335957, Q7601148, Q7750358, Q960458 (all `emu:ps-store:<QID>`).
- 5 rows **still open although the official lists dropped the game**, where our dated rows cover the same start:
  Toy Story 3 (Q195280, gone by 2026-09-29), Soulcalibur: Broken Destiny (Q2635263, by 2025-03-24), Toy Story 2: Buzz
  Lightyear to the Rescue (Q2709135, by 2026-09-29), Buzz Lightyear of Star Command (Q5003536, by 2026-10-19), Kingdom
  of Paradise (Q6412638, by 2024-09-25).
- Kept: `stream:psplus-premium:Q1153708` (Demon's Souls, PS3 streaming, open from 2022-06-13), see above.
"""


# ---------------------------------------------------------------- entry point

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", choices=["gamepass", "psplus", "all"], default="all")
    a = ap.parse_args(argv)
    repo = Repo()
    out = {"works": {}, "releases": {}, "release_of": [], "runs_on": [], "offers": []}
    report: list[str] = [f"# Subscription catalogue history (generated {date.today()})", ""]
    if a.part in ("gamepass", "all"):
        harvest_gamepass(repo, out, report)
    if a.part in ("psplus", "all"):
        harvest_psplus(repo, out, report)
    n = {"works.csv": write("works.csv", list(out["works"].values())),
         "releases.csv": write("releases.csv", list(out["releases"].values())),
         "release_of.csv": write("release_of.csv", out["release_of"]),
         "runs_on.csv": write("runs_on.csv", out["runs_on"]),
         "offers.csv": write("offers.csv", out["offers"])}
    report += ["## Rows written", ""] + [f"- {k}: {v}" for k, v in n.items()]
    report += ["", "## Counts", ""] + [f"- {k}: {v}" for k, v in sorted(stats.items())]
    report += ["", "## Skipped", ""] + [f"- {v} x {k}" for k, v in sorted(skipped.items())]
    report += [""] + tables(repo, out)
    text = METHOD + "\n" + "\n".join(report) + "\n" + CHECKS
    (OUT / "report.md").write_text(text, encoding="utf-8", newline="\n")
    print("\n".join(report[-40:]))
    return 0


def tables(repo: Repo, out: dict) -> list[str]:
    """Offers per service and year joined, and games in each catalogue on Jan 1 of each year."""
    rows = out["offers"]
    work = dict(repo.rel_work) | {r["release"]: r["work"] for r in out["release_of"]}
    svcs = sorted({r["service"] for r in rows})
    years = sorted({r["from"][:4] for r in rows})
    lines = ["## Offers per service and year joined", "", "| service | " + " | ".join(years) + " | total |",
             "|---" * (len(years) + 2) + "|"]
    for sv in svcs:
        c = Counter(r["from"][:4] for r in rows if r["service"] == sv)
        lines.append(f"| {sv} | " + " | ".join(str(c.get(y, "")) for y in years) + f" | {sum(c.values())} |")
    ys = list(range(2018, 2027))
    lines += ["", "## Games in each catalogue on January 1 (these rows only; from 2026-12-07 the live feed's rows)", "",
              "| service | " + " | ".join(map(str, ys)) + " |", "|---" * (len(ys) + 1) + "|"]
    for sv in svcs:
        cells = []
        for y in ys:
            d = f"{y}-01-01"
            cells.append(str(len({work.get(r["release"], r["release"]) for r in rows if r["service"] == sv
                                  and r["from"] <= d and (not r["until"] or d < r["until"])})))
        lines.append(f"| {sv} | " + " | ".join(cells) + " |")
    return lines + [""]


if __name__ == "__main__":
    sys.exit(main())

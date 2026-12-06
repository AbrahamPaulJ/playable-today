"""Nintendo harvester: Nintendo Classics (NSO) catalogues and first-party Switch remasters/compilations.

Part 1 parses the per-system tables on the enwiki page "Nintendo Classics" and writes one emulated release per
(service, work) with its add date and, where the table says so, its removal date.
Part 2 writes Nintendo-published Switch remasters, remakes, ports and compilations from a short hand-picked list;
every date in that list must be found in the cited Wikipedia article (near a keyword) or the product is skipped.

Run: python -m playable.harvest.nintendo   (outputs in data/sources/nintendo/)
"""
from __future__ import annotations

import re
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime

import mwparserfromhell as mwp
import requests

from playable.harvest.common import SOURCES, get, qids_for_titles, wikitext, write_csv

H = "nintendo"
PAGE = "Nintendo Classics"
TODAY = date.today().isoformat()

# Official pages checked by hand (Dec 6, 2026) for the tier and platform rules; also used in services.yaml.
OFFICIAL_CLASSICS = "https://www.nintendo.com/us/online/nintendo-switch-online/classic-games/"
OFFICIAL_PLANS = "https://www.nintendo.com/us/switch/online/"
OFFICIAL_FAQ = "https://www.nintendo.com/us/online/nintendo-switch-online/"
OFFICIAL_BC = "https://www.nintendo.com/us/gaming-systems/switch-2/transfer-guide/compatible-games/"

# Table caption -> (service, platform or None when the table has a Platform column).
TABLES = {
    "List of NES games on Nintendo Classics": ("nso", "nes"),
    "List of SNES games on Nintendo Classics": ("nso", "snes"),
    "List of Game Boy and Game Boy Color games on Nintendo Classics": ("nso", None),
    "List of Nintendo 64 games on Nintendo Classics": ("nso-expansion", "n64"),
    "List of Sega Genesis / Mega Drive games on Nintendo Classics": ("nso-expansion", "genesis"),
    "List of Game Boy Advance games on Nintendo Classics": ("nso-expansion", "gba"),
    "List of GameCube games on Nintendo Classics": ("nso-gamecube", "gamecube"),
    "List of Virtual Boy games on Nintendo Classics": ("nso-expansion", "virtualboy"),
}
PLATFORM_CELL = {"GB": "gb", "GBC": "gbc"}

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def wp_url(title: str, rev: int) -> str:
    return f"https://en.wikipedia.org/w/index.php?title={title.replace(' ', '_')}&oldid={rev}"


def parse_date(text: str) -> str | None:
    m = re.search(r"(%s) (\d{1,2}), (\d{4})" % "|".join(MONTHS), text)
    if not m:
        return None
    return datetime.strptime(m.group(0), "%B %d, %Y").date().isoformat()


def norm_title(t: str) -> str:
    t = t.strip().replace("_", " ")
    t = re.sub(r"\s+", " ", t)
    return t[:1].upper() + t[1:]


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def clean_cell(code: mwp.wikicode.Wikicode) -> mwp.wikicode.Wikicode:
    """Drop refs, notes and other templates; unwrap {{sort|key|shown}} to its shown part."""
    code = mwp.parse(str(code))
    for tag in code.filter_tags(recursive=False):
        if str(tag.tag).lower() in ("ref", "small"):
            try:
                code.remove(tag)
            except ValueError:
                pass
    for tpl in code.filter_templates(recursive=False):
        name = str(tpl.name).strip().lower()
        try:
            if name == "sort" and tpl.has(2):
                code.replace(tpl, str(tpl.get(2).value))
            else:
                code.remove(tpl)
        except ValueError:
            pass
    return code


def table_rows(table_code: str) -> list[list]:
    """Rows of a wikitable as lists of td/th Tag nodes, with rowspans expanded."""
    parsed = mwp.parse(table_code)
    rows = []
    pending: dict[int, list] = {}  # column -> [remaining rows, cell]
    for tr in parsed.filter_tags(matches=lambda n: n.tag == "tr", recursive=True):
        cells = [c for c in tr.contents.filter_tags(recursive=False) if c.tag in ("td", "th")]
        if not cells and not pending:
            continue
        row, col, it = [], 0, iter(cells)
        while True:
            if col in pending and pending[col][0] > 0:
                row.append(pending[col][1])
                pending[col][0] -= 1
                col += 1
                continue
            c = next(it, None)
            if c is None:
                break
            if c.has("rowspan"):
                try:
                    n = int(str(c.get("rowspan").value).strip())
                except ValueError:
                    n = 1
                if n > 1:
                    pending[col] = [n - 1, c]
            row.append(c)
            col += 1
        pending = {k: v for k, v in pending.items() if v[0] > 0}
        if row and all(c.tag == "th" for c in row):
            continue
        if row:
            rows.append(row)
    return rows


def resolve(titles: list[str]) -> tuple[dict[str, str], set[str], set[str]]:
    """title -> QID, plus titles that redirect into a section (#fragment) and titles that are disambiguation pages.
    The redirect query reuses qids_for_titles' exact request, so it comes from the cache."""
    qids = qids_for_titles(titles)
    to_section, disambig = set(), set()
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        d = get("https://en.wikipedia.org/w/api.php", {
            "action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "redirects": "1",
            "titles": "|".join(batch), "format": "json", "formatversion": "2"})
        q = d["query"]
        norm = {x["from"]: x["to"] for x in q.get("normalized", [])}
        frag = {x["from"]: x.get("tofragment") for x in q.get("redirects", [])}
        for t in batch:
            if frag.get(norm.get(t, t)):
                to_section.add(t)
        d = get("https://en.wikipedia.org/w/api.php", {
            "action": "query", "prop": "pageprops", "ppprop": "disambiguation", "redirects": "1",
            "titles": "|".join(batch), "format": "json", "formatversion": "2"})
        q = d["query"]
        alias = {}
        for kind in ("normalized", "redirects"):
            for x in q.get(kind, []):
                alias[x["to"]] = alias.get(x["from"], x["from"])
        for p in q.get("pages", []):
            if "disambiguation" in p.get("pageprops", {}):
                disambig.add(alias.get(p["title"], p["title"]))
    return qids, to_section, disambig


def series_items(qids: list[str]) -> set[str]:
    """QIDs whose English Wikidata description calls them a series or franchise (not a single game)."""
    found = set()
    qids = sorted(set(qids))
    for i in range(0, len(qids), 50):
        d = patient(get, "https://www.wikidata.org/w/api.php", {
            "action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": "descriptions",
            "languages": "en", "format": "json"})
        for k, e in d.get("entities", {}).items():
            desc = e.get("descriptions", {}).get("en", {}).get("value", "").lower()
            if re.search(r"\b(series|franchise)\b", desc):
                found.add(k)
    return found


# ---------------------------------------------------------------- part 1: Nintendo Classics

def harvest_classics(out: dict, report: dict) -> None:
    text, rev = patient(wikitext, PAGE)
    src = wp_url(PAGE, rev)
    report["classics_rev"] = rev
    tables = re.findall(r"^\{\|.*?^\|\}", text, flags=re.S | re.M)
    parsed_rows = []  # (service, platform, add, until, link, shown, row_no)
    reasons = Counter()
    read = Counter()
    seen_tables = set()
    for tbl in tables:
        cap = re.search(r"^\|\+\s*(.+)$", tbl, flags=re.M)
        if not cap or cap.group(1).strip() not in TABLES:
            continue
        caption = cap.group(1).strip()
        seen_tables.add(caption)
        service, fixed_platform = TABLES[caption]
        for row in table_rows(tbl):
            read[caption] += 1
            want = 5 if fixed_platform else 6
            if len(row) != want:
                reasons["malformed row (cell count)"] += 1
                continue
            date_cell, game_cell = row[0], row[1]
            if fixed_platform:
                platform, na_cell = fixed_platform, row[3]
            else:
                platform = PLATFORM_CELL.get(mwp.parse(str(row[3].contents)).strip_code().strip())
                na_cell = row[4]
                if not platform:
                    reasons["unknown platform cell"] += 1
                    continue
            style = str(game_cell.get("style").value) if game_cell.has("style") else ""
            if "lightyellow" in style.lower():
                reasons["SP variant (not a separate game)"] += 1
                continue
            raw_game = str(game_cell.contents)
            added = parse_date(clean_cell(date_cell.contents).strip_code())
            if not added:
                reasons["no add date (TBA)" if "tba" in str(date_cell.contents).lower()
                        else "unparseable add date"] += 1
                continue
            na = str(na_cell.contents)
            if "{{na}}" in na.replace(" ", "").lower():
                reasons["not offered in NA/PAL (Japan only)"] += 1
                continue
            if "{{ya}}" not in na.replace(" ", "").lower():
                reasons["unclear NA/PAL availability"] += 1
                continue
            until = ""
            if "<s>" in raw_game.lower():
                m = re.search(r"removed on ([A-Z][a-z]+ \d{1,2}, \d{4})", raw_game)
                if not m:
                    reasons["struck out without a removal date"] += 1
                    continue
                until = parse_date(m.group(1))
            game = clean_cell(game_cell.contents)
            links = [l for l in game.filter_wikilinks()
                     if not str(l.title).strip().lower().startswith(("file:", "image:", "category:"))]
            shown = re.sub(r"\s+", " ", game.strip_code()).strip().strip("'").strip()
            if not shown:
                reasons["empty game cell"] += 1
                continue
            link = norm_title(str(links[0].title)) if links else None
            parsed_rows.append((service, platform, added, until, link, shown))
    missing = set(TABLES) - seen_tables
    if missing:
        raise SystemExit(f"tables not found on {PAGE}: {sorted(missing)}")

    titles = sorted({r[4] for r in parsed_rows if r[4]})
    qids, to_section, disambig = patient(resolve, titles)
    series = series_items([qids[l] for l in titles if l in qids])
    keyed = []
    for service, platform, added, until, link, shown in parsed_rows:
        if link and "#" in link:
            work = f"wp:{link}"
            reasons["(written) link points into a section: wp: key"] += 1
        elif link and (link in disambig):
            reasons["link is a disambiguation page"] += 1
            continue
        elif link and link in to_section:
            work = f"wp:{link}"
            reasons["(written) redirect into a section: wp: key"] += 1
        elif link and link in qids and qids[link] in series:
            work = f"local:{slug(shown)}"  # several games can link the same series article
            reasons["(written) linked item is a series, not a game: local: key"] += 1
        elif link and link in qids:
            work = qids[link]
        elif link:
            work = f"local:{slug(shown)}"
            reasons["(written) red link, no QID: local: key"] += 1
        else:
            work = f"local:{slug(shown)}"
            reasons["(written) no wiki link: local: key"] += 1
        keyed.append((service, platform, added, until, work, shown))

    # One release per (service, work); several table rows can name the same work (e.g. GB and GBC versions).
    by_rel: dict[str, dict] = {}
    for service, platform, added, until, work, shown in keyed:
        rel = f"emu:{service}:{work}"
        r = by_rel.get(rel)
        if r:
            reasons["duplicate (service, work) merged"] += 1
            r["platforms"].add(platform)
            if added < r["from"]:
                r["from"] = added
            if r["until"] and (not until or until > r["until"]):
                r["until"] = until
            continue
        by_rel[rel] = {"service": service, "work": work, "title": shown, "from": added, "until": until,
                       "platforms": {platform}}
    for rel, r in sorted(by_rel.items()):
        out["releases"].append({"release": rel, "title": r["title"], "kind": "emulated",
                                "year": r["from"][:4], "source": src})
        out["release_of"].append({"release": rel, "work": r["work"], "via": "direct", "source": src})
        out["offers"].append({"service": r["service"], "release": rel, "from": r["from"], "until": r["until"],
                              "source": src})
        w = out["works"].setdefault(r["work"], {"work": r["work"], "title": r["title"], "year": "",
                                                "orig_platforms": set(), "mobygames_id": "", "source": src})
        w["orig_platforms"] |= r["platforms"]
    report["classics_read"] = dict(read)
    report["classics_reasons"] = dict(reasons)
    report["classics_rows_kept"] = len(keyed)
    report["classics_by_service"] = dict(Counter(r["service"] for r in by_rel.values()))
    report["classics_future"] = sum(1 for r in by_rel.values() if r["from"] > TODAY)


# ---------------------------------------------------------------- part 2: Switch remasters and compilations
# Each product: the enwiki title of the product (may redirect to a section of the original's article), kind,
# the original work title(s), via (direct for one game, includes for a compilation), dates, and a keyword that
# must appear within WINDOW characters of every date in the article text (evidence; otherwise skipped).
WINDOW = 1500
PRODUCTS = [
    dict(title="Super Mario 3D All-Stars", kind="compilation", via="includes",
         works=["Super Mario 64", "Super Mario Sunshine", "Super Mario Galaxy"],
         sold="2020-09-18", until="2021-03-31", key="release"),
    dict(title="Metroid Prime Remastered", kind="remaster", via="direct", works=["Metroid Prime"],
         sold="2023-02-08", key="Remastered"),
    dict(title="The Legend of Zelda: Skyward Sword HD", kind="remaster", via="direct",
         works=["The Legend of Zelda: Skyward Sword"], sold="2021-07-16", key="HD"),
    dict(title="The Legend of Zelda: Link's Awakening (2019 video game)", kind="remake", via="direct",
         works=["The Legend of Zelda: Link's Awakening"], sold="2019-09-20", key="release"),
    dict(title="Super Mario RPG (2023 video game)", kind="remake", via="direct", works=["Super Mario RPG"],
         sold="2023-11-17", key="remake"),
    dict(title="Advance Wars 1+2: Re-Boot Camp", kind="remake", via="includes",
         works=["Advance Wars", "Advance Wars 2: Black Hole Rising"], sold="2023-04-21", key="release"),
    dict(title="Paper Mario: The Thousand-Year Door (2024 video game)", kind="remake", via="direct",
         works=["Paper Mario: The Thousand-Year Door"], sold="2024-05-23", key="Switch"),
    dict(title="Luigi's Mansion 2 HD", kind="remaster", via="direct", works=["Luigi's Mansion: Dark Moon"],
         sold="2024-06-27", key="HD"),
    dict(title="Donkey Kong Country Returns HD", kind="remaster", via="direct",
         works=["Donkey Kong Country Returns"], sold="2025-01-16", key="HD"),
    dict(title="Xenoblade Chronicles: Definitive Edition", kind="remaster", via="direct",
         works=["Xenoblade Chronicles (video game)"], sold="2020-05-29", key="Definitive"),
    dict(title="Xenoblade Chronicles X: Definitive Edition", kind="remaster", via="direct",
         works=["Xenoblade Chronicles X"], sold="2025-03-20", key="Definitive"),
    dict(title="Kirby's Return to Dream Land Deluxe", kind="remake", via="direct",
         works=["Kirby's Return to Dream Land"], sold="2023-02-24", key="Deluxe"),
    dict(title="Mario vs. Donkey Kong (2024 video game)", kind="remake", via="direct",
         works=["Mario vs. Donkey Kong"], sold="2024-02-16", key="Switch"),
    dict(title="Pikmin 3 Deluxe", kind="port", via="direct", works=["Pikmin 3"], sold="2020-10-30", key="Deluxe"),
    dict(title="New Super Mario Bros. U Deluxe", kind="port", via="direct", works=["New Super Mario Bros. U"],
         sold="2019-01-11", key="Deluxe"),
    dict(title="Super Mario 3D World + Bowser's Fury", kind="port", via="direct", works=["Super Mario 3D World"],
         sold="2021-02-12", key="Fury"),
    dict(title="Donkey Kong Country: Tropical Freeze", kind="port", via="direct",
         works=["Donkey Kong Country: Tropical Freeze"], sold="2018-05-04", key="Switch"),
    dict(title="Captain Toad: Treasure Tracker", kind="port", via="direct",
         works=["Captain Toad: Treasure Tracker"], sold="2018-07-13", key="Switch"),
    dict(title="Fire Emblem: Shadow Dragon and the Blade of Light", kind="port", via="direct",
         works=["Fire Emblem: Shadow Dragon and the Blade of Light"], sold="2020-12-04", until="2021-03-31",
         key="Switch"),
    dict(title="Pokémon Brilliant Diamond and Shining Pearl", kind="remake", via="direct",
         works=["Pokémon Diamond and Pearl"], sold="2021-11-19", key="release"),
    dict(title="Famicom Detective Club: The Missing Heir", kind="remake", via="direct",
         works=["Famicom Detective Club: The Missing Heir"], sold="2021-05-14", key="Switch"),
    # Compilations with no enwiki article of their own (redirect into a section or missing): skipped, see report.
    dict(title="Pikmin 1+2", kind="compilation", via="includes", works=["Pikmin (video game)", "Pikmin 2"],
         sold="2023-06-21", key="1+2"),
    dict(title="Super Mario Galaxy + Super Mario Galaxy 2", kind="compilation", via="includes",
         works=["Super Mario Galaxy", "Super Mario Galaxy 2"], sold="2025-10-02", key="Galaxy 2"),
]


def date_forms(iso: str) -> list[str]:
    d = date.fromisoformat(iso)
    m = MONTHS[d.month - 1]
    return [f"{m} {d.day}, {d.year}", f"{d.day} {m} {d.year}", iso, f"{d.year}|{d.month}|{d.day}",
            f"{d.year}|{d.month:02d}|{d.day:02d}"]


def date_near(text: str, iso: str, key: str) -> bool:
    keys = [m.start() for m in re.finditer(re.escape(key), text, flags=re.I)]
    for form in date_forms(iso):
        for m in re.finditer(re.escape(form), text):
            if any(abs(k - m.start()) <= WINDOW for k in keys):
                return True
    return False


def target_of(title: str) -> tuple[str | None, str | None]:
    """Article a title lands on after redirects, and the section fragment if it redirects into one."""
    d = get("https://en.wikipedia.org/w/api.php", {
        "action": "query", "titles": title, "redirects": "1", "format": "json", "formatversion": "2"})
    q = d["query"]
    page = q["pages"][0]
    if page.get("missing"):
        return None, None
    frag = next((x.get("tofragment") for x in q.get("redirects", [])), None)
    return page["title"], frag


def patient(fn, *a, tries: int = 6, **k):
    """Retry on HTTP 429 after the helper's own backoff gives up (other harvesters share the rate limit)."""
    for i in range(tries):
        try:
            return fn(*a, **k)
        except requests.HTTPError as e:
            if e.response is None or e.response.status_code != 429 or i == tries - 1:
                raise
            time.sleep(90)


def fetch_many(titles: list[str]) -> dict[str, tuple[str, int]]:
    """Current wikitext and revision id of many articles, few pages per request (one cached request per batch)."""
    out: dict[str, tuple[str, int]] = {}
    titles = sorted(set(titles))
    for i in range(0, len(titles), 5):
        params = {"action": "query", "prop": "revisions", "rvprop": "content|ids", "rvslots": "main",
                  "titles": "|".join(titles[i:i + 5]), "format": "json", "formatversion": "2"}
        while True:
            d = patient(get, "https://en.wikipedia.org/w/api.php", params)
            for pg in d["query"].get("pages", []):
                for rv in pg.get("revisions", []):
                    if "content" in rv.get("slots", {}).get("main", {}):
                        out[pg["title"]] = (rv["slots"]["main"]["content"], rv["revid"])
            if "continue" not in d:
                break
            params = {**params, **d["continue"]}
    return out


def harvest_products(out: dict, report: dict) -> None:
    all_titles = sorted({p["title"] for p in PRODUCTS} | {w for p in PRODUCTS for w in p["works"]})
    qids = patient(qids_for_titles, all_titles)
    targets = {p["title"]: patient(target_of, p["title"]) for p in PRODUCTS}
    pages = fetch_many([a for a, _ in targets.values() if a])
    reasons = Counter()
    written = []
    series = series_items([q for q in qids.values()])
    for p in PRODUCTS:
        article, frag = targets[p["title"]]
        if article is None:
            reasons["product has no enwiki article"] += 1
            report.setdefault("product_skips", []).append(f"{p['title']}: no enwiki article")
            continue
        if article not in pages:
            reasons["article text not returned"] += 1
            report.setdefault("product_skips", []).append(f"{p['title']}: no text for [[{article}]]")
            continue
        text, rev = pages[article]
        src = wp_url(article, rev)
        dates = [p["sold"]] + ([p["until"]] if p.get("until") else [])
        bad = [d for d in dates if not date_near(text, d, p["key"])]
        if bad:
            reasons["date not found in article"] += 1
            report.setdefault("product_skips", []).append(f"{p['title']}: {bad} not found near '{p['key']}' "
                                                          f"in [[{article}]]")
            continue
        work_q = [qids.get(w) for w in p["works"]]
        if not all(work_q):
            reasons["included work has no QID"] += 1
            report.setdefault("product_skips", []).append(f"{p['title']}: no QID for some of {p['works']}")
            continue
        if any(q in series for q in work_q):
            reasons["original links to a series item"] += 1
            report.setdefault("product_skips", []).append(f"{p['title']}: {p['works']} resolve to a series item")
            continue
        own = qids.get(p["title"]) if not frag else None
        if own in work_q:
            own = None  # redirects to the original's article: no item of its own
        if own:
            rel = own
        elif p["via"] == "direct":
            rel = f"{work_q[0]}@switch"
        else:
            reasons["compilation without its own article/QID"] += 1
            report.setdefault("product_skips", []).append(
                f"{p['title']}: compilation without its own article (lands on [[{article}]]"
                f"{'#' + frag if frag else ''}); no release key")
            continue
        title = re.sub(r" \((?:\d{4} )?video game\)$", "", p["title"])
        out["releases"].append({"release": rel, "title": title, "kind": p["kind"], "year": p["sold"][:4],
                                "source": src})
        if own and p["via"] == "direct":
            # The product has its own item: it is its own work, derived from the original.
            out["release_of"].append({"release": rel, "work": own, "via": "direct", "source": src})
            out["works"].setdefault(own, {"work": own, "title": title, "year": p["sold"][:4],
                                          "orig_platforms": {"switch"}, "mobygames_id": "", "source": src})
            out["derived"].append({"work": own, "from_work": work_q[0], "kind": p["kind"], "source": src})
        else:
            for wq in work_q:
                out["release_of"].append({"release": rel, "work": wq, "via": p["via"], "source": src})
        for w, wq in zip(p["works"], work_q):
            out["works"].setdefault(wq, {"work": wq, "title": re.sub(r" \((?:\d{4} )?video game\)$", "", w),
                                         "year": "", "orig_platforms": set(), "mobygames_id": "",
                                         "source": f"https://en.wikipedia.org/wiki/{w.replace(' ', '_')}"})
        out["runs_on"].append({"release": rel, "platform": "switch", "mode": "native", "from": p["sold"],
                               "until": "", "source": src})
        out["sells"].append({"store": "eshop-switch", "release": rel, "from": p["sold"],
                             "until": p.get("until", ""), "source": src})
        written.append(rel)
    report["products_listed"] = len(PRODUCTS)
    report["products_written"] = len(written)
    report["products_reasons"] = dict(reasons)


# ---------------------------------------------------------------- checks and output

def checks(out: dict) -> list[tuple[str, bool, str]]:
    res = []
    offers = {(o["service"], o["release"]): o for o in out["offers"]}
    o = offers.get(("nso-gamecube", "emu:nso-gamecube:Q1940315"))
    res.append(("F-Zero GX (Q1940315) in nso-gamecube with add date", bool(o and o["from"]),
                f"from {o['from']}" if o else "missing"))
    o = offers.get(("nso-gamecube", "emu:nso-gamecube:Q639955"))
    res.append(("Super Mario Sunshine (Q639955) in nso-gamecube (Aug 2026)", bool(o and o["from"].startswith("2026-08")),
                f"from {o['from']}" if o else "missing"))
    sas = next((r["release"] for r in out["releases"] if r["title"] == "Super Mario 3D All-Stars"), None)
    inc = sas and any(r["release"] == sas and r["work"] == "Q639955" and r["via"] == "includes"
                      for r in out["release_of"])
    s = next((x for x in out["sells"] if x["release"] == sas), None)
    ok = bool(inc and s and s["from"] == "2020-09-18" and s["until"] == "2021-03-31")
    res.append(("Super Mario Sunshine in 3D All-Stars, sold 2020-09-18..2021-03-31", ok,
                f"{sas}: sold {s['from']}..{s['until']}" if s else "missing"))
    return res


HEADERS = {
    "works": ["work", "title", "year", "orig_platforms", "mobygames_id", "source"],
    "releases": ["release", "title", "kind", "year", "source"],
    "release_of": ["release", "work", "via", "source"],
    "derived": ["work", "from_work", "kind", "source"],
    "runs_on": ["release", "platform", "mode", "from", "until", "source"],
    "offers": ["service", "release", "from", "until", "source"],
    "sells": ["store", "release", "from", "until", "source"],
}


def main() -> None:
    out = {"works": {}, "releases": [], "release_of": [], "derived": [], "runs_on": [], "offers": [], "sells": []}
    report: dict = {}
    harvest_classics(out, report)
    harvest_products(out, report)
    works = []
    for w in sorted(out["works"].values(), key=lambda x: x["work"]):
        works.append({**w, "orig_platforms": ";".join(sorted(w["orig_platforms"]))})
    counts = {}
    for name, header in HEADERS.items():
        rows = works if name == "works" else out[name]
        write_csv(H, f"{name}.csv", header, rows)
        counts[name] = len(rows)
    res = checks(out)

    lines = ["# Nintendo harvester report", "",
             f"Generated {TODAY} by `python -m playable.harvest.nintendo`.", "",
             "## Sources",
             f"- enwiki [[{PAGE}]] revision {report['classics_rev']}: {wp_url(PAGE, report['classics_rev'])}",
             f"- Tiers checked on {OFFICIAL_CLASSICS} (FAQ: base = NES, Super NES, Game Boy; Expansion Pack adds "
             "Game Boy Advance, Nintendo 64, Virtual Boy, SEGA Genesis and GameCube, GameCube exclusive to "
             "Nintendo Switch 2), {OFFICIAL_PLANS} and {OFFICIAL_FAQ}.".format(OFFICIAL_PLANS=OFFICIAL_PLANS,
                                                                             OFFICIAL_FAQ=OFFICIAL_FAQ),
             f"- Switch 2 backward compatibility: {OFFICIAL_BC}", "",
             "## Must-pass checks"]
    lines += [f"- {'PASS' if ok else 'FAIL'}: {name} ({detail})" for name, ok, detail in res]
    lines += ["", "## Rows written"] + [f"- `{k}.csv`: {v}" for k, v in counts.items()]
    lines += ["", "## Nintendo Classics tables", "Rows read per table:"]
    lines += [f"- {k}: {v}" for k, v in report["classics_read"].items()]
    lines += [f"- total: {sum(report['classics_read'].values())}",
              f"- kept (written as offers, before merging duplicates): {report['classics_rows_kept']}",
              f"- releases/offers per service: {report['classics_by_service']}",
              f"- offers whose add date is after {TODAY}: {report['classics_future']}",
              "", "Skipped or noted, by reason (`(written)` = written with a weaker key, not skipped):"]
    lines += [f"- {k}: {v}" for k, v in sorted(report["classics_reasons"].items())]
    lines += ["", "## Switch remasters, remakes, ports and compilations",
              f"- listed: {report['products_listed']}, written: {report['products_written']}",
              f"- skipped by reason: {report['products_reasons']}"]
    lines += [f"  - {s}" for s in report.get("product_skips", [])]
    lines += ["", "## Caveats",
              "- Add dates are the table's dates (worldwide launch dates; some N64 rows use the Japanese date, as "
              "the page notes). Japan-only rows are skipped because the data model has no region.",
              "- SP variants (special save-state versions) are not separate games and are skipped.",
              "- Virtual Boy titles also need the Virtual Boy accessory (official page).",
              "- The Wikipedia lists say \"including the following\"; a title missing there is missing here.",
              "- Remasters without their own Wikidata item use `<original QID>@switch` as release key and "
              "`release_of` direct to the original work."]
    (SOURCES / H / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

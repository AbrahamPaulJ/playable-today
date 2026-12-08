"""Hamster's Arcade Archives line (Arcade Archives, Arcade Archives 2, ACA NEOGEO) as releases of the original games.

Source: the four game tables of the English Wikipedia article "Arcade Archives" (one revision, cited by oldid in
every row): title (with its wikilink to the original game), the North American release date per platform, and the
platforms. Console Archives (console games) and the embedded compilations are out of scope.

Per product (one game in one line on one platform, released in North America):
- Work = the original game's Wikidata QID, through the row's own wikilink -> pageprops.wikibase_item, only if the
  item is a single video game (not a compilation, series or franchise). A row in the Arcade Archives 2 table without
  a link inherits the link of the row with exactly the same title in the Arcade Archives table (Wikipedia links each
  game once per article). No other title matching. Unlinked, red-linked, section-linked and non-game rows are skipped
  and listed in report.md.
- Release `<QID>@<platform>`, kind `re-release`, title "<line prefix> <TITLE>" (Hamster's own naming), year and
  RUNS_ON `from` = the North American release date on that platform.
- Listing: the US store of that platform is searched with the existing checkers (eshop.py Algolia search + decide,
  psstore.py GraphQL search + decide, msstore.py xbox.com search + classify + displaycatalog confirm), restricted to
  Hamster products. listed -> sells.csv (from = the NA release date, source = the product page); clearly not there ->
  not_listed.csv; anything else -> neither (the graph then shows "buy (listing not checked)"). Pairs that
  data/sources/eshop|psstore|msstore already have are not written again.

    python -I -m playable.harvest.arcadearchives            # full run (store checks cached on disk)
    python -I -m playable.harvest.arcadearchives --parse    # parse and match only, print counts
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import json
import re
import sys
from collections import Counter, defaultdict
from urllib.parse import quote

from . import common
from .common import RAW, SOURCES, write_csv

H = "arcadearchives"
PAGE = "Arcade Archives"
CACHE = RAW / H
TODAY = dt.date.today().isoformat()
WP_API = "https://en.wikipedia.org/w/api.php"

# table id -> (line name, product title prefix)
TABLES = {
    "ACAlist": ("Arcade Archives", "Arcade Archives"),
    "ACA2list": ("Arcade Archives 2", "Arcade Archives 2"),
    "neogeolist": ("ACA Neo Geo", "ACA NEOGEO"),
    "aca2neogeolist": ("ACA2 Neo Geo", "ACA2NEOGEO"),  # the PS5 product is "ACA2NEOGEO THE KING OF FIGHTERS '98"
}
# platform column abbreviations used in the tables' headers and <sup> notes -> our platform ids (None = not modelled)
ABBR = {"NS": "switch", "NS2": "switch2", "PS4": "ps4", "PS5": "ps5", "XBO": "xboxone", "XSXS": "xboxseries",
        "PC": None, "IOS": None, "AND": None}
STORE = {"switch": "eshop-switch", "switch2": "eshop-switch2", "ps4": "ps-store", "ps5": "ps-store",
         "xboxone": "ms-store", "xboxseries": "ms-store"}
HAMSTER = ("arcade archives", "aca neogeo", "aca neo geo", "aca2 neogeo")
MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def oldid_url(rev: int) -> str:
    return f"https://en.wikipedia.org/w/index.php?title={quote(PAGE.replace(' ', '_'))}&oldid={rev}"


# ------------------------------------------------------------------------------------------------ wikitext parsing
def _strip_templates(s: str, names: tuple[str, ...]) -> str:
    """Remove {{name|...}} templates (balanced braces) for the given lower-case names."""
    out, i = [], 0
    while i < len(s):
        m = re.compile(r"\{\{\s*(" + "|".join(names) + r")\s*[|}]", re.I).search(s, i)
        if not m:
            out.append(s[i:])
            break
        out.append(s[i:m.start()])
        depth, j = 0, m.start()
        while j < len(s):
            if s.startswith("{{", j):
                depth += 1
                j += 2
            elif s.startswith("}}", j):
                depth -= 1
                j += 2
                if depth == 0:
                    break
            else:
                j += 1
        i = j
    return "".join(out)


def clean_cell(s: str) -> str:
    s = re.sub(r"<ref[^>/]*/>", "", s)
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = _strip_templates(s, ("efn", "refn", "efn-la", "notetag", "cn", "citation needed"))
    s = re.sub(r"<sup>\s*</sup>", "", s)
    return s.strip()


def plain(s: str) -> str:
    """Display text of a wikitext fragment."""
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\{\{nihongo\|([^|}]*)[^}]*\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"<[^>]+>", " ", s).replace("''", "").replace("&nbsp;", " ")
    return " ".join(s.split())


def parse_date(seg: str) -> str | None:
    m = re.search(r"\{\{\s*(?:dts|date table sorting|start date)\s*\|([^}]*)\}\}", seg, re.I)
    if not m:
        return None
    parts = [p.strip() for p in m.group(1).split("|") if p.strip() and "=" not in p]
    if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
        y, mo, d = map(int, parts[:3])
        return f"{y:04d}-{mo:02d}-{d:02d}"
    if not parts:
        return None
    t = parts[0]
    m2 = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", t)
    if m2:
        return t
    m2 = re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})", t)
    if m2 and m2.group(1)[:3].lower() in MONTHS:
        return f"{int(m2.group(3)):04d}-{MONTHS[m2.group(1)[:3].lower()]:02d}-{int(m2.group(2)):02d}"
    m2 = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]+)\.?\s+(\d{4})", t)
    if m2 and m2.group(2)[:3].lower() in MONTHS:
        return f"{int(m2.group(3)):04d}-{MONTHS[m2.group(2)[:3].lower()]:02d}-{int(m2.group(1)):02d}"
    return None


def parse_na(cell: str, cols: list[str], avail: dict[str, bool]) -> tuple[dict[str, str], str | None]:
    """North American date per platform abbreviation from the NA cell -> ({abbr: date}, problem or None).

    A cell with one date and no <sup> note dates every platform the row marks as available. Dated lines with notes
    ("Oct 11, 2018 <sup>NS / PS4</sup>") date the platforms they name. Anything else is a problem (no date)."""
    segs = [s.strip() for s in re.split(r"<br\s*/?>", cell) if s.strip()]
    out: dict[str, str] = {}
    if not segs:
        return {}, "empty NA cell"
    if len(segs) == 1 and re.fullmatch(r"\{\{\s*(unreleased|n/?a|tba)\s*\}\}|n/?a|-|–", segs[0], re.I):
        return {}, "not released in North America"
    if len(segs) == 1 and "<sup>" not in segs[0]:
        d = parse_date(segs[0])
        if not d:
            return {}, "NA: " + plain(segs[0])[:40]
        return {a: d for a in cols if avail.get(a)}, None
    for s in segs:
        d = parse_date(s)
        m = re.search(r"<sup>(.*?)</sup>", s)
        if not d or not m:
            return {}, "NA segment without date or platform note: " + plain(s)[:40]
        for a in re.split(r"\s*[/,]\s*", plain(m.group(1)).upper()):
            a = a.strip()
            if a not in ABBR:
                return {}, f"unknown platform note {a!r}"
            out.setdefault(a, d)
    return out, None


def split_cells(chunk: str) -> list[str]:
    cells: list[str] = []
    for line in chunk.split("\n"):
        if line.startswith("|"):
            cells += line[1:].split("||")
        elif cells:
            cells[-1] += "\n" + line
    return cells


def parse_table(text: str, tid: str) -> tuple[list[str], list[dict], list[str]]:
    """-> (platform abbreviations in column order, rows, problems)."""
    start = text.index(f'id="{tid}"')
    end = text.index("\n|}", start)
    body = text[start:end]
    chunks = body.split("\n|-")
    header = "\n".join(c for c in chunks if re.search(r"^\s*!", c, re.M))
    cols = []
    for line in header.split("\n"):
        m = re.match(r"!\s*\[\[([^\]|]*)(?:\|([^\]]+))?\]\]\s*$", line.strip())
        if m:
            cols.append((m.group(2) or m.group(1)).strip().upper())
    problems, rows = [], []
    for c in chunks[1:]:
        if re.search(r"^\s*!", c, re.M):
            continue
        c = re.sub(r"^[^\n]*\n", "", c, count=1)  # rest of the "|-" line (attributes)
        cells = [clean_cell(x) for x in split_cells(c)]
        if not cells:
            continue
        if len(cells) != 7 + len(cols):
            problems.append(f"{len(cells)} cells: {plain(cells[0])[:50]}")
            continue
        title_cell, company, orig, jp, na, eu, asia = cells[:7]
        avail = {}
        for a, v in zip(cols, cells[7:]):
            v = v.strip().lower()
            avail[a] = bool(re.fullmatch(r"\{\{\s*(ya|yes|y)\s*\}\}", v))
        raw = split_cells(c)
        notes = " ".join(raw[:1] + raw[4:5]).lower()  # footnotes on the title and the North America cell
        flags = []
        if "name=nous" in notes or "unavailable in the united states" in notes:
            flags.append("NA note: unavailable in the United States (Canada, Mexico, Brazil only)")
        if "game-removed" in notes or "removed from all digital stores" in notes:
            flags.append("note: removed from all digital stores (Aug 2020)")
        if "mistakenly listed" in notes:
            flags.append("NA note: briefly listed by mistake before release")
        rows.append({"table": tid, "title_cell": title_cell, "orig": plain(orig), "na": na, "avail": avail,
                     "flags": flags})
    return cols, rows, problems


def parse_title(cell: str) -> dict:
    """Wikilink target, display title and alternative names of a title cell."""
    cell = re.sub(r"\{\{\s*sort\s*\|[^|]*\|(.*)\}\}\s*$", r"\1", cell.strip(), flags=re.S | re.I)
    m = re.search(r"<br\s*/?>", cell)
    head, rest = (cell[:m.start()], cell[m.end():]) if m else (cell, "")
    links = re.findall(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]", head)
    alts = [plain(a).strip() for a in re.findall(r"\(([^()]*)\)", rest)] if rest else []
    return {"display": plain(head), "links": [(t.strip(), (d or t).strip()) for t, d in links],
            "alts": [a for a in alts if a]}


# ------------------------------------------------------------------------------------------------ Wikipedia/Wikidata
def resolve_links(targets: list[str]) -> dict[str, dict]:
    """enwiki link target -> {'qid', 'title' (final page), 'fragment' (redirect into a section), 'missing'}."""
    out: dict[str, dict] = {}
    for i in range(0, len(targets), 50):
        batch = targets[i:i + 50]
        d = patient_get(WP_API, {"action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "redirects": "1",
                                 "titles": "|".join(batch), "format": "json", "formatversion": "2"})
        q = d["query"]
        norm = {x["from"]: x["to"] for x in q.get("normalized", [])}
        red = {x["from"]: x for x in q.get("redirects", [])}
        pages = {p["title"]: p for p in q.get("pages", [])}
        for t in batch:
            n = norm.get(t, t)
            r = red.get(n)
            final = r["to"] if r else n
            p = pages.get(final, {})
            out[t] = {"title": final, "qid": p.get("pageprops", {}).get("wikibase_item"),
                      "fragment": (r or {}).get("tofragment"), "missing": "missing" in p or not p,
                      "redirect": bool(r)}
    return out


def patient_get(url: str, params: dict, **kw):
    import time
    import requests
    for attempt in range(20):
        try:
            return common.get(url, params, min_interval=kw.pop("min_interval", 1.5), **kw)
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code in (429, 502, 503, 504):
                time.sleep(30)
                continue
            raise
        except requests.ConnectionError:
            time.sleep(20)
    raise RuntimeError(f"gave up: {url}")


def wd_entities(qids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    qids = sorted(set(qids))
    for i in range(0, len(qids), 50):
        d = patient_get("https://www.wikidata.org/w/api.php", {
            "action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": "labels|claims|sitelinks",
            "languages": "en|mul", "sitefilter": "enwiki", "format": "json"})
        out.update({k: v for k, v in d.get("entities", {}).items() if "missing" not in v})
    return out


# ------------------------------------------------------------------------------------------------ rows -> products
def read_rows(text: str) -> tuple[list[dict], Counter, list[dict]]:
    """Every table row as {line, prefix, display, alts, link, products: {platform: date}, ...}; skipped rows too."""
    counts: Counter = Counter()
    rows, skipped = [], []
    for tid, (line, prefix) in TABLES.items():
        cols, trows, problems = parse_table(text, tid)
        counts[f"{line}: rows read"] = len(trows)
        for p in problems:
            skipped.append({"line": line, "title": p, "reason": "row not parsed"})
        for r in trows:
            t = parse_title(r["title_cell"])
            na, problem = parse_na(r["na"], cols, r["avail"])
            row = {"line": line, "prefix": prefix, "display": t["display"], "alts": t["alts"], "links": t["links"],
                   "orig_year": r["orig"][:4], "flags": r["flags"], "products": {}, "no_na": [], "problem": problem}
            for a in cols:
                plat = ABBR.get(a)
                if not r["avail"].get(a):
                    if a in na:
                        counts["NA date for a platform the row marks unavailable (ignored)"] += 1
                    continue
                if plat is None:
                    counts[f"{line}: {a} products (platform not modelled)"] += 1
                    continue
                if a in na:
                    row["products"][plat] = na[a]
                else:
                    row["no_na"].append(plat)
            rows.append(row)
    return rows, counts, skipped


def link_rows(rows: list[dict]) -> Counter:
    """Pick each row's link: its own single wikilink, or (Arcade Archives 2 / ACA2 Neo Geo rows only) the link of the
    one Arcade Archives / ACA Neo Geo row with exactly the same display title (Wikipedia links a game once per
    article, so the second table leaves the link out)."""
    c: Counter = Counter()
    first = {"Arcade Archives 2": "Arcade Archives", "ACA2 Neo Geo": "ACA Neo Geo"}
    linked: dict[tuple, set] = defaultdict(set)
    for r in rows:
        if r["line"] in first.values() and len(r["links"]) == 1:
            linked[(r["line"], r["display"])].add(r["links"][0][0])
    for r in rows:
        r["link"], r["link_how"] = None, ""
        src = linked.get((first.get(r["line"]), r["display"]), ())
        if len(r["links"]) == 1:
            r["link"], r["link_how"] = r["links"][0][0], "own link"
        elif len(r["links"]) > 1:
            r["unmatched"] = "several links in the title cell"
        elif len(src) == 1:
            r["link"] = next(iter(src))
            r["link_how"] = f"link of the same title in the {first[r['line']]} table"
        else:
            r["unmatched"] = "no link"
        c[r["link_how"] or r.get("unmatched", "")] += 1
    return c


def match_rows(rows: list[dict]) -> dict[str, dict]:
    """Set row['qid'] (or row['unmatched'] with a reason). Returns the Wikidata entities of matched QIDs."""
    from .wikidata import COMPILATION, REMASTER, VIDEO_GAME, _NOT_GAME, claim_ids, label
    targets = sorted({r["link"] for r in rows if r.get("link") and "#" not in r["link"]})
    res = resolve_links(targets)
    for r in rows:
        if not r.get("link"):
            continue
        if "#" in r["link"]:
            r["unmatched"] = "link into a section of an article"
            continue
        x = res[r["link"]]
        r["article"] = x["title"]
        if x["missing"]:
            r["unmatched"] = "red link (no article)"
        elif x["fragment"]:
            r["unmatched"] = f"redirect into a section ({x['title']}#{x['fragment']})"
        elif not x["qid"]:
            r["unmatched"] = "article has no Wikidata item"
        else:
            r["qid"] = x["qid"]
    ents = wd_entities([r["qid"] for r in rows if r.get("qid")])
    classes = wd_entities(sorted({c for e in ents.values() for c in claim_ids(e, "P31")}
                                 - {VIDEO_GAME, REMASTER, COMPILATION}))
    clabel = {q: label(e).lower() for q, e in classes.items()}
    for r in rows:
        if not r.get("qid"):
            continue
        e = ents.get(r["qid"])
        if not e:
            r["unmatched"], r["qid"] = "Wikidata item missing", None
            continue
        p31 = claim_ids(e, "P31")
        labs = [clabel.get(c, "") for c in p31]
        if COMPILATION in p31 or any("compilation" in lab and "series" not in lab for lab in labs):
            r["unmatched"] = f"linked item is a compilation ({r['qid']}: {label(e)})"
        elif not (VIDEO_GAME in p31 or REMASTER in p31 or any(
                "video game" in lab and not any(b in lab for b in _NOT_GAME) for lab in labs)):
            r["unmatched"] = (f"linked item is not a single video game ({r['qid']}: {label(e)}; "
                              f"P31 {', '.join(lab or c for c, lab in zip(p31, labs)) or 'none'})")
        if r.get("unmatched"):
            r["qid"] = None
    return ents


def collisions(rows: list[dict], ents: dict) -> int:
    """Two rows of one platform that link to the same game (e.g. "Assault" and "Assault Plus") would share the
    release key. Keep the row whose title is the game's own title; if none or several are, drop them all."""
    from .eshop import norm
    from .wikidata import label
    by: dict[tuple, list] = defaultdict(list)
    for r in rows:
        if r.get("qid"):
            for p in r["products"]:
                by[(r["qid"], p)].append(r)
    n = 0
    for (q, p), rs in by.items():
        if len(rs) < 2:
            continue
        own = {norm(label(ents[q])), norm(rs[0].get("article", "").split(" (")[0])}
        keep = [r for r in rs if norm(r["display"]) in own]
        for r in rs:
            if len(keep) == 1 and r is keep[0]:
                continue
            r["products"].pop(p, None)
            r.setdefault("dropped", []).append(
                (p, "same game and platform as " + " / ".join(f"{x['line']} {x['display']}" for x in rs if x is not r)))
            n += 1
    return n


# ------------------------------------------------------------------------------------------------ store checks
def family(line: str, title: str) -> bool:
    """Is a store product title one of this line's Hamster products?"""
    from .eshop import norm
    n = norm(title)
    if line == "Arcade Archives":
        return n.startswith("arcade archives ") and not n.startswith("arcade archives 2 ")
    if line == "Arcade Archives 2":
        return n.startswith("arcade archives 2 ")
    if line == "ACA Neo Geo":
        return n.startswith(("aca neogeo ", "aca neo geo "))
    return n.startswith(("aca2neogeo ", "aca2 neogeo "))


def near_family(prod: dict, titles: list[str]) -> str | None:
    """A product of the same line whose game name is close to ours (a spelling we do not know): then a failed exact
    match is not evidence that the product is missing."""
    from .eshop import norm, unwrap
    bare = [norm(b) for b in prod["bare"]]
    for t in titles:
        if not family(prod["line"], t):
            continue
        n = unwrap(norm(t))
        n = re.sub(r"^(?:aca2 ?neogeo|aca neo geo) ", "", n)
        for b in bare:
            if n == b or n.startswith(b + " ") or b.startswith(n + " ") or \
                    difflib.SequenceMatcher(None, n, b).ratio() >= 0.8:
                return t
    return None


def flat(name: str) -> str:
    """eshop.norm without spaces, long vowels romanised the way Hamster writes them (Bōken -> BOUKEN): 'Burger Time'
    = 'BurgerTime', 'Mr.Do!'s Castle' = 'Mr. Do's Castle', 'T.N.K III' = 'TNK III'."""
    from .eshop import norm
    for a, b in (("ō", "ou"), ("Ō", "Ou"), ("ū", "uu"), ("Ū", "Uu")):
        name = name.replace(a, b)
    return norm(name).replace(" ", "")


def same_name(prod: dict, titles: list[str]) -> list[str]:
    """Store titles of this line that equal one of our names under `flat` (case, punctuation, spaces, Roman numerals,
    '&', long vowels): the store's own spelling ("CHOPPER 1" for "Chopper I", "Burger Time" for "BurgerTime") is
    then also tried with the store's own decide."""
    from .eshop import norm, unwrap
    bare = {flat(b) for b in prod["bare"]}
    have = {c.strip().lower() for c in prod["cands"]}
    out = []
    for t in titles:
        n = re.sub(r"^(?:aca2 ?neogeo|aca neo geo) ", "", unwrap(norm(t))).replace(" ", "")
        if family(prod["line"], t) and n in bare and t.strip().lower() not in have:
            have.add(t.strip().lower())
            out.append(t.strip())
    return out


def combine(per_cand: list[tuple], prod: dict, titles: list[str]) -> tuple[str, dict | None, str]:
    """Decisions for each candidate title -> one decision: listed / gone / not / unsure."""
    listed = {}
    for dec, hit, key, note in per_cand:
        if dec == "listed":
            listed[key] = hit
    if len(listed) == 1:
        return "listed", next(iter(listed.values())), ""
    if len(listed) > 1:
        return "unsure", None, "several products: " + " | ".join(map(str, listed))
    decs = {d for d, *_ in per_cand}
    if decs <= {"not", "gone"}:
        near = near_family(prod, titles)
        if near:
            return "unsure", None, f"no exact title, but the line has a near title: {near}"
        gone = [(h, k) for d, h, k, _ in per_cand if d == "gone"]
        return ("gone", gone[0][0], "product page exists, not purchasable") if gone else ("not", None, "")
    return "unsure", None, "; ".join(n for d, _, _, n in per_cand if d == "unsure" and n)[:300]


_ESHOP: list = []


def check_eshop(prod: dict) -> dict:
    from . import eshop
    if not _ESHOP:
        _ESHOP.extend(eshop.algolia_keys())
    app, key = _ESHOP
    pname = "Nintendo Switch" if prod["platform"] == "switch" else "Nintendo Switch 2"
    hits, seen, used = [], set(), []
    for q in prod["cands"] + prod["bare"][:1] + prod.get("extra", []):
        q = eshop.query_text(q)
        used.append(q)
        for h in eshop.search(app, key, q):
            if h.get("url") not in seen:
                seen.add(h.get("url"))
                hits.append(h)
        on = [h["title"] for h in hits if pname in (h.get("corePlatforms") or [])]
        per = []
        for c in prod["cands"] + same_name(prod, on):
            dec, hit, note = eshop.decide({"title": c}, hits, pname, set())
            per.append((dec, hit, hit["url"] if hit else None, note))
        dec, hit, note = combine(per, prod, on)
        if dec == "listed":
            break
    out = {"decision": dec, "note": note, "query": used[0], "store_title": hit["title"].strip() if hit else ""}
    if hit:
        out["url"] = eshop.SITE + hit["url"]
    else:
        out["url"] = f"{eshop.endpoint(app)}?query={quote(used[0])}"
    return out


def check_ps(prod: dict) -> dict:
    from . import psstore
    psstore.CACHE = CACHE / "psstore"  # keep this harvester's store cache apart from psstore's
    pl = prod["platform"].upper()
    results, seen, used = [], set(), []
    first_total = 0
    steps = [(prod["cands"][0], 0), (prod["cands"][0], psstore.PAGE_SIZE)] +         [(q, 0) for q in prod["cands"][1:] + prod["bare"][:1] + prod.get("extra", [])]
    for q, off in steps:
        if off and first_total <= off:
            continue  # the first page held every result
        used.append(q)
        page = psstore.search(q, off)
        if q == prod["cands"][0] and not off:
            first_total = page.get("total") or 0
        for x in page["results"]:
            if x["id"] not in seen and family(prod["line"], x.get("name") or ""):
                seen.add(x["id"])
                results.append(x)
        on = [x["name"] for x in results if pl in (x.get("platforms") or []) or x.get("type") == "Concept"]
        per = []
        for c in prod["cands"] + same_name(prod, on):
            row = {"title": c, "platforms": pl, "kind": "re-release", "year": prod["date"][:4],
                   "release": prod["key"], "_shared": False}
            dec, why, p = psstore.decide(row, {"total": len(results), "results": results})
            dec = {"not_listed": "gone" if why == "unavailable" else "not"}.get(dec, dec)
            per.append((dec, p, p["id"] if p else None, "" if dec == "listed" else why))
        dec, p, note = combine(per, prod, on)
        if dec == "listed":
            break
    out = {"decision": dec, "note": note, "query": used[0], "store_title": (p or {}).get("name", "")}
    out["url"] = psstore.PRODUCT_URL.format(p["id"]) if dec == "listed" else \
        psstore.SEARCH_URL.format(quote(used[0], safe=""))
    return out


_MS: dict = {}


def check_ms(prod: dict) -> dict:
    from . import msstore
    msstore.CACHE = CACHE / "msstore"  # keep this harvester's store cache apart from msstore's
    if not _MS:
        _MS.update(msstore._load("search.json"))
    results, seen, used = [], set(), []
    row = lambda c: {"title": c, "platforms": prod["platform"], "release": prod["key"], "year": prod["date"][:4]}
    console = lambda: [x["title"] for x in results if {"XboxOne", "XboxSeriesX"} & set(x.get("on") or [])]

    def add(rs):
        for x in rs or []:
            if x["id"] not in seen and family(prod["line"], x.get("title") or ""):
                seen.add(x["id"])
                results.append(x)

    failed = False
    for q in prod["cands"] + prod["bare"][:1] + prod.get("extra", []):
        used.append(q)
        res = msstore.search(q, _MS)
        if res is None:
            failed = True
            continue
        add(res)
        if any(msstore.classify(row(c), results)["state"] == "listed"
               for c in prod["cands"] + same_name(prod, console())):
            break
    else:
        ids = msstore.autosuggest(prod["cands"][0], _MS) or []
        prods = msstore.fetch_products([i for i in ids if i not in seen])
        add([s for s in (msstore.as_summary(i, prods.get(i)) for i in ids) if s])
    msstore._save("search.json", _MS)
    per = []
    for r in map(row, prod["cands"] + same_name(prod, console())):
        d = msstore.classify(r, results)
        if d["state"] == "listed":
            pid, why = msstore.confirm(r, d["ids"], msstore.fetch_products(d["ids"]))
            per.append(("listed", pid, pid, "") if pid else ("unsure", None, None, why))
        else:
            per.append((d["state"], None, None, d.get("reason", "")))
    dec, pid, note = combine(per, prod, console())
    if failed and dec != "listed":
        dec, note = "unsure", "search page failed"
    if dec == "gone":
        dec = "not"
    out = {"decision": dec, "note": note, "query": used[0], "store_title": ""}
    if dec == "listed":
        out["store_title"] = msstore.fetch_products([pid]).get(pid, {}).get("title", "")
        out["url"] = msstore.PRODUCT_PAGE.format(pid)
    else:
        out["url"] = msstore.search_url(used[0])
    return out


CHECK = {"eshop-switch": check_eshop, "eshop-switch2": check_eshop, "ps-store": check_ps, "ms-store": check_ms}


# ------------------------------------------------------------------------------------------------ main
def products_of(rows: list[dict]) -> list[dict]:
    out = []
    other_games = {x["display"].casefold() for x in rows}
    for r in rows:
        if not r.get("qid"):
            continue
        for plat, date in r["products"].items():
            names = [r["display"]] + r["alts"]
            art = re.sub(r" \([^)]*\)$", "", r.get("article", ""))
            if art and r["display"].startswith(art) and re.match(r"\s*[:\-–]", r["display"][len(art):]):
                names.append(art)  # "The King of Fighters '98: The Slugfest" is sold as "... '98"
            # Hamster often sells a NEOGEO game under its title without the subtitle ("FATAL FURY 3" for "Fatal Fury
            # 3: Road to the Final Victory") or with a trailing year moved to the front ("2020 SUPER BASEBALL"). Both
            # are only extra exact-title candidates: a store product must still carry exactly that title.
            head = re.split(r"\s*:\s+", r["display"], maxsplit=1)[0]
            # ...but never when the shorter name is another game Hamster sells ("Shock Troopers" for "Shock
            # Troopers: 2nd Squad", "Ace Driver" for "Ace Driver: Victory Lap").
            if head != r["display"] and len(head.split()) >= 2 and head.casefold() not in other_games:
                names.append(head)
            m = re.match(r"^(.*\S)\s+((?:19|20)\d\d)$", r["display"])
            if m:
                names.append(f"{m.group(2)} {m.group(1)}")
            out.append({"key": f"{r['qid']}@{plat}", "qid": r["qid"], "platform": plat, "date": date,
                        "line": r["line"], "store": STORE[plat], "row": r,
                        "title": f"{r['prefix']} {r['display'].upper()}",
                        "cands": [f"{r['prefix']} {n}" for n in names], "bare": names})
    return out


def read_other(name: str) -> dict[tuple, dict]:
    out = {}
    for h in ("eshop", "psstore", "msstore"):
        path = SOURCES / h / name
        if path.exists():
            with path.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    out.setdefault((r["store"], r["release"]), {**r, "_h": h})
    return out


def other_works() -> set[str]:
    out = set()
    for path in SOURCES.glob("*/works.csv"):
        if path.parent.name == H:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            out |= {r["work"] for r in csv.DictReader(f)}
    return out


def is_hamster_url(url: str) -> bool | None:
    """Does another harvester's listing URL name a Hamster product? None = the URL does not say (xbox.com)."""
    if "xbox.com" in url:
        return None
    u = url.lower()
    return any(k in u for k in ("arcade-archives", "aca-neogeo", "aca-neo-geo")) or \
        bool(re.search(r"/product/[A-Z0-9]{6}-(?:CUSA|PPSA)\d+_00-HAM", url))


def main(argv: list[str] | None = None) -> int:
    from .wikidata import claim_strs, label, original_platforms, platform_map, year
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parse", action="store_true", help="parse and match only; write nothing")
    ap.add_argument("--limit", type=int, default=0, help="store-check only the first N products (testing)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(errors="replace")

    text, rev = common.wikitext(PAGE)
    src = oldid_url(rev)
    rows, counts, skipped = read_rows(text)
    link_counts = link_rows(rows)
    ents = match_rows(rows)
    n_coll = collisions(rows, ents)
    prods = products_of(rows)
    print(f"revision {rev}: {len(rows)} rows, {sum(1 for r in rows if r.get('qid'))} matched, {len(prods)} products")
    if a.parse:
        for r in rows:
            if r.get("unmatched"):
                print(f"  unmatched: {r['line']} | {r['display']} | {r['unmatched']}")
        return 0

    have_sells, have_nl = read_other("sells.csv"), read_other("not_listed.csv")
    todo = prods[:a.limit] if a.limit else prods
    for i, p in enumerate(todo, 1):
        k = (p["store"], p["key"])
        if k in have_sells:
            p["check"] = {"decision": "covered", "note": f"{have_sells[k]['_h']}/sells.csv",
                          "url": have_sells[k]["source"]}
            continue
        try:
            p["check"] = CHECK[p["store"]](p)
        except Exception as e:  # a store hiccup leaves this product unchecked, never guessed
            p["check"] = {"decision": "unsure", "note": f"check failed: {type(e).__name__}: {e}"[:200],
                          "url": "", "query": p["cands"][0]}
        if i % 50 == 0:
            print(f"{i}/{len(todo)} checked: " + ", ".join(f"{k}={v}" for k, v in sorted(
                Counter(x["check"]["decision"] for x in todo if "check" in x).items())), flush=True)
    # Before a product is called not listed, search again with the spellings other stores use for the same game
    # (a listed product's title, or a near title one of them saw): a search that missed a differently spelt product
    # must not become a not_listed row. Those spellings are extra queries; listed titles are also candidates.
    for p in todo:
        if p["check"]["decision"] not in ("not", "gone"):
            continue
        sib = [x for x in todo if x["row"] is p["row"] and x is not p and "check" in x]
        listed = [x["check"]["store_title"] for x in sib if x["check"]["decision"] == "listed"
                  and x["check"].get("store_title")]
        near = [m.group(1).strip() for x in sib for m in
                re.finditer(r"(?:near title|near matches|similar names): ([^;|]+)", x["check"].get("note", ""))]
        extra = [t for t in dict.fromkeys(listed + near) if t.lower() not in {c.lower() for c in p["cands"]}]
        if not extra:
            continue
        again = CHECK[p["store"]]({**p, "cands": p["cands"] + list(dict.fromkeys(listed)), "extra": extra})
        if again["decision"] != p["check"]["decision"]:
            again["note"] = (again.get("note") or "") + " (second search with other stores' spellings: " +                 "; ".join(extra) + ")"
            p["check"] = again
    # One store product found for two of our releases (an Xbox One product that also runs on Series, found for the
    # Series release too): it belongs to the earliest release; the others are unsure.
    by_url = defaultdict(list)
    for p in todo:
        if p["check"]["decision"] == "listed":
            by_url[(p["store"], p["check"]["url"])].append(p)
    for ps in by_url.values():
        for p in sorted(ps, key=lambda x: x["date"])[1:]:
            first = min(ps, key=lambda x: x["date"])
            p["check"] = {**p["check"], "decision": "unsure",
                          "note": f"store product already found for {first['key']}: {p['check']['url']}"}
    log, sells, not_listed, covered, conflicts = [], [], [], [], []
    for p in todo:
        k = (p["store"], p["key"])
        if k in have_sells:
            o = have_sells[k]
            covered.append({**{x: p[x] for x in ("store", "key", "title")}, "by": o["_h"], "source": o["source"],
                            "hamster": is_hamster_url(o["source"])})
        d = p["check"]
        if d["decision"] == "listed":
            sells.append({"store": p["store"], "release": p["key"], "from": p["date"], "until": "", "source": d["url"]})
            if k in have_nl:
                conflicts.append((p, have_nl[k]))
        elif d["decision"] in ("not", "gone"):
            if k in have_nl:
                d["note"] = (d.get("note") or "") + f" (already in {have_nl[k]['_h']}/not_listed.csv)"
                d["already_nl"] = True
            else:
                not_listed.append({"store": p["store"], "release": p["key"], "checked": TODAY,
                                   "query": d["query"], "source": d["url"]})
        log.append({"key": p["key"], "store": p["store"], "title": p["title"], "date": p["date"], **d})

    # ---- graph rows (every product, checked or not)
    have_works = other_works()
    pmap = platform_map()
    works, releases, release_of, runs_on = [], [], [], []
    for q in sorted({p["qid"] for p in prods}, key=lambda q: int(q[1:])):
        if q in have_works:
            continue
        e = ents[q]
        moby = claim_strs(e, "P11688")
        works.append({"work": q, "title": label(e), "year": year(e), "orig_platforms": ";".join(original_platforms(e, pmap)),
                      "mobygames_id": moby[0] if moby else "", "source": q})
    for p in prods:
        releases.append({"release": p["key"], "title": p["title"], "kind": "re-release", "year": p["date"][:4],
                         "source": src})
        release_of.append({"release": p["key"], "work": p["qid"], "via": "direct", "source": src})
        runs_on.append({"release": p["key"], "platform": p["platform"], "mode": "native", "from": p["date"],
                        "until": "", "source": src})
    if not a.limit:
        write_csv(H, "works.csv", ["work", "title", "year", "orig_platforms", "mobygames_id", "source"], works)
        write_csv(H, "releases.csv", ["release", "title", "kind", "year", "source"], releases)
        write_csv(H, "release_of.csv", ["release", "work", "via", "source"], release_of)
        write_csv(H, "runs_on.csv", ["release", "platform", "mode", "from", "until", "source"], runs_on)
        write_csv(H, "sells.csv", ["store", "release", "from", "until", "source"], sells)
        write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], not_listed)
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "decisions.json").write_text(json.dumps(log, indent=0, ensure_ascii=False), encoding="utf-8")
    stats = {"rev": rev, "src": src, "counts": counts, "skipped": skipped, "link_counts": link_counts,
             "collisions": n_coll, "works": works, "releases": releases, "sells": sells, "not_listed": not_listed,
             "covered": covered, "conflicts": conflicts, "log": log, "have_sells": have_sells}
    if not a.limit:
        write_report(rows, prods, stats)
    print(f"products {len(prods)}; sells {len(sells)}; not_listed {len(not_listed)}; covered {len(covered)}; "
          f"conflicts {len(conflicts)}")
    print(Counter((x["store"], x["decision"]) for x in log))
    return 0


def write_report(rows: list[dict], prods: list[dict], st: dict) -> None:
    log, counts = st["log"], st["counts"]
    sells_keys = {(r["store"], r["release"]) for r in st["sells"]} | set(st["have_sells"])
    pk = {p["key"]: p for p in prods}
    stores = ["eshop-switch", "eshop-switch2", "ps-store", "ms-store"]
    by = Counter((x["store"], x["decision"]) for x in log)
    nl_dupe = Counter(x["store"] for x in log if x.get("already_nl"))
    lines = [
        "# Arcade Archives (Hamster) harvester report", "",
        f"Run: {TODAY}. Source: English Wikipedia, \"{PAGE}\", revision {st['rev']} ({st['src']}), the four game "
        "tables *Arcade Archives* (`ACAlist`), *Arcade Archives 2* (`ACA2list`), *ACA Neo Geo* (`neogeolist`) and "
        "*ACA2 Neo Geo* (`aca2neogeolist`). Console Archives (console games) and the embedded compilations are out of "
        "scope. Wikipedia-derived rows are CC BY-SA 4.0.", "",
        "## Method", "",
        "- One product = one game in one line on one platform with a North American release date in the table's NA "
        "column (a single undated-note date covers every platform the row marks available; `<sup>NS / PS4</sup>` "
        "notes date the platforms they name). Platforms modelled: Switch, Switch 2, PS4, PS5, Xbox One, Xbox Series. "
        "PC, iOS and Android products are counted, not written.",
        "- Work = the original game: the title cell's own wikilink -> `pageprops.wikibase_item`, kept only if the "
        "item is a single video game (P31 video game / remaster, or a class labelled \"... video game\" that is not a "
        "series, franchise, etc.) and not a compilation. Rows of the *Arcade Archives 2* / *ACA2 Neo Geo* tables have "
        "no links (Wikipedia links each game once per article): they take the link of the row with exactly the same "
        "title in the *Arcade Archives* / *ACA Neo Geo* table. No other title matching.",
        "- Release `<QID>@<platform>`, kind `re-release`, title = Hamster's naming \"<line prefix> <TITLE IN CAPITALS>\" "
        "(prefixes `Arcade Archives`, `Arcade Archives 2`, `ACA NEOGEO`, `ACA2NEOGEO`), year and RUNS_ON `from` = the "
        "North American date. Two rows of one platform that link to the same game (\"Assault\" and \"Assault Plus\") "
        "would share a key: the row titled like the game keeps it, the other is dropped.",
        "- Listing (US stores, the existing checkers): Switch / Switch 2 through `eshop.search` + `eshop.decide` "
        "(nintendo.com Algolia index); PS4 / PS5 through `psstore.search` + `psstore.decide` (store GraphQL search); "
        "Xbox through `msstore.search` / `autosuggest` + `classify` + `confirm` (xbox.com search, displaycatalog "
        "purchase check). Store results are restricted to the same Hamster line (an *Arcade Archives* row never "
        "matches an *Arcade Archives 2* product). Queries: the product title, its alternative names, then the bare "
        "game title. The store's own spelling of the same name (equal after case, punctuation and Roman numerals: "
        "\"CHOPPER 1\" for \"Chopper I\") is tried too, and for a title with a subtitle the linked article's title "
        "(\"The King of Fighters '98: The Slugfest\" is sold as \"... '98\").",
        "- **listed** -> `sells.csv` (`from` = the NA release date, `source` = the product page). **not listed** -> "
        "`not_listed.csv` (`checked` = run date, `source` = the search URL, or the product page when it exists but "
        "cannot be bought): the search answered and no product of that line has a near name. **unsure** -> neither "
        "file (the graph shows \"buy (listing not checked)\"). One store product found for two of our releases goes "
        "to the earliest; the others are unsure.",
        "- (store, release) pairs already in `data/sources/eshop|psstore|msstore/sells.csv` are not checked or "
        "written again; not-listed pairs already in their `not_listed.csv` are not written again.", "",
        "## Rows read and matched", "",
        "| table | rows read |", "|---|---|"]
    for tid, (line, _) in TABLES.items():
        lines.append(f"| {line} | {counts[f'{line}: rows read']} |")
    um = Counter(re.sub(r" \(.*", "", r["unmatched"]) for r in rows if r.get("unmatched"))
    matched = [r for r in rows if r.get("qid")]
    lines += ["", f"- rows read: {len(rows)}; matched to a work: {len(matched)} "
                  f"({sum(1 for r in matched if r['link_how'] == 'own link')} by their own link, "
                  f"{sum(1 for r in matched if r['link_how'].startswith('link of the same'))} by the same title's "
                  f"link in the first table); unmatched: {sum(um.values())}"]
    lines += [f"  - unmatched, {k}: {v}" for k, v in um.most_common()]
    lines += [f"- distinct works: {len({r['qid'] for r in matched})}; of them new to the graph (written to "
              f"`works.csv`, title/year/platforms from Wikidata): {len(st['works'])}",
              f"- rows whose link is a redirect (kept; the target is the game): "
              f"{sum(1 for r in matched if r.get('article') and r['article'] != r['link'])}"]
    nodate = [(r, p) for r in matched for p in r["no_na"]]
    lines += ["", "## Products", "",
              f"- products written (one release each): {len(prods)}: " + ", ".join(
                  f"{k} {v}" for k, v in Counter(p["platform"] for p in prods).most_common()),
              f"- skipped, available on the platform but no North American release in the table: {len(nodate)} ("
              + "; ".join(f"{r['display']} {p}" for r, p in nodate) + ")",
              f"- skipped, row not released in North America at all: "
              f"{sum(1 for r in rows if r['problem'] == 'not released in North America')} ("
              + "; ".join(r["display"] for r in rows if r["problem"] == "not released in North America") + ")",
              f"- skipped, same game and platform as another row: {st['collisions']} ("
              + "; ".join(f"{r['line']} {r['display']} {p}" for r in rows for p, _ in r.get("dropped", [])) + ")"]
    lines += [f"- not modelled: {k.replace(' (platform not modelled)', '')}: {v}" for k, v in sorted(counts.items())
              if "not modelled" in k]
    other = [f"{r['display']}: {r['problem']}" for r in rows
             if r["problem"] and r["problem"] != "not released in North America"]
    if other:
        lines.append("- NA cell not understood (row skipped): " + "; ".join(other))
    lines += ["", "## Files written", "", "| file | rows |", "|---|---|",
              f"| works.csv | {len(st['works'])} |", f"| releases.csv | {len(st['releases'])} |",
              f"| release_of.csv | {len(st['releases'])} |", f"| runs_on.csv | {len(st['releases'])} |",
              f"| sells.csv | {len(st['sells'])} |", f"| not_listed.csv | {len(st['not_listed'])} |", "",
              "## Store checks", "",
              "| store | products | listed (`sells.csv`) | not listed (no match) | not listed (page, not purchasable) "
              "| unsure | already in another harvester's sells.csv | not listed, already in another not_listed.csv |",
              "|---|---|---|---|---|---|---|---|"]
    for s in stores:
        n = sum(1 for x in log if x["store"] == s)
        lines.append(f"| {s} | {n} | {by[(s, 'listed')]} | {by[(s, 'not')] - sum(1 for x in log if x['store'] == s and x['decision'] == 'not' and x.get('already_nl'))} "
                     f"| {by[(s, 'gone')] - sum(1 for x in log if x['store'] == s and x['decision'] == 'gone' and x.get('already_nl'))} "
                     f"| {by[(s, 'unsure')]} | {by[(s, 'covered')]} | {nl_dupe[s]} |")
    nh = [c for c in st["covered"] if c["hamster"] is False]
    lines += ["", f"Already covered pairs whose listing URL is not visibly a Hamster product: {len(nh)} (xbox.com "
              "URLs do not show the title and are not counted)", ""]
    lines += [f"- {c['store']} `{c['key']}` {c['title']}: {c['by']} -> {c['source']}" for c in nh] or ["- none"]
    lines += ["", "## Conflicts: found on sale, but another harvester's not_listed.csv says not listed", ""]
    lines += [f"- {p['store']} `{p['key']}` {p['title']}: on sale at {p['check']['url']}; "
              f"{o['_h']}/not_listed.csv (checked {o['checked']}, query \"{o['query']}\")"
              for p, o in st["conflicts"]] or ["- none"]
    flagged = [(r, p) for r in matched for p in prods if p["row"] is r and r["flags"]]
    lines += ["", "## Rows with a footnote that matters", ""]
    lines += [f"- {p['key']} {p['title']} ({p['store']}): {'; '.join(r['flags'])} -> {p['check']['decision']}"
              for r, p in flagged] or ["- none"]

    def has(store, key):
        return (store, key) in sells_keys

    def ro(key, work):
        return key in pk and pk[key]["qid"] == work

    nb, si, ch = "Q97171201@ps4", pk.get("Q25377021@switch"), pk.get("Q2964474@switch")
    checks = [
        ("Naughty Boy: `Q97171201@ps4` (Arcade Archives NAUGHTY BOY, PS4) has a US PS Store sells row and is a "
         "direct release of the work Q97171201", has("ps-store", nb) and ro(nb, "Q97171201")),
        ("Space Invaders Part II: `Q25377021@switch` runs on Switch from 2026-01-01",
         bool(si and si["date"] == "2026-01-01")),
        ("Chopper I: `Q2964474@switch` runs on Switch from 2025-08-21", bool(ch and ch["date"] == "2025-08-21")),
    ]
    lines += ["", "## Sanity checks (must pass)", ""]
    lines += [f"- [{'PASS' if ok else 'FAIL'}] {t}" for t, ok in checks]
    lines += ["", "## Unmatched rows (no release written)", "", "| table | title | link | reason |", "|---|---|---|---|"]
    for r in rows:
        if r.get("unmatched"):
            lines.append(f"| {r['line']} | {r['display']} | {r.get('link') or ''} | {r['unmatched']} |")
    lines += ["", "## Unsure listings (neither file)", "", "| store | release | title | note |", "|---|---|---|---|"]
    for x in log:
        if x["decision"] == "unsure":
            lines.append(f"| {x['store']} | {x['key']} | {x['title']} | {x['note'].replace('|', '/')} |")
    (SOURCES / H / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())

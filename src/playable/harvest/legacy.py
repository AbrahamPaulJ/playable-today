"""Closed stores and dated delistings ("legacy"): what you could buy before a store closed or a game left it.

Part 1, closed Nintendo stores (English Wikipedia list articles, each read at one revision, cited by `oldid`):
  * "List of Virtual Console games for Wii", "... for Wii U", "... for Nintendo 3DS": one table per original
    system, with a North American release date per game and footnotes for delistings ("Delisted on March 30, 2012",
    "Temporarily delisted from A to B");
  * "List of Wii games on Wii U eShop" (Wii discs sold as Wii U downloads);
  * "List of WiiWare games" (availability per region only; the date comes from Wikidata when it has one).
  Each game links an article -> its Wikidata item = our work (kept only if it is a video game or a compilation).
  A Virtual Console / Wii-on-Wii U product is an emulated catalogue release `emu:<store>:<QID>` that runs on the
  console it was sold for (from the NA date); a WiiWare game is the work's own Wii release (an existing release of
  the work that runs on the Wii, else `<QID>@wii`). `sells` runs from the NA date to the first delisting or the
  store's closure (data/curated/services.yaml `closed`: Wii Shop Channel 2019-01-30, Wii U and 3DS eShop 2023-03-27).

Part 2, dated Steam / GOG delistings (data/sources/pcstores/sells.csv rows whose `until` is only our check day,
  2026-12-07): see `pc_delistings`.

Part 3, Xbox 360 backward compatibility on the Microsoft Store: see `xbox_bc`.

Run:  python -I -m playable.harvest.legacy [--part nintendo|pc|xbox|all]   (outputs in data/sources/legacy/)
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

import yaml

from playable.harvest import common
from playable.harvest.arcadearchives import clean_cell, plain, resolve_links, split_cells, wd_entities
from playable.harvest.common import ROOT, SOURCES, write_csv

H = "legacy"
OUT = SOURCES / H
STATE = OUT / "_state"  # per-part rows, so one part can be re-run alone

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"], 1)}
HEADERS = {
    "works.csv": ["work", "title", "year", "orig_platforms", "mobygames_id", "source"],
    "releases.csv": ["release", "title", "kind", "year", "source"],
    "release_of.csv": ["release", "work", "via", "source"],
    "runs_on.csv": ["release", "platform", "mode", "from", "until", "source"],
    "sells.csv": ["store", "release", "from", "until", "source", "until_is_harvest_day"],
    "not_listed.csv": ["store", "release", "checked", "query", "source"],
}


def oldid_url(page: str, rev: int) -> str:
    return f"https://en.wikipedia.org/w/index.php?title={quote(page.replace(' ', '_'))}&oldid={rev}"


def closures() -> dict[str, str]:
    s = yaml.safe_load((ROOT / "data" / "curated" / "services.yaml").read_text(encoding="utf-8"))["stores"]
    return {k: str(v["closed"]) for k, v in s.items() if v.get("closed")}


# ------------------------------------------------------------------------------------------------ wikitext helpers
def templates(s: str, names: tuple[str, ...]) -> list[tuple[int, int, str]]:
    """(start, end, inner text) of every {{name|...}} template (balanced braces), for lower-case names."""
    out, i = [], 0
    pat = re.compile(r"\{\{\s*(" + "|".join(names) + r")\s*[|}]", re.I)
    while True:
        m = pat.search(s, i)
        if not m:
            return out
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
        out.append((m.start(), j, s[m.start() + 2:j - 2]))
        i = j


def efn_notes(text: str) -> dict[str, str]:
    """name -> text of every named footnote ({{efn|name=x|text}}), so a bare {{efn|name=x}} can be resolved."""
    named = {}
    for _, _, inner in templates(text, ("efn",)):
        parts = inner.split("|", 2)
        if len(parts) == 3 and parts[1].strip().lower().startswith("name="):
            named.setdefault(parts[1].split("=", 1)[1].strip(), parts[2])
    return named


def notes_of(cell: str, named: dict[str, str]) -> list[str]:
    out = []
    for _, _, inner in templates(cell, ("efn",)):
        parts = inner.split("|")
        name = next((p.split("=", 1)[1].strip() for p in parts[1:] if p.strip().lower().startswith("name=")), None)
        body = "|".join(p for p in parts[1:] if not p.strip().lower().startswith("name="))
        txt = body if body.strip() else named.get(name or "", "")
        out.append(plain(re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", txt, flags=re.S)))
    return out


def dts(seg: str) -> str | None:
    m = re.search(r"\{\{\s*(?:dts|date table sorting|start date|#invoke:Date table sorting\|main)\s*\|([^}]*)\}\}",
                  seg, re.I)
    if not m:
        return None
    parts = [p.strip() for p in m.group(1).split("|") if p.strip() and "=" not in p]
    if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
        y, mo, d = map(int, parts[:3])
        return f"{y:04d}-{mo:02d}-{d:02d}"
    if parts:
        return text_date(parts[0])
    return None


DATE_RX = re.compile(r"(?:([A-Z][a-z]+)\.?\s+(\d{1,2}),?\s+(\d{4}))|(?:(\d{1,2})\s+([A-Z][a-z]+)\.?\s+(\d{4}))|"
                     r"(?:(?:in\s+)?([A-Z][a-z]+)\s+(\d{4}))")


def text_date(t: str) -> str | None:
    d = dates_in(t)
    return d[0][0] if d else None


def dates_in(t: str) -> list[tuple[str, str]]:
    """Every date in a phrase, in order, as (YYYY-MM-DD, precision 'day'|'month'); a month-only date is its 1st."""
    out = []
    for m in DATE_RX.finditer(t):
        if m.group(1) and m.group(1)[:3].lower() in MONTHS:
            out.append((f"{int(m.group(3)):04d}-{MONTHS[m.group(1)[:3].lower()]:02d}-{int(m.group(2)):02d}", "day"))
        elif m.group(5) and m.group(5)[:3].lower() in MONTHS:
            out.append((f"{int(m.group(6)):04d}-{MONTHS[m.group(5)[:3].lower()]:02d}-{int(m.group(4)):02d}", "day"))
        elif m.group(7) and m.group(7)[:3].lower() in MONTHS:
            out.append((f"{int(m.group(8)):04d}-{MONTHS[m.group(7)[:3].lower()]:02d}-01", "month"))
    return out


NOT_NA = re.compile(r"\b(japan|europe|european|pal|australia|oceania|korea)\b", re.I)
IS_NA = re.compile(r"\b(north america|united states|na|all regions|worldwide)\b", re.I)
NOT_SOLD = re.compile(r"available exclusively|exclusive to|special limited release|never released to the general "
                      r"public|only available (?:via|as part of)", re.I)


def periods(na_from: str, notes: list[str]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Listing periods [(from, until, why)] from the NA date and the delisting footnotes that apply to NA."""
    events: list[tuple[str, str, str]] = []  # (date, 'off'|'on', note)
    used = []
    for n in notes:
        low = n.lower()
        if "delist" not in low and "removed" not in low:
            continue
        if NOT_NA.search(n) and not IS_NA.search(n):
            continue
        ds = dates_in(n)
        if not ds:
            continue
        used.append(n)
        if "temporarily" in low and len(ds) >= 2:
            events.append((ds[0][0], "off", n))
            events.append((ds[1][0], "on", n))
            for d, _ in ds[2:]:  # "...; delisted again on October 30, 2015"
                events.append((d, "off", n))
        else:
            events.append((ds[0][0], "off", n))
    events.sort()
    out, start, why = [], na_from, ""
    for d, kind, n in events:
        if kind == "off" and start is not None:
            if d > start:
                out.append((start, d, n))
            start = None
        elif kind == "on" and start is None:
            start = d
    if start is not None:
        out.append((start, "", ""))
    return out, used


def tables(text: str) -> list[dict]:
    """Every wikitable with its section heading, header labels and raw row chunks (with leading '!' row headers
    turned into cells)."""
    out = []
    for m in re.finditer(r"\n\{\|[^\n]*\n", text):
        start = m.start()
        end = text.find("\n|}", start)
        head = re.findall(r"\n(==+)\s*(.*?)\s*\1", text[:start])
        section = plain(head[-1][1]) if head else ""
        intro_start = text.rfind("\n==", 0, start)
        intro = text[intro_start:start]
        body = text[m.end() - 1:end]
        chunks = re.split(r"\n\|-[^\n]*", body)
        labels, rows = [], []
        for c in chunks:
            lines = [ln for ln in c.split("\n") if ln.strip()]
            if lines and all(ln.lstrip().startswith("!") for ln in lines) and not any("scope=\"row\"" in ln
                                                                                      or "scope=row" in ln
                                                                                      for ln in lines):
                for ln in lines:
                    for h in re.split(r"!!", ln.lstrip()[1:]):
                        h = h.split("|", 1)[1] if re.match(r"\s*(scope|style|class|rowspan|colspan)\s*=", h) and "|" in h else h
                        labels.append(plain(clean_cell(h)))
                continue
            if not lines:
                continue
            fixed = []
            for ln in c.split("\n"):
                if ln.lstrip().startswith("!"):
                    ln = "|" + re.sub(r"^\s*!\s*(?:scope=\"?row\"?\s*(?:id=\"[^\"]*\"\s*)?\|)?\s*", "", ln)
                    ln = re.sub(r"^\|\s*id=\"[^\"]*\"\s*!?\s*scope=\"?row\"?\s*\|", "|", ln)
                fixed.append(ln)
            cells = split_cells("\n".join(fixed))
            cells = [re.sub(r"^\s*(?:id|style|scope|class)=[^|\[{]*\|(?!\|)", "", x) for x in cells]
            rows.append(cells)
        out.append({"section": section, "intro": intro, "labels": labels, "rows": rows})
    return out


def title_link(cell: str) -> tuple[str, str | None]:
    """(display title, link target) of a title cell; the link must be the cell's first (italic) title."""
    cell = re.sub(r"\{\{\s*sort\s*\|[^|]*\|(.*)\}\}\s*$", r"\1", cell.strip(), flags=re.S | re.I)
    cell = clean_cell(cell)
    head = re.split(r"<br\s*/?>", cell)[0]
    links = re.findall(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]", head)
    return plain(head), (links[0][0].strip() if len(links) == 1 else None)


# ------------------------------------------------------------------------------------------------ part 1: Nintendo
LISTS = [
    # page, store, console it runs on, kind
    ("List of Virtual Console games for Wii", "wii-shop", "wii", "vc"),
    ("List of Virtual Console games for Wii U", "eshop-wiiu", "wiiu", "vc"),
    ("List of Virtual Console games for Nintendo 3DS", "eshop-3ds", "3ds", "vc"),
    ("List of Wii games on Wii U eShop", "eshop-wiiu", "wiiu", "wii-on-wiiu"),
    ("List of WiiWare games", "wii-shop", "wii", "wiiware"),
]
SYSTEM_ABBR = {"Nintendo Entertainment System": "NES", "Super Nintendo Entertainment System": "SNES",
               "Nintendo 64": "N64", "Sega Genesis": "Genesis", "TurboGrafx-16": "TurboGrafx-16", "Neo Geo": "Neo Geo",
               "Master System": "Master System", "Commodore 64": "C64", "MSX": "MSX",
               "Virtual Console Arcade": "Arcade", "Game Boy": "Game Boy", "Game Boy Color": "Game Boy Color",
               "Game Gear": "Game Gear", "Game Boy Advance": "GBA", "Nintendo DS": "DS", "PC Engine": "PC Engine"}
CONSOLE_NAME = {"wii": "Wii", "wiiu": "Wii U", "3ds": "3DS"}


def read_list(page: str, store: str, console: str, kind: str, stats: Counter) -> tuple[list[dict], str]:
    text, rev = common.wikitext(page)
    src = oldid_url(page, rev)
    named = efn_notes(text)
    rows = []
    for t in tables(text):
        labels = [x.lower() for x in t["labels"]]
        na_col = next((i for i, x in enumerate(labels) if x in ("na", "north america") or x.startswith("na ")
                       or x.startswith("north america")), None)
        section = t["section"]
        if not labels or not labels[0].startswith("title"):
            continue
        if kind == "wiiware" and section.lower() != "released games":
            stats[f"{page}: table '{section}' skipped (applications or discs)"] += len(t["rows"])
            continue
        if na_col is None:
            stats[f"{page}: table '{section}' has no North American column, skipped"] += len(t["rows"])
            continue
        # A section-wide removal ("All games were removed from the Wii Shop Channel in August 2013.")
        sec_until = None
        mm = re.search(r"All games were removed from the [^.]*? in ([A-Z][a-z]+ \d{4})", plain(t["intro"]))
        if mm:
            sec_until = dates_in(mm.group(1))[0][0]
        for cells in t["rows"]:
            if len(cells) <= na_col:
                stats[f"{page}: row with too few cells, skipped"] += 1
                continue
            raw_title, raw_na = cells[0], cells[na_col]
            display, link = title_link(raw_title)
            row = {"page": page, "src": src, "store": store, "console": console, "kind": kind,
                   "system": SYSTEM_ABBR.get(section, section), "display": display, "link": link}
            notes_title = notes_of(raw_title, named)
            notes_na = notes_of(raw_na, named)
            na_clean = clean_cell(raw_na)
            if kind == "wiiware":
                if not re.search(r"\{\{\s*(ya|yes|y)\s*\}\}", na_clean, re.I):
                    stats[f"{page}: not released in North America"] += 1
                    continue
                row["na"] = None
            else:
                row["na"] = dts(na_clean)
                if not row["na"]:
                    stats[f"{page}: no North American date (unreleased there)"] += 1
                    continue
            if any(NOT_SOLD.search(n) for n in notes_title + notes_na):
                stats[f"{page}: promotional only, never sold (footnote)"] += 1
                continue
            row["notes"] = notes_title + notes_na
            row["sec_until"] = sec_until
            rows.append(row)
            stats[f"{page}: rows with a North American release"] += 1
    return rows, src


def is_game(e: dict, clabel: dict[str, str]) -> bool:
    from playable.harvest.wikidata import COMPILATION, REMASTER, VIDEO_GAME, _NOT_GAME, claim_ids
    p31 = claim_ids(e, "P31")
    if VIDEO_GAME in p31 or REMASTER in p31 or COMPILATION in p31:
        return True
    labs = [clabel.get(c, "") for c in p31]
    return any(("video game" in lab or "compilation" in lab) and not any(b in lab for b in _NOT_GAME if b != "series")
               and "series" not in lab for lab in labs)


def read_sources(kind: str) -> list[dict]:
    out = []
    for path in sorted(SOURCES.glob(f"*/{kind}.csv")):
        if path.parent.name == H:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                r["_h"] = path.parent.name
                out.append(r)
    return out


def nintendo(report: list[str]) -> dict[str, list[dict]]:
    from playable.harvest.wikidata import claim_ids, claim_strs, label, original_platforms, platform_map, pub_dates, year
    stats: Counter = Counter()
    rows, srcs = [], {}
    for page, store, console, kind in LISTS:
        r, src = read_list(page, store, console, kind, stats)
        rows += r
        srcs[page] = src
    # link -> QID
    targets = sorted({r["link"] for r in rows if r["link"] and "#" not in r["link"]})
    res = resolve_links(targets)
    for r in rows:
        if not r["link"]:
            r["unmatched"] = "no single link in the title cell"
        elif "#" in r["link"]:
            r["unmatched"] = "link into a section of an article"
        else:
            x = res[r["link"]]
            if x["missing"]:
                r["unmatched"] = "red link"
            elif x["fragment"]:
                r["unmatched"] = "redirect into a section"
            elif not x["qid"]:
                r["unmatched"] = "article has no Wikidata item"
            else:
                r["qid"] = x["qid"]
            if x.get("fragment") or "#" in r["link"]:
                # A section of an article (a port or version with no article of its own): the same `wp:` key the
                # other harvesters use (nintendo.py: "wp:Excitebike#Vs. Excitebike").
                r["wp"] = f"wp:{x['title']}#{x['fragment']}" if x.get("fragment") else f"wp:{r['link']}"
    wp_keys = {k.lower(): k for k in {r["work"] for r in read_sources("works")} if k.startswith("wp:")}
    for r in rows:
        if "#" in (r["link"] or "") and not r.get("wp"):
            r["wp"] = f"wp:{r['link']}"
        if r.get("wp"):  # the spelling another harvester already uses ("Vs." / "VS." in the fragment)
            r["wp"] = wp_keys.get(r["wp"].lower(), r["wp"])
    ents = wd_entities([r["qid"] for r in rows if r.get("qid")])
    classes = wd_entities(sorted({c for e in ents.values() for c in claim_ids(e, "P31")}))
    clabel = {q: label(e).lower() for q, e in classes.items()}
    flat = lambda s: re.sub(r"[^a-z0-9]+", "", s.lower().replace("é", "e"))
    # A link to a series or a paired-versions article ("[[F-Zero]]", "[[Pokémon Red]]"): the game is the part of
    # that item with the same name (P527), or the "<title> (video game)" article with the same name.
    retry = [r for r in rows if r.get("qid") and (not ents.get(r["qid"]) or not is_game(ents[r["qid"]], clabel))]
    parts = wd_entities(sorted({p for r in retry for p in claim_ids(ents.get(r["qid"], {}), "P527")}))
    alt_pages = sorted({f"{r['display']} (video game)" for r in retry})
    alt = resolve_links(alt_pages)
    alt_ents = wd_entities([x["qid"] for x in alt.values() if x.get("qid") and not x["fragment"]])
    more = wd_entities(sorted({c for e in list(parts.values()) + list(alt_ents.values()) for c in claim_ids(e, "P31")}
                              - set(classes)))
    clabel.update({q: label(e).lower() for q, e in more.items()})
    for r in retry:
        cand = [p for p in claim_ids(ents.get(r["qid"], {}), "P527")
                if p in parts and flat(label(parts[p])) == flat(r["display"]) and is_game(parts[p], clabel)]
        a2 = alt.get(f"{r['display']} (video game)", {})
        if not cand and a2.get("qid") in alt_ents and not a2["fragment"] and is_game(alt_ents[a2["qid"]], clabel) \
                and flat(label(alt_ents[a2["qid"]])) == flat(r["display"]):
            cand = [a2["qid"]]
        if len(cand) == 1:
            r["qid"], r["link_how"] = cand[0], "linked article is a series or pair; same-name game item"
            ents[cand[0]] = parts.get(cand[0]) or alt_ents.get(cand[0])
            stats[f"{r['page']}: series/pair link resolved to the same-name game"] += 1
    for r in rows:
        if r.get("qid"):
            e = ents.get(r["qid"])
            if not e or not is_game(e, clabel):
                r["unmatched"] = "linked item is not a video game or compilation"
                r["qid"] = None
        if not r.get("qid") and r.get("wp"):
            r["qid"], r["unmatched"] = r["wp"], None
            stats[f"{r['page']}: section of an article -> wp: key"] += 1
    for r in rows:
        stats[f"{r['page']}: matched to a work" if r.get("qid") else f"{r['page']}: unmatched ({r['unmatched']})"] += 1

    closed = closures()
    have_works = {r["work"] for r in read_sources("works")} | {r["work"] for r in read_sources("release_of")}
    # Existing releases of each work and the consoles they run on (WiiWare games keep their own release).
    rel_of = defaultdict(set)
    for r in read_sources("release_of"):
        if r.get("via") != "includes":
            rel_of[r["work"]].add(r["release"])
    runs = defaultdict(set)
    for r in read_sources("runs_on"):
        if r["mode"] == "native":
            runs[r["release"]].add(r["platform"])
    pmap = platform_map()
    existing = {r["release"] for r in read_sources("releases")} | {r["release"] for r in read_sources("runs_on")}

    out = {k: [] for k in HEADERS}
    products: dict[tuple, dict] = {}
    for r in rows:
        if not r.get("qid"):
            continue
        q, e = r["qid"], ents.get(r["qid"]) or {}
        na = r["na"]
        if r["kind"] == "wiiware":
            # WiiWare lists give no dates: Wikidata's day-precision publication date for the Wii (or unqualified),
            # never before WiiWare's North American launch (2008-05-12).
            ds = sorted(d for d, prec, ps in pub_dates(e) if prec >= 11 and (not ps or "Q8079" in ps))
            ds = [d for d in ds if d >= "2008-05-12"]
            na = ds[0] if ds else None
            mine = sorted(x for x in rel_of.get(q, ()) if "wii" in runs.get(x, ()) and not x.startswith("emu:"))
            key = mine[0] if mine else f"{q}@wii"
            title = f"{label(e) or r['display']} (WiiWare)"
            rkind = "original"
        else:
            key = f"emu:{r['store']}:{q}"
            if r["kind"] == "vc":
                title = f"{r['display']} (Virtual Console, {r['system']}, {CONSOLE_NAME[r['console']]})"
            else:
                title = f"{r['display']} (Wii, Wii U eShop download)"
            rkind = "emulated" if r["kind"] == "vc" else "re-release"
        if (r["store"], key) in products:
            stats["same game twice in one store (kept the first row)"] += 1
            continue
        until_close = closed[r["store"]]
        per, used = periods(na or "", r["notes"])
        if r["sec_until"]:
            per = [(a, min(b or r["sec_until"], r["sec_until"]), "section intro: all games of this system were "
                    "removed from the Wii Shop Channel in " + r["sec_until"][:7]) for a, b, _ in per
                   if a < r["sec_until"]]
        sells = []
        for a, b, why in per:
            b = min(b or until_close, until_close)
            if r["kind"] == "wiiware":
                start = (f"from = Wikidata's publication date ({q})" if a else
                         "WiiWare, North America; no date in the list or on Wikidata")
            elif a == na:
                start = "North American date"
            else:
                start = f"relisted {a} per footnote: {used[0] if used else ''}"
            if b == until_close:
                end = f"listing ends at the store's closure {until_close}"
            else:
                month = (dates_in(why) and dates_in(why)[-1][1] == "month") or why.startswith("section")
                end = f"ended by footnote: {why}" + ("; the source gives only the month, so its first day is used"
                                                    if month else "")
            sells.append({"store": r["store"], "release": key, "from": a or "", "until": b,
                          "source": f"{r['src']} ({start}; {end})"})
            if b != until_close:
                stats["listing periods ended by a delisting footnote"] += 1
        products[(r["store"], key)] = {"row": r, "key": key}
        out["sells.csv"] += sells
        if key not in existing:
            out["releases.csv"].append({"release": key, "title": title, "kind": rkind,
                                        "year": (na or year(e) or "")[:4], "source": r["src"]})
            out["release_of.csv"].append({"release": key, "work": q, "via": "direct", "source": r["src"]})
            out["runs_on.csv"].append({"release": key, "platform": r["console"], "mode": "native", "from": na or "",
                                       "until": "", "source": r["src"]})
            stats[f"products: new release ({r['kind']}, {r['store']})"] += 1
        else:
            stats[f"products: existing release sold ({r['kind']}, {r['store']})"] += 1
        if q not in have_works:
            have_works.add(q)
            moby = claim_strs(e, "P11688")
            out["works.csv"].append({"work": q, "title": label(e) or r["display"], "year": year(e) if e else "",
                                     "orig_platforms": ";".join(original_platforms(e, pmap)) if e else "",
                                     "mobygames_id": moby[0] if moby else "", "source": q if e else r["src"]})
    unmatched = [r for r in rows if not r.get("qid")]
    report += ["## Part 1: closed Nintendo stores (Virtual Console, Wii on Wii U, WiiWare)", ""]
    report += [f"- `{p}`: {srcs[p]}" for p, *_ in LISTS]
    report += ["", "| count | what |", "|---|---|"] + [f"| {v} | {k} |" for k, v in sorted(stats.items())]
    report += ["", f"Unmatched rows: {len(unmatched)} (no work; nothing written). First 40:", ""]
    report += [f"- {r['page'].replace('List of ', '')} | {r['system']} | {r['display']} | {r['unmatched']}"
               for r in unmatched[:40]]
    report += [""]
    return out


# ------------------------------------------------------------------------------------------------ delistedgames.com
DELISTED_API = "https://delistedgames.com/wp-json/wp/v2/posts"
CACHE = common.RAW / H
CHECK_PC = "2026-12-07"    # pcstores.py's check day (its `until` for every delisted row)
CHECK_XBOX = "2026-12-08"  # msstore_bc.py's check day


def _jload(name: str) -> dict:
    import json
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _jsave(name: str, d: dict) -> None:
    import json
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / name).write_text(json.dumps(dict(d), ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")


def dg_search(title: str, cache: dict) -> list[dict]:
    """delistedgames.com entries for a search, as {title, link, delisted: [(date, platforms)], relisted: [...]}.
    Only the dated 'Delisting' / 'Relisting' lines of each entry are kept (facts, linked back to the page)."""
    from playable.harvest.msstore_bc import _dates, _plain
    if title not in cache:
        try:
            d = common.get(DELISTED_API, {"search": title, "_fields": "title,link,content", "per_page": 10},
                           cache=False, min_interval=2.0)
        except Exception as e:  # noqa: BLE001 - a failed search is "no date", never a guess
            print(f"delistedgames failed: {title!r}: {e}", file=sys.stderr)
            return []
        hits = []
        for p in d if isinstance(d, list) else []:
            text = _plain((p.get("content") or {}).get("rendered", ""))
            i, j = text.find("Delisting"), text.find("Developer")
            k = text.find("Relisting")
            dl = text[i + 9:(k if 0 < k < j else j)] if i >= 0 and j > i else ""
            rl = text[k + 9:j] if 0 <= k < j else ""
            hits.append({"title": _plain((p.get("title") or {}).get("rendered", "")), "link": p.get("link", ""),
                         "delisted": _dates(dl), "relisted": _dates(rl)})
        cache[title] = hits
    return cache[title]


def dg_date(titles: list[str], platform_rx: str, cache: dict, before: str) -> tuple[str, str, str, str] | None:
    """(date, page, matched title) of the latest delisting naming the platform (no later relisting there), from the
    first entry whose title is one of `titles` (msstore_bc.same_title: case, punctuation, edition suffixes)."""
    from playable.harvest.msstore_bc import same_title
    rx = re.compile(platform_rx)
    for t in titles:
        if not t:
            continue
        for h in dg_search(t, cache):
            if not any(same_title(h["title"], x) for x in titles if x):
                continue
            e = dg_entry(h["link"], cache.setdefault("__entries2__", {}))
            us = lambda s: not re.search(r"\((?:[A-Z]{2},?\s*)+\)", s) or re.search(r"\bNA\b", s)
            dl = sorted(d for d, s in e["delisted"] if rx.search(s) and us(s) and d <= before)
            rl = sorted(d for d, s in e["relisted"] if rx.search(s) and us(s))
            if dl and not (rl and rl[-1] > dl[-1]):
                d = dl[-1]
                if len(d) == 7:  # month only: its first day, and the source says so
                    return f"{d}-01", h["link"], h["title"], f", month only ({d}): its first day is used"
                return d, h["link"], h["title"], ""
    return None


DG_DATE = re.compile(r"(January|February|March|April|May|June|July|August|September|October|November|December)"
                     r"\s+(\d{1,2}),?\s+(\d{4})")
DG_MONTH = re.compile(r"(January|February|March|April|May|June|July|August|September|October|November|December)"
                      r"\s+(\d{4})")


def dg_items(seg: str, default: str) -> list[tuple[str, str]]:
    """(date, platforms) for each dated item of a Delisting / Relisting block: 'YYYY-MM-DD' for a full date, 'YYYY-MM'
    for a month-only one ("September 2021 - Xbox 360"). An item that names no platform ("Delisting May 30, 2012" on a
    one-platform page) takes the page's Digital Release platforms."""
    from datetime import datetime
    out = []
    ms = sorted(list(DG_DATE.finditer(seg)) + list(DG_MONTH.finditer(seg)), key=lambda m: m.start())
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(seg)
        plats = seg[m.end():end].strip(" -–—:")
        try:
            if m.re is DG_DATE:
                d = datetime.strptime(f"{m[1]} {int(m[2])} {m[3]}", "%B %d %Y").date().isoformat()
            else:
                d = datetime.strptime(f"{m[1]} 1 {m[2]}", "%B %d %Y").date().isoformat()[:7]
        except ValueError:
            continue
        if not re.sub(r"\((?:[A-Z]{2}(?:,\s*)?)+\)|[^A-Za-z]", "", plats):
            plats = (plats + " " + default).strip()
        out.append((d, plats))
    return out


def dg_entry(link: str, ecache: dict) -> dict:
    """One delistedgames.com entry, fetched by slug: its dated delistings and relistings (with platforms)."""
    from playable.harvest.msstore_bc import _plain
    slug = link.rstrip("/").rsplit("/", 1)[-1]
    if slug not in ecache:
        try:
            d = common.get(DELISTED_API, {"slug": slug, "_fields": "content"}, cache=False, min_interval=2.0)
            text = _plain((d[0].get("content") or {}).get("rendered", "")) if d else ""
        except Exception as e:  # noqa: BLE001
            print(f"delistedgames entry failed: {slug}: {e}", file=sys.stderr)
            return {"delisted": [], "relisted": []}
        i, j, k = text.find("Digital Release"), text.find("Delisting"), text.find("Developer")
        r = text.find("Relisting")
        release = text[i + 15:j] if 0 <= i < j else ""
        # the platforms a one-platform page releases on: the words before the first date of the release block
        rel_plats = " ".join(re.split(DG_DATE, release)[0::4]) if len(DG_DATE.findall(release)) == 1 else ""
        dl = text[j + 9:(r if 0 < r < k else k)] if 0 <= j < k else ""
        rl = text[r + 9:k] if 0 <= r < k else ""
        ecache[slug] = {"delisted": dg_items(dl, rel_plats), "relisted": dg_items(rl, rel_plats)}
    return ecache[slug]


# ------------------------------------------------------------------------------------------------ Wayback Machine
CDX = "https://web.archive.org/cdx/search/cdx"


def cdx(url: str) -> list[tuple[str, str]] | None:
    """(timestamp, status) of daily-collapsed captures of a page and the URLs under it (prefix match on the URL with
    a trailing slash, which also covers ".../app/123/Name/"). None when the CDX server does not answer."""
    import hashlib
    import json
    import time
    import requests
    u = url.rstrip("/") + "/"
    params = {"url": u, "matchType": "prefix", "fl": "timestamp,statuscode", "output": "json",
              "collapse": "timestamp:8", "limit": "5000"}
    path = common.RAW / "http" / hashlib.sha1((CDX + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    if path.exists():
        d = json.loads(path.read_text(encoding="utf-8"))
    else:
        d = None
        for attempt in range(3):
            try:
                time.sleep(1.0)
                r = requests.get(CDX, params=params, headers={"User-Agent": common.UA}, timeout=(20, 120))
                if r.status_code == 200:
                    d = r.json() if r.text.strip() else []
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(d), encoding="utf-8")
                    break
                time.sleep(10 * (attempt + 1))
            except Exception as e:  # noqa: BLE001
                print(f"cdx failed ({attempt}): {u}: {e}", file=sys.stderr)
                time.sleep(60 * (attempt + 1))
        if d is None:
            return None
    return sorted({(r[0], r[1]) for r in (d[1:] if d else [])})


def classify(store: str, app: str, url: str, ts: str, cache: dict) -> str:
    """'sold' | 'gone' | 'unknown' for one capture: Steam/GOG page with a purchase option, or the page redirected
    away from the game / missing / without any purchase option."""
    import requests
    key = f"{url}@{ts}"
    if key in cache:
        return cache[key]
    wb = f"https://web.archive.org/web/{ts}id_/{url}"
    out = "unknown"
    try:
        import time
        for attempt in range(4):  # the Wayback Machine refuses connections for a while when asked too fast
            time.sleep(3.0)
            try:
                r = requests.get(wb, headers={"User-Agent": common.UA}, allow_redirects=False, timeout=(20, 60),
                                 stream=True)
                if r.status_code in (429, 503):
                    r.close()
                    time.sleep(60 * (attempt + 1))
                    continue
                break
            except requests.ConnectionError:
                time.sleep(60 * (attempt + 1))
        else:
            return "unknown"
        if r.status_code in (301, 302, 303, 307, 308):
            loc = r.headers.get("Location", "")
            if "agecheck" in loc or (store == "steam" and f"/app/{app}" in loc) or \
                    (store == "gog" and "/game/" in loc and app in loc):
                out = "unknown"  # age gate or the same page under another URL
            else:
                out = "gone"
        elif r.status_code == 404:
            out = "gone"
        elif r.status_code == 200:
            body = r.raw.read(3_000_000, decode_content=True).decode("utf-8", "replace")
            if store == "steam":
                if re.search(r"btn_addtocart|addToCart\(|game_purchase_price|discount_final_price", body):
                    out = "sold"
                elif re.search(r"agegate|agecheck", body) and "game_area_purchase" not in body:
                    out = "unknown"
                elif "game_area_purchase" in body or "is no longer available" in body or "not available" in body:
                    out = "gone"
                elif f"/app/{app}" not in body:
                    out = "gone"  # the store front page (old captures of a redirect)
            else:
                if re.search(r"buy-now|add-to-cart|addToCart|cart-button|productcard|price", body, re.I) and \
                        app in body:
                    out = "sold"
                else:
                    out = "gone"
        r.close()
    except Exception as e:  # noqa: BLE001
        print(f"wayback failed: {wb}: {e}", file=sys.stderr)
        return "unknown"
    cache[key] = out
    return out


def wayback_bound(store: str, app: str, url: str, cache: dict, max_fetch: int = 10) -> dict | None:
    """Last capture still on sale and the first capture after it that is not: a bound on the delisting date."""
    caps = [ts for ts, st in (cdx(url) or []) if st in ("200", "301", "302", "404", "-") and ts[:8] <= "20261207"]
    if not caps:
        return None
    seen: dict[int, str] = {}
    fetched = 0

    def at(i: int) -> str:
        nonlocal fetched
        if i not in seen:
            fetched += 1
            seen[i] = classify(store, app, url, caps[i], cache)
        return seen[i]

    # the newest capture that answers, from the end
    hi = len(caps) - 1
    while hi >= 0 and at(hi) == "unknown" and fetched < max_fetch:
        hi -= 1
    if hi < 0 or seen.get(hi) != "gone":
        return None
    # step back until a capture still on sale
    step, lo = 1, None
    i = hi
    while fetched < max_fetch:
        i = max(0, i - step)
        s = at(i)
        if s == "sold":
            lo = i
            break
        if s == "gone":
            hi = i
        if i == 0:
            break
        step *= 2
    if lo is None:
        return None
    while hi - lo > 1 and fetched < max_fetch:
        mid = (lo + hi) // 2
        s = at(mid)
        if s == "sold":
            lo = mid
        elif s == "gone":
            hi = mid
        else:  # an unknown capture: try the neighbours once each
            for j in (mid + 1, mid - 1):
                if lo < j < hi and at(j) != "unknown":
                    if seen[j] == "sold":
                        lo = j
                    else:
                        hi = j
                    break
            else:
                break
    if hi - lo > 1:
        # bound not tight (fetch cap): still a true bound, just wider
        pass
    t = lambda ts: f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
    return {"sold": t(caps[lo]), "gone": t(caps[hi]), "sold_ts": caps[lo], "gone_ts": caps[hi], "fetched": fetched}


# ------------------------------------------------------------------------------------------------ part 2: Steam/GOG
def titles_by_key() -> tuple[dict, dict]:
    wt, rt = {}, {}
    for r in read_sources("works"):
        wt.setdefault(r["work"], r["title"])
    for r in read_sources("releases"):
        rt.setdefault(r["release"], r["title"])
    return wt, rt


def pc_delistings(report: list[str]) -> dict[str, list[dict]]:
    import json
    stats: Counter = Counter()
    wt, rt = titles_by_key()
    rows = [r for r in source_rows("pcstores", "pc") if r["until"] == CHECK_PC]
    steam = json.loads((common.RAW / "pcstores" / "steam_appdetails.json").read_text(encoding="utf-8"))
    dcache, wcache = _jload("delistedgames.json"), _jload("wayback.json")
    old = common.RAW / "msstore_bc" / "delistedgames.json"  # msstore_bc.py's searches (same API, same format)
    if old.exists():
        for k, v in json.loads(old.read_text(encoding="utf-8")).items():
            dcache.setdefault(k, v)
    out, replaced, log = [], [], []
    todo = []
    for n, r in enumerate(rows, 1):  # phase A: delistedgames.com (one search per name, paced)
        url = r["source"].split(" ")[0]
        store = r["store"]
        m = re.search(r"/app/(\d+)", url) if store == "steam" else re.search(r"gog\.com/(?:en/)?(?:game/)?([a-z0-9_]+)$",
                                                                                  url.rstrip("/"))
        app = m.group(1) if m else ""
        sd = steam.get(app, {}) if store == "steam" else {}
        names = [rt.get(r["release"]), wt.get(r["release"].split("@")[0]), sd.get("name")]
        names = list(dict.fromkeys(re.sub(r"[™®©�]", "", x).strip() for x in names if x))
        frm = ""
        if sd.get("release_date"):
            from datetime import datetime
            for fmt in ("%b %d, %Y", "%d %b, %Y", "%B %d, %Y"):
                try:
                    frm = datetime.strptime(sd["release_date"], fmt).date().isoformat()
                    break
                except ValueError:
                    pass
        plat = r"\bSteam\b" if store == "steam" else r"\bGOG\b"
        hit = dg_date(names, plat, dcache, CHECK_PC)
        rec = {"store": store, "release": r["release"], "title": names[0] if names else "", "url": url}
        if hit and (not frm or hit[0] > frm):
            out.append({"store": store, "release": r["release"], "from": frm, "until": hit[0],
                        "source": f"{hit[1]} ({'GOG' if store == 'gog' else 'Steam'} delisting date, entry "
                                  f"'{hit[2]}'{hit[3]}; {url} not sold on {CHECK_PC}"
                                  + ("; from = the store's own release date" if frm else "") + ")"})
            replaced.append(r)
            stats["dated by delistedgames.com"] += 1
            log.append({**rec, "how": "delistedgames", "until": hit[0], "evidence": hit[1]})
        else:
            todo.append((r, store, app, url, frm, rec))
        if n % 20 == 0:
            _jsave("delistedgames.json", dcache)
            print(f"pc: delistedgames {n}/{len(rows)} {dict(stats)}", flush=True)
    _jsave("delistedgames.json", dcache)

    from concurrent.futures import ThreadPoolExecutor
    def bound(t):  # phase B: Wayback Machine, a few pages at a time
        r, store, app, url, frm, rec = t
        return t, (wayback_bound(store, app, url, wcache) if app else None)
    with ThreadPoolExecutor(max_workers=1) as ex:
        for k, (t, b) in enumerate(ex.map(bound, todo), 1):
            r, store, app, url, frm, rec = t
            if b and (not frm or b["gone"] > frm):
                out.append({"store": store, "release": r["release"], "from": frm, "until": b["gone"],
                            "source": f"https://web.archive.org/web/{b['gone_ts']}/{url} (first Wayback capture "
                                      f"without a purchase option after the last capture with one, "
                                      f"https://web.archive.org/web/{b['sold_ts']}/{url}: delisted between "
                                      f"{b['sold']} and {b['gone']}; the first-gone date is used"
                                      + ("; from = the store's own release date" if frm else "") + ")"})
                replaced.append(r)
                stats["bounded by Wayback Machine captures"] += 1
                log.append({**rec, "how": "wayback", "until": b["gone"],
                            "evidence": f"on sale {b['sold']}, gone {b['gone']}"})
            else:
                stats["no date found (pcstores row kept: until = its check day, flagged as harvest day)"] += 1
                log.append({**rec, "how": "none", "until": "", "evidence": ""})
            if k % 10 == 0:
                _jsave("wayback.json", wcache)
                print(f"pc: wayback {k}/{len(todo)} {dict(stats)}", flush=True)
    _jsave("delistedgames.json", dcache)
    _jsave("wayback.json", wcache)
    (CACHE / "pc_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    report += ["## Part 2: dated Steam / GOG delistings", "",
               f"Input: `data/sources/pcstores/sells.csv` rows whose `until` is the pcstores check day ({CHECK_PC}): "
               f"{len(rows)}.", "",
               "- delistedgames.com (WordPress REST search; the entry title must equal the release, work or Steam "
               "store name; the latest dated delisting that names Steam / GOG, with no later relisting there).",
               "- else the Wayback Machine (CDX list of daily captures of the store page; captures classified by "
               "whether the page offers a purchase: Steam `btn_addtocart` / price markup; a redirect to the store "
               "front or a 404 counts as gone; age-gate redirects are skipped). `until` = the first capture "
               "without a purchase after the last capture with one, which is a bound (the delisting happened "
               "between the two dates, both in the source column).",
               "- `from` = the Steam store's own release date (appdetails, as pcstores.py) when known.", "",
               "| count | what |", "|---|---|"] + [f"| {v} | {k} |" for k, v in sorted(stats.items())] + [""]
    report += ["| store | release | title | how | until | evidence |", "|---|---|---|---|---|---|"]
    report += [f"| {x['store']} | {x['release']} | {x['title']} | {x['how']} | {x['until']} | {x['evidence']} |"
               for x in log]
    report += [""]
    save_replaced("pc", replaced)
    return {"sells.csv": out}


# ------------------------------------------------------------------------------------------------ part 3: Xbox BC
def xbox_bc(report: list[str]) -> dict[str, list[dict]]:
    """Dated history of backward-compatible Xbox 360 / original Xbox titles on the Microsoft Store.

    msstore_bc.py checks the store today. A title sold today gets `from` = the day it joined backward compatibility
    (already there). Two classes lose their history, fixed here:
      1. delisted titles it could not date (`until` = its check day 2026-12-08, `from` empty): from = the BC date;
         until = the delistedgames.com date when an entry matches, else the check day flagged
         `until_is_harvest_day` (the builder and the saved queries then treat it as "gone by", not an event).
      2. titles not on sale today (not_listed.csv) that the list calls digital (XBLA, XBLA (Delisted)) or that have
         no format, with a dated Xbox delisting on delistedgames.com after the BC date: sold from the BC date until
         that delisting.
    """
    stats: Counter = Counter()
    with (ROOT / "data" / "checklists" / "ms-store-bc.csv").open(encoding="utf-8", newline="") as f:
        cl = {r["release"]: r for r in csv.DictReader(f)}
    sells = source_rows("msstore_bc", "xbox")
    with (SOURCES / "msstore_bc" / "not_listed.csv").open(encoding="utf-8", newline="") as f:
        nl = list(csv.DictReader(f))
    dcache = _jload("delistedgames_xbox.json")
    # msstore_bc.py's own delistedgames cache has the exact-title searches it already made
    old = (common.RAW / "msstore_bc" / "delistedgames.json")
    if old.exists():
        import json
        for k, v in json.loads(old.read_text(encoding="utf-8")).items():
            dcache.setdefault(k, v)
    wt, rt = titles_by_key()
    xb = r"Xbox (360|One)"

    def names(rel: str) -> list[str]:
        c = cl.get(rel, {})
        t = c.get("title") or rt.get(rel) or ""
        ns = [t, wt.get(c.get("work", ""), ""), rt.get(rel, "")]
        if ":" in t:
            ns.append(t.split(":")[0])
        return list(dict.fromkeys(x for x in ns if x))

    out, replaced, log, nl_out = [], [], [], []
    for r in sells:
        if r["until"] != CHECK_XBOX or "(delisted:" not in r["source"]:
            continue
        c = cl.get(r["release"], {})
        bc = c.get("bc_from", "")
        hit = dg_date(names(r["release"]), xb, dcache, CHECK_XBOX)
        page = r["source"].split(" ")[0]
        if hit and (not bc or hit[0] > bc):
            out.append({"store": "ms-store", "release": r["release"], "from": bc, "until": hit[0],
                        "source": f"{hit[1]} (Xbox delisting date, entry '{hit[2]}'{hit[3]}; {page} has no purchase offer on "
                                  f"{CHECK_XBOX}; from = date added to backward compatibility, {c.get('source', '')})"})
            stats["harvest-day delisting: dated by delistedgames.com"] += 1
            log.append({"release": r["release"], "title": c.get("title", ""), "how": "delistedgames", "from": bc,
                        "until": hit[0], "evidence": hit[1]})
        elif hit:
            # Delisted before it joined backward compatibility: the Xbox One store never sold it, the row is wrong
            # and is removed with no replacement (the BC route for owners stays, from the xbox/ runs_on row).
            stats["harvest-day delisting: delisted on or before its BC date (row removed, never sold as BC)"] += 1
            nl_out.append({"store": "ms-store", "release": r["release"], "checked": CHECK_XBOX, "query": c.get("title", ""),
                           "source": f"{page} (no purchase offer on {CHECK_XBOX}, msstore_bc.py's check; delisted "
                                     f"{hit[0]} per {hit[1]}, before it joined backward compatibility on {bc})"})
            log.append({"release": r["release"], "title": c.get("title", ""), "how": "removed: delisted before BC",
                        "from": bc, "until": hit[0], "evidence": hit[1]})
        else:
            out.append({"store": "ms-store", "release": r["release"], "from": bc, "until": CHECK_XBOX,
                        "until_is_harvest_day": "true",
                        "source": f"{page} (no purchase offer on {CHECK_XBOX}, our check day: the delisting date is "
                                  f"unknown, so `until` is flagged as a harvest day; from = date added to backward "
                                  f"compatibility, {c.get('source', '')})"})
            stats["harvest-day delisting: date still unknown (flagged until_is_harvest_day)"] += 1
            log.append({"release": r["release"], "title": c.get("title", ""), "how": "unknown (flagged)", "from": bc,
                        "until": CHECK_XBOX, "evidence": ""})
        replaced.append(r)
    for r in nl:
        c = cl.get(r["release"])
        if not c or c["list_format"] == "Disc Only":
            stats[f"not listed today, list format '{(c or {}).get('list_format', '?')}': skipped (never sold digitally)"] \
                += 1 if c else 0
            continue
        bc = c.get("bc_from", "")
        hit = dg_date(names(r["release"]), xb, dcache, CHECK_XBOX)
        if not hit:
            stats[f"not listed today, list format '{c['list_format'] or 'blank'}': no dated Xbox delisting found"] += 1
            continue
        if bc and hit[0] <= bc:
            stats[f"not listed today, list format '{c['list_format'] or 'blank'}': delisted on or before its BC date "
                  "(never sold as backward compatible)"] += 1
            continue
        out.append({"store": "ms-store", "release": r["release"], "from": bc, "until": hit[0],
                    "source": f"{hit[1]} (Xbox delisting date, entry '{hit[2]}'{hit[3]}; on sale from the date added to "
                              f"backward compatibility, {c.get('source', '')}; not listed on {CHECK_XBOX}: {r['source']})"})
        stats[f"not listed today, list format '{c['list_format'] or 'blank'}': sold from the BC date to a dated "
              "delisting"] += 1
        log.append({"release": r["release"], "title": c.get("title", ""), "how": "delistedgames (not listed today)",
                    "from": bc, "until": hit[0], "evidence": hit[1]})
    _jsave("delistedgames_xbox.json", dcache)
    report += ["## Part 3: Xbox 360 / original Xbox backward compatibility on the Microsoft Store", "",
               "Backward-compatibility dates come from `data/checklists/ms-store-bc.csv` (xbox.py: the enwiki list "
               "'List of backward-compatible games for Xbox One and Series X/S', revision 1387832471, date added "
               "per title); the `bc` RUNS_ON rows in data/sources/xbox/ already start on that date, and titles on "
               "sale today already have `from` = that date (msstore_bc). Fixed here:", "",
               "| count | what |", "|---|---|"] + [f"| {v} | {k} |" for k, v in sorted(stats.items()) if v] + [""]
    report += ["| release | title | how | from | until | evidence |", "|---|---|---|---|---|---|"]
    report += [f"| {x['release']} | {x['title']} | {x['how']} | {x['from']} | {x['until']} | {x['evidence']} |"
               for x in log] + [""]
    save_replaced("xbox", replaced)
    return {"sells.csv": out, "not_listed.csv": nl_out}


def source_rows(h: str, part: str) -> list[dict]:
    """Another harvester's sells.csv rows plus the rows an earlier run of this part replaced (and --prune removed
    from it), so a re-run sees the same input."""
    key = lambda r: (r["store"], r["release"], r["from"], r["until"], r["source"])
    with (SOURCES / h / "sells.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    have = {key(r) for r in rows}
    p = STATE / f"{part}.replaced.tsv"
    if p.exists():
        with p.open(encoding="utf-8", newline="") as f:
            rows += [r for r in csv.DictReader(f, delimiter="\t") if key(r) not in have]
    return rows


def save_replaced(part: str, rows: list[dict]) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    hdr = ["store", "release", "from", "until", "source"]
    with (STATE / f"{part}.replaced.tsv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=hdr, lineterminator="\n", delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def prune() -> dict[str, int]:
    """Remove from pcstores/ and msstore_bc/ sells.csv exactly the rows this harvester replaced with dated ones
    (rows listed in data/sources/legacy/_state/*.replaced.tsv). Other rows and the files' order stay as they are."""
    n = {}
    for part, h in (("pc", "pcstores"), ("xbox", "msstore_bc")):
        p = STATE / f"{part}.replaced.tsv"
        if not p.exists():
            continue
        with p.open(encoding="utf-8", newline="") as f:
            gone = {(r["store"], r["release"], r["from"], r["until"], r["source"]) for r in
                    csv.DictReader(f, delimiter="\t")}
        path = SOURCES / h / "sells.csv"
        with path.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            hdr, rows = rd.fieldnames, list(rd)
        keep = [r for r in rows if (r["store"], r["release"], r["from"], r["until"], r["source"]) not in gone]
        n[f"{h}/sells.csv rows removed"] = len(rows) - len(keep)
        if len(keep) != len(rows):
            write_csv(h, "sells.csv", hdr, keep)
    return n


# ------------------------------------------------------------------------------------------------ merge + write
def save_part(part: str, rows: dict[str, list[dict]]) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    for name, rs in rows.items():
        hdr = HEADERS[name] if name in HEADERS else (list(rs[0]) if rs else [])
        with (STATE / f"{part}.{name}").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=hdr, lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)


def merge_parts() -> dict[str, int]:
    n = {}
    for name, hdr in HEADERS.items():
        rows, seen = [], set()
        for path in sorted(STATE.glob(f"*.{name}")):
            with path.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    k = tuple(r.get(h, "") for h in hdr)
                    if k not in seen:
                        seen.add(k)
                        rows.append(r)
        if rows:
            write_csv(H, name, hdr, [{h: r.get(h, "") for h in hdr} for r in rows])
        n[name] = len(rows)
    return n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", default="all", choices=["nintendo", "pc", "xbox", "all", "none"])
    ap.add_argument("--prune", action="store_true", help="also remove the replaced rows from pcstores/ and "
                    "msstore_bc/ sells.csv")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(errors="replace")
    for part, fn in (("nintendo", nintendo), ("pc", pc_delistings), ("xbox", xbox_bc)):
        if a.part in (part, "all"):
            report: list[str] = []
            rows = fn(report)
            save_part(part, rows)
            (STATE / f"{part}.report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
            print("\n".join(report))
    n = merge_parts()
    print(n)
    if a.prune:
        print(prune())
    write_report(n)
    return 0


REPORT_HEAD = """# Legacy stores and dated delistings (harvest/legacy.py)

Run: 2026-12-08. Three classes of missing history, each fixed at the source level:

1. **Closed Nintendo stores.** The Wii Shop Channel (closed 2019-01-30), the Wii U eShop and the 3DS eShop (purchases
   ended 2023-03-27) had no data, so a question dated before a closure found no route. Stores `wii-shop`,
   `eshop-wiiu`, `eshop-3ds` (data/curated/services.yaml, with `closed`; no `sells_for`, so nothing is inferred for a
   release without a row here).
2. **Steam / GOG delistings dated only by our own check** (pcstores.py: `until` = 2026-12-07 for every game it found
   unsold), so the graph sold e.g. Sonic CD on Steam in mid-2022.
3. **Xbox 360 / original Xbox backward-compatible titles on the Microsoft Store**: undated delistings (`until` =
   msstore_bc.py's check day 2026-12-08, `from` empty) and titles not on sale today whose earlier sale was lost.

Every row's `source` names the page and says how the date was obtained. A date we only know as "gone by our check"
is never presented as an event: such rows carry `until_is_harvest_day = true`, which build.py turns into the
`until_is_harvest_day` flag on the SELLS edge (so the "delisted" saved query leaves them out).

Re-run: `python -I -m playable.harvest.legacy [--part nintendo|pc|xbox] [--prune]` (caches in data/raw/legacy/ and
data/raw/http/; per-part rows in data/sources/legacy/_state/, merged into the CSVs here). `--prune` removes from
pcstores/ and msstore_bc/ sells.csv exactly the rows replaced here (listed in `_state/*.replaced.tsv`).
"""


def write_report(n: dict[str, int]) -> None:
    path = OUT / "report.md"
    keep = ""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if "\n## Hand checks" in old:
            keep = old[old.index("\n## Hand checks") + 1:]
    parts = [(STATE / f"{p}.report.md") for p in ("nintendo", "pc", "xbox")]
    body = [REPORT_HEAD, "## Files written", "", "| file | rows |", "|---|---|"]
    body += [f"| {k} | {v} |" for k, v in n.items()] + [""]
    for p in parts:
        if p.exists():
            body.append(p.read_text(encoding="utf-8"))
    text = "\n".join(body).rstrip("\n") + "\n" + ("\n" + keep if keep else "")
    path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())

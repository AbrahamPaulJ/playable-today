"""PlayStation harvester: PS1 / PS2 / PSP classics on PS4/PS5 and PS3 streaming in PlayStation Plus Premium.

Sources
- enwiki "List of downloadable PlayStation 2 games": PS2 classics sold on the PS Store for PS4/PS5; a dagger marks
  titles that are also in the PS Plus Premium Classics catalogue.
- enwiki "List of downloadable PlayStation games (North America)" / "(PAL region)" and
  "List of downloadable PlayStation Portable games": PS1/PSP classics with PS4/PS5 dates. A PS4/PS5 date that cites
  a PS Plus Premium / Classics / Game Catalog source is taken as the PS Plus Premium addition date.
- PlayStation.Blog feed for the "playstation-plus" tag (full post text): the May 16 2022 launch line-up post
  ("Original PS3 Games (via streaming)") and the monthly Game Catalog posts' "Premium | Classics" sections.
  PS3 entries are streaming-only (ps4, ps5, pc: stated in the launch post). PS1/PS2/PSP entries only add or date
  offers for titles already found in the Wikipedia lists (exact normalised-title match).

Release keys: `emu:ps-store:<work>` for an emulated PS1/PS2/PSP classic (one product, sold on the PS Store and,
where marked, in the Premium Classics catalogue); `stream:psplus-premium:<work>` for a PS3 game streamed by
PS Plus Premium (runs_on mode `stream`).

Run: python -I -m playable.harvest.playstation
"""
from __future__ import annotations

import html
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime

import requests

from .common import SOURCES, get, wikitext, write_csv
from .common import qids_for_titles as _qids_for_titles

H = "playstation"
WIKI = "https://en.wikipedia.org/w/index.php?title={}&oldid={}"
FEED = "https://blog.playstation.com/tag/playstation-plus/feed/"
FEED_PAGES = 15  # page 15 reaches back to April 2022 (the PS Plus relaunch was announced Mar 29 2022)
PS3_QID = "Q10683"
GAME_P31 = {"Q7889"}  # video game; other P31 values are counted and fall back to a wp:/local: key

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"], 1)}
MON3 = {k[:3]: v for k, v in MONTHS.items()}

skipped: Counter = Counter()
stats: Counter = Counter()


def entities(qids: list[str], props: str = "labels|claims") -> dict[str, dict]:
    """Wikidata entities, 50 per request, 3 s apart, waiting out 429s (other harvesters share the IP)."""
    out: dict[str, dict] = {}
    for i in range(0, len(qids), 50):
        for attempt in range(6):
            try:
                d = get("https://www.wikidata.org/w/api.php", {
                    "action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": props,
                    "languages": "en|mul", "sitefilter": "enwiki", "format": "json"}, min_interval=3.0)
                break
            except requests.HTTPError as e:
                if e.response is None or e.response.status_code != 429 or attempt == 5:
                    raise
                time.sleep(90)
        out.update(d.get("entities", {}))
    return out


def qids_for_titles(titles: list[str]) -> dict[str, str]:
    """common.qids_for_titles, retried after a pause on 429 (finished batches come from the cache)."""
    for attempt in range(6):
        try:
            return _qids_for_titles(titles)
        except requests.HTTPError as e:
            if e.response is None or e.response.status_code != 429 or attempt == 5:
                raise
            time.sleep(90)


# ---------------------------------------------------------------- wikitext table parsing
def split_top(s: str, sep: str) -> list[str]:
    """Split on `sep` outside [[...]], {{...}} and <ref>...</ref>."""
    out, depth_b, depth_t, buf, i = [], 0, 0, [], 0
    while i < len(s):
        if s.startswith("[[", i):
            depth_b += 1; buf.append("[["); i += 2; continue
        if s.startswith("]]", i) and depth_b:
            depth_b -= 1; buf.append("]]"); i += 2; continue
        if s.startswith("{{", i):
            depth_t += 1; buf.append("{{"); i += 2; continue
        if s.startswith("}}", i) and depth_t:
            depth_t -= 1; buf.append("}}"); i += 2; continue
        if s.startswith("<ref", i):
            m = re.compile(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", re.S).match(s, i)
            if m:
                buf.append(m.group(0)); i = m.end(); continue
        if not depth_b and not depth_t and s.startswith(sep, i):
            out.append("".join(buf)); buf = []; i += len(sep); continue
        buf.append(s[i]); i += 1
    out.append("".join(buf))
    return out


def table_rows(wt: str, must_have: str) -> list[list[dict]]:
    """Rows of the first wikitable whose header contains `must_have`. Each cell: {attrs, text, span}."""
    for m in re.finditer(r"\n\{\|(.*?)\n\|\}", wt, re.S):
        body = m.group(1)
        header = "\n".join(ln for ln in body.split("\n") if ln.startswith("!"))
        if must_have not in header:
            continue
        rows = []
        for chunk in re.split(r"\n\|-[^\n]*", body)[1:]:
            lines = chunk.split("\n")
            cells_raw: list[str] = []
            for ln in lines:
                if ln.startswith("!"):
                    cells_raw = None  # header row
                    break
                if ln.startswith("|") and not ln.startswith("|}"):
                    cells_raw.extend(split_top(ln[1:], "||"))
                elif cells_raw and not ln.startswith("<!--"):
                    cells_raw[-1] += "\n" + ln
            if not cells_raw:
                continue
            row = []
            for c in cells_raw:
                parts = split_top(c, "|")
                if len(parts) > 1 and not re.search(r"\[\[|\{\{|<ref", parts[0]):
                    attrs, text = parts[0], "|".join(parts[1:])
                else:
                    attrs, text = "", c
                lead = re.match(r"\s*((?:colspan|rowspan|style|align)\s*=\s*(?:\"[^\"]*\"|\S+)\s*)+", text)
                if lead:  # `| colspan=3 {{n/a|Unreleased}}`: attributes without a separator
                    attrs += " " + lead.group(0); text = text[lead.end():]
                sp = re.search(r"colspan\s*=\s*\"?(\d+)", attrs)
                row.append({"attrs": attrs, "text": text.strip(), "span": int(sp.group(1)) if sp else 1})
            rows.append(row)
        return rows
    raise RuntimeError(f"table with {must_have!r} not found")


def named_refs(wt: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r"<ref\s+name\s*=\s*\"?([^\">/]+?)\"?\s*>(.*?)</ref>", wt, re.S):
        out.setdefault(m.group(1).strip(), m.group(2))
    return out


def cell_refs(text: str, refs: dict[str, str]) -> list[str]:
    out = []
    for m in re.finditer(r"<ref([^>]*?)/>|<ref([^>]*)>(.*?)</ref>", text, re.S):
        if m.group(3) is not None:
            out.append(m.group(3))
        else:
            n = re.search(r"name\s*=\s*\"?([^\"/>]+?)\"?\s*$", (m.group(1) or "").strip())
            if n and n.group(1).strip() in refs:
                out.append(refs[n.group(1).strip()])
    return out


def strip_refs(t: str) -> str:
    return re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", t, flags=re.S)


def cell_dates(text: str) -> list[date]:
    t = strip_refs(text)
    out = []
    for m in re.finditer(r"\{\{dts\|(\d{4})\|([A-Za-z]+|\d{1,2})\|(\d{1,2})", t):
        mo = m.group(2)
        mon = int(mo) if mo.isdigit() else MON3.get(mo[:3].lower())
        if mon:
            out.append(date(int(m.group(1)), mon, int(m.group(3))))
    for m in re.finditer(r"\b([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})", t):
        mon = MONTHS.get(m.group(1).lower())
        if mon:
            out.append(date(int(m.group(3)), mon, int(m.group(2))))
    return out


def is_red(cell: dict) -> bool:
    return "{{no|" in cell["text"] or "background:#fbb" in cell["attrs"].replace(" ", "").lower()


def title_link(text: str) -> tuple[str, str | None]:
    """(display title, link target or None) from a title cell."""
    t = strip_refs(text)
    t = re.sub(r"\{\{efn[^{}]*(\{\{[^{}]*\}\}[^{}]*)*\}\}", "", t)
    t = re.sub(r"\{\{dagger[^}]*\}\}", "", t)
    t = re.sub(r"<span[^>]*>\s*</span>", "", t)
    m = re.search(r"\{\{sort\|[^|]*\|(.*)\}\}", t)
    if m:
        t = m.group(1)
    link = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", t)
    target = link.group(1).strip() if link else None
    disp = re.sub(r"\[\[(?:[^\]|]+\|)?([^\]]+)\]\]", r"\1", t)
    disp = re.sub(r"\{\{[^{}]*\}\}|<[^>]+>|'''?", "", disp)
    disp = re.sub(r"\s+", " ", disp).strip(" *")
    return disp, target


def norm(s: str) -> str:
    s = html.unescape(s).lower()
    s = re.sub(r"\(original playstation version\)|[™®©*]", "", s)
    s = s.replace("&", " and ").replace("’", "'")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"^the ", "", s.strip())
    return s.strip()


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", html.unescape(s).lower()).strip("-")


# ---------------------------------------------------------------- Wikipedia lists
def parse_ps2() -> tuple[list[dict], str]:
    wt, rev = wikitext("List of downloadable PlayStation 2 games")
    src = WIKI.format("List_of_downloadable_PlayStation_2_games", rev)
    refs = named_refs(wt)
    out = []
    for row in table_rows(wt, "PlayStation 4"):
        stats["ps2 rows read"] += 1
        slots: list[dict] = []
        for c in row:
            slots.extend([c] * c["span"])
        # Title, Dev, Pub, PS3 JP/NA/EU, PS4 JP/NA/EU, PS5 JP/NA/EU, Ref
        if len(slots) not in (12, 13):
            skipped["ps2: row has unexpected cell count"] += 1
            continue
        disp, target = title_link(row[0]["text"])
        rec = {"title": disp, "target": target, "list": "ps2", "source": src,
               "plus": "{{dagger" in row[0]["text"],
               "bonus_only": bool(re.search(r"pre-order|bonus|only available", row[0]["text"], re.I))}
        for plat, rng in (("ps4", slots[6:9]), ("ps5", slots[9:12])):
            ds, live = [], []
            for c in dict((id(c), c) for c in rng).values():
                d = cell_dates(c["text"])
                ds += d
                if d and not is_red(c):
                    live += d
            rec[plat] = min(ds) if ds else None
            rec[plat + "_live"] = bool(live)
            rec[plat + "_refs"] = []
        if not rec["ps4"] and not rec["ps5"]:
            skipped["ps2: PS3-only classic (no PS4/PS5 release)"] += 1
            continue
        out.append(rec)
    return out, src


def parse_simple(page: str, lst: str, ps4_col: int, ps5_col: int) -> tuple[list[dict], str]:
    wt, rev = wikitext(page)
    src = WIKI.format(page.replace(" ", "_"), rev)
    refs = named_refs(wt)
    out = []
    for row in table_rows(wt, "PS4"):
        stats[f"{lst} rows read"] += 1
        if len(row) <= ps5_col:
            skipped[f"{lst}: row has too few cells"] += 1
            continue
        disp, target = title_link(row[0]["text"])
        rec = {"title": disp, "target": target, "list": lst, "source": src, "plus": False, "bonus_only": False}
        for plat, col in (("ps4", ps4_col), ("ps5", ps5_col)):
            c = row[col]
            d = cell_dates(c["text"])
            rec[plat] = min(d) if d else None
            rec[plat + "_live"] = bool(d) and not is_red(c)
            rec[plat + "_refs"] = cell_refs(c["text"], refs)
        if not rec["ps4"] and not rec["ps5"]:
            if strip_refs(row[ps4_col]["text"]).strip() or strip_refs(row[ps5_col]["text"]).strip():
                skipped[f"{lst}: PS4/PS5 cell has no parseable date"] += 1
            else:
                skipped[f"{lst}: not released on PS4/PS5"] += 1
            continue
        plus_refs = [r for r in rec["ps4_refs"] + rec["ps5_refs"]
                     if re.search(r"Premium|Classics|Game Catalog|all-new-playstation-plus", r, re.I)]
        if plus_refs:
            rec["plus"] = True
            rec["plus_from"] = min(d for d in (rec["ps4"], rec["ps5"]) if d)
        out.append(rec)
    return out, src


# ---------------------------------------------------------------- PlayStation.Blog
def blog_entries() -> list[dict]:
    """Classics entries from PS Plus posts: {title, plat (as written), date, link, kind}."""
    out = []
    seen_links = set()
    for p in range(1, FEED_PAGES + 1):
        t = get(FEED, {"paged": p} if p > 1 else None, as_json=False, min_interval=2.0)
        for item in re.findall(r"<item>(.*?)</item>", t, re.S):
            title = html.unescape(re.search(r"<title>(.*?)</title>", item, re.S).group(1))
            link = re.search(r"<link>(.*?)</link>", item).group(1).strip()
            if "Southeast Asia" in title or link in seen_links:
                continue
            seen_links.add(link)
            pub = parsedate_to_datetime(re.search(r"<pubDate>(.*?)</pubDate>", item).group(1)).date()
            m = re.search(r"<content:encoded><!\[CDATA\[(.*?)\]\]></content:encoded>", item, re.S)
            if not m:
                continue
            text = html.unescape(re.sub(r"<[^>]+>", "\n", m.group(1)))
            lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
            if "/2022/05/16/" in link:
                out += launch_lineup(lines, link)
                continue
            heads = [i for i, ln in enumerate(lines)
                     if re.search(r"(Premium|Deluxe)\s*\|.*Classics|Classics\s*\|\s*PlayStation Premium", ln)]
            if not heads:
                continue
            stats["blog posts with a Classics section"] += 1
            avail = avail_date(lines, pub)
            for ln in lines[heads[0] + 1:]:
                if re.match(r"(PlayStation Plus|Game Catalog|PlayStation Premium|Did you like)", ln) or "|" in ln and "Game Catalog" in ln:
                    break
                e = re.match(r"^[\s ]*(.+?)\s*\|\s*((?:PS\s?VR2|PS[1-5]|PSP)(?:\s*[,/]\s*PS[1-5])*)\**\s*$", ln)
                if e:
                    out.append({"title": e.group(1).strip("  ").replace("’", "'"), "plat": e.group(2).replace(" ", ""),
                                "date": avail, "link": link})
    return out


def avail_date(lines: list[str], pub: date) -> date:
    """Latest `<Month D>` in the post intro that falls within 3 weeks after publication (posts say e.g. "one game
    playable from today Wednesday November 15, all other titles available Tuesday, November 21"); else pubDate."""
    intro = " ".join(lines[:40])
    found = []
    for m in re.finditer(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)"
                         r"\s+(\d{1,2})\b(?!,?\s*\d{4})", intro):
        for yr in (pub.year, pub.year + 1):
            try:
                d = date(yr, MONTHS[m.group(1).lower()], int(m.group(2)))
            except ValueError:
                continue
            if timedelta(0) <= d - pub <= timedelta(days=21):
                found.append(d)
    if found:
        stats["blog posts dated by stated availability"] += 1
        return max(found)
    stats["blog posts dated by publication date"] += 1
    return pub


def launch_lineup(lines: list[str], link: str) -> list[dict]:
    """May 16 2022 post: 'Title' line followed by 'Studio, Original PlayStation|PSP|PS3' line."""
    body = " ".join(lines)
    m = re.search(r"North and South America on (June \d{1,2})", body)
    d = datetime.strptime(m.group(1) + " 2022", "%B %d %Y").date() if m else date(2022, 5, 16)
    out = []
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Classic Games Catalog"))
    end = next(i for i, ln in enumerate(lines) if ln.startswith("Time-Limited Game Trials"))
    seq = [ln for ln in lines[start:end] if ln != "|"]
    for i in range(len(seq) - 1):
        nxt = seq[i + 1]
        mm = re.search(r",\s*(Original Play[Ss]tation|PSP|PS3|PS4)\s*$", nxt)
        if mm and not re.search(r",\s*(Original Play[Ss]tation|PSP|PS3|PS4)\s*$", seq[i]):
            plat = {"Original PlayStation": "PS1", "Original Playstation": "PS1"}.get(mm.group(1), mm.group(1))
            out.append({"title": seq[i].replace("’", "'"), "plat": plat, "date": d, "link": link})
    stats["launch line-up entries"] = len(out)
    return out


# ---------------------------------------------------------------- main
def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ps2, ps2_src = parse_ps2()
    na, _ = parse_simple("List of downloadable PlayStation games (North America)", "ps1-na", 5, 6)
    pal, _ = parse_simple("List of downloadable PlayStation games (PAL region)", "ps1-pal", 5, 6)
    psp, _ = parse_simple("List of downloadable PlayStation Portable games", "psp", 5, 6)
    blog = blog_entries()

    # ---- work keys for Wikipedia rows
    rows = ps2 + na + pal + psp
    targets = sorted({r["target"] for r in rows if r["target"] and "#" not in r["target"]})
    qmap = qids_for_titles(targets)
    ents = entities(sorted(set(qmap.values())), "labels|claims")
    p31_other: Counter = Counter()

    def p31(q):
        return {c["mainsnak"].get("datavalue", {}).get("value", {}).get("id")
                for c in ents.get(q, {}).get("claims", {}).get("P31", [])}

    # a link to a series page (e.g. [[Ape Escape]]): try the "<title> (video game)" article instead
    retry = {r["title"] + " (video game)" for r in rows
             if r["target"] and (r["target"] not in qmap or "#" in r["target"]
                                 or not p31(qmap[r["target"]]) & GAME_P31)}
    qmap2 = qids_for_titles(sorted(retry))
    ents.update(entities(sorted(set(qmap2.values()) - set(ents))))

    for r in rows:
        t = r["target"]
        q = qmap.get(t) if t and "#" not in t else None
        q2 = qmap2.get(r["title"] + " (video game)")
        if q and p31(q) & GAME_P31:
            r["work"] = q
        elif q2 and p31(q2) & GAME_P31:
            r["work"] = q2
            stats["work: resolved via '<title> (video game)' after a non-game link"] += 1
        else:
            if q:
                p31_other.update(p31(q))
                skipped["work: linked item is not a video game item, used local: key"] += 1
            elif t and "#" in t:
                skipped["work: link is to a section, used local: key"] += 1
            elif t:
                skipped["work: linked page has no Wikidata item, used wp: key"] += 1
            if t and "#" not in t and not q:
                r["work"] = "wp:" + t
            else:
                r["work"] = "local:" + slug(r["title"])

    # ---- merge the two PS1 lists (NA first; PAL adds missing titles and earlier dates)
    by_work: dict[str, dict] = {}
    for r in ps2 + na + pal + psp:
        k = r["work"]
        if k in by_work:
            a = by_work[k]
            if a["list"].startswith("ps1") and r["list"].startswith("ps1"):
                for plat in ("ps4", "ps5"):
                    if r[plat] and (not a[plat] or r[plat] < a[plat]):
                        a[plat] = r[plat]
                    a[plat + "_live"] = a[plat + "_live"] or r[plat + "_live"]
                if r["plus"] and (not a["plus"] or r.get("plus_from", date.max) < a.get("plus_from", date.max)):
                    a["plus"], a["plus_from"] = True, r["plus_from"]
                stats["ps1 PAL rows merged into NA rows"] += 1
            else:
                skipped["duplicate work across lists (kept first)"] += 1
            continue
        by_work[k] = r
    recs = list(by_work.values())

    # ---- blog: offers for listed titles, and PS3 streaming titles
    index: dict[str, list[dict]] = defaultdict(list)
    for r in recs:
        index[norm(r["title"])].append(r)
    ps3_titles: dict[str, dict] = {}
    for e in blog:
        stats["blog Classics entries read"] += 1
        if e["plat"] == "PS3":
            k = norm(e["title"])
            if k not in ps3_titles or e["date"] < ps3_titles[k]["date"]:
                ps3_titles[k] = e
            continue
        if e["plat"] in ("PS4", "PSVR2"):
            skipped["blog: PS4-native or PS VR2 entry (not a classic emulation)"] += 1
            continue
        hits = index.get(norm(e["title"]), [])
        if len(hits) != 1:
            skipped["blog: classic not matched to exactly one listed title" if not hits
                    else "blog: classic title matches several listed titles"] += 1
            continue
        r = hits[0]
        if not r["plus"] or r.get("plus_from") is None or e["date"] < r["plus_from"]:
            if not r["plus"]:
                stats["offers added from blog only"] += 1
            r["plus"], r["plus_from"], r["plus_src"] = True, e["date"], e["link"]
        stats["blog classics matched to listed titles"] += 1

    # PS3: resolve titles to a Wikidata item whose platforms include PS3
    cands = {}
    for k, e in ps3_titles.items():
        t = e["title"].replace("’", "'")
        cands[k] = [t, t + " (video game)"]
    qm = qids_for_titles(sorted({c for cs in cands.values() for c in cs}))
    ents3 = entities(sorted(set(qm.values())), "labels|claims")
    ps3 = []
    for k, e in ps3_titles.items():
        q = None
        for c in cands[k]:
            qq = qm.get(c)
            plats = {x["mainsnak"].get("datavalue", {}).get("value", {}).get("id")
                     for x in ents3.get(qq, {}).get("claims", {}).get("P400", [])} if qq else set()
            if PS3_QID in plats:
                q = qq
                break
        if not q:
            skipped["ps3 streaming: no Wikidata game item with platform PS3 for the title"] += 1
            continue
        ps3.append({"work": q, "title": e["title"], "date": e["date"], "link": e["link"]})
        ents[q] = ents3[q]

    # ---- write
    def year_of(q):
        ys = []
        for c in ents.get(q, {}).get("claims", {}).get("P577", []):
            v = c["mainsnak"].get("datavalue", {}).get("value", {}).get("time")
            if v and re.match(r"\+\d{4}", v):
                ys.append(int(v[1:5]))
        return min(ys) if ys else ""

    def moby(q):
        for c in ents.get(q, {}).get("claims", {}).get("P1933", []):
            return c["mainsnak"].get("datavalue", {}).get("value", "")
        return ""

    works, releases, release_of, runs_on, sells, offers = [], [], [], [], [], []
    orig = {"ps2": "ps2", "ps1-na": "ps1", "ps1-pal": "ps1", "psp": "psp"}
    label = {"ps2": "PS2", "ps1-na": "PS1", "ps1-pal": "PS1", "psp": "PSP"}
    for r in sorted(recs, key=lambda r: r["work"]):
        w, src = r["work"], r["source"]
        rel = f"emu:ps-store:{w}"
        first = min(d for d in (r["ps4"], r["ps5"]) if d)
        works.append({"work": w, "title": r["title"], "year": year_of(w) if w.startswith("Q") else "",
                      "orig_platforms": orig[r["list"]], "mobygames_id": moby(w) if w.startswith("Q") else "",
                      "source": w if w.startswith("Q") else src})
        releases.append({"release": rel, "title": f"{r['title']} ({label[r['list']]} Classic, PS4/PS5)",
                         "kind": "emulated", "year": first.year, "source": src})
        release_of.append({"release": rel, "work": w, "via": "direct", "source": src})
        for plat in ("ps4", "ps5"):
            if r[plat]:
                runs_on.append({"release": rel, "platform": plat, "mode": "native",
                                "from": r[plat].isoformat(), "until": "", "source": src})
        if r["bonus_only"]:
            skipped["sells: release was a pre-order bonus only (no sells row)"] += 1
        elif r["ps4_live"] or r["ps5_live"]:
            sells.append({"store": "ps-store", "release": rel, "from": first.isoformat(), "until": "",
                          "source": src})
        else:
            skipped["sells: delisted from the PS Store, delisting date unknown (no sells row)"] += 1
        if r["plus"]:
            pf = r.get("plus_from")
            offers.append({"service": "psplus-premium", "release": rel, "from": pf.isoformat() if pf else "",
                           "until": "", "source": r.get("plus_src", src)})
            if not pf:
                stats["offers without a start date"] += 1
    for p in sorted(ps3, key=lambda p: p["work"]):
        rel = f"stream:psplus-premium:{p['work']}"
        if any(x["work"] == p["work"] for x in works):
            skipped["ps3 streaming: work already listed as a classic (kept both)"] += 1
        else:
            works.append({"work": p["work"], "title": p["title"], "year": year_of(p["work"]),
                          "orig_platforms": "ps3", "mobygames_id": moby(p["work"]), "source": p["work"]})
        releases.append({"release": rel, "title": f"{p['title']} (PS3, PS Plus Premium cloud streaming)",
                         "kind": "original", "year": year_of(p["work"]), "source": p["link"]})
        release_of.append({"release": rel, "work": p["work"], "via": "direct", "source": p["link"]})
        for plat in ("ps4", "ps5", "pc"):
            runs_on.append({"release": rel, "platform": plat, "mode": "stream", "from": p["date"].isoformat(),
                            "until": "", "source": p["link"]})
        offers.append({"service": "psplus-premium", "release": rel, "from": p["date"].isoformat(), "until": "",
                       "source": p["link"]})

    files = {
        "works.csv": (["work", "title", "year", "orig_platforms", "mobygames_id", "source"], works),
        "releases.csv": (["release", "title", "kind", "year", "source"], releases),
        "release_of.csv": (["release", "work", "via", "source"], release_of),
        "runs_on.csv": (["release", "platform", "mode", "from", "until", "source"], runs_on),
        "sells.csv": (["store", "release", "from", "until", "source"], sells),
        "offers.csv": (["service", "release", "from", "until", "source"], offers),
    }
    for name, (hdr, rs) in files.items():
        write_csv(H, name, hdr, rs)

    # ---- must-pass checks
    rule_ok = "a: ps5, b: ps4" in (SOURCES.parents[0] / "curated" / "platforms.yaml").read_text(encoding="utf-8") \
        or "{a: ps5, b: ps4" in (SOURCES.parents[0] / "curated" / "platforms.yaml").read_text(encoding="utf-8")
    ps2_ps4 = [r for r in recs if r["list"] == "ps2" and r["ps4"]]
    famous = [r["title"] for r in ps2_ps4 if re.search(r"Jak|Ratchet|Okami|Ōkami|Sly|Ico|Shadow of the Colossus|"
                                                        r"Dark Cloud|Rogue Galaxy|Bully|Grand Theft Auto", r["title"])]
    ps3_only = [p["title"] for p in ps3 if not any(x["work"] == p["work"] for x in recs)]
    checks = [
        (f">= 3 PS2 classics with a ps4 release, ps5 via the ps5-plays-ps4 rule "
         f"({len(ps2_ps4)} found; e.g. {', '.join(famous[:6])})", len(ps2_ps4) >= 3 and rule_ok),
        (f">= 1 PS3 streaming-only title ({len(ps3_only)} found; e.g. {', '.join(sorted(ps3_only)[:5])})",
         len(ps3_only) >= 1),
    ]
    lines = ["# PlayStation harvest report", "", f"Generated {date.today().isoformat()} by "
             "`python -I -m playable.harvest.playstation`.", "", "## Sources",
             f"- {ps2_src}", f"- {na[0]['source'] if na else ''}", f"- {pal[0]['source'] if pal else ''}",
             f"- {psp[0]['source'] if psp else ''}",
             f"- {FEED} (pages 1-{FEED_PAGES}, full post text; launch line-up "
             "https://blog.playstation.com/2022/05/16/20220516-psplus/)", "",
             "## Must-pass checks"] + [f"- [{'x' if ok else ' '}] {t}" for t, ok in checks] + [
             "", "## Rows read", *[f"- {k}: {v}" for k, v in sorted(stats.items())],
             "", "## Rows written", *[f"- {k}: {len(v[1])}" for k, v in files.items()],
             "", "## Rows skipped / fallbacks, by reason", *[f"- {k}: {v}" for k, v in sorted(skipped.items())],
             "", "## Modelling notes",
             "- `emu:ps-store:<work>` is one emulated product per classic: sold on the PS Store and, where the source "
             "says so, in the PS Plus Premium Classics catalogue. runs_on ps4 (and ps5 where the list gives a PS5 "
             "date; PS1/PSP PS4 and PS5 versions are bundled); otherwise PS5 reaches it through the `plays` rule.",
             "- PS3 titles: `stream:psplus-premium:<work>`, runs_on mode **stream** on ps4, ps5 and pc "
             "(source: the May 16 2022 PlayStation.Blog post says PS3 games stream to PS4, PS5 and PC). "
             "`stream` is a new runs_on mode value; the builder should render it as \"streaming (PS Plus Premium)\".",
             "- PS2 dagger rows give no addition date; the date comes from a matching PlayStation.Blog Classics "
             "entry when one exists, else `from` is empty.",
             "- PS1/PSP offers: a PS4/PS5 date cell that cites a PS Plus Premium / Classics / Game Catalog source, "
             "or an exact-title match in a blog Classics section. Offer `from` is the PS4 release date or the "
             "post's stated availability date (else its publication date).",
             "- Removals from the Classics catalogue are not tracked (`until` empty). Delisted store items (red "
             "cells) get no sells row because the delisting date is unknown; their runs_on rows stay (owners can "
             "still play).",
             "- PS3-only PS2 classics (PS3 store) are out of scope and skipped.",
             f"- Linked items that are not video-game items (P31 seen: {dict(p31_other.most_common(6))}) use a "
             "local: key."]
    (SOURCES / H / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())

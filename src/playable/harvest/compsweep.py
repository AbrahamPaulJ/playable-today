"""Compilation sweep: complete the contents of every compilation sold on a current platform, as a class.

Run 4 of the evaluation found compilations whose contents were missing or partial (a game sold today only inside a
collection or one of its add-on packs showed "not playable"). This harvester:

1. Enumerates compilation units: every release of kind `compilation`, every work or release that already has
   `includes` rows, every work whose Wikidata P31 is video game compilation (Q16070115), and works whose title looks
   like a collection, keeping those with a release on a current platform. Wikidata compilations on a current
   platform that are missing from our data entirely (one SPARQL) are added as works with a release per platform.
2. Reads contents from Wikidata P527, then the English Wikipedia article (linked titles in game tables, bullet
   lists and timelines, via the compilations source's parser; then unlinked titles in game tables/lists, matched to
   our works by exact normalised title). Every Wikipedia-derived row cites the revision (oldid).
3. Steam (Wikidata P1733): a compilation with no Steam row gets its listing (sold now or not), and every add-on
   (DLC) of a compilation's Steam app becomes its own release `<QID>+<YYYY-MM-DD>+dlc<appid>`, running on PC from the
   add-on's Steam date and sold on Steam, whose `includes` are the compilation games the add-on names (a one-game
   add-on: its name; a pack: the compilation's games its store description lists).
4. A match that is not unique, or a row that may be a later addition, goes to unsure.csv and not into the graph.

Output (data/sources/compsweep/): works.csv, releases.csv, release_of.csv, runs_on.csv, sells.csv, unsure.csv,
units.csv (the compilations seen and what was added), report.md is written by hand from the run's numbers.

    python -I -m playable.harvest.compsweep [--no-steam]
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict

import requests

from . import compilations as comp
from .coverage import _IS_COMP, _LEAD_REMAKE
from .common import RAW, SOURCES, UA, write_csv
from .wikidata import (COMPILATION, claim_ids, claim_strs, entities, enwiki_title, is_compilation, is_video_game,
                       label, platform_first_dates, platform_map, platforms_of, pub_dates, qids_for_titles, sparql,
                       wikitext, year)

H = "compsweep"
CACHE = RAW / H
CURRENT = ["switch", "switch2", "ps4", "ps5", "xboxone", "xboxseries", "pc"]
TODAY = dt.date.today().isoformat()
WD = "https://www.wikidata.org/wiki/"
HEAD = {
    "works.csv": ["work", "title", "year", "orig_platforms", "mobygames_id", "source"],
    "releases.csv": ["release", "title", "kind", "year", "source"],
    "release_of.csv": ["release", "work", "via", "source"],
    "runs_on.csv": ["release", "platform", "mode", "from", "until", "source"],
    "sells.csv": ["store", "release", "from", "until", "source"],
}
COMP_TITLE = re.compile(r"\b(collection|classics|trilogy|anthology|compilation|archives|anniversary|bundle|"
                        r"double pack|\d+-in-1|origins|legacy|stadium|vintage|saga|chronicles|arcade)\b", re.I)


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = t.replace("&", " and ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def log(*a):
    print(*a, flush=True)


# --------------------------------------------------------------------------------------------- our data
def read(kind: str) -> list[dict]:
    rows = []
    for path in sorted(SOURCES.glob(f"*/{kind}.csv")):
        if path.parent.name == H:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                r["_h"] = path.parent.name
                rows.append(r)
    return rows


class Ours:
    def __init__(self):
        self.works: dict[str, dict] = {}
        for r in read("works"):
            w = self.works.setdefault(r["work"], {"title": "", "year": "", "orig": ""})
            w["title"] = w["title"] or r.get("title", "")
            w["year"] = w["year"] or r.get("year", "")
            w["orig"] = w["orig"] or r.get("orig_platforms", "")
        self.releases: dict[str, dict] = {}
        for r in read("releases"):
            x = self.releases.setdefault(r["release"], {"title": "", "kind": "", "year": ""})
            for k in ("title", "kind", "year"):
                x[k] = x[k] or r.get(k, "")
        self.direct: dict[str, set[str]] = defaultdict(set)   # release -> works
        self.of_work: dict[str, set[str]] = defaultdict(set)  # work -> releases
        self.includes: dict[str, set[str]] = defaultdict(set)  # release -> games
        for r in read("release_of"):
            if r["via"] == "includes":
                self.includes[r["release"]].add(r["work"])
            else:
                self.direct[r["release"]].add(r["work"])
                self.of_work[r["work"]].add(r["release"])
        self.runs: dict[str, set[str]] = defaultdict(set)
        for r in read("runs_on"):
            self.runs[r["release"]].add(r["platform"])
        self.sells: dict[str, set[str]] = defaultdict(set)
        for r in read("sells"):
            self.sells[r["release"]].add(r["store"])
        self.by_title: dict[str, set[str]] = defaultdict(set)
        for k, w in self.works.items():
            if w["title"]:
                self.by_title[norm(w["title"])].add(k)

    def title(self, k: str) -> str:
        return (self.works.get(k) or {}).get("title") or (self.releases.get(k) or {}).get("title") or k

    def year(self, k: str) -> int | None:
        y = (self.works.get(k) or {}).get("year") or (self.releases.get(k) or {}).get("year") or ""
        return int(y) if y.isdigit() else None


def base_of(rel: str, ours: Ours) -> str:
    """The compilation work a release belongs to: its QID key without a dated or platform suffix, else its direct
    work."""
    b = rel.split("+")[0]
    if re.fullmatch(r"Q\d+", b):
        return b
    m = re.fullmatch(r"(Q\d+)@[a-z0-9]+", rel)
    if m:
        return m.group(1)
    ws = sorted(ours.direct.get(rel, ()))
    return ws[0] if len(ws) == 1 else rel


def units(ours: Ours, stats: Counter) -> dict[str, dict]:
    """base work -> {members: releases, plats: current platforms}"""
    members: dict[str, set[str]] = defaultdict(set)
    for rel in ours.releases:
        members[base_of(rel, ours)].add(rel)
    for w, rels in ours.of_work.items():
        members[w] |= rels
    comp_bases = set()
    for rel, x in ours.releases.items():
        if x["kind"] == "compilation" or ours.includes.get(rel):
            comp_bases.add(base_of(rel, ours))
    qids = [b for b in members if re.fullmatch(r"Q\d+", b)
            and any(ours.runs.get(r, set()) & set(CURRENT) for r in members[b])]
    log(f"  QID works with a current-platform release: {len(qids)}")
    wd_comp = all_compilations()
    for q in qids:
        if q in wd_comp:
            comp_bases.add(q)
            stats["units: Wikidata P31 compilation"] += 1
    out = {}
    for b, rels in members.items():
        plats = set()
        for r in rels:
            plats |= ours.runs.get(r, set()) & set(CURRENT)
        if not plats:
            continue
        title = ours.title(b)
        if b in comp_bases:
            out[b] = {"members": rels, "plats": plats, "why": "compilation"}
        elif COMP_TITLE.search(title):
            out[b] = {"members": rels, "plats": plats, "why": "title"}
    stats["units with a current-platform release"] = len(out)
    stats["units: by title only (contents only when a source says so)"] = sum(1 for u in out.values()
                                                                               if u["why"] == "title")
    return out


def all_compilations() -> set[str]:
    """Every item whose P31 is video game compilation (one SPARQL, cached)."""
    rows = sparql(f"SELECT ?item WHERE {{ ?item wdt:P31 wd:{COMPILATION} }}")
    return {r["item"]["value"].rsplit("/", 1)[1] for r in rows}


# --------------------------------------------------------------------------------------------- Wikidata: missing
def safe_sparql(query: str) -> list[dict]:
    """WDQS through the shared cache; a truncated (timed-out) answer is dropped from the cache and counts as empty."""
    import hashlib
    from . import common
    url, params = "https://query.wikidata.org/sparql", {"query": query, "format": "json"}
    path = RAW / "http" / hashlib.sha1((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    try:
        text = common.get(url, params, min_interval=60.0, as_json=False)
        return json.loads(text, strict=False)["results"]["bindings"]
    except Exception as ex:  # noqa: BLE001 - a timeout or a bad answer: say so, go on
        log("  SPARQL failed:", str(ex)[:120])
        path.unlink(missing_ok=True)
        return []


def missing_compilations(ours: Ours, pmap: dict[str, str]) -> list[str]:
    cur = {q for q, p in pmap.items() if p in CURRENT}
    vals = " ".join(f"wd:{q}" for q in sorted(cur))
    rows = sparql(f"""SELECT DISTINCT ?item WHERE {{ ?item wdt:P31 wd:{COMPILATION} ; wdt:P400 ?p .
                      VALUES ?p {{ {vals} }} }}""")
    # video games on a current platform titled like a collection (Top Racer Collection is P31 video game)
    for q in sorted(cur):
        rows += safe_sparql(f"""SELECT DISTINCT ?item WHERE {{ ?item wdt:P400 wd:{q} ; wdt:P31 wd:Q7889 ;
                      rdfs:label ?l . FILTER(LANG(?l) = "en")
                      FILTER(REGEX(?l, "(collection|classics|anthology|trilogy|compilation|archives|bundle|double pack|[0-9]+-in-1)", "i")) }}""")
    qs = sorted({r["item"]["value"].rsplit("/", 1)[1] for r in rows}, key=lambda q: int(q[1:]))
    known = set(ours.works) | {base_of(r, ours) for r in ours.releases}
    return [q for q in qs if q not in known]


# --------------------------------------------------------------------------------------------- Wikipedia contents
_ROW_SPLIT = re.compile(r"\n\|-[^\n]*")
_TABLE = re.compile(r"\{\|.*?\n\|\}", re.S)
_LATER = re.compile(r"\b(dlc|downloadable|update|added|add-on|addon|expansion|season pass|plus|bonus|"
                    r"exclusive|pre-?order|unlock\w*)\b", re.I)


def _plain_cell(cell: str) -> str:
    cell = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", cell, flags=re.S)
    cell = re.sub(r"\{\{(?:nihongo|nihongo2|Nihongo)\|([^|}]*)[^}]*\}\}", r"\1", cell)
    cell = re.sub(r"\{\{[^{}]*\}\}", "", cell)
    cell = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", cell)
    cell = re.sub(r"<[^>]+>|'''?|\[\d+\]", "", cell)
    if "|" in cell:  # attribute | content
        cell = cell.rsplit("|", 1)[1]
    return html.unescape(cell).strip(" *#:\n\t")


def unlinked_rows(text: str) -> list[tuple[str, str]]:
    """(title text, the row's raw text) for game-table rows and list bullets whose title has no link."""
    out = []
    for head, raw in comp._sections(text):
        if comp._SKIP_SECTION.search(head):
            continue
        for table in _TABLE.findall(raw):
            headers = re.findall(r"^!(.*)$", table, flags=re.M)
            hdr = " ".join(headers)
            if not re.search(r"\b(title|game|name)s?\b", hdr, re.I):
                continue
            for row in _ROW_SPLIT.split(table)[1:]:
                row = row.strip()
                if not row or row.startswith("|}"):
                    continue
                # first cell: a header cell ("! scope=row | Title") or the first data cell
                first = re.split(r"\n[|!]|\|\||!!", "\n" + row.lstrip("|!"), maxsplit=2)
                cells = [c for c in re.split(r"\n[|!]|\|\||!!", "\n" + row) if c.strip()]
                if not cells:
                    continue
                c0 = cells[0]
                if "[[" in c0:
                    continue  # linked: the compilations parser reads it
                t = _plain_cell(c0)
                if t and not re.fullmatch(r"[\d\s\-–/,.]+|(?:yes|no|n/?a|tba|\?)|(?:original )?(?:titles?|games?|"
                                          r"names?|years?|platforms?|release|developer|publisher|notes?)", t, re.I):
                    out.append((t, row))
        if re.search(r"game|title|content|includ|list|overview|feature|lineup|collection", head, re.I):
            body = _TABLE.sub("", raw)
            for line in body.split("\n"):
                if line.startswith("*") and "[[" not in line.split("(")[0].split(" – ")[0]:
                    t = _plain_cell(re.split(r"\s+[(–—-]\s*|\s*\(|:\s", line.lstrip("*# "), maxsplit=1)[0])
                    if 2 <= len(t) <= 80:
                        out.append((t, line))
    return out


def drop_sibling_sections(text: str, own: str, comp_labels: set[str]) -> tuple[str, int]:
    """Cut subsections (level 3+) headed by another compilation's title (Capcom Arcade 2nd Stadium inside the
    Capcom Arcade Stadium article)."""
    own_n = norm(own)
    out, skip_level, cut = [], 0, 0
    for line in text.split("\n"):
        m = re.match(r"^(={2,6})\s*(.*?)\s*\1\s*$", line)
        if m:
            level = len(m.group(1))
            if skip_level and level > skip_level:
                continue
            skip_level = 0
            h = norm(_plain_cell(m.group(2)))
            if level >= 3 and h != own_n and h in comp_labels:
                skip_level, cut = level, cut + 1
                continue
        elif skip_level:
            continue
        out.append(line)
    return "\n".join(out), cut


def page(title: str) -> tuple[str, int, str] | None:
    """(wikitext, revision id, the title after redirects): the same request as common.wikitext, so cached."""
    from . import common
    from .wikidata import patient
    try:
        d = patient(common.get, "https://en.wikipedia.org/w/api.php", {
            "action": "query", "prop": "revisions", "rvprop": "content|ids", "rvslots": "main",
            "titles": title, "format": "json", "formatversion": "2", "redirects": "1"})
        pg = d["query"]["pages"][0]
        rev = pg["revisions"][0]
        return rev["slots"]["main"]["content"], rev["revid"], pg["title"]
    except (KeyError, IndexError):
        return None


def same_name(page: str, lab: str) -> bool:
    a, b = norm(re.sub(r"\s*\([^)]*\)$", "", page)), norm(lab)
    return bool(a and b) and (a == b or a.startswith(b + " ") or b.startswith(a + " "))


_CONTENT_HEAD = re.compile(r"game|title|content|includ|line-?up|overview|feature|collection|compilation|list|"
                           r"release|version|volume|vol\b|pack|bundle|summary|synopsis|edition", re.I)
_NOT_CONTENT_HEAD = re.compile(r"recept|critic|sales|legacy|develop|history|background|marketing|controvers|"
                               r"sequel|successor|related|series|other|see also|reference|note|external|award|"
                               r"accolade|soundtrack|music|cancel", re.I)


def content_only(text: str) -> str:
    """The lead and the level-2 sections whose heading says they list the contents (Games, Included games,
    Overview, Contents, Game list ...)."""
    parts = re.split(r"\n(==[^=\n].*?==)[ \t]*\n", "\n" + text)
    keep = [parts[0]]
    for i in range(1, len(parts) - 1, 2):
        h = parts[i].strip("= ").strip()
        if _CONTENT_HEAD.search(h) and not _NOT_CONTENT_HEAD.search(h):
            keep += [parts[i], parts[i + 1]]
    return "\n".join(keep)


def drop_series_timelines(text: str, own: str) -> str:
    """A {{Timeline of release years}} in a compilation article is usually the whole series' timeline; keep one only
    when its title names this compilation or says it lists what is included."""
    import mwparserfromhell
    code = mwparserfromhell.parse(text)
    for tpl in code.filter_templates(recursive=False):
        name = str(tpl.name).strip().lower()
        if name.startswith(("timeline of release years", "video game timeline")):
            title = norm(_plain_cell(str(tpl.get("title").value))) if tpl.has("title") else ""
            if not title or not (norm(own) in title or re.search(r"includ|contain|featured|in the collection",
                                                                    title)):
                try:
                    code.remove(tpl)
                except ValueError:
                    pass
    return str(code)


_NUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
_COUNT = re.compile(r"\b(\d{1,3}|" + "|".join(_NUM) + r")\s+(?:[\w'’-]+\s+){0,4}?(?:games|titles)\b", re.I)


def lead_count(text: str) -> int | None:
    """The number of games the lead says the compilation holds ("It contains eight different Castlevania games")."""
    lead = re.split(r"\n==", text, maxsplit=1)[0]
    lead = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|\{\{[^{}]*\}\}", "", lead, flags=re.S)
    for m in _COUNT.finditer(lead):
        n = m.group(1).lower()
        v = int(n) if n.isdigit() else _NUM[n]
        if 2 <= v <= 300:
            return v
    return None


_REV_VERB = re.compile(r"\b(includ\w*|compil\w*|collect\w*|bundl\w*|as part of|packag\w*|alongside|together with|"
                       r"along with|contain\w*|re-?releas\w*|ported|remaster\w*|featur\w*|available (?:in|on|as))\b",
                       re.I)
_REV_NEG = re.compile(r"\b(not|n't|never|omit\w*|exclud\w*|without|except|absent|missing|lack\w*|cancel\w*|"
                      r"sequel|prequel|predecessor|successor|follow-?up|spin-?off|remake|reboot|inspired|"
                      r"unlike|other games|will|planned|upcoming|scheduled|video showing|trailer|demo|footage|"
                      r"soundtrack|originat\w*|prototype|pitch\w*|began as|started as|based on)\b", re.I)


def mention_sentences(lab: str, own: str, ours: "Ours") -> list[tuple[str, str, str, str]]:
    """(page title, page QID, sentence, oldid URL) for game articles with a sentence naming the compilation."""
    from .wikidata import wp
    d = wp({"action": "query", "list": "search", "srsearch": f'"{lab}"', "srlimit": 12, "srnamespace": 0,
            "srprop": ""})
    titles = [x["title"] for x in d.get("query", {}).get("search", [])]
    if not titles:
        return []
    tq = qids_for_titles(titles)
    out = []
    want = norm(lab)
    for t in titles:
        gq = tq.get(t)
        if not gq or gq == own or gq not in ours.works:
            continue
        r = page(t)
        if not r:
            continue
        text = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", r[0], flags=re.S)
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
        own_t = norm(re.sub(r"\s*\([^)]*\)$", "", t))
        for para in text.split("\n"):
            if para.startswith(("|", "!", "{", "[[Category", "[[File")):
                continue
            plain = _plain_cell(para)
            for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", plain):
                ns = norm(sent)
                if f" {want} " not in f" {ns} " or not re.search(re.escape(lab.lower()) + r"(?![\w+]|\s*(?:vol\b|volume\b|\d))", sent.lower()):
                    continue  # the exact name ("Pac-Man Museum+" is not "Pac-Man Museum")
                if not _REV_VERB.search(sent) or _REV_NEG.search(sent):
                    continue
                subj = ns.replace(want, " ")
                if own_t and (f" {own_t} " in f" {subj} " or re.search(r"\b(it|its|the game|both games|this game|"
                                                                        r"the original|this version|the title)\b",
                                                                        ns)):
                    out.append((t, gq, sent.strip(), comp.oldid_url(r[2], r[1])))
                    # other games the same sentence links ("alongside remasters of Etrian Odyssey II and III")
                    raw = next((x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z'\[])", para)
                                if norm(_plain_cell(x)).find(want) >= 0), "")
                    links = [x for x in re.findall(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]", raw)]
                    if links:
                        lq = qids_for_titles(links)
                        for x in links:
                            oq = lq.get(x)
                            same = norm(re.sub(r"\s*\([^)]*\)$", "", x)) == norm(ours.title(oq) if oq else "")
                            if oq and oq != gq and oq != own and oq in ours.works and same:  # not via a redirect
                                out.append((x, oq, sent.strip(), comp.oldid_url(r[2], r[1])))
                    break
            else:
                continue
            break
    return out


def year_ok_q(gq: str, ge: dict, u: dict, ce: dict, ours: "Ours") -> bool:
    py = year(ge) or str(ours.year(gq) or "")
    cy = u.get("year") or year(ce) or ""
    return not (str(py).isdigit() and str(cy).isdigit() and int(py) > int(cy))


def unwrap_lists(text: str) -> str:
    """Game lists kept inside list templates ({{columns-list}}, {{col-list}}, {{flatlist}}, {{plainlist}}, {{ubl}})
    become plain lines, so the list parsers see them (the compilations parser drops every template)."""
    import mwparserfromhell
    code = mwparserfromhell.parse(text)
    for tpl in code.filter_templates(recursive=False):
        name = str(tpl.name).strip().lower()
        if name in ("columns-list", "col-list", "flatlist", "plainlist", "ubl", "unbulleted list", "div col",
                    "multicol", "bulleted list", "hlist"):
            body = "\n".join(str(p.value).strip() for p in tpl.params if not p.showkey or str(p.name).strip() == "1")
            if name in ("ubl", "unbulleted list", "bulleted list", "hlist"):
                body = "\n".join("* " + x.strip() for x in body.split("\n") if x.strip())
            try:
                code.replace(tpl, "\n" + body + "\n")
            except ValueError:
                pass
    return str(code)


def game_item(q: str, e: dict, ours: "Ours") -> bool:
    """A full game: in our works, or a Wikidata instance of video game (Q7889) itself (class labels alone let in
    "video game mechanic"); never a compilation."""
    if is_compilation(e):
        return False
    from .wikidata import class_labels
    if any(re.search(r"mechanic|feature|gameplay|element|concept|technique|genre|perspective|term",
                     lab) for lab in class_labels(claim_ids(e, "P31")).values()):
        return False
    return "Q7889" in claim_ids(e, "P31") or (q in ours.works and is_video_game(e))


PLAT_WORDS = {  # Wikidata platform label (normalised) -> words a contents row uses for it
    "nintendo entertainment system": ["nes", "famicom", "nintendo entertainment system"],
    "family computer": ["nes", "famicom"],
    "super nintendo entertainment system": ["snes", "super nes", "super famicom", "super nintendo"],
    "super famicom": ["snes", "super nes", "super famicom", "super nintendo"],
    "sega genesis": ["genesis", "mega drive", "megadrive"], "mega drive": ["genesis", "mega drive"],
    "game boy": ["game boy", "gb"], "game boy color": ["game boy color", "gbc"],
    "game boy advance": ["game boy advance", "gba"], "nintendo 64": ["nintendo 64", "n64"],
    "playstation": ["playstation", "ps1", "psx"], "playstation 2": ["playstation 2", "ps2"],
    "atari 2600": ["atari 2600", "2600", "vcs"], "atari 7800": ["7800"], "atari 5200": ["5200"],
    "atari lynx": ["lynx"], "atari jaguar": ["jaguar"], "atari 8 bit computers": ["atari 8 bit", "400 800"],
    "commodore 64": ["commodore 64", "c64"], "zx spectrum": ["spectrum"], "amiga": ["amiga"],
    "intellivision": ["intellivision"], "turbografx 16": ["turbografx", "pc engine"],
    "pc engine": ["turbografx", "pc engine"], "neo geo": ["neo geo", "neogeo", "mvs", "aes"],
    "sega master system": ["master system"], "game gear": ["game gear"], "sega saturn": ["saturn"],
    "dreamcast": ["dreamcast"], "msx": ["msx"], "ms dos": ["dos", "ms dos", "pc"],
    "microsoft windows": ["windows", "pc"], "arcade video game machine": ["arcade"], "arcade game": ["arcade"],
    "arcade system board": ["arcade"], "nintendo ds": ["nintendo ds", "ds"], "game com": ["game com"],
}
OUR_PLAT_WORDS = {"nes": "nintendo entertainment system", "snes": "super nintendo entertainment system",
                  "genesis": "sega genesis", "gb": "game boy", "gbc": "game boy color", "gba": "game boy advance",
                  "n64": "nintendo 64", "ps1": "playstation", "ps2": "playstation 2", "c64": "commodore 64",
                  "arcade": "arcade game", "mastersystem": "sega master system", "gamegear": "game gear",
                  "saturn": "sega saturn", "dreamcast": "dreamcast", "dos": "ms dos", "pc": "microsoft windows",
                  "ds": "nintendo ds"}


def row_evidence(cand: str, row: str, ours: "Ours") -> tuple[bool, str]:
    """An unlinked title is the candidate game only when the row names one of the game's original platforms and,
    if the row gives a year, the game's year."""
    from .wikidata import class_labels
    text = " " + norm(_plain_cell(row) + " " + re.sub(r"\[\[|\]\]|\|", " ", row)) + " "
    plats = set()
    if re.fullmatch(r"Q\d+", cand):
        e = entities([cand]).get(cand)
        if e:
            plats |= {norm(x) for x in class_labels(claim_ids(e, "P400")).values() if x}
    for p in (ours.works.get(cand) or {}).get("orig", "").split(";"):
        if p in OUR_PLAT_WORDS:
            plats.add(OUR_PLAT_WORDS[p])
    words = {w for p in plats for w in PLAT_WORDS.get(p, [p])}
    hit = sorted(w for w in words if w and f" {w} " in text)
    if not hit:
        return False, "the row names none of its platforms"
    years = set(re.findall(r"\b(19[5-9]\d|20[0-3]\d)\b", row))
    y = ours.year(cand)
    if years and y and str(y) not in years:
        return False, f"the row's year {'/'.join(sorted(years))} is not its year {y}"
    return True, f"= {cand} by title, platform '{hit[0]}'" + (f", year {y}" if years and y else "")


def linked_rows(text: str) -> list[tuple[list[str], str]]:
    structured, prose = comp.parse_article(text)
    return [(g, "structured") for g in structured] + [(g, "prose") for g in prose]


# --------------------------------------------------------------------------------------------- Steam
_s = requests.Session()
_s.headers["User-Agent"] = UA
_last = [0.0]


def _steam_get(appid: str) -> dict:
    wait = 1.6 - (time.monotonic() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for attempt in range(6):
        r = _s.get("https://store.steampowered.com/api/appdetails",
                   params={"appids": appid, "filters": "basic,price_overview,packages,release_date", "cc": "us",
                           "l": "en"}, timeout=60)
        _last[0] = time.monotonic()
        if r.status_code in (429, 502, 503, 403):
            time.sleep(min(180, 15 * 2 ** attempt))
            continue
        r.raise_for_status()
        return r.json() or {}
    return {}


def _iso(text: str) -> str:
    for fmt in ("%d %b, %Y", "%b %d, %Y", "%d %B, %Y", "%B %d, %Y"):
        try:
            return dt.datetime.strptime((text or "").strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def steam(appids: list[str], cache: dict, cap: int, stats: Counter) -> None:
    calls = 0
    for a in appids:
        if a in cache:
            continue
        if calls >= cap:
            stats["steam: not checked (call cap)"] += 1
            continue
        d = _steam_get(a)
        calls += 1
        x = (d or {}).get(a) or {}
        data = x.get("data") if isinstance(x.get("data"), dict) else {}
        rd = data.get("release_date") or {}
        desc = re.sub(r"<[^>]+>", "\n", data.get("detailed_description") or "")
        cache[a] = {"success": bool(x.get("success")), "type": data.get("type", ""), "name": data.get("name", ""),
                    "is_free": bool(data.get("is_free")), "has_price": "price_overview" in data,
                    "packages": len(data.get("packages") or []), "coming_soon": bool(rd.get("coming_soon")),
                    "release_date": rd.get("date", ""), "dlc": [str(i) for i in data.get("dlc") or []],
                    "fullgame": str((data.get("fullgame") or {}).get("appid") or ""),
                    "desc": html.unescape(desc)[:6000], "checked": TODAY}
        if calls % 25 == 0:
            _save("steam.json", cache)
            log(f"  steam {calls} calls")
    _save("steam.json", cache)
    stats["steam appdetails calls this run"] += calls


def sold(i: dict) -> str:
    if not i.get("success"):
        return "delisted"
    if i.get("coming_soon"):
        return "coming soon"
    return "sold" if (i.get("is_free") or i.get("has_price") or i.get("packages")) else "delisted"


def _load(name: str):
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _save(name: str, data) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / name).write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf-8")


# --------------------------------------------------------------------------------------------- matching
_NOT_GAME_DLC = re.compile(r"\b(soundtrack|ost|music|album|track|artbook|art book|wallpaper|frame|bezel|costume|skin|"
                           r"theme|avatar|invincib\w*|support|booster|coin|token|cheat|upgrade|mode|feature|"
                           r"filter|digital|manual|guide|sticker|emote|outfit|voice)\b", re.I)
_PACK = re.compile(r"\b(pack|vol\.?|volume|collection|bundle|set|expansion|wider world|edition|selection|"
                   r"series|games|chronicles|anthology|timeline|\d+\s*-?\s*in\s*-?\s*1)\b", re.I)


def strip_base(name: str, base_names: list[str]) -> str:
    n = norm(name)
    for b in sorted({norm(x) for x in base_names if x}, key=len, reverse=True):
        if b and n.startswith(b + " "):
            return n[len(b) + 1:]
    return n


_PACK_NOTE = re.compile(r"(?:included|added|available)\s+(?:in|with|as part of|via)\s+(?:the\s+)?[\"“]([^\"”]{3,80})[\"”]",
                        re.I)


def pack_rows(text: str) -> dict[str, list[str]]:
    """Game-table rows whose notes say 'Included in "<pack>" DLC' (Atari 50): normalised pack name -> the row's
    first linked title."""
    out: dict[str, list[str]] = defaultdict(list)
    for table in _TABLE.findall(text):
        for row in _ROW_SPLIT.split(table)[1:]:
            m = _PACK_NOTE.search(row)
            if not m:
                continue
            links = re.findall(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]", row)
            t = comp._target(links[0]) if links else None
            if t:
                out[re.sub(r"^the ", "", norm(m.group(1)))].append(t)
                out[norm(m.group(1))].append(t)
    return out


def single_title(name: str, r: str, ours: "Ours", profile: set[str], base_e: dict | None,
                 stats: Counter) -> tuple[str | None, str]:
    """A one-game add-on's game: our work with the add-on's title (also without a trailing subtitle, and a Wikidata
    label/alias search for regional names), released no later than the compilation; among several, the one whose
    original platform matches the compilation's other games (arcade for an arcade collection). Returns (QID, why) or
    (None, 'reason: candidates')."""
    by = year(base_e) if base_e else ""
    variants = [r, re.sub(r"^(?:the |a k a )", "", r)]
    raw = strip_base(name, [])
    head = re.split(r"\s+-\s+|:\s+", re.sub(r"^[^:：]*[:：]\s*", "", unicodedata.normalize("NFKC", name)), maxsplit=1)[0]
    variants.append(norm(head))
    cands: list[str] = []
    how = "exact title"
    for k, v in enumerate(variants):
        cands = [w for w in ours.by_title.get(v, ()) if re.fullmatch(r"Q\d+", w)]
        if cands:
            if k == 2 and v not in variants[:2]:
                how = "exact title without its subtitle"
            break
    if not cands:
        from .wikidata import wd
        d = wd({"action": "wbsearchentities", "search": unicodedata.normalize("NFKC", re.sub(r"^[^:：]*[:：]\s*", "",
                                                                                          name)).strip(),
                "language": "en", "limit": 7, "type": "item"})
        cands = [x["id"] for x in d.get("search", []) if x["id"] in ours.works
                 and norm(x.get("match", {}).get("text", "")) in variants]
        how = "Wikidata label/alias search"
        if cands:
            stats["one-game add-ons matched through a Wikidata alias"] += 1
    if by.isdigit():
        cands = [c for c in cands if not ((ours.year(c) or 0) > int(by))]
    if len(cands) > 1 and profile:
        pc = [c for c in cands if set((ours.works.get(c) or {}).get("orig", "").split(";")) & profile]
        if len(pc) == 1:
            return pc[0], f"{how} '{ours.title(pc[0])}', the one on the collection's platform ({'/'.join(sorted(profile))[:40]})"
        cands = pc or cands
    if len(cands) == 1:
        return cands[0], f"{how} '{ours.title(cands[0])}'"
    if cands:
        return None, "several works with this title:" + ";".join(sorted(cands))
    return None, ""



def desc_titles(desc: str, known: dict[str, str]) -> set[str]:
    """Known contents whose title is a line (or a line's head) of a store description."""
    found = set()
    lines = [norm(x) for x in re.split(r"\n|•|·|\u30fb|, (?=[A-Z])", desc) if x.strip()]
    for ln in lines:
        for t, q in known.items():
            if not t:
                continue
            if ln == t or re.match(re.escape(t) + r"( \d{4}| [a-z]+ ?(version|ver)| arcade| nes| snes)?$", ln) \
                    or (len(t) >= 6 and re.match(re.escape(t) + r" (19|20)\d\d\b", ln)):
                found.add(q)
    return found


# --------------------------------------------------------------------------------------------- harvest
def harvest(do_steam: bool = True, steam_cap: int = 2500) -> dict:
    stats: Counter = Counter()
    ours = Ours()
    pmap = platform_map()
    U = units(ours, stats)
    wd_comp = all_compilations()
    out = {k: [] for k in HEAD}
    unsure: list[dict] = []
    added: dict[str, dict] = {}

    # 1. Wikidata compilations on a current platform missing from our data
    miss = missing_compilations(ours, pmap)
    stats["Wikidata compilations on a current platform not in our data"] = len(miss)
    ments = entities(miss)
    new_units = {}
    for q in miss:
        e = ments.get(q)
        if not e or not label(e):
            continue
        plats = [p for p in platforms_of(e, pmap) if p in CURRENT]
        if plats:
            new_units[q] = {"members": {q}, "plats": set(plats), "why": "new (Wikidata)", "title": label(e),
                            "year": year(e), "dates": platform_first_dates(e, pmap)}
            ours.releases[q] = {"title": label(e), "kind": "compilation", "year": year(e)}
    U.update(new_units)

    # 2. contents: Wikidata P527 and the enwiki article
    bases = sorted(U)
    qbases = [b for b in bases if re.fullmatch(r"Q\d+", b) and U[b]["why"] != "title"]
    ents = entities(qbases)
    # local (non-QID) units: resolve their title to an enwiki page / QID that is a compilation
    loc = [b for b in bases if not re.fullmatch(r"Q\d+", b) and U[b]["why"] != "title"
           or (not re.fullmatch(r"Q\d+", b) and COMP_TITLE.search(ours.title(b)))]
    ltitles = sorted({re.sub(r"\s*\((?:PS4|PS5|Xbox One|Switch|PC)\)$", "", ours.title(b)) for b in loc})
    lq = qids_for_titles(ltitles) if ltitles else {}
    lents = entities(sorted(set(lq.values())))
    alias = {}
    for b in loc:
        t = re.sub(r"\s*\((?:PS4|PS5|Xbox One|Switch|PC)\)$", "", ours.title(b))
        q = lq.get(t)
        if q and q in lents and is_compilation(lents[q]) and re.sub(r"^the ", "", norm(label(lents[q]))) == re.sub(r"^the ", "", norm(t)):
            alias[b] = q
    stats["local units resolved to a Wikidata compilation by title"] = len(alias)
    ents.update(lents)
    pages = {}
    for b in bases:
        q = alias.get(b, b)
        e = ents.get(q)
        if not e:
            continue
        if U[b]["why"] == "title" and b not in alias and not is_compilation(e):
            continue
        U[b]["qid"] = q
        t = enwiki_title(e)
        # only an article about this compilation itself: a sitelink to a series or list article ("Star Wars: The
        # Best of PC" -> a list of Star Wars games) would read the whole series as its contents
        if t and same_name(t, label(e)):
            pages[b] = t
        elif t:
            stats["article skipped: its title is not the compilation's name"] += 1
    log(f"  units with a Wikidata item: {sum(1 for b in bases if U[b].get('qid'))}, with an article: {len(pages)}")

    texts = {}
    for b, t in pages.items():
        r = page(t)
        if not r:
            continue
        short = norm(re.sub(r"\s*\([^)]*\)$", "", r[2]))
        lab = norm(label(ents[U[b]["qid"]]))
        lead = re.split(r"\n==", r[0], maxsplit=1)[0]
        bold = {norm(_plain_cell(x)) for x in re.findall(r"'{3,}(.+?)'{3,}", lead)}
        if short != lab and lab.startswith(short + " ") and not any(x == lab or x.startswith(lab) for x in bold):
            stats["article skipped: about a shorter name, does not name the compilation in bold"] += 1
            log("  skipped article", r[2], "for", label(ents[U[b]["qid"]]))
            continue
        if not same_name(r[2], label(ents[U[b]["qid"]])) or (  # the sitelink redirects to a series or list article
                short != norm(label(ents[U[b]["qid"]])) and any(w not in U for w in ours.by_title.get(short, ()))):
            # ... or to the article of one game it shares a name with ("The Sims 2: Ultimate Collection")
            stats["article skipped: redirects to another subject"] += 1
            log("  skipped article", r[2], "for", label(ents[U[b]["qid"]]))
            continue
        texts[b] = (r[2], r[0], r[1])
    texts_full = {b: x[1] for b, x in texts.items()}
    # every linked target in one batch
    groups = {}
    allt = set()
    comp_labels = {norm(label(ents[U[x]["qid"]])) for x in bases if U[x].get("qid") in ents}
    comp_labels |= {norm(ours.title(x)) for x in bases if U[x]["why"] != "title"}
    for b in list(texts):
        t, text, rev = texts[b]
        text, cut = drop_sibling_sections(text, label(ents[U[b]["qid"]]), comp_labels)
        stats["sibling subsections skipped"] += cut
        text = unwrap_lists(drop_series_timelines(content_only(text), label(ents[U[b]["qid"]])))
        texts[b] = (t, text, rev)
    for b, (t, text, rev) in texts.items():
        vol = comp.volume_of(label(ents[U[b]["qid"]]))
        try:
            structured, prose = comp.parse_article(text, vol)
        except Exception as ex:  # a malformed page: skip it, say so
            stats["article parse error"] += 1
            log("  parse error", t, ex)
            continue
        groups[b] = (structured, prose, vol)
        for g in structured + prose:
            allt.update(g)
    packs_raw = {b: pack_rows(texts_full[b]) for b in texts}
    for v in packs_raw.values():
        for names in v.values():
            allt.update(names)
    tq = qids_for_titles(sorted(allt)) if allt else {}
    p527 = {b: claim_ids(ents[U[b]["qid"]], "P527") for b in bases if U[b].get("qid")}
    gents = entities(sorted(set(tq.values()) | {q for v in p527.values() for q in v}))

    def year_ok(part: str, b: str) -> bool:
        py = year(gents[part]) if part in gents else (ours.year(part) or "")
        cy = U[b].get("year") or (year(ents[U[b]["qid"]]) if U[b].get("qid") in ents else "") or ours.year(b) or ""
        return not (str(py).isdigit() and str(cy).isdigit() and int(py) > int(cy))

    parts: dict[str, dict[str, str]] = defaultdict(dict)  # base -> {game: source}
    for b in bases:
        q = U[b].get("qid")
        if not q:
            continue
        comp_title = label(ents[q])
        if U[b]["why"] == "new (Wikidata)" and q not in wd_comp and len(p527.get(b, [])) < 2 and not (
                b in texts and _IS_COMP.search(texts[b][1][:6000])):
            stats["new title-like items skipped: not shown to be a compilation"] += 1
            continue
        for g in p527.get(b, []):
            e = gents.get(g)
            if e and game_item(g, e, ours) and g != q:
                if year_ok(g, b):
                    parts[b].setdefault(g, WD + q)
                else:
                    unsure.append({"compilation": b, "title": label(e), "candidate": g,
                                   "why": "P527 part released after the compilation", "source": WD + q})
        if b not in texts:
            continue
        t, text, rev = texts[b]
        src = comp.oldid_url(t, rev)
        structured, prose, vol = groups.get(b, ([], [], None))
        for g in structured:
            for x in g:
                gq = tq.get(x)
                if not gq or gq == q:
                    continue
                e = gents.get(gq)
                if e and game_item(gq, e, ours):
                    if year_ok(gq, b):
                        parts[b].setdefault(gq, src)
                    else:
                        unsure.append({"compilation": b, "title": x, "candidate": gq,
                                       "why": "linked game released after the compilation (a later addition?)",
                                       "source": src})
                    break
        for title, row in ([] if vol else unlinked_rows(text)):
            cy = U[b].get("year") or year(ents[q]) or ""
            n = norm(title)
            if not n or n == norm(comp_title):
                continue
            cy = str(cy)
            cands = [w for w in ours.by_title.get(n, ()) if w != b and not (w in U and U[w]["why"] != "title")
                     and not (cy.isdigit() and (ours.year(w) or 0) > int(cy))]
            qc = [w for w in cands if re.fullmatch(r"Q\d+", w)]
            cands = qc or cands
            if _LATER.search(_plain_cell(row)):
                unsure.append({"compilation": b, "title": title, "candidate": ";".join(cands),
                               "why": "row mentions DLC / an update (maybe a later addition)", "source": src})
            elif len(cands) == 1:
                ok, why = row_evidence(cands[0], row, ours)
                if ok:
                    parts[b].setdefault(cands[0], f"{src} (unlinked title '{title}' {why}; compsweep match)")
                else:
                    unsure.append({"compilation": b, "title": title, "candidate": cands[0],
                                   "why": f"one work has this title but {why}", "source": src})
            elif cands:
                unsure.append({"compilation": b, "title": title, "candidate": ";".join(sorted(cands)),
                               "why": "several works with this title", "source": src})
            else:
                stats["unlinked rows with no work of that title"] += 1

        # the lead's own count of games ("It contains eight different Castlevania games"): when the contents we
        # already had (or Wikidata's) reach it, the article's other links are something else (a sibling volume, a
        # series list); when the new rows would exceed it, they go to unsure.csv for a person to read
        if _LEAD_REMAKE.search(re.split(r"\n==", text, maxsplit=1)[0]):
            wp_new = [g for g, s0 in parts[b].items() if s0 != WD + q]
            for g in wp_new:
                unsure.append({"compilation": b, "title": ours.title(g), "candidate": g,
                               "why": "the article's lead calls it a remake / remakes", "source": src})
                del parts[b][g]
            continue
        n = lead_count(texts_full[b])
        had = set()
        for r in U[b]["members"]:
            had |= ours.includes.get(r, set())
        trusted = had | {g for g, s0 in parts[b].items() if s0 == WD + q}
        wp_new = [g for g, s0 in parts[b].items() if s0 != WD + q and g not in had]
        if n and wp_new and (len(trusted) >= n or len(trusted) + len(wp_new) > n):
            why = (f"the article says {n} games and {len(trusted)} were already linked" if len(trusted) >= n else
                   f"the article says {n} games but this would make {len(trusted) + len(wp_new)}")
            for g in wp_new:
                unsure.append({"compilation": b, "title": ours.title(g) if g in ours.works else label(gents.get(g, {})),
                               "candidate": g, "why": why, "source": src})
                del parts[b][g]
            stats["units whose article rows went to unsure (lead count)"] += 1


    # 2b. compilations with no contents yet: the articles of the games inside often say so ("Both games were
    # re-released in Star Wars: Battlefront Classic Collection"). Search enwiki for the compilation's exact name; a page
    # that is one of our games and has a sentence naming the compilation with an "included / re-released in / as part
    # of" verb (and no negation) counts that game as inside.
    for b in bases:
        q = U[b].get("qid")
        if not q or q not in ents or parts[b]:
            continue
        if U[b]["why"] == "new (Wikidata)" and q not in wd_comp:
            continue
        had = set()
        for r in U[b]["members"]:
            had |= ours.includes.get(r, set())
        if had:
            continue
        lab = label(ents[q])
        if len(norm(lab)) < 8:
            continue
        for title, gq, sent, src in mention_sentences(lab, q, ours):
            if gq in had or gq == q or gq in U:
                continue
            ge = entities([gq]).get(gq)
            if not ge or not game_item(gq, ge, ours) or not year_ok_q(gq, ge, U[b], ents[q], ours):
                continue
            parts[b].setdefault(gq, f"{src} (its own article: \"{sent[:320]}\")")
            stats["parts from the games' own articles (name search)"] += 1

    # 2a. hand rows (contents.csv): contents read from a game's own article where the compilation has no list of its
    # own; each row quotes the sentence
    cpath = SOURCES / H / "contents.csv"
    if cpath.exists():
        with cpath.open(encoding="utf-8", newline="") as f:
            for m in csv.DictReader(f):
                if m["compilation"] in U:
                    parts[m["compilation"]].setdefault(m["game"], m["source"])
                    stats["hand contents rows (contents.csv)"] += 1
                else:
                    stats["hand contents rows whose compilation is not a unit"] += 1

    # hand-checked rows found wrong in review (exclude.csv): never written
    excluded = set()
    epath = SOURCES / H / "exclude.csv"
    if epath.exists():
        with epath.open(encoding="utf-8", newline="") as f:
            excluded = {(m["compilation"], m["game"]) for m in csv.DictReader(f)}
    for b in bases:
        for g in [g for g in parts[b] if (b, g) in excluded or (U[b].get("qid"), g) in excluded]:
            del parts[b][g]
            stats["rows excluded by hand (exclude.csv)"] += 1

    # 3. Steam: compilation listings and add-ons
    steam_cache = _load("steam.json")
    sids = {b: claim_strs(ents[U[b]["qid"]], "P1733") for b in bases if U[b].get("qid") in ents}
    if do_steam:
        steam([a for v in sids.values() for a in v if a.isdigit()], steam_cache, steam_cap, stats)
        dl = []
        for b, v in sids.items():
            for a in v:
                i = steam_cache.get(a) or {}
                if sold(i) == "sold" and i.get("type") == "game" and 0 < len(i.get("dlc", [])) <= 150:
                    dl += i["dlc"]
        log(f"  add-ons to check: {len(dl)}")
        steam(dl, steam_cache, steam_cap, stats)

    def existing(b):
        s = set()
        for r in U[b]["members"]:
            s |= ours.includes.get(r, set())
        return s

    def contents_titles(b):
        known = {}
        for g in existing(b) | set(parts[b]):
            for t in (ours.title(g), label(gents[g]) if g in gents else ""):
                if t and t != g:
                    known.setdefault(norm(t), g)
        return known

    # rows
    def add_release(key, title, kind, yr, src):
        out["releases.csv"].append({"release": key, "title": title, "kind": kind, "year": yr, "source": src})

    for b in bases:
        u = U[b]
        q = u.get("qid") or b
        cur = existing(b)
        new = {g: s for g, s in parts[b].items() if g not in cur and g != b}
        members = sorted(r for r in u["members"] if "+" not in r)
        info = {"base": b, "title": ours.title(b) if b in ours.works or b in ours.releases else u.get("title", ""),
                "why": u["why"], "plats": ";".join(sorted(u["plats"])), "had": len(cur), "added": 0,
                "steam_added": "", "addons": 0, "addon_includes": 0}
        if u["why"] == "new (Wikidata)":
            if not new:
                stats["new Wikidata compilations skipped: no contents found"] += 1
                continue
            out["works.csv"].append({"work": b, "title": u["title"], "year": u["year"],
                                     "orig_platforms": ";".join(sorted(u["plats"])), "mobygames_id": "",
                                     "source": WD + b})
            add_release(b, u["title"], "compilation", u["year"], WD + b)
            for p in sorted(u["plats"]):
                out["runs_on.csv"].append({"release": b, "platform": p, "mode": "native",
                                           "from": u["dates"].get(p, ""), "until": "", "source": WD + b})
            members = [b]
            stats["new compilations added (Wikidata)"] += 1
        for g, s in new.items():
            for r in members:
                out["release_of.csv"].append({"release": r, "work": g, "via": "includes", "source": s})
        info["added"] = len(new)
        all_contents = cur | set(new)

        # Steam listing of the compilation itself. Several game apps on one item are volumes (Battle Network Legacy
        # Collection Vol. 1 / Vol. 2), each with part of the contents: no whole-compilation row (hand rows instead)
        apps = [a for a in sids.get(b, []) if (steam_cache.get(a) or {}).get("type") == "game"]
        if len(apps) > 1 and not any("steam" in ours.sells.get(r, set()) for r in u["members"]):
            unsure.append({"compilation": b, "title": info["title"], "candidate": ";".join(apps),
                           "why": "several Steam apps (volumes?): which games each sells is not known",
                           "source": f"https://store.steampowered.com/app/{apps[0]}/"})
            stats["compilations with several Steam apps (left to hand rows)"] += 1
        for a in (sids.get(b, []) if len(apps) <= 1 else []):
            i = steam_cache.get(a)
            if not i or i.get("type") not in ("game", ""):
                continue
            has = any("steam" in ours.sells.get(r, set()) for r in u["members"])
            pc = [r for r in members if "pc" in ours.runs.get(r, set())] or \
                 ([b] if u["why"] == "new (Wikidata)" and "pc" in u["plats"] else [])
            st = sold(i)
            if has or st == "coming soon" or not all_contents:
                break
            url = f"https://store.steampowered.com/app/{a}/"
            if pc:
                rk = pc[0]
            else:
                rk = f"{q}@pc" if re.fullmatch(r"Q\d+", q) else f"{b}@pc"
                if rk in ours.releases:
                    break
                add_release(rk, i["name"] or info["title"], "compilation", _iso(i["release_date"])[:4], url)
                out["runs_on.csv"].append({"release": rk, "platform": "pc", "mode": "native",
                                           "from": _iso(i["release_date"]), "until": "", "source": url})
                if b in ours.works or u["why"] == "new (Wikidata)":
                    out["release_of.csv"].append({"release": rk, "work": b, "via": "direct", "source": url})
                for g in sorted(all_contents):
                    out["release_of.csv"].append({"release": rk, "work": g, "via": "includes",
                                                  "source": parts[b].get(g) or f"{url} (same contents as {b})"})
            if st == "sold":
                out["sells.csv"].append({"store": "steam", "release": rk, "from": _iso(i["release_date"]),
                                         "until": "", "source": url})
            else:
                out["sells.csv"].append({"store": "steam", "release": rk, "from": "", "until": TODAY,
                                         "source": f"{url} (not sold: appdetails on {TODAY}, US store; harvest day)"})
            info["steam_added"] = f"{a}:{st}:{rk}"
            stats[f"compilation Steam listing added ({st})"] += 1
            break

        # add-ons
        known = contents_titles(b)
        for a in sids.get(b, []):
            i = steam_cache.get(a)
            if not i or sold(i) != "sold" or i.get("type") != "game":
                continue
            base_names = [i["name"], info["title"], label(ents[q]) if q in ents else ""]
            base_names += [re.split(r"\s*[:：]\s*|\s+-\s+", x)[0] for x in base_names if x]
            base_names = [x for x in base_names if x and (len(norm(x).split()) >= 2 or x in base_names[:3])]
            dlcs = [(d, steam_cache[d]) for d in i.get("dlc", []) if d in steam_cache]
            packs = {}
            if b in texts:
                psrc = comp.oldid_url(texts[b][0], texts[b][2])
                for pname, links in packs_raw.get(b, {}).items():
                    qs = {tq[x] for x in links if tq.get(x) and tq[x] in gents and game_item(tq[x], gents[tq[x]], ours)}
                    if qs:
                        packs[pname] = (qs, psrc)
            profile = set()
            for g in existing(b) | set(parts[b]):
                profile |= set((ours.works.get(g) or {}).get("orig", "").split(";")) - {""}
            if re.search(r"\barcade\b", " ".join(base_names), re.I):
                profile.add("arcade")
            matches = []  # (add-on id, info, games, how, kind)
            for d, di in dlcs:
                if di.get("type") != "dlc" or sold(di) != "sold" or di.get("fullgame") not in ("", a):
                    if di.get("type") == "dlc":
                        stats["add-ons not sold now / other base (skipped)"] += 1
                    continue
                r = strip_base(di["name"], base_names)
                r2 = re.sub(r"^(?:the |a k a )", "", r)
                url = f"https://store.steampowered.com/app/{d}/"
                games, how, kind = None, "", ""
                for key in (r, r2):
                    if key in packs:
                        games, how, kind = packs[key][0], (f"{packs[key][1]} (the article's game table marks these "
                                                           f"games as included in this add-on)"), "pack table"
                        break
                if not games and (r in known or r2 in known):
                    games, how, kind = ({known.get(r) or known[r2]},
                                        f"{url} (one-game add-on: its name is the game's title)", "known")
                if not games and _NOT_GAME_DLC.search(r) and not _PACK.search(r):
                    stats["add-ons that are not games (frames, music, features)"] += 1
                    continue
                if not games and not _PACK.search(r):
                    g, why = single_title(di["name"], r, ours, profile, ents.get(q), stats)
                    if g:
                        games, how = {g}, f"{url} (one-game add-on: {why})"
                        kind = "head" if "without its subtitle" in why else "title"
                    elif why:
                        unsure.append({"compilation": b, "title": di["name"], "candidate": why.split(":", 1)[-1],
                                       "why": f"one-game add-on (Steam {d}): {why.split(':', 1)[0]}", "source": url})
                        stats["add-ons not matched"] += 1
                        continue
                if not games:
                    found = desc_titles(di.get("desc", ""), known)
                    if len(found) >= 2:
                        games, how, kind = found, f"{url} (pack: the compilation games its store description lists)", "desc"
                if not games:
                    if r and not _NOT_GAME_DLC.search(r):
                        unsure.append({"compilation": b, "title": di["name"], "candidate": "",
                                       "why": f"add-on (Steam {d}) not matched to the compilation's games",
                                       "source": url})
                    stats["add-ons not matched"] += 1
                    continue
                matches.append((d, di, games, how, kind))
            # a title match is trusted only in a collection sold game by game (3+ one-game add-ons, or contents on a
            # known platform); a game two add-ons claim keeps the exact-title one
            n_title = sum(1 for m in matches if m[4] in ("title", "head", "known"))
            claimed = Counter(g for m in matches if m[4] in ("title", "known") for g in m[2])
            anyclaim = Counter(g for m in matches if m[4] in ("title", "known", "head") for g in m[2])
            for d, di, games, how, kind in matches:
                url = f"https://store.steampowered.com/app/{d}/"
                why = ""
                if kind in ("title", "head") and n_title < 3 and not any(
                        set((ours.works.get(g) or {}).get("orig", "").split(";")) & profile for g in games):
                    why = ("title match in a collection with fewer than 3 one-game add-ons, and the game is not on "
                           "the platform of the collection's other games")
                elif kind == "head" and any(claimed[g] or anyclaim[g] > 1 for g in games):
                    why = "matched only without its subtitle, and another add-on has this exact title"
                if why:
                    unsure.append({"compilation": b, "title": di["name"], "candidate": ";".join(sorted(games)),
                                   "why": f"add-on (Steam {d}): {why}", "source": url})
                    stats["add-ons not matched"] += 1
                    continue
                games = {g for g in games if (b, g) not in excluded and (q, g) not in excluded}
                if not games:
                    continue
                dd = _iso(di.get("release_date", ""))
                if not dd:
                    stats["add-ons with no Steam date (skipped)"] += 1
                    continue
                rk = f"{q}+{dd}+dlc{d}"
                add_release(rk, f"{di['name']} (add-on for {i['name']})", "compilation", dd[:4], url)
                out["runs_on.csv"].append({"release": rk, "platform": "pc", "mode": "native", "from": dd,
                                           "until": "", "source": url})
                out["sells.csv"].append({"store": "steam", "release": rk, "from": dd, "until": "", "source": url})
                for g in sorted(games):
                    out["release_of.csv"].append({"release": rk, "work": g, "via": "includes", "source": how})
                info["addons"] += 1
                info["addon_includes"] += len(games)
                stats["add-on releases"] += 1
                stats["add-on includes"] += len(games)
        added[b] = info
        if info["added"]:
            stats["units given new contents"] += 1
            stats["includes added (games x releases counted once per game)"] += info["added"]

    # hand rows (data/sources/compsweep/manual.csv): products with no Wikidata contents or article game list, each
    # row citing the page that names the game inside
    mpath = SOURCES / H / "manual.csv"
    if mpath.exists():
        with mpath.open(encoding="utf-8", newline="") as f:
            for m in csv.DictReader(f):
                rk, url = m["release"], m["store_url"] or m["include_source"].split(" ")[0]
                if not re.fullmatch(r"Q\d+", m["work"]) or m["work"] not in ours.works:
                    out["works.csv"].append({"work": m["work"], "title": m["title"], "year": m["year"],
                                             "orig_platforms": m["platform"], "mobygames_id": "",
                                             "source": WD + m["work"] if m["work"].startswith("Q") else url})
                add_release(rk, m["title"], "compilation", m["year"], url)
                out["release_of.csv"].append({"release": rk, "work": m["work"], "via": "direct", "source": url})
                out["runs_on.csv"].append({"release": rk, "platform": m["platform"], "mode": "native",
                                           "from": m["from"], "until": "", "source": url})
                if m["store"]:
                    out["sells.csv"].append({"store": m["store"], "release": rk, "from": m["from"], "until": "",
                                             "source": m["store_url"]})
                out["release_of.csv"].append({"release": rk, "work": m["includes"], "via": "includes",
                                              "source": m["include_source"]})
                stats["manual includes"] += 1

    # dedupe
    for k, rows in out.items():
        seen, uniq = set(), []
        for r in rows:
            key = tuple(r.values())[:3] if k != "sells.csv" else (r["store"], r["release"])
            if key in seen:
                continue
            seen.add(key)
            uniq.append(r)
        out[k] = uniq
        write_csv(H, k, HEAD[k], uniq)
    write_csv(H, "unsure.csv", ["compilation", "title", "candidate", "why", "source"], unsure)
    write_csv(H, "units.csv", ["base", "title", "why", "plats", "had", "added", "steam_added", "addons",
                               "addon_includes"], [added[b] for b in sorted(added)])
    stats["unsure rows"] = len(unsure)
    for k, rows in out.items():
        stats[f"rows: {k}"] = len(rows)
    _save("stats.json", dict(stats))
    return stats


def main():
    st = harvest(do_steam="--no-steam" not in sys.argv)
    for k, v in sorted(st.items()):
        log(f"{k}: {v}")


if __name__ == "__main__":
    main()

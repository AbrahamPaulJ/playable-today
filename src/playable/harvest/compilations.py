"""Compilations harvester: compilation releases, the games they include, and the platforms they run on.

Candidates:
- Wikidata items that are an instance of video game compilation (Q16070115) with a current platform in P400
  (switch, switch2, ps4, ps5, xboxone, xboxseries, pc), found with CirrusSearch `haswbstatement`;
- compilations linked from the seed works (wikidata/works.csv) through P361 or a P527 backlink.

Parts come from P527 (has part) plus inverse P361 (part of), and from the compilation's enwiki article: the
{{Timeline of release years}} template, wikitables, bullet lists and, only when none of those yields a game,
sentences that say what the compilation includes. Every Wikipedia-derived edge cites the revision (oldid) used.

Outputs (data/sources/compilations/): releases.csv, release_of.csv, runs_on.csv, wikidata_gaps.csv, report.md.

    python -m playable.harvest.compilations
"""
from __future__ import annotations

import csv
import re
import time
import urllib.parse
from collections import Counter

import mwparserfromhell

from .common import SOURCES, write_csv
from .wikidata import (COMPILATION, HEADERS, _ENT, claim_ids, entities, enwiki_title, is_compilation, is_video_game,
                       label, platform_first_dates, platform_map, platforms_of, qids_for_titles, search_statements, sparql,
                       wikitext, wp, year, backlinks_many)

HARVESTER = "compilations"
CURRENT = ["switch", "switch2", "ps4", "ps5", "xboxone", "xboxseries", "pc"]

# enwiki articles we always include (named in docs/ideas/deep-playable-today.md), resolved to QIDs.
NAMED = [
    "Metal Gear Solid: Master Collection Vol. 1", "Rare Replay", "Halo: The Master Chief Collection",
    "Mass Effect Legendary Edition", "Sonic Origins", "Street Fighter 30th Anniversary Collection",
    "Teenage Mutant Ninja Turtles: The Cowabunga Collection", "Mega Man Legacy Collection",
    "Final Fantasy X/X-2 HD Remaster", "Kingdom Hearts HD 1.5 Remix", "Super Mario 3D All-Stars",
]

_SKIP_SECTION = re.compile(r"recept|develop|marketing|legacy|sales|reference|notes|see also|external|further|"
                           r"production|accolade|award|controvers|music|soundtrack|audio|reviews|critical|"
                           r"omit|exclu|removed|cancel|technical|lawsuit|legal|sequel|follow|unreleased|unlicensed|history|"
                           r"media|cultural|common elements|cast|character|plot|story|setting|adaptation|other", re.I)
_INCLUDE_VERB = re.compile(r"\b(includ\w*|compil\w*|collect\w*|packag\w*|bundl\w*|contain\w*|consist\w* of|"
                           r"compris\w*|features?|featuring|focus\w* on|presents?)\b", re.I)
_SIBLING = re.compile(r"(Collection|Vol\.|Volume|Anthology|Classics|Trilogy|Edition|Remix|ReMIX|Chronicles)'*"
                      r"\s+(?:2|3|4|II|III|Two|Three)\b")
_NOT_THIS = re.compile(r"\b(sequel|successor|followed|follow-up|predecessor|preceded|unlike|instead|absence|omit\w*|exclud\w*|"
                       r"not includ\w*|absent|missing|removed|later released|separately)\b", re.I)
_LINK = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")
_ITALIC_LINK = re.compile(r"''+\s*\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")


def oldid_url(title: str, rev: int) -> str:
    return f"https://en.wikipedia.org/w/index.php?title={urllib.parse.quote(title.replace(' ', '_'))}&oldid={rev}"


def _target(t: str) -> str | None:
    t = t.strip().split("#")[0].strip()
    if not t or ":" in t[:12] and t.split(":")[0].lower() in ("file", "image", "category", "wikt", "wiktionary",
                                                                "help", "wikipedia", "template", "s", "commons"):
        return None
    return t[0].upper() + t[1:]


_VOLUME = re.compile(r"\b(?:Vol\.|Volume)\s*(\d+|[IVX]+)\b", re.I)


def volume_of(label: str) -> str | None:
    m = _VOLUME.search(label or "")
    return m.group(1).upper() if m else None


def _clean(text: str, volume: str | None = None) -> tuple[str, list[list[str]]]:
    """Strip refs, files and templates; return (plain wikitext, candidate groups from timeline templates).

    Without `volume`, a timeline whose title names a sibling volume ("Games included in Vol. 2") is ignored. With
    `volume`, only timelines whose title names exactly that volume are used."""
    code = mwparserfromhell.parse(text)
    groups: list[list[str]] = []
    for tag in code.filter_tags(recursive=True):
        if str(tag.tag).lower() in ("ref", "gallery"):
            try:
                code.remove(tag)
            except ValueError:
                pass
    for tpl in code.filter_templates(recursive=False):
        name = str(tpl.name).strip().lower()
        if name.startswith(("timeline of release years", "video game timeline")):
            title = str(tpl.get("title").value) if tpl.has("title") else ""
            if volume is not None:
                keep = volume_of(title) == volume
            else:
                keep = not _SIBLING.search(title)
            if keep:
                for p in tpl.params:
                    if re.fullmatch(r"\d{4}[a-z]?", str(p.name).strip()):
                        for piece in re.split(r"<br\s*/?>", str(p.value)):
                            links = [x for x in (_target(m) for m in _LINK.findall(piece)) if x]
                            if links:
                                groups.append(links)
        try:
            code.remove(tpl)
        except ValueError:
            pass
    plain = str(code)
    plain = re.sub(r"\[\[(?:File|Image):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]", "", plain, flags=re.I)
    return plain, groups


def _sections(text: str) -> list[tuple[str, str]]:
    """Level-2 sections (subsections stay inside their parent's body)."""
    parts = re.split(r"\n(==[^=\n].*?==)[ \t]*\n", "\n" + text)
    out = [("(lead)", parts[0])]
    for i in range(1, len(parts) - 1, 2):
        out.append((parts[i].strip("= ").strip(), parts[i + 1]))
    return out


def parse_article(text: str, volume: str | None = None) -> tuple[list[list[str]], list[list[str]]]:
    """(structured candidate groups, prose candidate groups).

    Structured groups are the ordered link targets of one timeline entry, table row or bullet; the first one that
    validates as a game is taken. Prose groups are the italic links of one sentence that says what is included.
    With `volume` (an article about several volumes), only timelines titled with that volume are read."""
    structured: list[list[str]] = []
    prose: list[list[str]] = []
    for head, raw in _sections(text):
        if _SKIP_SECTION.search(head):
            continue
        body, timeline = _clean(raw, volume)
        structured += timeline
        if volume is not None:
            continue
        for table in re.findall(r"\{\|.*?\n\|\}", body, flags=re.S):
            headers = " ".join(re.findall(r"^!.*$", table, flags=re.M))
            if not re.search(r"\b(title|game|name)s?\b", headers, re.I):
                continue
            for row in re.split(r"\n\|-", table)[1:]:
                links = [x for x in (_target(m) for m in _ITALIC_LINK.findall(row)) if x]
                links += [x for x in (_target(m) for m in _LINK.findall(row)) if x and x not in links]
                if links:
                    structured.append(links)
        body_nt = re.sub(r"\{\|.*?\n\|\}", "", body, flags=re.S)
        for line in body_nt.split("\n"):
            if line.startswith(("*", "#")):
                links = [x for x in (_target(m) for m in _ITALIC_LINK.findall(line)) if x]
                links += [x for x in (_target(m) for m in _LINK.findall(line)) if x and x not in links]
                if links:
                    structured.append(links)
            elif line.strip() and not line.startswith(("|", "!", "{", ":")):
                for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z'\[])", line):
                    if _INCLUDE_VERB.search(sent) and not _SIBLING.search(sent) and not _NOT_THIS.search(sent):
                        links = [x for x in (_target(m) for m in _ITALIC_LINK.findall(sent)) if x]
                        if len(links) >= 2:
                            prose.append(links)
    return structured, prose


# --------------------------------------------------------------------------------------------- candidates
def candidates(pmap: dict[str, str], stats: Counter) -> tuple[list[str], set[str]]:
    """(compilation QIDs, the subset linked from seed works)."""
    found: dict[str, None] = {}
    by_plat = {p: [q for q, k in pmap.items() if k == p] for p in CURRENT}
    try:  # one paced WDQS query; CirrusSearch per platform is the fallback
        rows = sparql("SELECT DISTINCT ?item ?plat WHERE { VALUES ?plat { " +
                      " ".join(f"wd:{q}" for qs in by_plat.values() for q in qs) +
                      f" }} ?item wdt:P31 wd:{COMPILATION}; wdt:P400 ?plat }}")
        for r in rows:
            h, plat = r["item"]["value"].rsplit("/", 1)[-1], r["plat"]["value"].rsplit("/", 1)[-1]
            stats[f"candidates via P400 {pmap[plat]}"] += 1
            found[h] = None
    except Exception as e:  # noqa: BLE001
        print(f"  WDQS failed ({e}); CirrusSearch instead", flush=True)
        for p, qs in by_plat.items():
            for q in qs:
                hits = search_statements(f"haswbstatement:P31={COMPILATION} haswbstatement:P400={q}", limit=2000)
                stats[f"candidates via P400 {p}"] += len(hits)
                for h in hits:
                    found[h] = None
    named = qids_for_titles(NAMED)
    for t in NAMED:
        if t in named:
            found[named[t]] = None
        else:
            stats["named compilation without QID"] += 1
    linked: set[str] = set()
    works_csv = SOURCES / "wikidata" / "works.csv"
    seeds = []
    if works_csv.exists():
        with works_csv.open(encoding="utf-8") as f:
            seeds = [r["work"] for r in csv.DictReader(f) if re.fullmatch(r"Q\d+", r["work"])]
    sents = entities(seeds)
    back = backlinks_many(seeds)
    for q in seeds:
        e = sents.get(q)
        linked.update((claim_ids(e, "P361") if e else []) + back.get(q, []))
    lents = entities(sorted(linked))
    linked = {c for c in linked if c in lents and is_compilation(lents[c])}
    stats["candidates linked from seed works"] = len(linked)
    for c in sorted(linked, key=lambda q: int(q[1:])):
        found[c] = None
    return list(found), linked


def resolve_articles(comps: list[str], ents: dict, stats: Counter,
                     landing: dict[str, str] | None = None) -> dict[str, tuple[str, str | None]]:
    """compilation -> (enwiki page, volume or None). `landing`, if given, is filled with compilation -> the page its
    sitelink or label lands on after redirects, for every compilation (also those whose article is not read).

    The page is the item's enwiki sitelink, else a page titled exactly like its label. Many sitelinks point at
    redirects to broader pages (a series article, a list of games); those, and labels that redirect, are used only in
    volume mode ("... Vol. 1" -> the timeline titled Vol. 1), otherwise skipped."""
    want = {}
    for c in comps:
        t = enwiki_title(ents[c]) or label(ents[c])
        if t:
            want[c] = (t, bool(enwiki_title(ents[c])))
    uniq = sorted({t for t, _ in want.values()})
    found: dict[str, tuple[str, bool, str]] = {}  # asked title -> (page title, via redirect, page's wikibase item)
    for i in range(0, len(uniq), 50):
        d = wp({"action": "query", "titles": "|".join(uniq[i:i + 50]), "redirects": "1", "prop": "pageprops",
                "ppprop": "wikibase_item"})
        q = d["query"]
        norm = {x["from"]: x["to"] for x in q.get("normalized", [])}
        redir = {x["from"]: x["to"] for x in q.get("redirects", [])}
        pages = {pg["title"]: pg for pg in q.get("pages", []) if not pg.get("missing") and not pg.get("invalid")}
        for asked in uniq[i:i + 50]:  # follow each asked title forward (several may redirect to one page)
            t = norm.get(asked, asked)
            redirected = t in redir
            t = redir.get(t, t)
            pg = pages.get(t)
            if pg:
                found[asked] = (pg["title"], redirected, pg.get("pageprops", {}).get("wikibase_item", ""))
    out = {}
    comp_set = set(comps)
    for c, (t, is_sitelink) in want.items():
        if t not in found:
            stats["article: none"] += 1
            continue
        title, redirected, item = found[t]
        if landing is not None:
            landing[c] = title
        vol = volume_of(label(ents[c]))
        if redirected:
            if vol:
                out[c] = (title, vol)
                stats["article: redirect, read in volume mode"] += 1
            else:
                stats["article skipped: sitelink/label redirects to a broader page"] += 1
        elif is_sitelink:
            out[c] = (title, None)
            stats["article: own sitelink"] += 1
        elif item and item != c and item in comp_set:
            stats["article skipped: exact-label page belongs to another compilation item"] += 1
        else:
            out[c] = (title, None)
            stats["article: exact label (no sitelink)"] += 1
    return out


_VOL_TAIL = re.compile(r"[\s:]*(?:vol(?:ume)?\.?\s*)?(?:\d+|ii|iii|iv|two|three)$", re.I)


def series_name(t: str) -> str:
    """A compilation's title without its volume number: "Mega Man X: Legacy Collection 2" -> "mega man x legacy
    collection"."""
    t = re.sub(r"[^a-z0-9 ]+", " ", (t or "").lower())
    return " ".join(_VOL_TAIL.sub("", " ".join(t.split())).split())


def siblings_of(comps: list[str], ents: dict, landing: dict[str, str]) -> dict[str, set[str]]:
    """Other compilations that share a compilation's enwiki article (one article about Collection 1 and 2) or its
    title up to a volume number. An article about several volumes lists every volume's games, so a game that
    Wikidata places in a sibling is not taken from that article for this one."""
    by_page: dict[str, set[str]] = {}
    by_name: dict[str, set[str]] = {}
    for c in comps:
        if c in landing:
            by_page.setdefault(landing[c], set()).add(c)
        n = series_name(label(ents[c]))
        if n:
            by_name.setdefault(n, set()).add(c)
    out = {}
    for c in comps:
        sib = (by_page.get(landing.get(c), set()) if c in landing else set()) | by_name.get(series_name(label(ents[c])), set())
        out[c] = sib - {c}
    return out


# --------------------------------------------------------------------------------------------- main
def harvest() -> dict:
    stats: Counter = Counter()
    pmap = platform_map()
    cands, linked = candidates(pmap, stats)
    ents = entities(cands)
    comps = []
    for q in cands:
        e = ents.get(q)
        if not e:
            stats["candidate skipped: missing item"] += 1
            continue
        plats = platforms_of(e, pmap)
        if not (set(plats) & set(CURRENT)) and q not in linked:
            stats["candidate skipped: no current platform and not linked from a seed"] += 1
            continue
        if not is_compilation(e):
            stats["candidate skipped: not a compilation"] += 1
            continue
        comps.append(q)
    print(f"compilations: {len(comps)}", flush=True)

    releases, release_of, runs_on, gaps = [], [], [], []
    wd_parts: dict[str, list[str]] = {}
    inverse = backlinks_many(comps, props=("P361",))
    for c in comps:
        wd_parts[c] = list(dict.fromkeys(claim_ids(ents[c], "P527") + inverse.get(c, [])))
    entities(sorted({p for ps in wd_parts.values() for p in ps}))

    landing: dict[str, str] = {}
    articles = resolve_articles(comps, ents, stats, landing)
    siblings = siblings_of(comps, ents, landing)
    wp_parse: dict[str, tuple[str, int, list[list[str]], list[list[str]]]] = {}
    for i, c in enumerate(comps):
        if c not in articles:
            continue
        t, volume = articles[c]
        got = wikitext(t)
        if not got:
            stats["enwiki article missing"] += 1
            continue
        text, rev = got
        s, p = parse_article(text, volume)
        wp_parse[c] = (t, rev, s, p)
        if i % 100 == 99:
            print(f"  articles {i + 1}/{len(comps)}", flush=True)
    titles = sorted({x for (_, _, s, p) in wp_parse.values() for g in s + p for x in g})
    tq = qids_for_titles(titles)
    entities(sorted(set(tq.values())))

    def valid_part(c: str, q: str | None, reason: Counter) -> bool:
        pe = _ENT.get(q) if q else None
        if not pe:
            reason["no QID / item"] += 1
            return False
        if q == c:
            reason["the compilation itself"] += 1
            return False
        if is_compilation(pe):
            reason["nested compilation"] += 1
            return False
        if not is_video_game(pe):
            reason["not a video game"] += 1
            return False
        py, cy = year(pe), year(_ENT[c])
        if py and cy and py > cy:
            reason["released after the compilation"] += 1
            return False
        return True

    skip_wd, skip_wp = Counter(), Counter()
    sibling_drops: list[tuple[str, str, list[str]]] = []
    for c in comps:
        e = ents[c]
        title = label(e) or (enwiki_title(e) or "")
        releases.append({"release": c, "title": title, "kind": "compilation", "year": year(e), "source": c})
        dates = platform_first_dates(e, pmap)
        for p in platforms_of(e, pmap):
            runs_on.append({"release": c, "platform": p, "mode": "native", "from": dates.get(p, ""), "until": "",
                            "source": c})
        wd_ok = [p for p in wd_parts[c] if valid_part(c, p, skip_wd)]
        for p in wd_ok:
            release_of.append({"release": c, "work": p, "via": "includes", "source": c})
        wp_ok: list[str] = []
        method = ""
        if c in wp_parse:
            t, rev, structured, prose = wp_parse[c]
            for group in structured:
                for link in group:
                    q = tq.get(link)
                    if valid_part(c, q, Counter() if link != group[-1] else skip_wp):
                        if q not in wp_ok:
                            wp_ok.append(q)
                        break
            method = "structured" if wp_ok else ""
            if not wp_ok:
                for group in prose:  # a list sentence: at least two of its italic links must be games
                    reason = Counter()
                    good = [tq.get(t) for t in group if valid_part(c, tq.get(t), reason)]
                    if len(set(good)) >= 2:
                        skip_wp.update(reason)
                        wp_ok += [q for q in dict.fromkeys(good) if q not in wp_ok]
                    else:
                        skip_wp["prose sentence with fewer than 2 games"] += 1
                method = "prose" if wp_ok else "none found"
            src = oldid_url(t, rev)
            # Siblings whose Wikidata parts do not overlap this volume's: the volumes split the games between them.
            split = [s2 for s2 in siblings[c] if wd_parts[s2] and not set(wd_parts[s2]) & set(wd_ok)]
            sib_parts = {q for s2 in split for q in wd_parts[s2]}
            plain_c = " ".join(re.sub(r"[^a-z0-9 ]+", " ", label(ents[c]).lower()).split())
            head = bool(wd_ok) and plain_c == series_name(label(ents[c])) and any(
                series_name(label(ents[s2])) == plain_c and label(ents[s2]).lower() != label(ents[c]).lower()
                for s2 in siblings[c])
            for p in wp_ok:
                if p in wd_ok:
                    continue
                if p in sib_parts or head:
                    # The article is shared with other volumes and lists their games too: the Mega Man X Legacy
                    # Collection article covers Collection 2, and X5 is on it. An article game that Wikidata places in
                    # a sibling volume (whose games do not overlap this one's) is left out; and an unnumbered
                    # compilation whose article is the series' ("Namco Museum" next to "Namco Museum Vol. 2") keeps
                    # only its own Wikidata parts.
                    why = "Wikidata puts it in a sibling volume" if p in sib_parts else                         "series article, not in this compilation's Wikidata parts"
                    stats[f"article part skipped: shared article, {why}"] += 1
                    sibling_drops.append((c, p, sorted(s2 for s2 in split if p in wd_parts[s2])))
                    continue
                release_of.append({"release": c, "work": p, "via": "includes", "source": src})
        stats[f"parse method: {method or 'no enwiki article'}"] += 1
        gaps.append({"compilation": c, "title": title, "n_parts_in_wikidata": len(wd_ok),
                     "n_parts_from_wikipedia": len(wp_ok) if c in wp_parse else ""})

    write_csv(HARVESTER, "releases.csv", HEADERS["releases.csv"], releases)
    write_csv(HARVESTER, "release_of.csv", HEADERS["release_of.csv"], release_of)
    write_csv(HARVESTER, "runs_on.csv", HEADERS["runs_on.csv"], runs_on)
    write_csv(HARVESTER, "wikidata_gaps.csv", ["compilation", "title", "n_parts_in_wikidata", "n_parts_from_wikipedia"],
              gaps)
    counts = {"releases.csv": len(releases), "release_of.csv": len(release_of), "runs_on.csv": len(runs_on),
              "wikidata_gaps.csv": len(gaps)}
    checks = must_pass(release_of, gaps)
    write_report(stats, counts, skip_wd, skip_wp, gaps, release_of, checks,
                 [(label(ents[c]), c, label(_ENT[p]) if p in _ENT else p, p, [label(ents[x]) for x in sib])
                  for c, p, sib in sibling_drops])
    return {"counts": counts, "checks": checks}


def _qid(title: str) -> str | None:
    return qids_for_titles([title]).get(title)


def must_pass(release_of, gaps) -> list[tuple[str, bool, str]]:
    inc = {(r["release"], r["work"]): r["source"] for r in release_of}
    gap = {g["compilation"]: g for g in gaps}
    out = []
    # Turtles in Time: the arcade item and the SNES item (TMNT IV) are separate on Wikidata.
    cow = _qid("Teenage Mutant Ninja Turtles: The Cowabunga Collection")
    tit = [_qid("Teenage Mutant Ninja Turtles: Turtles in Time"), "Q108219422"]
    hit = [(w, inc[(cow, w)]) for w in tit if (cow, w) in inc]
    others = sorted({r["release"] for r in release_of if r["work"] in tit and r["release"] != cow})
    runs = SOURCES / "wikidata" / "runs_on.csv"
    direct_current = []
    if runs.exists():
        with runs.open(encoding="utf-8") as f:
            direct_current = [r["release"] + "/" + r["platform"] for r in csv.DictReader(f)
                              if r["release"].split("@")[0] in tit and r["platform"] in CURRENT]
    out.append(("Turtles in Time reachable only via Cowabunga Collection",
                bool(hit) and not direct_current,
                f"includes edges {hit}; other compilations containing it {others}; "
                f"direct current-platform releases {direct_current}"))
    mgs = "Q118650385"  # the Vol. 1 item; its enwiki title resolves to the series item Q121773555
    mgs3 = _qid("Metal Gear Solid 3: Snake Eater")
    src = inc.get((mgs, mgs3), "")
    g = gap.get(mgs, {})
    out.append(("MGS3 -> Master Collection Vol. 1 includes edge from Wikipedia, gap recorded",
                "oldid=" in src and g.get("n_parts_in_wikidata") == 0,
                f"source {src or 'none'}; gap row {g}"))
    mm = _qid("Mega Man Legacy Collection")
    mm2 = _qid("Mega Man 2")
    out.append(("Mega Man 2 -> Legacy Collection includes edge", (mm, mm2) in inc,
                f"source {inc.get((mm, mm2), 'none')}"))
    mmx, x5, x4 = _qid("Mega Man X Legacy Collection"), _qid("Mega Man X5"), _qid("Mega Man X4")
    out.append(("Mega Man X Legacy Collection has X4 and not X5 (X5 is in Collection 2)",
                (mmx, x4) in inc and (mmx, x5) not in inc, f"X4 {inc.get((mmx, x4), 'none')}; X5 {inc.get((mmx, x5), 'none')}"))
    out.append(("at least 100 compilations", len(gaps) >= 100, f"{len(gaps)}"))
    return out


def write_report(stats, counts, skip_wd, skip_wp, gaps, release_of, checks, drops=()):
    with_parts = sum(1 for g in gaps if g["n_parts_in_wikidata"] or g["n_parts_from_wikipedia"])
    no_wd = sum(1 for g in gaps if g["n_parts_in_wikidata"] == 0 and g["n_parts_from_wikipedia"])
    wd_edges = sum(1 for r in release_of if not r["source"].startswith("http"))
    lines = ["# Compilations harvester report", "",
             f"Run: {time.strftime('%Y-%m-%d')}. Sources: Wikidata (CC0) for items, platforms and P527/P361; "
             "enwiki articles (CC BY-SA 4.0, revision in each row's `source`) for missing contents.", "",
             "## Rows written", ""]
    lines += [f"- `{k}`: {v}" for k, v in counts.items()]
    lines += ["", f"- compilations with at least one known part: {with_parts}",
              f"- includes edges from Wikidata: {wd_edges}; from Wikipedia only: {len(release_of) - wd_edges}",
              f"- **graph self-audit**: {no_wd} compilations have parts on Wikipedia but **no** has-part edge on "
              "Wikidata (see `wikidata_gaps.csv`; Wikidata was not edited)", "",
              "## Rows read and skipped", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(stats.items())]
    lines += ["", "Wikidata parts skipped: " + (", ".join(f"{k} {v}" for k, v in skip_wd.items()) or "none"),
              "", "Wikipedia links skipped (last link of a row/bullet, or a prose link): " +
              (", ".join(f"{k} {v}" for k, v in skip_wp.items()) or "none"), "",
              "## Must-pass checks", ""]
    lines += [f"- [{'PASS' if ok else 'FAIL'}] {name}: {detail}" for name, ok, detail in checks]
    lines += ["", "## Article parts left out: the article is shared with other volumes", "",
              "An enwiki article shared with other compilation items (their sitelinks redirect to it, or their title is "
              "this one plus a volume number) lists every volume's games. An article game that Wikidata places in a "
              "sibling volume, whose Wikidata games do not overlap this one's, is left out; an unnumbered compilation "
              "whose article is the series' keeps only its own Wikidata parts.",
              "", "| compilation | game left out | Wikidata puts it in |", "|---|---|---|"]
    lines += [f"| {ct} ({c}) | {pt} ({p}) | {'; '.join(sib) or '(series article; not a Wikidata part of this one)'} |"
              for ct, c, pt, p, sib in drops]
    lines += ["", "## Method", "",
              "- Structured parse: `{{Timeline of release years}}` entries, wikitable rows and bullet lines outside "
              "reception/development/sales/reference sections; per row the first link that resolves to a single "
              "video game released no later than the compilation is taken.",
              "- Prose fallback (only when the structured parse finds nothing): italic links in sentences with an "
              "inclusion verb (includes, compiles, collects, packages, features, ...), skipping sentences that name a "
              "sibling volume (\"Collection 2\", \"Vol. 2\").",
              "- `n_parts_from_wikipedia` is empty when the compilation has no enwiki article.", ""]
    (SOURCES / HARVESTER / "report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    res = harvest()
    print("rows:", res["counts"])
    for name, ok, detail in res["checks"]:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


if __name__ == "__main__":
    main()

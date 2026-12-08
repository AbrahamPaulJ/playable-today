"""Fixes after eval run 3 ("fixes2"): three classes of graph errors, each fixed at the source level.

Part `delist`: Steam / GOG listings dated only by our own check, and temporary delistings of games still on sale.
  * Group delistings (publisher catalogue removals, licence expiries) and single dated entries are listed by hand in
    data/sources/fixes2/delistings.csv: one row per announcement, with the stores, the dated events (`-date` =
    delisted, `+date` = relisted), the titles exactly as the announcement names them (`announced=our title` where the
    names differ) and the page. Every announced name must occur in the cached page text, or the run stops.
  * Relistings: every delistedgames.com entry titled "[RELISTED]" (WordPress REST search, cached in
    data/raw/fixes2/relisted_raw.json), its dated Delisting / Relisting lines naming Steam or GOG.
  Each event list is applied to the Steam / GOG rows of data/sources/pcstores/ and data/sources/storecheck/ whose
  release, work or Steam store name equals an announced name (case, punctuation, a leading "Disney's" and a
  subtitle on one side ignored). A row's listing becomes one SELLS row per period: a delisting ends a period, a
  relisting starts a new one. The input rows replaced are listed in data/sources/fixes2/_state/*.replaced.tsv and
  removed from their source by `--prune` (legacy.prune, same mechanism as data/sources/legacy/).

Part `contents`: collection contents and catalogue rows written by hand in data/sources/fixes2/manual/*.csv (each
  row cites its page); see the report.

Run:  python -I -m playable.harvest.fixes2 [--prune]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime

from playable.harvest import common, legacy
from playable.harvest.common import SOURCES, write_csv
from playable.harvest.msstore_bc import _plain

H = "fixes2"
OUT = SOURCES / H
STATE = OUT / "_state"
MANUAL = OUT / "manual"
CACHE = common.RAW / H
CHECK_PC = legacy.CHECK_PC  # pcstores.py's check day: `until` of every row it found unsold
TARGETS = (("pcstores", "pcstores"), ("storecheck", "storecheck"))
HEADERS = dict(legacy.HEADERS, **{"offers.csv": ["service", "release", "from", "until", "source"]})
PLATFORM_RX = {"steam": r"\bSteam\b", "gog": r"\bGOG\b"}


# ------------------------------------------------------------------------------------------------ names
def read_sources(kind: str) -> list[dict]:
    """Every other source's rows of <kind>.csv (not this harvester's own output, so a re-run sees the same input)."""
    return [r for r in legacy.read_sources(kind) if r["_h"] != H]


def norm(s: str) -> str:
    s = re.sub(r"[™®©�]", "", s or "").lower().replace("’", "'").replace("&", " and ")
    s = re.sub(r"\[relisted\]", "", s)
    s = re.sub(r"[^a-z0-9]", "", s)
    return re.sub(r"^disney(?:s)?(?=.{4})", "", s)


def keys(s: str) -> tuple[str, str]:
    """(whole title, title before a subtitle) normalised."""
    pre = re.split(r"\s*(?::| - | – )\s*", s or "", maxsplit=1)[0]
    return norm(s), norm(pre)


def same(announced: str, ours: str) -> bool:
    a, ap = keys(announced)
    o, op = keys(ours)
    return bool(a) and (a == o or a == op or ap == o)


def get_post(link: str) -> dict:
    """A delistedgames.com post or entry (title, date, plain text), fetched once by slug and cached."""
    p = CACHE / "dg_posts.json"
    cache = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    slug = link.rstrip("/").rsplit("/", 1)[-1]
    if slug not in cache:
        d = common.get(legacy.DELISTED_API, {"slug": slug, "_fields": "title,link,content,date"}, min_interval=2.0)
        if not d:
            raise SystemExit(f"no delistedgames.com post {slug}")
        cache[slug] = {"title": _plain(d[0]["title"]["rendered"]), "date": d[0]["date"], "link": d[0]["link"],
                       "text": _plain(d[0]["content"]["rendered"])}
        CACHE.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
    return cache[slug]


def steam_date(s: str) -> str:
    for fmt in ("%b %d, %Y", "%d %b, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except (ValueError, TypeError):
            pass
    return ""


# ------------------------------------------------------------------------------------------------ part: delist
def input_rows() -> list[dict]:
    rows = []
    for part, h in TARGETS:
        for r in legacy.source_rows(h, part, STATE):
            if r["store"] in PLATFORM_RX:
                rows.append({**r, "_h": h, "_part": part})
    return rows


def row_names(rows: list[dict]) -> None:
    wt, rt = legacy.titles_by_key()
    work_of = {}
    for r in read_sources("release_of"):
        if r.get("via") in ("direct", "", None):
            work_of.setdefault(r["release"], r["work"])
    steam = json.loads((common.RAW / "pcstores" / "steam_appdetails.json").read_text(encoding="utf-8"))
    for r in rows:
        url = r["source"].split(" ")[0]
        m = re.search(r"/app/(\d+)", url) if r["store"] == "steam" else None
        sd = steam.get(m.group(1), {}) if m else {}
        w = work_of.get(r["release"], r["release"].split("@")[0])
        r["_names"] = [x for x in dict.fromkeys([rt.get(r["release"]), wt.get(w), sd.get("name")]) if x]
        r["_url"] = url
        r["_store_from"] = steam_date(sd.get("release_date", ""))


def curated_events() -> list[dict]:
    out = []
    with (OUT / "delistings.csv").open(encoding="utf-8", newline="") as f:
        for g in csv.DictReader(f):
            post = get_post(g["source"])
            text = norm(post["title"] + " " + post["text"])
            events = []
            for e in g["events"].split(";"):
                events.append((e[1:], "-" if e[0] == "-" else "+"))
            members = []
            for m in g["members"].split("|"):
                said, _, ours = m.partition("=")
                if norm(said) not in text:
                    raise SystemExit(f"{g['id']}: '{said}' is not on {g['source']}")
                members.append((said, ours or said))
            out.append({"id": g["id"], "stores": g["stores"].split(";"), "events": sorted(events),
                        "members": members, "source": g["source"], "note": g["note"], "kind": "announcement"})
    return out


def relisted_events() -> list[dict]:
    """[RELISTED] entries: per store, the dated delistings and relistings that name it (North America or no region)."""
    raw = json.loads((CACHE / "relisted_raw.json").read_text(encoding="utf-8"))
    us = lambda s: not re.search(r"\((?:[A-Z]{2},?\s*)+\)", s) or re.search(r"\b(?:NA|US)\b", s)
    out = []
    for p in raw:
        title = _plain(p["title"]["rendered"])
        if "[RELISTED]" not in title:
            continue
        text = _plain(p["content"]["rendered"])
        i, j, k = text.find("Digital Release"), text.find("Delisting"), text.find("Developer")
        r = text.find("Relisting")
        if not (0 <= i < j < k):
            continue
        release = text[i + 15:j]
        dl = text[j + 9:(r if 0 < r < k else k)]
        rl = text[r + 9:k] if 0 <= r < k else ""
        rel_plats = " ".join(re.split(legacy.DG_DATE, release)[0::4]) if len(legacy.DG_DATE.findall(release)) == 1 else ""
        name = re.sub(r"\s*\[RELISTED\]\s*$", "", title).strip()
        for store, rx in PLATFORM_RX.items():
            ev = [(d, "-") for d, s in legacy.dg_items(dl, rel_plats) if re.search(rx, s) and us(s)]
            ev += [(d, "+") for d, s in legacy.dg_items(rl, rel_plats) if re.search(rx, s) and us(s)]
            if not any(k == "+" for _, k in ev) or any(len(d) != 10 or "[no later than]" in d for d, _ in ev):
                continue  # only dated relistings; month-only dates are not used here
            out.append({"id": "relisted:" + p["link"].rstrip("/").rsplit("/", 1)[-1], "stores": [store],
                        "events": sorted(ev), "members": [(name, name)], "source": p["link"],
                        "note": "delistedgames.com entry: dated Delisting / Relisting lines naming " + store.upper(),
                        "kind": "relisted", "exact": True})
    return out


def periods(r: dict, events: list[tuple[str, str]], log: list[str]) -> list[tuple[str, str, bool]] | None:
    """The listing periods of input row `r` once the dated events are applied; None if they contradict our check."""
    frm = r["from"] or r["_store_from"]
    harvest_end = r["until"] == CHECK_PC
    out, start, open_ = [], frm, True
    for d, kind in events:
        if frm and d <= frm:
            log.append(f"{r['store']} {r['release']}: event {kind}{d} before the store page's date {frm}, ignored")
            continue
        if kind == "-" and open_:
            out.append((start, d, False))
            open_ = False
        elif kind == "+" and not open_:
            start, open_ = d, True
    if open_:
        if r["until"] and not harvest_end:
            if any(d >= r["until"] for d, _ in events):
                return None
        out.append((start, r["until"], harvest_end))
    elif not r["until"]:
        log.append(f"{r['store']} {r['release']} ({r['_names'][:1]}): the source's last event is a delisting but our "
                   f"check found it on sale; row left as it is")
        return None
    return out


def delist(report: list[str]) -> dict[str, list[dict]]:
    rows = input_rows()
    row_names(rows)
    stats: Counter = Counter()
    log: list[str] = []
    groups = curated_events() + relisted_events()
    hits: dict[int, list[dict]] = defaultdict(list)
    for g in groups:
        for said, ours in g["members"]:
            found = False
            for n, r in enumerate(rows):
                if r["store"] not in g["stores"]:
                    continue
                ok = any((norm(ours) == norm(x)) if g.get("exact") else same(ours, x) for x in r["_names"])
                if not ok:
                    continue
                if g["kind"] == "announcement" and r["until"] != CHECK_PC:
                    log.append(f"{g['id']}: {r['store']} {r['release']} {r['_names'][:1]} is on sale by our check "
                               f"(until '{r['until']}'); not changed")
                    continue
                hits[n].append({**g, "said": said})
                found = True
            if not found and g["kind"] == "announcement":
                stats[f"announced names with no Steam/GOG row of ours left to date ({g['id']})"] += 1
    out, replaced, table = [], [], []
    for n, gs in sorted(hits.items()):
        r = rows[n]
        g = gs[0]
        if len({x["id"] for x in gs}) > 1:
            log.append(f"{r['store']} {r['release']}: matched {[x['id'] for x in gs]}; the first is used")
        ps = periods(r, g["events"], log)
        if ps is None:
            stats["matched, left as it is (contradicts our check or no change)"] += 1
            continue
        if len(ps) == 1 and ps[0][0] == r["from"] and ps[0][1] == r["until"]:
            continue
        evs = ", ".join(("delisted " if k == "-" else "relisted ") + d for d, k in g["events"])
        for a, b, hd in ps:
            src = (f"{g['source']} ({r['store'].upper() if r['store'] == 'gog' else 'Steam'}: {evs}; "
                   f"announced as '{g['said']}'; store page {r['_url']}"
                   + ("; from = the Steam page's own release date" if a and a == r["_store_from"] and not r["from"]
                      else "")
                   + ("; until = only the day our check found it unsold" if hd else "") + ")")
            out.append({"store": r["store"], "release": r["release"], "from": a, "until": b, "source": src,
                        "until_is_harvest_day": "true" if hd else ""})
        replaced.append(r)
        stats[f"rows replaced ({g['kind']})"] += 1
        stats[f"rows replaced from {r['_h']}"] += 1
        table.append(f"| {r['store']} | {r['release']} | {r['_names'][0] if r['_names'] else ''} | {g['id']} | "
                     + "; ".join(f"{a or '?'}..{b or 'open'}" for a, b, _ in ps) + " |")
    for part, _ in TARGETS:
        legacy.save_replaced(part, [r for r in replaced if r["_part"] == part], STATE)
    undated = [r for r in rows if r["until"] == CHECK_PC and r not in replaced]
    report += ["## Part 1: dated group delistings and relistings (Steam / GOG)", "",
               f"Input: {len(rows)} Steam / GOG rows of pcstores/ and storecheck/ "
               f"({sum(r['until'] == CHECK_PC for r in rows)} dated only by our check, {CHECK_PC}).",
               f"Announcements and entries: {sum(g['kind'] == 'announcement' for g in groups)} hand-listed "
               "(data/sources/fixes2/delistings.csv), "
               f"{sum(g['kind'] == 'relisted' for g in groups)} [RELISTED] entry/store pairs with dated events.", "",
               "| count | what |", "|---|---|"] + [f"| {v} | {k} |" for k, v in sorted(stats.items())] + [
               f"| {len(undated)} | rows still dated only by our check |", "",
               "| store | release | title | evidence | periods |", "|---|---|---|---|---|"] + table + ["",
               "Log (matches not applied):", ""] + [f"- {x}" for x in log] + [""]
    return {"sells.csv": out}


# ------------------------------------------------------------------------------------------------ part: wp keys
def resolve_wp(report: list[str]) -> dict[str, list[dict]]:
    """Catalogue releases keyed by a Wikipedia link that resolved to no Wikidata item (`emu:<service>:wp:<link>`, a
    redirect to a section: Nintendo Classics' 'Super Mario World: Super Mario Advance 2') belong to no work we know,
    so the work's own questions never reach them. Each is linked to the one work whose title equals the release's
    title (without the '(Virtual Console, ...)' suffix), when exactly one work has that title."""
    titles: dict[str, set[str]] = defaultdict(set)
    for r in read_sources("works"):
        if not r["work"].startswith("wp:"):
            titles[norm(r["title"])].add(r["work"])
    for p in (OUT / "manual" / "works.csv",):
        if p.exists():
            with p.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    titles[norm(r["title"])].add(r["work"])
    linked: dict[str, set[str]] = defaultdict(set)
    for r in read_sources("release_of"):
        linked[r["release"]].add(r["work"])
    out, table, seen = [], [], set()
    for path in sorted(SOURCES.glob("*/releases.csv")):
        if path.parent.name == H:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rid = r["release"]
                if ":wp:" not in rid or rid in seen or any(not w.startswith("wp:") for w in linked[rid]):
                    continue
                seen.add(rid)
                t = re.sub(r"\s*\((?:Virtual Console|PS1 Classic|PSP Classic|PS2 Classic)[^)]*\)\s*$", "", r["title"])
                hit = titles.get(norm(t), set())
                if len(hit) != 1:
                    table.append(f"| {rid} | {r['title']} | {'no work' if not hit else 'several: ' + ', '.join(sorted(hit))} |")
                    continue
                w = next(iter(hit))
                out.append({"release": rid, "work": w, "via": "direct",
                            "source": r["source"].split(" ")[0] + f" (title '{t}' = work {w}; fixes2 title match)"})
                table.append(f"| {rid} | {r['title']} | -> {w} |")
    report += ["## Part 3: catalogue entries keyed by an unresolved Wikipedia link", "",
               f"{len(out)} of {len(seen)} `...:wp:...` releases linked to the one work with their title.", "",
               "| release | title | result |", "|---|---|---|"] + table + [""]
    return {"release_of.csv": out}


# ------------------------------------------------------------------------------------------------ part: contents
def contents(report: list[str]) -> dict[str, list[dict]]:
    """Compilations on current platforms that had no contents: data/sources/fixes2/collections.csv names each one
    (our work key), its English Wikipedia article and the article links of the games it contains, read by hand from
    the article. Every link must occur in the article at the cited revision; links resolve to Wikidata items through
    the article's own pageprops. Each release of the compilation work gets an `includes` row per game."""
    from playable.harvest.wikidata import label, year
    rels: dict[str, set[str]] = defaultdict(set)
    for r in read_sources("release_of"):
        if r.get("via") in ("direct", ""):
            rels[r["work"]].add(r["release"])
    have_inc = {(r["release"], r["work"]) for r in read_sources("release_of") if r.get("via") == "includes"}
    known = {r["work"] for r in read_sources("works")}
    out, works, table = [], [], []
    with (OUT / "collections.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for c in rows:
        text, rev = common.wikitext(c["article"])
        flat = re.sub(r"\s+", " ", text.replace("_", " ")).lower()
        links = [x.strip() for x in c["games"].split("|") if x.strip()]
        for l in links:
            if f"[[{l.lower()}" not in flat:
                raise SystemExit(f"{c['work']}: [[{l}]] is not linked in {c['article']} (rev {rev})")
        q = common.qids_for_titles(links)
        missing = [l for l in links if l not in q]
        if missing:
            raise SystemExit(f"{c['work']}: no Wikidata item for {missing}")
        src = f"https://en.wikipedia.org/w/index.php?title={c['article'].replace(' ', '_')}&oldid={rev}"
        targets = sorted(rels.get(c["work"], set())) or [c["work"]]
        new_works = [q[l] for l in links if q[l] not in known]
        if new_works:
            for qid, e in common.entities(sorted(set(new_works)), props="labels|claims").items():
                works.append({"work": qid, "title": label(e) or qid, "year": year(e) or "", "orig_platforms": "",
                              "mobygames_id": "", "source": f"https://www.wikidata.org/wiki/{qid}"})
                known.add(qid)
        n = 0
        for rel in targets:
            for l in links:
                if (rel, q[l]) in have_inc:
                    continue
                out.append({"release": rel, "work": q[l], "via": "includes", "source": src})
                n += 1
        table.append(f"| {c['work']} | {c['article']} | {len(links)} | {len(targets)} | {n} |")
    report += ["## Part 4: compilation contents (data/sources/fixes2/collections.csv)", "",
               f"{len(rows)} compilations, {len(out)} `includes` rows, {len(works)} new works (Wikidata label/year).", "",
               "| compilation | article | games | releases | rows |", "|---|---|---|---|---|"] + table + [""]
    return {"release_of.csv": out, "works.csv": works}


# ------------------------------------------------------------------------------------------------ part: manual
def manual(report: list[str]) -> dict[str, list[dict]]:
    """Hand-written rows (each with its page) for collection contents and catalogue entries: copied as they are."""
    out: dict[str, list[dict]] = {}
    for name in HEADERS:
        p = MANUAL / name
        if p.exists():
            with p.open(encoding="utf-8", newline="") as f:
                out[name] = [dict(r) for r in csv.DictReader(f)]
    report += ["## Part 2: hand-written rows (data/sources/fixes2/manual/)", ""] + [
        f"- {k}: {len(v)} rows" for k, v in sorted(out.items())] + [""]
    return out


# ------------------------------------------------------------------------------------------------ merge + main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prune", action="store_true", help="also remove the replaced rows from their source CSVs")
    a = ap.parse_args(argv)
    report = [f"# Fixes after eval run 3 (harvest/fixes2.py)", "",
              f"Run: {datetime.now().date().isoformat()}. Re-run: `python -I -m playable.harvest.fixes2 [--prune]`.", ""]
    merged: dict[str, list[dict]] = defaultdict(list)
    for part in (delist, resolve_wp, contents, manual):
        for name, rs in part(report).items():
            merged[name] += rs
    for name, rs in merged.items():
        hdr = HEADERS[name]
        write_csv(H, name, hdr, [{k: r.get(k, "") for k in hdr} for r in rs])
        print(name, len(rs))
    if a.prune:
        print(legacy.prune(STATE, TARGETS))
    (OUT / "_state" / "run_report.md").write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

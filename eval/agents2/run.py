"""Agents eval, run 2: questions chosen without our graph, plus "as of a past date" questions. See PLAN.md.

    python -I eval/agents2/run.py draw          # draw.json: seeded sample of VGHF study rows + owned sets (no graph)
    python -I eval/agents2/run.py wikidata      # sources/wikidata.json: label, P577, P400 of the drawn QIDs (wording)
    python -I eval/agents2/run.py build         # questions.json from draw.json + DESCRIPTORS + dated.py (frozen)
    python -I eval/agents2/run.py hashes        # sha256 of PLAN.md and questions.json, LF line endings
    python -I eval/agents2/run.py ask --arm claude-alone [--ids t01,d01] [--limit N]
    python -I eval/agents2/run.py parse         # parsed.json: the final JSON block of every answer
    python -I eval/agents2/run.py graph         # graph_answers.json (the CLI's route walk, as of each question's date)

Arms: claude-alone, claude-web, claude-relate, gpt-alone, gpt-web (commands, flags and models are run 1's:
eval/agents/run.py claude_cmd / codex_cmd). gemini-alone and gemini-search are reserved (PLAN.md). Every answer is
appended to raw/<arm>.jsonl as soon as it finishes, so a run resumes where it stopped; a usage-limit error stops the
run (exit 3) without writing a row.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import random
import shutil
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN1 = ROOT / "eval" / "agents"
RAW = HERE / "raw"
sys.path.insert(0, str(RUN1))
import run as run1  # noqa: E402  (run 1's harness: prompt, commands, event parsing; not edited)

SEED = 20261208
TODAY = "2026-12-07"
TODAY_TEXT = "December 7, 2026"

# Owned sets for the "today" questions (graph ids for the graph arms; words as asked). Run 1's six plus two.
OWNED_TODAY = {
    "switch2-exp": run1.OWNED["switch2-exp"],
    "switch-exp": (["switch", "nso-expansion"],
                   "an original Nintendo Switch (not a Switch 2) with a Nintendo Switch Online + Expansion Pack "
                   "membership"),
    "switch-nso": run1.OWNED["switch-nso"],
    "ps5-premium": run1.OWNED["ps5-premium"],
    "ps5": run1.OWNED["ps5"],
    "xsx-ultimate": run1.OWNED["xsx-ultimate"],
    "pc": run1.OWNED["pc"],
    "pc-gamepass": (["pc", "pc-gamepass"], "a Windows PC with a PC Game Pass subscription and no other subscriptions"),
}

# Strata for "today": the VGHF study sheet (a loose original-platform stratum) x the study's own 2023 label.
TODAY_QUOTA = {  # sheet: (survey Y, survey N)
    "Historical games": (6, 6), "PlayStation 2": (3, 3), "Game Boy Advance": (2, 2), "Game Boy": (2, 1),
    "Game Boy Color": (1, 1), "Commodore 64": (2, 1),
}

PROMPT_TODAY = run1.PROMPT  # run 1's prompt, verbatim

PROMPT_ASOF = """Today is {today}. I live in the United States. On {asof_text}, I owned {owned}. I did not own a \
copy of the game.

On {asof_text}, how could I legally have played "{title}" (first released {year} on {platforms}) on what I owned?

Count only ways that were official and available on that date: buying it digitally from an official store for a \
device I owned (it can be the game itself, or a collection, remaster or port that contains the same game; backward \
compatibility counts if the product ran on my device), or a subscription I had then that included it. Do not count \
second-hand copies, ROMs or unofficial emulators. A remake that is a different game does not count. If nothing I owned \
worked, say which single purchase available on that date (a console or a subscription tier) would have given me a way.

Answer briefly, then end your reply with exactly one JSON block in this format:
```json
{{"as_of": "YYYY-MM-DD", "playable_then": true, "routes": [{{"how": "buy|subscription|own copy/backward compat", \
"product": "...", "platform_or_service": "..."}}], "if_not_what_to_buy": ["..."]}}
```
"playable_then" is true if at least one route existed on what I owned on that date (buying the game counts). Leave \
"routes" empty if there were none."""


def sha_lf(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def write_json(p: Path, obj) -> None:
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------------------------------------------
# draw: the "today" sample, from the VGHF study rows only (labels.csv: sheet, row, title, the study's 2023 label and
# the row's Wikidata QID via MobyGames ID P11688 / P1933). No graph query, no store, no route.

def draw(_a) -> int:
    out = HERE / "draw.json"
    if out.exists():
        print(f"{out} exists: the draw is pre-registered; delete it by hand to redo", file=sys.stderr)
        return 1
    run1_works = {q["work"] for q in json.loads((RUN1 / "questions.json").read_text(encoding="utf-8"))["questions"]}
    rows = list(csv.DictReader((ROOT / "data/sources/vghf/labels.csv").open(encoding="utf-8")))
    pool: dict[tuple, list[dict]] = {}
    seen: set[str] = set()
    for r in rows:  # file order; a QID on two sheets stays with its first row
        w = r["work"]
        if not w or r["work_flag"] or r["work_via"] not in ("P11688", "P1933") or w in run1_works or w in seen:
            continue
        seen.add(w)
        pool.setdefault((r["sheet"], r["available"]), []).append(r)
    rng = random.Random(SEED)
    chosen = []
    for sheet, (ny, nn) in TODAY_QUOTA.items():
        for label, n in (("Y", ny), ("N", nn)):
            cand = sorted(pool[(sheet, label)], key=lambda r: int(r["row"]))
            for r in rng.sample(cand, n):
                chosen.append({"work": r["work"], "vghf_sheet": sheet, "vghf_row": int(r["row"]),
                               "vghf_title": r["title"], "vghf_year": r["year"], "vghf_2023": label})
    rng.shuffle(chosen)
    sets = list(OWNED_TODAY)
    cycle = (sets * (len(chosen) // len(sets) + 1))[:len(chosen)]
    rng.shuffle(cycle)
    for c, s in zip(chosen, cycle):
        c["set"] = s
    write_json(out, {"seed": SEED, "pool": {f"{k[0]}/{k[1]}": len(v) for k, v in sorted(pool.items())},
                     "excluded_run1_works": sorted(run1_works), "draw": chosen})
    print(f"wrote {out} ({len(chosen)} games)", file=sys.stderr)
    return 0


def wikidata(_a) -> int:
    """Label, earliest publication date (with its platform qualifiers) and platforms of each drawn QID: wording only."""
    d = json.loads((HERE / "draw.json").read_text(encoding="utf-8"))
    qids = [c["work"] for c in d["draw"]]
    url = ("https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=labels|claims&languages=en&ids="
           + "|".join(qids))
    req = urllib.request.Request(url, headers={"User-Agent": "playable-today-eval/0.1 (research script)"})
    ents = json.loads(urllib.request.urlopen(req, timeout=60).read())["entities"]
    plats: set[str] = set()
    out = {}
    for q, e in ents.items():
        cl = e.get("claims", {})
        dates = []
        for s in cl.get("P577", []):
            v = s["mainsnak"].get("datavalue", {}).get("value", {})
            quals = [x["datavalue"]["value"]["id"] for x in s.get("qualifiers", {}).get("P400", []) if "datavalue" in x]
            places = [x["datavalue"]["value"]["id"] for x in s.get("qualifiers", {}).get("P291", []) if "datavalue" in x]
            if v.get("time"):
                dates.append({"time": v["time"], "platforms": quals, "places": places})
                plats.update(quals)
        ps = [s["mainsnak"]["datavalue"]["value"]["id"] for s in cl.get("P400", []) if "datavalue" in s["mainsnak"]]
        plats.update(ps)
        out[q] = {"label": e.get("labels", {}).get("en", {}).get("value"), "P577": sorted(dates, key=lambda x: x["time"]),
                  "P400": ps}
    names = {}
    pl = sorted(plats)
    for i in range(0, len(pl), 50):
        u = ("https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=labels&languages=en&ids="
             + "|".join(pl[i:i + 50]))
        r = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=req.headers), timeout=60).read())
        names.update({k: v.get("labels", {}).get("en", {}).get("value", k) for k, v in r["entities"].items()})
    for v in out.values():
        v["P400"] = [names.get(p, p) for p in v["P400"]]
        for x in v["P577"]:
            x["platforms"] = [names.get(p, p) for p in x["platforms"]]
    (HERE / "sources").mkdir(exist_ok=True)
    write_json(HERE / "sources" / "wikidata.json", {"fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                                                    "url": url, "items": out})
    print(f"wrote sources/wikidata.json ({len(out)})", file=sys.stderr)
    return 0


# ---------------------------------------------------------------------------------------------------------------
# build: questions.json (today questions t01.., dated questions d01..)

def build(_a) -> int:
    out = HERE / "questions.json"
    if out.exists():
        print(f"{out} exists: the question list is pre-registered; delete it by hand to redo", file=sys.stderr)
        return 1
    from descriptors import DESCRIPTORS  # hand-written wording (title, year, original platforms) per drawn QID
    from dated import DATED, OWNED_DATED
    d = json.loads((HERE / "draw.json").read_text(encoding="utf-8"))
    qs = []
    for i, c in enumerate(d["draw"], 1):
        title, year, where, why = DESCRIPTORS[c["work"]]
        ids, words = OWNED_TODAY[c["set"]]
        qs.append({"id": f"t{i:02d}", "kind": "today", "asof": TODAY, **c, "title": title, "year": year,
                   "platforms": where, "wording_source": why, "owned_ids": ids, "owned_text": words,
                   "prompt": PROMPT_TODAY.format(date=TODAY_TEXT, owned=words, title=title, year=year,
                                                 platforms=where)})
    for i, q in enumerate(DATED, 1):
        ids, words = OWNED_DATED[q["set"]]
        asof = dt.date.fromisoformat(q["asof"])
        asof_text = f"{asof:%B} {asof.day}, {asof.year}"
        qs.append({"id": f"d{i:02d}", "kind": "dated", **q, "owned_ids": ids, "owned_text": words,
                   "prompt": PROMPT_ASOF.format(today=TODAY_TEXT, asof_text=asof_text, owned=words, title=q["title"],
                                                year=q["year"], platforms=q["platforms"])})
    works = [q["work"] for q in qs if q["kind"] == "today"]
    assert len(set(works)) == len(works)
    clash = set(works) & {q["work"] for q in qs if q["kind"] == "dated"}
    assert not clash, clash
    write_json(out, {"seed": SEED, "date": TODAY, "questions": qs})
    print(f"wrote {out} ({len(qs)} questions)", file=sys.stderr)
    return 0


def hashes(_a) -> int:
    for f in ("PLAN.md", "questions.json"):
        print(f"{f} sha256 (LF) {sha_lf(HERE / f)}")
    return 0


# ---------------------------------------------------------------------------------------------------------------
# ask: run 1's commands and event parsing, on this run's questions

def ask(a) -> int:
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]
    if a.ids:
        want = set(a.ids.split(","))
        qs = [q for q in qs if q["id"] in want]
    RAW.mkdir(exist_ok=True)
    log = RAW / f"{a.arm}.jsonl"
    done = set()
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["id"])
    todo = [q for q in qs if q["id"] not in done][: a.limit or None]
    print(f"{a.arm}: {len(todo)} to ask ({len(done)} done)", file=sys.stderr)
    for q in todo:
        scratch = Path(tempfile.mkdtemp(prefix=f"pt2-{a.arm}-"))
        try:
            row = run1.ask_one(a.arm, q, scratch)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        if row.get("limit"):
            print(f"USAGE LIMIT on {q['id']}: {row['limit'][:300]}", file=sys.stderr)
            return 3
        row["kind"], row["asof"] = q["kind"], q["asof"]
        with log.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"  {q['id']} {row['seconds']:.0f}s tools={row['tool_calls']} final={'yes' if row['answer'] else 'NO'}"
              f"{' ERROR ' + row['error'][:200] if row.get('error') else ''}", file=sys.stderr)
    return 0


def parse(_a) -> int:
    out = {}
    for f in sorted(RAW.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            j = run1.final_json(r["answer"])
            said = None
            if isinstance(j, dict):
                said = j.get("playable_then", j.get("playable_now"))
            out.setdefault(r["arm"], {})[r["id"]] = {
                "json": j, "parsed": isinstance(said, bool), "said_playable": said if isinstance(said, bool) else None,
                "seconds": r["seconds"], "tool_calls": r["tool_calls"],
                "tools_used": sorted({c["name"] for c in r["calls"]}), "model": r["model"]}
    write_json(HERE / "parsed.json", out)
    for arm, d in out.items():
        print(f"{arm}: {len(d)} answers, {sum(x['parsed'] for x in d.values())} parsed", file=sys.stderr)
    return 0


def graph(_a) -> int:
    """Our own answer to every question, as of the question's date (the same code the CLI and MCP server use).
    Not run until the graph fixes are committed (PLAN.md)."""
    from playable.cli import unlocks
    conn = run1._conn()
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]
    out = {}
    for q in qs:
        run1.TODAY = q["asof"]  # graph_routes reads the date from run 1's module constant
        t = time.perf_counter()
        rs = run1.graph_routes(conn, q["work"], q["owned_ids"])
        buy = [] if rs else unlocks(conn, q["work"], q["owned_ids"], dt.date.fromisoformat(q["asof"]))
        out[q["id"]] = {"work": q["work"], "title": q["title"], "set": q["set"], "asof": q["asof"],
                        "seconds": time.perf_counter() - t, "playable_now": bool(rs),
                        "routes": [{k: r[k] for k in ("how", "via", "via_id", "device", "device_id", "release",
                                                      "release_key", "release_kind", "chain", "chain_kinds", "hop",
                                                      "sources")} for r in rs],
                        "if_not_what_to_buy": [{"buy": k, "routes": n} for k, n in buy]}
    run1.TODAY = TODAY
    (HERE / "graph_answers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n",
                                             encoding="utf-8", newline="\n")
    print(f"wrote graph_answers.json ({len(out)})", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(HERE))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("draw", "wikidata", "build", "hashes", "parse", "graph"):
        sub.add_parser(c)
    p = sub.add_parser("ask")
    p.add_argument("--arm", required=True, choices=["claude-alone", "claude-web", "claude-relate", "gpt-alone", "gpt-web"])
    p.add_argument("--ids", default="")
    p.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    return {"draw": draw, "wikidata": wikidata, "build": build, "hashes": hashes, "ask": ask, "parse": parse,
            "graph": graph}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())

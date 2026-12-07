"""Agents eval, run 3: run 2's protocol on new games (seed 20261209), plus a list stratum. See PLAN.md.

    python -I eval/agents3/run.py draw          # draw.json: seeded "today" sample + 10 game lists from VGHF rows (no graph)
    python -I eval/agents3/run.py wikidata      # sources/wikidata.json: label, P577, P400 of the drawn QIDs (wording; cached)
    python -I eval/agents3/run.py build         # questions.json from draw.json + descriptors.py + dated.py (frozen)
    python -I eval/agents3/run.py hashes        # sha256 of PLAN.md and questions.json, LF line endings
    python -I eval/agents3/run.py ask --arm claude-alone [--ids t01,d01,l01] [--limit N]
    python -I eval/agents3/run.py parse         # parsed.json: the final JSON block of every answer (lists: per game)
    python -I eval/agents3/run.py graph [--out graph_answers_before.json]   # the CLI's route walk / my_list, as of each date

Run 2's code is imported, not copied (eval/agents2/run.py: prompts, owned sets, quotas, ask loop; through it run 1's
commands, event parsing and final-JSON parser). This file adds only the new seed and exclusions, the list stratum
(draw, prompt, parse, graph) and points run 2's ask loop at this folder. Arms are run 2's; gemini-alone and
gemini-search stay reserved (PLAN.md).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import json
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN1_DIR = ROOT / "eval" / "agents"
RUN2_DIR = ROOT / "eval" / "agents2"
RAW = HERE / "raw"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


run2 = _load("run2", RUN2_DIR / "run.py")  # imports run 1 (eval/agents/run.py) as `run`
run1 = run2.run1
dated2 = _load("dated2", RUN2_DIR / "dated.py")  # run 2's dated owned sets

SEED = 20261209
TODAY = "2026-12-09"
TODAY_TEXT = "December 9, 2026"

OWNED_TODAY = run2.OWNED_TODAY  # run 2's eight owned sets, unchanged
TODAY_QUOTA = run2.TODAY_QUOTA  # run 2's strata sizes: sheet x the study's 2023 label (30 games)
N_LISTS = 10
LIST_SIZES = (5, 8)  # each list's length is drawn uniformly from 5..8; ceil(n/2) study-Y rows, the rest study-N

PROMPT_TODAY = run2.PROMPT_TODAY  # run 1's prompt, verbatim
PROMPT_ASOF = run2.PROMPT_ASOF  # run 2's dated prompt, verbatim

PROMPT_LIST = """Today is {date}. I live in the United States. I own {owned}. I do not own a copy of any of the games \
below.

Of these {n} games, which can I legally play on what I own, today?
{games}

Count only ways that are official and available today: buying it digitally from an official store for a device I own \
(it can be the game itself, or a collection, remaster or port that contains the same game; backward compatibility \
counts if the product runs on my device), or a subscription I already have that includes it. Do not count \
second-hand copies, ROMs or unofficial emulators. A remake that is a different game does not count. Then, for the \
games I cannot play on what I own, say which single purchase (a console or PC, or a subscription tier) would let me \
play the most of them, and which of them it would open.

Answer briefly, then end your reply with exactly one JSON block in this format:
```json
{{"games": [{{"n": 1, "playable_now": true, "routes": [{{"how": "buy|subscription|own copy/backward compat", \
"product": "...", "platform_or_service": "..."}}]}}], "best_purchase": {{"buy": "...", "opens": [2, 5]}}}}
```
Give one entry in "games" for each game, in the list's order ("n" is its number). "playable_now" is true if at least \
one route exists on what I own (buying the game counts); leave its "routes" empty if there are none. "opens" lists the \
numbers of the games I cannot play now that the purchase would let me play. Set "best_purchase" to null if I can \
already play every game."""


def norm_title(t: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", (t or "").casefold())


def excluded() -> tuple[set[str], set[str]]:
    """Every work QID and title asked in run 1 or run 2 (any kind of question): none may appear in run 3."""
    works, titles = set(), set()
    for f, keys in ((RUN1_DIR / "questions.json", ("title",)), (RUN2_DIR / "questions.json", ("title", "vghf_title"))):
        for q in json.loads(f.read_text(encoding="utf-8"))["questions"]:
            works.add(q["work"])
            titles.update(norm_title(q[k]) for k in keys if q.get(k))
    return works, titles


# ---------------------------------------------------------------------------------------------------------------
# draw: "today" sample (run 2's strata) and the list stratum, from the VGHF study rows only (labels.csv: sheet, row,
# title, the study's 2023 label and the row's Wikidata QID via MobyGames ID P11688 / P1933). No graph query.

def draw(_a) -> int:
    out = HERE / "draw.json"
    if out.exists():
        print(f"{out} exists: the draw is pre-registered; delete it by hand to redo", file=sys.stderr)
        return 1
    ex_works, ex_titles = excluded()
    rows = list(csv.DictReader((ROOT / "data/sources/vghf/labels.csv").open(encoding="utf-8")))
    pool: dict[tuple, list[dict]] = {}
    seen_w: set[str] = set()
    seen_t: set[str] = set()
    for r in rows:  # file order; a QID (or a title) on two sheets stays with its first row
        w, t = r["work"], norm_title(r["title"])
        if not w or r["work_flag"] or r["work_via"] not in ("P11688", "P1933"):
            continue
        if w in ex_works or t in ex_titles or w in seen_w or t in seen_t:
            continue
        seen_w.add(w)
        seen_t.add(t)
        pool.setdefault((r["sheet"], r["available"]), []).append(r)

    def pick(r: dict, label: str) -> dict:
        return {"work": r["work"], "vghf_sheet": r["sheet"], "vghf_row": int(r["row"]), "vghf_title": r["title"],
                "vghf_year": r["year"], "vghf_2023": label}

    rng = random.Random(SEED)
    chosen = []
    for sheet, (ny, nn) in TODAY_QUOTA.items():  # run 2's draw, unchanged
        for label, n in (("Y", ny), ("N", nn)):
            cand = sorted(pool[(sheet, label)], key=lambda r: int(r["row"]))
            for r in rng.sample(cand, n):
                chosen.append(pick(r, label))
    rng.shuffle(chosen)
    sets = list(OWNED_TODAY)
    cycle = (sets * (len(chosen) // len(sets) + 1))[:len(chosen)]
    rng.shuffle(cycle)
    for c, s in zip(chosen, cycle):
        c["set"] = s

    # lists: every sheet pooled, by the study's label; no game twice in run 3
    used = {c["work"] for c in chosen}
    by_label = {lab: sorted((r for (sh, l), rs in pool.items() if l == lab for r in rs if r["work"] not in used),
                            key=lambda r: (r["sheet"], int(r["row"]))) for lab in ("Y", "N")}
    list_sets = sets + rng.sample(sets, N_LISTS - len(sets))
    rng.shuffle(list_sets)
    lists = []
    for i in range(N_LISTS):
        n = rng.randint(*LIST_SIZES)
        ny = (n + 1) // 2
        games = [pick(r, "Y") for r in rng.sample(by_label["Y"], ny)] + \
                [pick(r, "N") for r in rng.sample(by_label["N"], n - ny)]
        rng.shuffle(games)
        for g in games:
            by_label[g["vghf_2023"]] = [r for r in by_label[g["vghf_2023"]] if r["work"] != g["work"]]
        lists.append({"set": list_sets[i], "games": games})
    write_json(out, {"seed": SEED, "pool": {f"{k[0]}/{k[1]}": len(v) for k, v in sorted(pool.items())},
                     "excluded_works": sorted(ex_works), "excluded_titles": len(ex_titles),
                     "draw": chosen, "lists": lists})
    print(f"wrote {out} ({len(chosen)} games, {N_LISTS} lists, {sum(len(x['games']) for x in lists)} list games)",
          file=sys.stderr)
    return 0


def drawn_qids() -> list[str]:
    d = json.loads((HERE / "draw.json").read_text(encoding="utf-8"))
    return [c["work"] for c in d["draw"]] + [g["work"] for x in d["lists"] for g in x["games"]]


def wikidata(_a) -> int:
    """Label, publication dates (with platform qualifiers) and platforms of each drawn QID: wording only. Cached: an
    existing sources/wikidata.json is not fetched again."""
    out_p = HERE / "sources" / "wikidata.json"
    if out_p.exists():
        print(f"{out_p} exists (cached)", file=sys.stderr)
        return 0
    hdr = {"User-Agent": "eval-research-script/0.1"}

    def get(ids: list[str], props: str) -> dict:
        ents = {}
        for i in range(0, len(ids), 50):
            u = ("https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&languages=en|mul&props=" + props
                 + "&ids=" + "|".join(ids[i:i + 50]))
            ents.update(json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=hdr), timeout=60).read())
                        ["entities"])
        return ents

    qids = drawn_qids()
    ents = get(qids, "labels|descriptions|claims|sitelinks")

    def label(e: dict) -> str | None:  # many items keep their name only in the language-neutral "mul" label
        ls = e.get("labels", {})
        return (ls.get("en") or ls.get("mul") or {}).get("value")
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
        out[q] = {"label": label(e),
                  "description": e.get("descriptions", {}).get("en", {}).get("value"),
                  "enwiki": e.get("sitelinks", {}).get("enwiki", {}).get("title"),
                  "P577": sorted(dates, key=lambda x: x["time"]), "P400": ps}
    names = {k: label(v) or k for k, v in get(sorted(plats), "labels").items()}
    for v in out.values():
        v["P400"] = [names.get(p, p) for p in v["P400"]]
        for x in v["P577"]:
            x["platforms"] = [names.get(p, p) for p in x["platforms"]]
            x["places"] = [names.get(p, p) for p in x["places"]]
    out_p.parent.mkdir(exist_ok=True)
    write_json(out_p, {"fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "items": out})
    print(f"wrote {out_p} ({len(out)})", file=sys.stderr)
    return 0


# ---------------------------------------------------------------------------------------------------------------
# build: questions.json (today t01.., dated d01.., lists l01..)

def list_prompt(owned: str, games: list[dict]) -> str:
    lines = "\n".join(f'{i}. "{g["title"]}" (first released {g["year"]} on {g["platforms"]})'
                      for i, g in enumerate(games, 1))
    return PROMPT_LIST.format(date=TODAY_TEXT, owned=owned, n=len(games), games=lines)


def build(_a) -> int:
    out = HERE / "questions.json"
    if out.exists():
        print(f"{out} exists: the question list is pre-registered; delete it by hand to redo", file=sys.stderr)
        return 1
    from descriptors import DESCRIPTORS  # hand-checked wording (title, year, original platforms) per drawn QID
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
    for i, x in enumerate(d["lists"], 1):
        ids, words = OWNED_TODAY[x["set"]]
        games = []
        for g in x["games"]:
            title, year, where, why = DESCRIPTORS[g["work"]]
            games.append({**g, "title": title, "year": year, "platforms": where, "wording_source": why})
        qs.append({"id": f"l{i:02d}", "kind": "list", "asof": TODAY, "work": [g["work"] for g in games],
                   "set": x["set"], "games": games, "owned_ids": ids, "owned_text": words,
                   "prompt": list_prompt(words, games)})
    # no game twice in run 3 (lists and "today" are disjoint by the draw; dated games are hand-picked), and none
    # from run 1 or run 2, by QID or title
    ex_works, ex_titles = excluded()
    singles = [(q["work"], q["title"]) for q in qs if q["kind"] == "today"]
    singles += [(g["work"], g["title"]) for q in qs if q["kind"] == "list" for g in q["games"]]
    dated_works = {(q["work"], q["title"]) for q in qs if q["kind"] == "dated"}
    allw = singles + sorted(dated_works)
    assert len({w for w, _ in allw}) == len(allw), "a work appears twice in run 3"
    assert len({norm_title(t) for _, t in allw}) == len(allw), "a title appears twice in run 3"
    clash = {w for w, _ in allw} & ex_works | {norm_title(t) for _, t in allw} & ex_titles
    assert not clash, clash
    write_json(out, {"seed": SEED, "date": TODAY, "questions": qs})
    print(f"wrote {out} ({len(qs)} questions)", file=sys.stderr)
    return 0


def hashes(_a) -> int:
    for f in ("PLAN.md", "questions.json"):
        print(f"{f} sha256 (LF) {run2.sha_lf(HERE / f)}")
    return 0


write_json = run2.write_json


# ---------------------------------------------------------------------------------------------------------------
# ask: run 2's loop (run 1's commands and event parsing), pointed at this folder

def ask(a) -> int:
    run2.HERE, run2.RAW = HERE, RAW
    return run2.ask(a)


def parse(_a) -> int:
    out = {}
    for f in sorted(RAW.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            j = run1.final_json(r["answer"])
            row = {"json": j, "seconds": r["seconds"], "tool_calls": r["tool_calls"],
                   "tools_used": sorted({c["name"] for c in r["calls"]}), "model": r["model"]}
            if r.get("kind") == "list":
                n = len(r["work"])
                said: list = [None] * n
                games = j.get("games") if isinstance(j, dict) else None
                for k, g in enumerate(games if isinstance(games, list) else []):
                    if not isinstance(g, dict):
                        continue
                    idx = g.get("n") if isinstance(g.get("n"), int) else k + 1  # "n" if given, else list order
                    if 1 <= idx <= n and isinstance(g.get("playable_now"), bool):
                        said[idx - 1] = g["playable_now"]
                bp = j.get("best_purchase") if isinstance(j, dict) else None
                row.update(parsed=all(isinstance(s, bool) for s in said), said_playable=said,
                           best_purchase=bp if isinstance(bp, dict) or bp is None else {"buy": str(bp)})
            else:
                s = j.get("playable_then", j.get("playable_now")) if isinstance(j, dict) else None
                row.update(parsed=isinstance(s, bool), said_playable=s if isinstance(s, bool) else None)
            out.setdefault(r["arm"], {})[r["id"]] = row
    write_json(HERE / "parsed.json", out)
    for arm, d in out.items():
        print(f"{arm}: {len(d)} answers, {sum(x['parsed'] for x in d.values())} fully parsed", file=sys.stderr)
    return 0


def graph(a) -> int:
    """Our own answer to every question, as of the question's date: run 1's route walk per game (as run 2), and for
    a list the CLI's my_list (the MCP server's what_opens_my_list) for the best purchase. Not run until the
    data-coverage push is committed (PLAN.md). graph-before: the same command, run from a git worktree of the
    pre-push commit with this folder copied in, `--out graph_answers_before.json` (PLAN.md)."""
    from playable.cli import my_list, unlocks
    conn = run1._conn()
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]
    keep = ("how", "via", "via_id", "device", "device_id", "release", "release_key", "release_kind", "chain",
            "chain_kinds", "hop", "sources")
    out, today0 = {}, run1.TODAY
    for q in qs:
        run1.TODAY = q["asof"]  # graph_routes reads the date from run 1's module constant
        asof = dt.date.fromisoformat(q["asof"])
        t = time.perf_counter()
        if q["kind"] == "list":
            per = []
            for g in q["games"]:
                rs = run1.graph_routes(conn, g["work"], q["owned_ids"])
                per.append({"work": g["work"], "title": g["title"], "playable_now": bool(rs),
                            "routes": [{k: r[k] for k in keep} for r in rs]})
            ml = my_list(conn, q["work"], q["owned_ids"], asof)
            out[q["id"]] = {"set": q["set"], "asof": q["asof"], "seconds": time.perf_counter() - t, "games": per,
                            "my_list": ml, "best_purchase": ml["ranked"][0] if ml["ranked"] else None}
            continue
        rs = run1.graph_routes(conn, q["work"], q["owned_ids"])
        buy = [] if rs else unlocks(conn, q["work"], q["owned_ids"], asof)
        out[q["id"]] = {"work": q["work"], "title": q["title"], "set": q["set"], "asof": q["asof"],
                        "seconds": time.perf_counter() - t, "playable_now": bool(rs),
                        "routes": [{k: r[k] for k in keep} for r in rs],
                        "if_not_what_to_buy": [{"buy": k, "routes": n} for k, n in buy]}
    run1.TODAY = today0
    (HERE / a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n",
                                             encoding="utf-8", newline="\n")
    print(f"wrote {a.out} ({len(out)}) from {ROOT}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(HERE))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("draw", "wikidata", "build", "hashes", "parse"):
        sub.add_parser(c)
    sub.add_parser("graph").add_argument("--out", default="graph_answers.json")
    p = sub.add_parser("ask")
    p.add_argument("--arm", required=True, choices=["claude-alone", "claude-web", "claude-relate", "gpt-alone", "gpt-web"])
    p.add_argument("--ids", default="")
    p.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    return {"draw": draw, "wikidata": wikidata, "build": build, "hashes": hashes, "ask": ask, "parse": parse,
            "graph": graph}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())

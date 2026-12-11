"""Run 6 adjudication (a thin copy of run 5's adjudicate.py: folder and date changed only), written down as rules so every call is visible and re-runnable (run 2's design).

    python -I eval/agents5/adjudicate.py      # truth.json + adjudication.md + scores.json; stops on any unjudged claim

Truth (truth.py: T) is per question ("t01".., "d01"..) and per list game ("l01.4" = list l01, game 4): the true
routes, each with the source the grader read, whether the game was playable on the owned set on the question's date
(None = the only candidate route is disputed: left out of yes/no), and ordered rules that classify each claimed
route ("how | product | platform_or_service", lower-cased; for the graph arms "how | release | via on device"). The
first matching rule wins; a claim no rule matches stops the script. Best purchases (truth.py: BP) are judged per
list: every single purchase's count of truly locked games it opens, the maximal ones, and ordered rules that map
each arm's named purchase to one purchase key (a name covering two products maps to the weaker one, PLAN.md).

Rule kinds: ("hit", [route ids]) / ("wrong", category, why) / ("disputed", why).
Wrong categories (run 2's): nonexistent, delisted, wrong platform, not in that subscription/tier, not the same game,
illegal/unofficial, not owned, wrong date (existed only before or only after the question's date).
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from truth import BP, HEAD, T  # noqa: E402

ARMS = ["graph", "claude-relate", "claude-web", "gpt-web",
        "gemini-alone", "gemini-search"]
GRAPH_ARMS = {"graph": "graph_answers.json"}


def load():
    qs = {q["id"]: q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]}
    parsed = json.loads((HERE / "parsed.json").read_text(encoding="utf-8"))
    graphs = {a: json.loads((HERE / f).read_text(encoding="utf-8")) for a, f in GRAPH_ARMS.items()
              if (HERE / f).exists()}
    return qs, parsed, graphs


def keys(qs: dict) -> list[tuple[str, str, int]]:
    """(truth key, question id, list game number or 0) for every scored item."""
    out = []
    for qid, q in qs.items():
        if q["kind"] == "list":
            out += [(f"{qid}.{n}", qid, n) for n in range(1, len(q["games"]) + 1)]
        else:
            out.append((qid, qid, 0))
    return out


def graph_route(r: dict) -> str:
    return f"{r['how']} | {r['release']} | {r['via']} on {r['device']}"


def list_entry(j, n: int):
    """The model's entry for list game n, found as run.py parse finds it ("n" if given, else list order)."""
    games = j.get("games") if isinstance(j, dict) else None
    hit = None
    for k, g in enumerate(games if isinstance(games, list) else []):
        if isinstance(g, dict) and ((g.get("n") if isinstance(g.get("n"), int) else k + 1) == n):
            hit = g
    return hit


def claims(arm: str, qid: str, n: int, parsed: dict, graphs: dict, drop_unchecked: bool = False):
    """(claims, said_playable, no_answer), or None when the arm has not answered."""
    if arm in GRAPH_ARMS:
        g = graphs.get(arm, {}).get(qid)
        if g is None:
            return None
        x = g["games"][n - 1] if n else g
        rs = [r for r in x["routes"] if not (drop_unchecked and "not checked" in r["how"])]
        said = bool(rs) if drop_unchecked else x["playable_now"]
        return [graph_route(r) for r in rs], said, False
    p = parsed.get(arm, {}).get(qid)
    if p is None:
        return None
    if n:
        said = p["said_playable"][n - 1]
        e = list_entry(p["json"], n)
        rs = (e or {}).get("routes") or []
        no_answer = not isinstance(said, bool)
    else:
        if not p["parsed"]:
            return [], None, True
        rs, said, no_answer = p["json"].get("routes") or [], p["said_playable"], False
    out = [" | ".join(str(x.get(k) or "") for k in ("how", "product", "platform_or_service"))
           for x in rs if isinstance(x, dict)]
    return out, (said if isinstance(said, bool) else None), no_answer


def judge(t: dict, cl: list[str], key: str, arm: str, bad: list) -> dict:
    c = {"matched": [], "wrong": [], "disputed": [], "calls": []}
    for s in cl:
        low = s.lower()
        for rx, verdict in t["rules"]:
            if re.search(rx, low):
                break
        else:
            bad.append((key, arm, s))
            continue
        c["calls"].append({"claim": s, "verdict": verdict[0], "detail": verdict[1:]})
        if verdict[0] == "hit":
            c["matched"] += [r for r in verdict[1] if r not in c["matched"]]
        elif verdict[0] == "wrong":
            c["wrong"].append({"claim": s, "category": verdict[1], "why": verdict[2]})
        else:
            c["disputed"].append({"claim": s, "why": verdict[1]})
    return c


def adjudicate(qs, parsed, graphs, drop_unchecked=False):
    out, bad, pending = {}, [], []
    for key, qid, n in keys(qs):
        if key not in T:
            pending.append(key)
            continue
        t = T[key]
        entry = {"playable_now": t["playable"], "routes": t["routes"], "note": t.get("note", ""), "claims": {}}
        for arm in ARMS:
            got = claims(arm, qid, n, parsed, graphs, drop_unchecked)
            if got is None:
                continue
            cl, said, no_answer = got
            c = judge(t, cl, key, arm, bad)
            entry["claims"][arm] = {"said_playable": said, "no_answer": no_answer, **c}
        out[key] = entry
    bp = {}
    for lid, b in BP.items():
        bp[lid] = {"counts": b["counts"], "best": b["best"], "note": b.get("note", ""), "arms": {}}
        for arm in ARMS:
            if arm in GRAPH_ARMS:
                g = graphs.get(arm, {}).get(lid)
                if g is None:
                    continue
                named = g["best_purchase"]["buy"] if g["best_purchase"] else None
            else:
                p = parsed.get(arm, {}).get(lid)
                if p is None:
                    continue
                named = (p["best_purchase"] or {}).get("buy") if isinstance(p["best_purchase"], dict) else None
            s = "none" if named is None else str(named).lower()
            for rx, k in b["rules"]:
                if re.search(rx, s):
                    break
            else:
                bad.append((lid, arm, f"best purchase: {named}"))
                continue
            bp[lid]["arms"][arm] = {"named": named, "as": k, "right": k in b["best"]}
    return out, bp, bad, pending


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    qs, parsed, graphs = load()
    out, bp, bad, pending = adjudicate(qs, parsed, graphs)
    if bad:
        for b in bad:
            print("UNJUDGED", *b)
        return 1
    (HERE / "truth.json").write_text(json.dumps({"items": out, "best_purchase": bp}, indent=1, ensure_ascii=False)
                                     + "\n", encoding="utf-8", newline="\n")
    print(f"wrote truth.json ({len(out)} items; not yet adjudicated: {', '.join(pending) or 'none'})")
    write_md(out, bp, qs)
    sens_out, _, _, _ = adjudicate(qs, parsed, graphs, drop_unchecked=True)
    score(out, bp, qs, parsed, graphs, sens_out)
    return 0


def write_md(out: dict, bp: dict, qs: dict) -> None:
    L = [HEAD.rstrip(), ""]
    for key, t in out.items():
        qid, _, n = key.partition(".")
        q = qs[qid]
        pl = {True: "playable", False: "not playable", None: "undetermined (only route disputed)"}[t["playable_now"]]
        if n:
            g = q["games"][int(n) - 1]
            if n == "1":
                L += [f"## List {qid} - owned: {q['owned_text']}", ""]
            L += [f"### {key} {g['title']} ({g['year']}, {g['platforms']}), today (2026-12-11)", "",
                  f"**Truth: {pl}.** VGHF {g['vghf_sheet']} row {g['vghf_row']}, 2023 label {g['vghf_2023']}.", ""]
        else:
            when = "today (2026-12-11)" if q["kind"] == "today" else f"on {q['asof']}"
            L += [f"### {qid} {q['title']} ({q['year']}, {q['platforms']}), {when} - owned: {q['owned_text']}", "",
                  f"**Truth: {pl}.**" + (f" Event: {q['event']}." if q["kind"] == "dated" else
                                           f" VGHF {q['vghf_sheet']} row {q['vghf_row']}, 2023 label {q['vghf_2023']}."),
                  ""]
        for rid, d in t["routes"].items():
            L.append(f"- `{rid}`: {d}")
        if t["note"]:
            L += ["", f"Note: {t['note']}"]
        L += ["", "| Arm | said playable | claim (how / product / platform) | verdict |", "|---|---|---|---|"]
        for arm, c in t["claims"].items():
            said = "no answer" if c["no_answer"] else str(c["said_playable"]).lower()
            if not c["calls"]:
                L.append(f"| {arm} | {said} | (no routes) | |")
            for i, call in enumerate(c["calls"]):
                v = call["verdict"]
                det = (", ".join(call["detail"][0]) if v == "hit" else
                       f"{call['detail'][0]}: {call['detail'][1]}" if v == "wrong" else call["detail"][0])
                claim = call["claim"].replace("|", "/")
                L.append(f"| {arm if i == 0 else ''} | {said if i == 0 else ''} | {claim} | **{v}** {det} |")
        L.append("")
        if n and int(n) == len(q["games"]) and qid in bp:
            b = bp[qid]
            cnt = ", ".join(f"{k} {v}" for k, v in b["counts"].items())
            L += [f"#### {qid} best single purchase", "", f"Opens (truly locked games): {cnt}. "
                  f"**Right: {' / '.join(b['best'])}.**", ""]
            if b["note"]:
                L += [f"Note: {b['note']}", ""]
            L += ["| Arm | named | graded as | right |", "|---|---|---|---|"]
            for arm, a in b["arms"].items():
                L.append(f"| {arm} | {str(a['named']).replace('|', '/')} | {a['as']} | {'yes' if a['right'] else 'no'} |")
            L.append("")
    (HERE / "adjudication.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("wrote adjudication.md")


def rows_for(out: dict, qs: dict, parsed: dict, graphs: dict) -> dict[str, list[dict]]:
    rows: dict[str, list[dict]] = {}
    for key, t in out.items():
        qid, _, n = key.partition(".")
        n_truth = len(t["routes"])
        for arm, c in t["claims"].items():
            if arm in GRAPH_ARMS:
                secs, calls = graphs[arm][qid]["seconds"], 0
            else:
                secs, calls = parsed[arm][qid]["seconds"], parsed[arm][qid]["tool_calls"]
            rows.setdefault(arm, []).append({
                "id": key, "q": qid, "kind": qs[qid]["kind"],
                "yesno": None if t["playable_now"] is None else c["said_playable"] is t["playable_now"],
                "no_answer": c["no_answer"], "recall": len(c["matched"]) / n_truth if n_truth else None,
                "hits": len(c["matched"]), "n_truth": n_truth, "wrong": len(c["wrong"]),
                "wrong_categories": [w["category"] for w in c["wrong"]],
                "claimed": len(c["matched"]) + len(c["wrong"]) + len(c["disputed"]),
                "fully_right": (t["playable_now"] is not None and c["said_playable"] is t["playable_now"]
                                and not c["wrong"] and (not t["playable_now"] or len(c["matched"]) > 0)),
                "seconds": secs, "tool_calls": calls})
    return rows


def summ(rs):
    if not rs:
        return None
    yn = [r["yesno"] for r in rs if r["yesno"] is not None]
    rec = [r for r in rs if r["recall"] is not None]
    cats: dict[str, int] = {}
    for r in rs:
        for k in r["wrong_categories"]:
            cats[k] = cats.get(k, 0) + 1
    return {"n": len(rs), "yesno_n": len(yn), "yesno_correct": sum(yn), "recall_n": len(rec),
            "route_recall": statistics.mean(r["recall"] for r in rec) if rec else None,
            "routes_found": sum(r["hits"] for r in rec), "routes_true": sum(r["n_truth"] for r in rec),
            "answers_with_a_wrong_route": sum(r["wrong"] > 0 for r in rs),
            "wrong_routes": sum(r["wrong"] for r in rs), "claimed_routes": sum(r["claimed"] for r in rs),
            "wrong_by_category": cats, "no_answer": sum(r["no_answer"] for r in rs),
            "fully_right": sum(r["fully_right"] for r in rs),
            "median_seconds": statistics.median(r["seconds"] for r in rs),
            "median_tool_calls": statistics.median(r["tool_calls"] for r in rs)}


def summarize(rows: dict, qs: dict, bp: dict) -> dict:
    pairs: dict[str, list[str]] = {}
    for qid, q in qs.items():
        if q["kind"] == "dated":
            pairs.setdefault(q["work"], []).append(qid)
    summary = {}
    for arm, rs in rows.items():
        single = [r for r in rs if r["kind"] != "list"]
        lst = [r for r in rs if r["kind"] == "list"]
        by = {r["id"]: r for r in single}
        ev = [ids for ids in pairs.values() if all(i in by and by[i]["yesno"] is not None for i in ids)]
        lists = {}
        for lid in sorted({r["q"] for r in lst}):
            g = [r for r in lst if r["q"] == lid]
            b = bp.get(lid, {}).get("arms", {}).get(arm)
            lists[lid] = {"yesno": [sum(r["yesno"] for r in g if r["yesno"] is not None),
                                    sum(r["yesno"] is not None for r in g)],
                          "purchase_right": b["right"] if b else None, "purchase_as": b["as"] if b else None,
                          "fully_right": bool(b and b["right"] and all(r["yesno"] for r in g if r["yesno"] is not None)),
                          # PLAN.md's definition (run 6's primary outcome): also no wrong route named in the list
                          "fully_right_plan": bool(b and b["right"] and all(r["yesno"] for r in g if r["yesno"] is not None)
                                                   and not any(r["wrong"] for r in g))}
        summary[arm] = {"all": summ(single), "today": summ([r for r in single if r["kind"] == "today"]),
                        "dated": summ([r for r in single if r["kind"] == "dated"]),
                        "events_all_dates_right": [sum(all(by[i]["yesno"] for i in ids) for ids in ev), len(ev)],
                        "list_games": summ(lst),
                        "lists": {"purchase_right": [sum(bool(x["purchase_right"]) for x in lists.values()), len(lists)],
                                  "fully_right": [sum(x["fully_right"] for x in lists.values()), len(lists)],
                                  "fully_right_plan": [sum(x["fully_right_plan"] for x in lists.values()), len(lists)],
                                  "per_list": lists}}
    return summary


def score(out: dict, bp: dict, qs: dict, parsed: dict, graphs: dict, sens_out: dict) -> None:
    """Run 3's metrics on the 55 single questions (all, today, dated), the list stratum separately, and the
    not-pre-registered sensitivity (graph arms with "buy (listing not checked)" routes removed)."""
    rows = rows_for(out, qs, parsed, graphs)
    summary = summarize(rows, qs, bp)
    srows = rows_for(sens_out, qs, parsed, graphs)
    ssum = summarize({a: srows[a] for a in ("graph", "graph-before", "claude-relate") if a in srows}, qs, bp)
    (HERE / "scores.json").write_text(json.dumps({
        "summary": summary, "rows": rows,
        "sensitivity_not_preregistered": {
            "what": "graph and graph-before with every 'buy (listing not checked)' route removed (a game left with no "
                    "route counts as 'not playable'); claude-relate never repeated such a route, so it is unchanged",
            "summary": ssum}}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("\n| Arm | set | yes/no correct | route recall | true routes found | answers with a wrong route | "
          "wrong / claimed | fully right | no answer | median s | median tool calls |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for arm, s in summary.items():
        for part in ("all", "today", "dated", "list_games"):
            x = s[part]
            if not x:
                continue
            rr = "-" if x["route_recall"] is None else f"{x['route_recall']:.0%}"
            print(f"| {arm} | {part} | {x['yesno_correct']}/{x['yesno_n']} | {rr} | {x['routes_found']}/{x['routes_true']} | "
                  f"{x['answers_with_a_wrong_route']} | {x['wrong_routes']}/{x['claimed_routes']} | {x['fully_right']}/{x['n']} | "
                  f"{x['no_answer']} | {x['median_seconds']:.1f} | {x['median_tool_calls']:g} |")
    print()
    for arm, s in summary.items():
        e, l = s["events_all_dates_right"], s["lists"]
        print(f"{arm}: list purchase right {l['purchase_right'][0]}/{l['purchase_right'][1]}; lists fully right "
              f"(PLAN.md: also no wrong route) {l['fully_right_plan'][0]}/{l['fully_right_plan'][1]}; (run 5's code: "
              f"yes/no and purchase only) {l['fully_right'][0]}/{l['fully_right'][1]}; "
              f"wrong by category {s['list_games']['wrong_by_category']}")
    print("\nper list: yes/no right / scored, purchase (as graded)")
    for arm, s in summary.items():
        print(arm, " ".join(f"{lid}:{v['yesno'][0]}/{v['yesno'][1]}{'+' if v['purchase_right'] else '-'}({v['purchase_as']})"
                            for lid, v in s["lists"]["per_list"].items()))
    print("\nSENSITIVITY (not pre-registered): 'buy (listing not checked)' routes removed")
    for arm, s in ssum.items():
        for part in ("list_games",):
            x = s[part]
            if not x:
                continue
            rr = "-" if x["route_recall"] is None else f"{x['route_recall']:.0%}"
            print(f"  {arm} {part}: yes/no {x['yesno_correct']}/{x['yesno_n']}, recall {rr}, "
                  f"wrong {x['wrong_routes']}/{x['claimed_routes']}, fully right {x['fully_right']}/{x['n']}")


if __name__ == "__main__":
    sys.exit(main())

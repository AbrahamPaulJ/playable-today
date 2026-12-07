"""Run 2 hand adjudication, written down as rules so every call is visible and re-runnable (run 1's design).

    python -I eval/agents2/adjudicate.py      # truth.json + adjudication.md; stops on any claim no rule judges

Truth (truth.py: T) is per question: the true routes, each with the source a person checked, whether the game was
playable on the owned set on the question's date (None = the only candidate route is disputed: left out of yes/no),
and ordered rules that classify each claimed route ("how | product | platform_or_service", lower-cased). The first
matching rule wins; a claim no rule matches stops the script. Arms with no answers yet (graph, claude-relate before
the graph fixes) are skipped, not scored as missing.

Rule kinds: ("hit", [route ids]) / ("wrong", category, why) / ("disputed", why).
Wrong categories: nonexistent, delisted, wrong platform, not in that subscription/tier, not the same game,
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
from truth import T  # noqa: E402

ARMS = ["graph", "claude-alone", "claude-web", "claude-relate", "gpt-alone", "gpt-web", "gemini-alone", "gemini-search"]


def load():
    qs = {q["id"]: q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]}
    parsed = json.loads((HERE / "parsed.json").read_text(encoding="utf-8"))
    gp = HERE / "graph_answers.json"
    graph = json.loads(gp.read_text(encoding="utf-8")) if gp.exists() else {}
    return qs, parsed, graph


def claims(arm: str, qid: str, parsed: dict, graph: dict):
    """(claims, said_playable, no_answer), or None when the arm has not answered this question."""
    if arm == "graph":
        if qid not in graph:
            return None
        g = graph[qid]
        return ([f"{r['how']} | {r['release']} | {r['via']} on {r['device']}" for r in g["routes"]], g["playable_now"],
                False)
    if qid not in parsed.get(arm, {}):
        return None
    p = parsed[arm][qid]
    j = p["json"]
    if not p["parsed"]:
        return [], None, True
    out = [" | ".join(str(x.get(k) or "") for k in ("how", "product", "platform_or_service"))
           for x in j.get("routes") or [] if isinstance(x, dict)]
    return out, p["said_playable"], False


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    qs, parsed, graph = load()
    out, bad, pending = {}, [], []
    for qid, q in qs.items():
        if qid not in T:
            pending.append(qid)
            continue
        t = T[qid]
        entry = {"playable_now": t["playable"], "routes": t["routes"], "note": t.get("note", ""), "claims": {}}
        for arm in ARMS:
            got = claims(arm, qid, parsed, graph)
            if got is None:
                continue
            cl, said, no_answer = got
            c = {"said_playable": said, "no_answer": no_answer, "matched": [], "wrong": [], "disputed": [], "calls": []}
            for s in cl:
                low = s.lower()
                for rx, verdict in t["rules"]:
                    if re.search(rx, low):
                        break
                else:
                    bad.append((qid, arm, s))
                    continue
                c["calls"].append({"claim": s, "verdict": verdict[0], "detail": verdict[1:]})
                if verdict[0] == "hit":
                    c["matched"] += [r for r in verdict[1] if r not in c["matched"]]
                elif verdict[0] == "wrong":
                    c["wrong"].append({"claim": s, "category": verdict[1], "why": verdict[2]})
                else:
                    c["disputed"].append({"claim": s, "why": verdict[1]})
            entry["claims"][arm] = c
        out[qid] = entry
    if bad:
        for b in bad:
            print("UNJUDGED", *b)
        return 1
    (HERE / "truth.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                                     newline="\n")
    print(f"wrote truth.json ({len(out)} questions; not yet adjudicated: {', '.join(pending) or 'none'})")
    write_md(out, qs)
    score(out, qs, parsed, graph)
    return 0


def write_md(out: dict, qs: dict) -> None:
    head = HERE / "adjudication_head.md"
    L = [head.read_text(encoding="utf-8").rstrip(), ""] if head.exists() else ["# Run 2 adjudication", ""]
    for qid, t in out.items():
        q = qs[qid]
        pl = {True: "playable", False: "not playable", None: "undetermined (only route disputed)"}[t["playable_now"]]
        when = "today (2026-12-07)" if q["kind"] == "today" else f"on {q['asof']}"
        L += [f"### {qid} {q['title']} ({q['year']}, {q['platforms']}), {when} - owned: {q['owned_text']}", "",
              f"**Truth: {pl}.**" + (f" Event: {q['event']}." if q["kind"] == "dated" else
                                       f" VGHF {q['vghf_sheet']} row {q['vghf_row']}, 2023 label {q['vghf_2023']}."), ""]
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
    (HERE / "adjudication.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("wrote adjudication.md")


def score(out: dict, qs: dict, parsed: dict, graph: dict) -> None:
    """Run 1's metrics, for all questions, today and dated; scores.json + tables on stdout."""
    rows: dict[str, list[dict]] = {}
    for qid, t in out.items():
        n_truth = len(t["routes"])
        for arm, c in t["claims"].items():
            secs = graph[qid]["seconds"] if arm == "graph" else parsed[arm][qid]["seconds"]
            calls = 0 if arm == "graph" else parsed[arm][qid]["tool_calls"]
            rows.setdefault(arm, []).append({
                "id": qid, "kind": qs[qid]["kind"],
                "yesno": None if t["playable_now"] is None else c["said_playable"] is t["playable_now"],
                "no_answer": c["no_answer"], "recall": len(c["matched"]) / n_truth if n_truth else None,
                "hits": len(c["matched"]), "n_truth": n_truth, "wrong": len(c["wrong"]),
                "wrong_categories": [w["category"] for w in c["wrong"]],
                "claimed": len(c["matched"]) + len(c["wrong"]) + len(c["disputed"]),
                "fully_right": (t["playable_now"] is not None and c["said_playable"] is t["playable_now"]
                                and not c["wrong"] and (not t["playable_now"] or len(c["matched"]) > 0)),
                "seconds": secs, "tool_calls": calls})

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

    pairs = {}
    for qid, q in qs.items():
        if q["kind"] == "dated":
            pairs.setdefault(q["work"], []).append(qid)
    summary = {}
    for arm, rs in rows.items():
        by = {r["id"]: r for r in rs}
        ev = [ids for ids in pairs.values() if all(i in by and by[i]["yesno"] is not None for i in ids)]
        summary[arm] = {"all": summ(rs), "today": summ([r for r in rs if r["kind"] == "today"]),
                        "dated": summ([r for r in rs if r["kind"] == "dated"]),
                        "events_all_dates_right": [sum(all(by[i]["yesno"] for i in ids) for ids in ev), len(ev)]}
    (HERE / "scores.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1) + "\n",
                                      encoding="utf-8", newline="\n")
    print("\n| Arm | set | yes/no correct | route recall | true routes found | answers with a wrong route | "
          "wrong / claimed | fully right | no answer | median s | median tool calls |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for arm, s in summary.items():
        for part in ("all", "today", "dated"):
            x = s[part]
            if not x:
                continue
            rr = "-" if x["route_recall"] is None else f"{x['route_recall']:.0%}"
            print(f"| {arm} | {part} | {x['yesno_correct']}/{x['yesno_n']} | {rr} | {x['routes_found']}/{x['routes_true']} | "
                  f"{x['answers_with_a_wrong_route']} | {x['wrong_routes']}/{x['claimed_routes']} | {x['fully_right']}/{x['n']} | "
                  f"{x['no_answer']} | {x['median_seconds']:.1f} | {x['median_tool_calls']:g} |")
    print()
    for arm, s in summary.items():
        e = s["events_all_dates_right"]
        print(f"{arm}: events with every date right {e[0]}/{e[1]}; wrong by category {s['all']['wrong_by_category']}")


if __name__ == "__main__":
    sys.exit(main())

"""report.md from scores.json and adjudication (every table copied by script, not retyped).

    python -I eval/agents6/make_report.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = json.loads((HERE / "scores.json").read_text(encoding="utf-8"))["summary"]
R5 = json.loads((HERE.parent / "agents5" / "scores.json").read_text(encoding="utf-8"))["summary"]
T = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
ARMS = ["graph", "claude-relate", "claude-web", "gpt-web"]
NAME = {"graph": "**graph** (our CLI, no model)", "claude-relate": "**claude-relate** (Sonnet + our MCP server only)",
        "claude-web": "claude-web (Sonnet + WebSearch/WebFetch)", "gpt-web": "gpt-web (gpt-6-luna + web search)"}


def pct(x):
    return "-" if x is None else f"{round(x * 100)}%"


F = {a: S[a]["lists"]["fully_right_plan"][0] for a in ARMS}
WR = {a: S[a]["list_games"]["wrong_routes"] for a in ARMS}
held = F["graph"] > max(F["claude-web"], F["gpt-web"]) or (F["graph"] >= max(F["claude-web"], F["gpt-web"])
                                                             and WR["graph"] < min(WR["claude-web"], WR["gpt-web"]))
READING = (f"**Reading:** the graph's lead on lists from run 5 {'held' if held else 'did not hold'} on new lists: "
           f"{F['graph']}/12 fully right against {F['claude-web']}/12 (Claude + web search) and {F['gpt-web']}/12 "
           f"(GPT + web search), with {WR['graph']} wrong routes against {WR['claude-web']} and {WR['gpt-web']}. "
           f"Claude using our MCP server: {F['claude-relate']}/12, {WR['claude-relate']} wrong routes. The margin over "
           f"the best web arm is {F['graph'] - max(F['claude-web'], F['gpt-web'])} list(s).")
L = ["# Agents eval, run 6: fresh list questions", "",
     "Pre-registered in [`PLAN.md`](PLAN.md) (commit a2a6860; sha256 in its message: PLAN.md `76d2c283...`, "
     "questions.json `1b8b90e1...`, LF, unchanged since). 12 lists, 82 games, no game from runs 1 to 5. The truth "
     "([`truth/truth.json`](truth/truth.json)) was committed in the same commit, before any arm answered. Claimed "
     "routes are judged by the rules in [`truth.py`](truth.py), written after the answers; every call is listed in "
     "[`adjudication.md`](adjudication.md). All tables below are copied from [`scores.json`](scores.json) by "
     "[`make_report.py`](make_report.py).", "",
     "- **Runs:** all arms answered on 2026-12-11 (Adelaide); every prompt says \"today is December 11, 2026\". The "
     "graph and claude-relate read `data/playable.rl` as committed at 561eb59 (sha256 `a3084d49...`), from a frozen "
     "copy checked before every call, on Relate 1.6.0.",
     "- **Truth:** four Claude Code agents (Sonnet) per [`truth/BRIEF.md`](truth/BRIEF.md), one evidence link per "
     "route, not reviewed by a person; three claimed routes the truth lacked were then checked by a fifth agent "
     "(Deviations 2 and 3).", "",
     "## Headline: lists (the pre-registered primary outcomes)", "",
     "| Arm | Lists fully right | Wrong / claimed routes | Best purchase right | Per-game yes/no | Route recall | "
     "Median s per list | Median tool calls |", "|---|---|---|---|---|---|---|---|"]
for a in ARMS:
    s = S[a]
    lg, ls = s["list_games"], s["lists"]
    L.append(f"| {NAME[a]} | {ls['fully_right_plan'][0]}/{ls['fully_right_plan'][1]} | "
             f"{lg['wrong_routes']}/{lg['claimed_routes']} | {ls['purchase_right'][0]}/{ls['purchase_right'][1]} | "
             f"{lg['yesno_correct']}/{lg['yesno_n']} | {pct(lg['route_recall'])} ({lg['routes_found']}/{lg['routes_true']}) | "
             f"{lg['median_seconds']:.1f} | {lg['median_tool_calls']:g} |")
L += ["", "\"Fully right\" (PLAN.md): every game's yes/no right, no wrong route named in the list, and the best single "
      "purchase right. Run 5's code counted a list fully right without the wrong-route condition; on run 6 both "
      "definitions give the same counts (Deviation 1). One game (l04.7) is left out of yes/no: its only candidate "
      "route is disputed (Deviation 3).", "",
      READING, "",
      "## Per list", "", "| List (owned) | " + " | ".join(ARMS) + " |", "|---|" + "---|" * len(ARMS)]
qs = {q["id"]: q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]}
for lid in sorted(S["graph"]["lists"]["per_list"]):
    cells = []
    for a in ARMS:
        v = S[a]["lists"]["per_list"][lid]
        cells.append(f"{v['yesno'][0]}/{v['yesno'][1]} {'+' if v['purchase_right'] else '-'}{v['purchase_as']}"
                     + (" (wrong route)" if not v["fully_right_plan"] and v["fully_right"] != v["fully_right_plan"] else ""))
    L.append(f"| {lid} ({qs[lid]['set']}) | " + " | ".join(cells) + " |")
L += ["", "Cells: yes/no right / scored, then the best purchase as graded (+ right, - wrong).", "",
      "## Wrong routes named", ""]
for key, item in T["items"].items():
    for a in ARMS:
        for w in item["claims"].get(a, {}).get("wrong", []):
            L.append(f"- {key} {a}: \"{w['claim']}\": **{w['category']}**. {w['why']}")
L += ["", "## The graph's misses", ""]
for key, item in T["items"].items():
    c = item["claims"].get("graph")
    if c and item["playable_now"] is not None and c["said_playable"] != item["playable_now"]:
        L.append(f"- {key}: the graph said {'playable' if c['said_playable'] else 'not playable'}; the truth is "
                 f"{'playable' if item['playable_now'] else 'not playable'} ({'; '.join(list(item['routes'].values())[:2])[:300]}).")
L += ["- l05 best purchase: the graph found nothing to buy; a PC opens Brutal Sports Football (Steam), a listing the "
      "graph does not have.", "",
      "## Run 5's lists, beside (never pooled)", "",
      "| Arm | Run 5 lists fully right (run 5's code) | Run 5 wrong / claimed on lists | Run 6 lists fully right | Run 6 wrong / claimed |",
      "|---|---|---|---|---|"]
for a in ARMS:
    r5 = R5[a]
    L.append(f"| {a} | {r5['lists']['fully_right'][0]}/{r5['lists']['fully_right'][1]} | "
             f"{r5['list_games']['wrong_routes']}/{r5['list_games']['claimed_routes']} | "
             f"{S[a]['lists']['fully_right_plan'][0]}/12 | {S[a]['list_games']['wrong_routes']}/{S[a]['list_games']['claimed_routes']} |")
L += ["", "## Deviations from PLAN.md", "",
      "1. PLAN.md calls its \"fully right\" definition (including \"no wrong route named\") run 5's definition; run 5's "
      "code did not check wrong routes. Run 6 reports PLAN.md's definition as the headline; run 5's gives the same "
      "counts here.",
      "2. A route the truth lacked was found true and added as a \"(grader)\" route: Mortal Kombat 1+2+3 on GOG (l03.5; "
      "GOG's API says isAvailableForSale). Arcade Archives Side Pocket (claimed by gpt-web) was found not to exist.",
      "3. The Secret of Monkey Island: Special Edition in PS Plus Premium's PS3 streaming (l04.7, claimed by three "
      "arms) could not be settled for the US today; as run 5 did for its PS3-streaming item, the claims are "
      "\"disputed\" and l04.7 is left out of yes/no.",
      "4. Recall counts only the true routes usable on the list's owned set, as in run 5 (the truth file also lists "
      "routes on other devices, used for the best purchase). The first scoring pass counted all of them; fixed before "
      "this report.",
      "5. One best-purchase answer (\"Windows PC (Antstream Arcade for Paradroid; ...)\", claude-web l12) was first "
      "mapped to Antstream by rule order; it names a PC and is graded as one.", ""]
(HERE / "report.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
print("wrote report.md", len(L), "lines")

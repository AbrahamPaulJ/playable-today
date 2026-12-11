"""Every number the README's "For judges" section states, rebuilt from the result file it comes from.

    python -I tools/check_claims.py           # list each claim, where it comes from, and whether README.md has it
    python -I tools/check_claims.py --check   # exit 1 if any claim is missing from README.md (CI, tests/test_claims.py)

Each claim is the exact text the README must contain, built from a committed result file, so a number cannot be
retyped wrong or go stale after a rerun: rerun the result, and the check fails until the README says the new number.
The store's counts (works, releases, size) are checked the same way by tools/readme_stats.py; the README's command
outputs by tools/expected_outputs.py.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def pct(x: float) -> str:
    return f"{round(x * 100)}%"


def claims() -> list[tuple[str, str, str]]:
    """(the text the README must contain, what it is, the file it comes from)."""
    out = []
    ev = load("eval/results.json")["core"]
    out += [(f"{pct(ev['direct']['recall'])} to {pct(ev['graph']['recall'])}", "survey replay recall, direct to graph walk",
             "eval/results.json core"),
            (f"{pct(ev['direct']['precision'])} / {pct(ev['graph']['precision'])} precision",
             "survey replay precision, direct / graph walk", "eval/results.json core"),
            (f"n = {ev['n']}", "survey games on the whole-game sheets", "eval/results.json core")]
    sheets = load("eval/results.json")["by_sheet"]
    ps = [sheets[k]["graph"]["precision"] for k in ("Game Boy", "Game Boy Color", "Game Boy Advance", "Commodore 64")]
    out.append((f"precision is {pct(min(ps))} to {pct(max(ps))}", "replay precision on the platform sheets",
                "eval/results.json by_sheet"))
    s = load("eval/agents5/scores.json")["summary"]
    g, cw, gw = s["graph"], s["claude-web"], s["gpt-web"]
    out += [(f"{g['all']['n']} fresh pre-registered questions", "run 5 single questions asked", "eval/agents5/scores.json"),
            (f"{g['all']['yesno_correct']}/{g['all']['yesno_n']}", "run 5 single questions, graph", "eval/agents5/scores.json"),
            (f"{max(cw['all']['yesno_correct'], gw['all']['yesno_correct'])}/{gw['all']['yesno_n']}",
             "run 5 single questions, best web arm", "eval/agents5/scores.json"),
            (f"{g['lists']['fully_right'][0]}/10 lists fully right", "run 5 lists, graph", "eval/agents5/scores.json"),
            (f"{cw['lists']['fully_right'][0]}/10 and {gw['lists']['fully_right'][0]}/10",
             "run 5 lists, claude-web and gpt-web", "eval/agents5/scores.json"),
            (f"{g['list_games']['wrong_routes']} wrong routes out of {g['list_games']['claimed_routes']}",
             "run 5 lists, graph wrong routes", "eval/agents5/scores.json"),
            (f"{cw['list_games']['wrong_routes']}/{cw['list_games']['claimed_routes']} and "
             f"{gw['list_games']['wrong_routes']}/{gw['list_games']['claimed_routes']}",
             "run 5 lists, web arms' wrong routes", "eval/agents5/scores.json")]
    old_, new_ = load("eval/agents5/graph_answers.json"), load("eval/agents5/graph_answers_relate160.json")
    strip = lambda d: {k: v for k, v in d.items() if k != "seconds"}
    same = sum(strip(old_[k]) == strip(new_.get(k, {})) for k in old_)
    out.append((f"same {same} of {len(old_)} answers", "graph arm re-answered under Relate 1.6.0, identical",
                "eval/agents5/graph_answers*.json"))
    c = load("eval/changed-since.json")
    L, sv = c["lost"], c["survey"]
    out += [(f"**{L['dated_other']} games**", "lost since 2023-04-15, dated, stores and big subscriptions",
             "eval/changed-since.json"),
            (f"{L['dated_other_subscription_only']} left a subscription and {L['dated_other_buy']} were delisted",
             "split of the above", "eval/changed-since.json"),
            (f"{L['dated_antstream_only']} more on Antstream", "Antstream-only dated lost", "eval/changed-since.json"),
            (f"{sv['came_back_core']} games the survey found out of print", "came back, whole-game sheets",
             "eval/changed-since.json")]
    m = re.search(r"20 of the (\d+) non-Antstream", (ROOT / "eval/lost-check/sample.json").read_text(encoding="utf-8"))
    out.append((f"20 of the {m.group(1)} it held then", "spot check sample, from the list's first version",
                "eval/lost-check/sample.json"))
    import csv
    ps = {r["release"] for r in csv.DictReader((ROOT / "data/checklists/ps-store-psplus.csv").open(encoding="utf-8"))}
    sold = {r["release"] for r in csv.DictReader((ROOT / "data/sources/psstore/sells.csv").open(encoding="utf-8"))
            if r["release"] in ps}
    out += [(f"one of the {len(ps)} PS4", "PS Plus releases checked against the PS Store", "data/checklists/ps-store-psplus.csv"),
            (f"{len(sold)} of them are still sold", "of those, listed", "data/sources/psstore/sells.csv")]
    chk = ROOT / "eval" / "lost-check" / "check.md"
    if chk.exists():
        m = re.search(r"non-Antstream group \(20\): (\d+) GONE, (\d+) AVAILABLE, (\d+) UNSURE", chk.read_text(encoding="utf-8"))
        if m:
            out += [(f"{m.group(1)} of 20 confirmed gone", "spot check, non-Antstream", "eval/lost-check/check.md"),
                    (f"{m.group(2)} still sold", "spot check, non-Antstream, available", "eval/lost-check/check.md"),
                    (f"{m.group(3)} unsure", "spot check, non-Antstream, unsure", "eval/lost-check/check.md")]
        m = re.search(r"Antstream group \(6\): (\d+) GONE, (\d+) AVAILABLE, (\d+) UNSURE", chk.read_text(encoding="utf-8"))
        if m:
            out.append((f"{m.group(1)} of 6 Antstream games confirmed gone", "spot check, Antstream", "eval/lost-check/check.md"))
    m = re.search(r"\*\*Summary: (\d+) CONFIRMED.*?\((\d+) games\)", (ROOT / "eval" / "came-back-check.md").read_text(encoding="utf-8"))
    if m:
        out.append((f"check of {m.group(2)} of them confirmed {m.group(1)}", "came-back check", "eval/came-back-check.md"))
    n = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "tests"], capture_output=True, text=True,
                       cwd=ROOT).stdout
    m = re.search(r"(\d+) tests? collected", n)
    if m:
        out.append((f"{m.group(1)} tests", "pytest tests collected", "pytest --collect-only"))
    fns = sum(len(re.findall(r"(?m)^def test_", f.read_text(encoding="utf-8"))) for f in (ROOT / "tests").glob("test_*.py"))
    out.append((f"{fns} test functions", "test functions in tests/", "tests/test_*.py"))
    return out


def main() -> int:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    missing = 0
    for text, what, src in claims():
        ok = text in readme
        missing += not ok
        if "--check" not in sys.argv or not ok:
            print(f"{'ok  ' if ok else 'MISSING'}  {text!r:50}  {what} ({src})")
    print(f"{missing} claim(s) missing from README.md" if missing else "every claim is in README.md")
    return 1 if missing and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())

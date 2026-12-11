"""Draft descriptors.py from sources/wikidata.json and sources/enwiki.json (run 5's rules: title as Wikidata names
the game, first-release year, platforms of the first release year). The draft is then reviewed entry by entry by
hand against the sources before `run.py build`; reviewed edits are made in descriptors.py, not here.

    python -I eval/agents6/draft_descriptors.py > eval/agents6/descriptors.py
"""
import json
import sys
import re
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
wd = json.loads((HERE / "sources" / "wikidata.json").read_text(encoding="utf-8"))["items"]
ew = json.loads((HERE / "sources" / "enwiki.json").read_text(encoding="utf-8"))["items"]
draw = json.loads((HERE / "draw.json").read_text(encoding="utf-8"))
SHORT = {"Nintendo Entertainment System": "NES", "Super Nintendo Entertainment System": "Super NES",
         "Microsoft Windows": "Windows", "arcade video game machine": "arcade", "PlayStation 2": "PlayStation 2",
         "Sega Genesis": "Sega Mega Drive (Genesis)", "Commodore 64": "Commodore 64"}


def join(xs):
    xs = [SHORT.get(x, x) for x in dict.fromkeys(xs)]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


print('"""Wording for the drawn list games: (title as asked, first-release year, original platform(s), source).')
print()
print("Drafted by draft_descriptors.py from Wikidata (sources/wikidata.json: label, P577 with platform qualifiers,")
print("P400) and the English Wikipedia lead (sources/enwiki.json, with revision ids), then reviewed by hand against")
print("those sources before the questions were built; where neither has the game, the VGHF row. Not from our graph.")
print('Run 5\'s rules: platforms of the first release year; one item for every version is named as the game."""')
print()
print("DESCRIPTORS = {")
for i, lst in enumerate(draw["lists"], 1):
    print(f"    # --- l{i:02d} ({lst['set']}) ---")
    for g in lst["games"]:
        q = g["work"]
        it = wd.get(q, {})
        title = it.get("label") or g["vghf_title"]
        dates = sorted((d["time"][1:5], d.get("platforms") or []) for d in it.get("P577", []) if d.get("time"))
        if dates:
            y = dates[0][0]
            plats = [p for yy, ps in dates if yy == y for p in ps] or (it.get("P400") or [])[:3]
            why = f"Wikidata P577 {y}"
        else:
            y, plats, why = g["vghf_year"] or "", (it.get("P400") or [])[:3], "VGHF row year"
        if not plats:
            plats, why = [g["vghf_sheet"]], why + "; platform from VGHF sheet"
        lead = re.sub(r"\s+", " ", (ew.get(q) or {}).get("lead", ""))[:160]
        src = (f"enwiki rev {ew[q]['revid']}; " if q in ew else "") + why
        print(f"    {q!r}: ({title!r}, {int(y) if str(y).isdigit() else None}, {join(plats)!r}, {src!r}),")
        print(f"    #   VGHF: {g['vghf_sheet']} row {g['vghf_row']} {g['vghf_title']!r} {g['vghf_year']} {g['vghf_2023']}"
              f" | enwiki: {lead}")
print("}")

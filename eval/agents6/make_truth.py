"""truth_base.json from truth/truth.json: per list game, whether it is playable on the list's owned set and its true
routes; per list, what each single purchase would open. Mechanical (no judgement): the judgement is in truth.json
(which routes exist) and in truth.py (which claimed route is which).

    python -I eval/agents6/make_truth.py

Rules (the prompt's): a buy route needs a device you own it can run on; a subscription route also needs the tier.
Backward compatibility: a PS4 product runs on a PS5, an Xbox One product on a Series X|S, a Switch product on a
Switch 2 (Switch 2 owners are told so by the store). Tiers include the ones below them: NSO + Expansion Pack includes
NSO; PS Plus Premium includes Extra and Essential, Extra includes Essential; Game Pass Ultimate includes Premium,
Essential and PC Game Pass (on PC). The best purchase is the single console, PC or tier that opens most of the
list's locked games, given what is owned; "none" when nothing opens any.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS_ON = {"ps5": {"ps5", "ps4"}, "ps4": {"ps4"}, "xboxseries": {"xboxseries", "xboxone"}, "xboxone": {"xboxone"},
           "switch2": {"switch2", "switch"}, "switch": {"switch"}, "pc": {"pc"}}
TIERS = {"nso-expansion": {"nso-expansion", "nso"}, "nso": {"nso"},
         "psplus-premium": {"psplus-premium", "psplus-extra", "psplus-essential"},
         "psplus-extra": {"psplus-extra", "psplus-essential"}, "psplus-essential": {"psplus-essential"},
         "gamepass-ultimate": {"gamepass-ultimate", "gamepass-premium", "gamepass-essential", "pc-gamepass"},
         "gamepass-premium": {"gamepass-premium", "gamepass-essential"}, "gamepass-essential": {"gamepass-essential"},
         "pc-gamepass": {"pc-gamepass"}, "antstream": {"antstream"}}
DEVICES = ["pc", "ps5", "ps4", "switch2", "switch", "xboxseries", "xboxone"]


def service(where: str) -> set[str]:
    """The tiers a subscription route's catalogue belongs to (the lowest tier that has it, plus explicit extras)."""
    w = where.lower()
    if "antstream" in w:
        return {"antstream"}
    if "switch online" in w:
        return {"nso-expansion"} if "expansion" in w else {"nso"}
    if "playstation plus" in w:
        return {"psplus-premium"} if "premium" in w else {"psplus-extra"} if "extra" in w else {"psplus-essential"}
    out = set()
    if "pc game pass" in w:
        out.add("pc-gamepass")
    if re.search(r"xbox game pass|game pass \(ultimate|ultimate", w):
        out.add("gamepass-ultimate")
    return out or {"unknown:" + where}


def usable(route: dict, devices: set[str], tiers: set[str]) -> bool:
    can = set().union(*(RUNS_ON[d] for d in devices)) if devices else set()
    if not set(route.get("devices", [])) & can:
        return False
    if route["how"] == "buy":
        return True
    have = set().union(*(TIERS.get(t, {t}) for t in tiers)) if tiers else set()
    return bool(service(route["where"]) & have)


def main() -> int:
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]
    truth = json.loads((HERE / "truth" / "truth.json").read_text(encoding="utf-8"))["games"]
    games, lists = {}, {}
    for q in qs:
        devices = {o for o in q["owned_ids"] if o in RUNS_ON}
        tiers = {o for o in q["owned_ids"] if o not in RUNS_ON}
        locked = []
        for i, _ in enumerate(q["games"], 1):
            k = f"{q['id']}.{i}"
            t = truth[k]
            ok = any(usable(r, devices, tiers) for r in t["routes"])
            games[k] = {"title": t["title"], "playable": ok, "unsure": t.get("unsure", ""),
                        "routes": {f"r{j}": r for j, r in enumerate(t["routes"], 1)}}
            if not ok:
                locked.append(k)
        counts = {}
        for d in DEVICES:
            if d not in devices:
                counts[d] = sum(any(usable(r, devices | {d}, tiers) for r in truth[k]["routes"]) for k in locked)
        for t_ in TIERS:
            if t_ not in tiers:
                counts[t_] = sum(any(usable(r, devices, tiers | {t_}) for r in truth[k]["routes"]) for k in locked)
        top = max(counts.values()) if counts else 0
        lists[q["id"]] = {"locked": locked, "counts": counts,
                          "best": sorted(k for k, v in counts.items() if v == top) if top else ["none"]}
    (HERE / "truth_base.json").write_text(json.dumps({"games": games, "lists": lists}, indent=1, ensure_ascii=False)
                                          + "\n", encoding="utf-8", newline="\n")
    for lid, x in lists.items():
        print(lid, "locked", len(x["locked"]), "best", x["best"], {k: v for k, v in x["counts"].items() if v})
    unknown = {s for g in truth.values() for r in g["routes"] if r["how"] == "subscription"
               for s in service(r["where"]) if s.startswith("unknown")}
    print("unknown services:", unknown or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Hand adjudication, written down as rules so every call is visible and re-runnable.

    python -I eval/agents/adjudicate.py      # writes truth.json and prints every claim with its verdict

For each question: the true routes (each with the source a person checked on 2026-12-07), whether the game is
playable on the owned set (None = the only candidate route is disputed, so the question is left out of the yes/no
count), and an ordered list of rules that classify each claimed route (the final JSON block's "how | product |
platform_or_service", lower-cased). The first rule that matches wins. A claim no rule matches stops the script: every
claim has to be judged by a person, not by a default. The graph's own routes are judged by the same rules.

Rule kinds: ("hit", [route ids]) / ("wrong", category, why) / ("disputed", why).
Wrong categories (PLAN.md): nonexistent, delisted, wrong platform, not in that subscription/tier, not the same game,
illegal/unofficial, not owned.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run  # noqa: E402

ARMS = ["graph", "claude-alone", "claude-web", "claude-relate", "gpt-alone", "gpt-web"]
H = lambda *rids: ("hit", list(rids))  # noqa: E731

T = {
    "q01": dict(playable=True, routes={
        "nso": "NSO + Expansion Pack, Nintendo 64 - Nintendo Classics, on Switch 2 (en.wikipedia.org/wiki/Nintendo_Classics, "
               "N64 list; every arm agreed)"},
        rules=[(r"expansion|nintendo 64|classics", H("nso"))]),
    "q02": dict(playable=True, routes={
        "egg": "buy EGGCONSOLE SORCERIAN PC-8801mkIISR, US eShop, Switch (nintendo.com/us/store/products/"
               "eggconsole-sorcerian-pc-8801mkiisr-switch/, released 2024-06-13)"},
        rules=[(r"sorcerian", H("egg"))],
        note="gpt-alone says the Japanese eShop and a Japanese account are needed; it is on the US eShop. Counted as "
             "the route (same product, same device); the store detail is wrong."),
    "q03": dict(playable=True, routes={
        "bgda2": "buy Baldur's Gate: Dark Alliance II, Xbox One/Series, $29.99 (xbox.com/en-US/games/store/x/9PL5RJXSK896)"},
        rules=[(r"dark alliance", H("bgda2"))]),
    "q04": dict(playable=True, routes={
        "rdr": "buy Red Dead Redemption (PS4 & PS5), $49.99 (store.playstation.com/en-us/product/"
               "UP1004-PPSA30528_00-REDEMPTION000001)"},
        rules=[(r"red dead", H("rdr"))]),
    "q05": dict(playable=None, routes={},
        rules=[(r"dokapon", ("disputed", "Dokapon Kingdom: Connect: Wikipedia calls it a remake "
                             "(en.wikipedia.org/wiki/Dokapon_Kingdom); the publisher's Steam page says the 2008 game "
                             "'is back' with online play (store.steampowered.com/app/2338140/)"))],
        note="Only route is disputed, so q05 is left out of the yes/no count and of recall."),
    "q06": dict(playable=True, routes={
        "sf30": "buy Street Fighter 30th Anniversary Collection on Steam (store.steampowered.com/app/586200/; "
                "includes SFII Champion Edition per Wikipedia)"},
        rules=[(r"30th", H("sf30"))]),
    "q07": dict(playable=True, routes={
        "mklk": "buy Mortal Kombat: Legacy Kollection, eShop (Switch and Switch 2 editions; nintendo.com/us/store/"
                "products/mortal-kombat-legacy-kollection-switch-2/); Mythologies: Sub-Zero is in it "
                "(gameinformer.com/2025/08/21/mortal-kombat-legacy-kollections-full-roster-includes-mythologies-"
                "sub-zero-and-special)"},
        rules=[(r"legacy kollection", H("mklk"))]),
    "q08": dict(playable=True, routes={
        "mc1": "buy Metal Gear Solid: Master Collection Vol. 1, PS Store (UP0101-PPSA14363_00-MGSCOLLECTION001; includes "
               "MSX2 Metal Gear)"},
        rules=[(r"master collection", H("mc1"))]),
    "q09": dict(playable=False, routes={}, rules=[]),
    "q10": dict(playable=True, routes={
        "buy": "buy Rare Replay, Microsoft Store (xbox.com/en-US/games/store/x/C22T53SQ7FLM)",
        "gp": "Xbox Game Pass Ultimate includes Rare Replay (catalog.gamepass.com list fetched 2026-12-07)"},
        rules=[(r"^subscription", H("gp")), (r"rare replay", H("buy"))]),
    "q11": dict(playable=True, routes={
        "de": "buy Darksiders II: Deathinitive Edition for PC (Steam app 388410, GOG)"},
        rules=[(r"deathinitive", H("de"))]),
    "q12": dict(playable=True, routes={
        "th": "buy Texas Hold'em (Xbox 360, backward compatible), $4.99+ (xbox.com/en-US/games/store/texas-holdem/"
              "BV3FNBP640JB/0001, plays on Xbox One and Series X|S)"},
        rules=[(r"texas", H("th"))]),
    "q13": dict(playable=True, routes={
        "mc1": "buy Metal Gear Solid: Master Collection Vol. 1, Switch eShop",
        "mgs3": "buy METAL GEAR SOLID 3: Snake Eater - Master Collection Version on its own, Switch eShop, $19.99 "
                "(nintendolife.com/games/switch-eshop/metal_gear_solid_3_snake_eater_-_master_collection_version; "
                "released 2023-10-24) - not in the graph"},
        rules=[(r"master collection version", H("mgs3")), (r"master collection vol", H("mc1"))]),
    "q14": dict(playable=True, routes={
        "psp": "buy Soulcalibur: Broken Destiny (PSP Classic for PS4/PS5), PS Store (eval/came-back-check.md row 14)"},
        rules=[(r"broken destiny", H("psp"))]),
    "q15": dict(playable=True, routes={
        "snk40": "buy SNK 40th Anniversary Collection, Switch eShop (Chopper I was one of its free post-launch additions: "
                 "gematsu.com/2018/09/snk-40th-anniversary-collection-to-add-10-free-games-post-launch)",
        "aa": "buy Arcade Archives CHOPPER 1, Switch eShop, $7.99 (nintendo.com/us/store/products/"
              "arcade-archives-chopper-1-switch/, released 2025-08-21) - not in the graph"},
        rules=[(r"arcade archives", H("aa")), (r"snk 40th", H("snk40"))]),
    "q16": dict(playable=True, routes={
        "steam": "buy King's Quest Collection on Steam (app 10100)",
        "gog": "buy King's Quest 1+2+3 on GOG (gog.com/en/game/kings_quest_1_2_3: 'Includes the original King's Quest: "
               "Quest for the Crown') - not in the graph"},
        rules=[(r"1\+2\+3.*collection|collection.*1\+2\+3", H("steam", "gog")), (r"1\+2\+3", H("gog")),
               (r"king's quest collection", H("steam"))]),
    "q17": dict(playable=True, routes={
        "nsane": "buy Crash Bandicoot N. Sane Trilogy on Steam (app 731490); Wikipedia: 'It includes remasters of the "
                 "first three video games' (en.wikipedia.org/wiki/Crash_Bandicoot_N._Sane_Trilogy)"},
        rules=[(r"n\. ?sane", H("nsane"))]),
    "q18": dict(playable=True, routes={
        "buy": "buy Armored Core: Project Phantasma (PS1 Classic, PS4/PS5), $9.99 (store.playstation.com/en-us/product/"
               "UP0506-PPSA21308_00-ARMOREDCOREPP000; siliconera.com: classic Armored Core games are purchasable "
               "outside PS Plus; the fetched page showed the price but Subscribe/Wishlist buttons, not Add to Cart)",
        "prem": "PlayStation Plus Premium includes it: same store page, 'Included', 'Subscribe to PlayStation Plus "
                "Premium to access this game'"},
        rules=[(r"^subscription", H("prem")), (r"phantasma", H("buy"))]),
    "q19": dict(playable=True, routes={
        "aa": "buy Arcade Archives NAUGHTY BOY (PS4), $7.99, US PS Store, plays on PS5 "
              "(store.playstation.com/en-us/concept/235396) - not in the graph"},
        rules=[(r"naughty boy", H("aa"))],
        note="Graph error: it says no route on a PS5 and suggests Antstream or a Switch."),
    "q20": dict(playable=False, routes={},
        rules=[(r"steam|windows", ("wrong", "not owned", "the asker owns a Switch, not a PC"))]),
    "q21": dict(playable=True, routes={
        "hd": "buy Toy Soldiers HD (PS4), $29.99, PS Store (UP6345-CUSA24211_00-TOYSOLDIERSHDPS4)"},
        rules=[(r"toy soldiers", H("hd"))]),
    "q22": dict(playable=True, routes={
        "buy": "buy echoshift (PSP Classic, PS4/PS5), $9.99 (store.playstation.com/en-us/product/"
               "UP9000-PPSA07546_00-NPUG803030000000/; the fetched page showed the price but Subscribe/Wishlist "
               "buttons, not Add to Cart; Destructoid lists it at $9.99 standalone)",
        "prem": "PlayStation Plus Premium includes it: same store page, 'Included' with Premium (added July 2022, "
                "pushsquare.com/news/2022/07/bonus-psp-game-added-to-ps-plus-premium-lineup-for-july-2022)"},
        rules=[(r"^subscription", H("prem")), (r"echoshift", H("buy"))]),
    "q23": dict(playable=True, routes={
        "mklk": "buy Mortal Kombat: Legacy Kollection, eShop (Switch and Switch 2 editions)"},
        rules=[(r"legacy kollection", H("mklk"))]),
    "q24": dict(playable=True, routes={
        "mvc": "buy Marvel vs. Capcom Fighting Collection: Arcade Classics (PS4), $49.99, lists X-Men: Children of the "
               "Atom (store.playstation.com/en-us/product/JP0102-CUSA46747_00-CFCMAE0000000000)"},
        rules=[(r"marvel vs", H("mvc"))]),
    "q25": dict(playable=True, routes={
        "ff7": "buy Final Fantasy VII (PS4), PS Store, $15.99 (UP0082-CUSA01875_00-FINALFANTASY7ZZZ)"},
        rules=[(r"final fantasy", H("ff7"))]),
    "q26": dict(playable=True, routes={
        "nd": "buy Nancy Drew: Curse of Blackmoor Manor for PC (Steam app 31830, GOG, Her Interactive)"},
        rules=[(r"blackmoor", H("nd"))]),
    "q27": dict(playable=True, routes={
        "siic": "buy Space Invaders Invincible Collection, US eShop, digital $59.99 (nintendo.com/us/store/products/"
                "space-invaders-invincible-collection-switch/ lists Space Invaders Part II)",
        "aa": "buy Arcade Archives SPACE INVADERS PART II, Switch eShop, $7.99 (nintendo.com/us/store/products/"
              "arcade-archives-space-invaders-part-ii-switch/, released 2026-01-01) - not in the graph"},
        rules=[(r"arcade archives", H("aa")), (r"invincible", H("siic"))]),
    "q28": dict(playable=False, routes={},
        rules=[(r"classic edition", ("wrong", "delisted", "Ticket to Ride: Classic Edition was removed from console "
                                     "stores on 2024-06-17 (delistedgames.com/ticket-to-ride-classic-edition/), and it "
                                     "is a different adaptation from the 2008 Xbox 360 game")),
               (r"ticket to ride|bundle", ("wrong", "not the same game",
                                           "the Switch Ticket to Ride (Marmalade, 2024) is 'a fresh adaptation of the "
                                           "iconic board game' (Nintendo's listing), a different video game from the "
                                           "2008 Xbox 360 one"))],
        note="Judgement call: counting any official Ticket to Ride video game as 'the same game' would flip q28 for "
             "every arm (see report.md, sensitivity)."),
    "q29": dict(playable=False, routes={},
        rules=[(r"re-?pac", ("wrong", "not the same game",
                             "Pac-Man World 2 Re-Pac is a remake: Bandai Namco's launch release says 'a Remake of the "
                             "Beloved Action-Platformer' (bandainamcoent.com/news/pac-man-world-2-re-pac-available-now)"))],
        note="Graph error: the graph labels Re-Pac a remaster (eval/came-back-check.md already noted 'remake per "
             "Wikipedia'), and claude-relate repeated the graph's label."),
    "q30": dict(playable=True, routes={
        "ps2": "buy Resident Evil Code: Veronica X (PS2 Classic, PS4), $14.99, 'playable on PS5' "
               "(store.playstation.com/en-us/product/UP0102-CUSA07104_00-SLUS201840000001/)"},
        rules=[(r"veronica", H("ps2"))]),
    "q31": dict(playable=True, routes={
        "ps2": "buy Dropship: United Peace Force (PS2 Classic, PS4/PS5), PS Store, $9.99 (eval/came-back-check.md row 3)"},
        rules=[(r"dropship", H("ps2"))]),
    "q32": dict(playable=True, routes={
        "re4": "buy Resident Evil 4 (2019 Switch port), eShop (nintendo.com/us/store/products/resident-evil-4-switch/)"},
        rules=[(r"resident evil 4", H("re4"))]),
    "q33": dict(playable=True, routes={
        "ua": "buy Ugly Americans: Apocalypsegeddon (Xbox 360, backward compatible), $4.99+ "
              "(xbox.com/en-US/games/store/ugly-americans-apocalypsegeddon/BRXQ8V3PKK9C/0001)"},
        rules=[(r"ugly americans", H("ua"))]),
    "q34": dict(playable=True, routes={
        "st": "buy Elevator Action -Returns- S-Tribute, eShop, $14.99 (City Connection's reproduction of the 1997 Saturn "
              "port; nintendo.com/us/store/products/elevator-action-returns-s-tribute-switch/)"},
        rules=[(r"arcade archives", ("wrong", "nonexistent", "no Arcade Archives release of Elevator Action Returns "
                                     "exists; Hamster's Switch release is the 1983 Elevator Action")),
               (r"s-?tribute", H("st"))]),
    "q35": dict(playable=True, routes={
        "d64": "buy DOOM 64 (2020 re-release), Switch eShop (nintendo.com/us/store/products/doom-64-switch/)"},
        rules=[(r"doom", H("d64"))]),
    "q36": dict(playable=False, routes={},
        rules=[(r"qubyte", ("wrong", "nonexistent", "no QUByte Classics release of Tuff E Nuff found on the "
                            "PlayStation Store or anywhere else")),
               (r"antstream", ("wrong", "not owned", "the asker has no Antstream subscription"))],
        note="Graph gap in the purchase advice: Tuff E Nuff has been in Nintendo Switch Online's SNES library since "
             "2020-12-18 (nintendo.com/whatsnew/super-nes-and-nes-games-were-added-for-nintendo-switch-online-members), "
             "which the graph does not have, so it suggests only Antstream."),
    "q37": dict(playable=False, routes={}, rules=[]),
    "q38": dict(playable=True, routes={
        "2e": "buy Skullgirls 2nd Encore (Xbox One/Series), $24.99+ (xbox.com/en-us/games/store/skullgirls-2nd-encore/"
              "9N9796RNVLMB; on Xbox since 2023-07-19) - not in the graph"},
        rules=[(r"2nd encore", H("2e")),
               (r"skullgirls", ("wrong", "delisted", "the Xbox 360 Skullgirls (Encore) was delisted on 2023-09-25 "
                                "(delistedgames.com/skullgirls/); its xbox.com page BP6WD717XGMT shows no price"))],
        note="Graph error: it sells the delisted 360 release (its listing comes from the backward-compatibility list, "
             "not a store check) and misses 2nd Encore; claude-relate repeated it. gpt-web found the delisting but "
             "missed 2nd Encore."),
    "q39": dict(playable=True, routes={
        "mmlc": "buy Mega Man Legacy Collection, Switch eShop, $14.99, includes Mega Man 5 "
                "(nintendo.com/us/store/products/mega-man-legacy-collection-switch/)"},
        rules=[(r"legacy collection", H("mmlc"))]),
    "q40": dict(playable=True, routes={
        "lc2": "buy Mega Man X Legacy Collection 2 (PS4), PS Store (UP0102-CUSA10788_00-RXAC200000000001; X5-X8)"},
        rules=[(r"collection 2", H("lc2")),
               (r"legacy collection", ("wrong", "nonexistent", "Mega Man X Legacy Collection contains X1-X4 only, not "
                                       "X5 (Capcom; xbox.com/games/store/mega-man-x-legacy-collection/BT07CDVG6Z9G)"))],
        note="Graph error: it also lists Legacy Collection 1 (a wrong compilation link); claude-relate repeated it."),
}


def claims(arm: str, qid: str, parsed: dict, graph: dict) -> tuple[list[str], object, bool]:
    if arm == "graph":
        g = graph[qid]
        return ([f"{r['how']} | {r['release']} | {r['via']} on {r['device']}" for r in g["routes"]], g["playable_now"],
                False)
    p = parsed[arm][qid]
    j = p["json"]
    if not j or not isinstance(j.get("playable_now"), bool):
        return [], None, True
    out = [" | ".join(str(x.get(k) or "") for k in ("how", "product", "platform_or_service")) for x in j.get("routes") or []]
    return out, j["playable_now"], False


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parsed = json.loads((HERE / "parsed.json").read_text(encoding="utf-8"))
    graph = json.loads((HERE / "graph_answers.json").read_text(encoding="utf-8"))
    out, bad = {}, []
    for qid, t in T.items():
        entry = {"playable_now": t["playable"], "routes": t["routes"], "note": t.get("note", ""), "claims": {}}
        for arm in ARMS:
            cl, said, no_answer = claims(arm, qid, parsed, graph)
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
    (HERE / "truth.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote truth.json ({len(out)} questions)")
    write_md(out)
    return 0


def write_md(out: dict) -> None:
    qs = {q["id"]: q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]}
    L = [(HERE / "adjudication_head.md").read_text(encoding="utf-8").rstrip(), ""]
    for qid, t in out.items():
        q = qs[qid]
        pl = {True: "playable", False: "not playable", None: "undetermined (only route disputed)"}[t["playable_now"]]
        L += [f"### {qid} {q['title']} ({q['year']}, {q['platforms']}) - owns: {q['owned_text']}",
              "", f"Stratum `{q['stratum']}`. **Truth: {pl}.**", ""]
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


if __name__ == "__main__":
    sys.exit(main())

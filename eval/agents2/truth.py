"""Run 2 truth and the rules that judge each claimed route (read by adjudicate.py). Checked 2026-12-07.

Every route has the source a person (the grader, with fetched pages; no LLM judged anything) checked. Routes marked
"(grader)" were found by the grader's own search, not by any arm. "Not playable" truths rest on the grader's search
(stores, compilations, Arcade Archives lists, NSO lists, Wikipedia re-release sections) and on every arm's claims
being checked; where a catalogue could not be read in full it is said in the note.
"""
H = lambda *rids: ("hit", list(rids))  # noqa: E731
NONE = r"^$"  # no claims expected; any claim stops the script for a hand call

# A PS Plus Premium "Classics" negative: the live catalogue page renders in JavaScript and could not be read in full.
PSPLUS_NOTE = ("Absence from PS Plus Premium rests on Wikipedia's PS2/PS1 Classics lists and press lists (the live "
               "catalogue page could not be read in full); no arm claimed it.")

T = {
    # ------------------------------------------------------------------------------------------- today (2026-12-07)
    "t01": dict(playable=False, routes={}, rules=[],
                note="Barrage (Mango Grits/Activision, 1998): GOG lists it only on its Dreamlist ('Vote to bring this "
                     "game to GOG', gog.com/dreamlist/game/barrage-1998); Steam's 'Barrage' (app 2879570) is a 2025 "
                     "board-game adaptation. No re-release anywhere, so no purchase opens a route."),
    "t02": dict(playable=False, routes={}, rules=[],
                note="Bowling (Agetec, PS1): no PC, Steam or Game Pass release (en.wikipedia.org/wiki/"
                     "Bowling_(1999_video_game)). gpt-web's advice (a PS3/PSP/Vita and the $5.99 PS one Classic) was not "
                     "checked: secondary metric only."),
    "t03": dict(playable=True, routes={
        "nso": "Game Boy - Nintendo Switch Online (any NSO membership; Switch 2 supported) includes Kirby's Dream Land 2 "
               "(nintendo.com/us/store/products/game-boy-nintendo-switch-online-switch/; added 2023-03, siliconera.com)"},
        rules=[(r"game boy|kirby|nintendo switch online", H("nso"))]),
    "t04": dict(playable=False, routes={}, rules=[],
                note="Frogger: Ancient Shadow: no re-release; not on the Xbox One backward-compatibility list (Wikipedia "
                     "list read A-U). The backward-compatible XBLA 'Frogger' is a different game."),
    "t05": dict(playable=False, routes={}, rules=[],
                note="No re-release (Wikipedia); not in Sega Genesis Classics; not seen in NSO Genesis (list read in part)."),
    "t06": dict(playable=False, routes={}, rules=[],
                note="No Switch release. A Windows PC opens a route: Steam app 15190 (and GOG, per gpt-web's advice)."),
    "t07": dict(playable=None, routes={}, rules=[],
                note="Version question: no product contains the Game Boy Advance version (a different game from the "
                     "PS2 original per Wikipedia; cartridges only). The 2021 PS4 reissue of the PS2 game (PS Store "
                     "concept 10002902, playable on PS5) is another platform's version, so it is 'disputed' by the "
                     "pre-registered version rule. No arm claimed it; every arm said not playable. Undetermined, left "
                     "out of yes/no (counting it as 'not playable' adds 1 to every arm)."),
    "t08": dict(playable=True, routes={
        "cac": "buy Castlevania Advance Collection, US eShop, $19.99 (nintendo.com/us/store/products/"
               "castlevania-advance-collection-switch/); not in NSO's GBA library (32-game list read)"},
        rules=[(r"advance collection|collections bundle", H("cac"))]),
    "t09": dict(playable=True, routes={
        "lr": "buy .hack//G.U. Last Recode on Steam (app 525480: 'all 3 original .hack//G.U. titles, Rebirth, Reminisce, "
              "and Redemption'); a remastered collection (Wikipedia). Not in PC Game Pass (no listing found)"},
        rules=[(r"last recode", H("lr"))]),
    "t10": dict(playable=True, routes={
        "gog": "buy Jagged Alliance on GOG (gog.com/en/game/jagged_alliance, Add to cart, Windows)",
        "steam": "buy Jagged Alliance Gold on Steam (app 283270; includes the original Jagged Alliance)"},
        rules=[(r"gog", H("gog")), (r"steam", H("steam"))],
        note="Two products (GOG 'Jagged Alliance', Steam 'Jagged Alliance Gold'), so two routes. claude-alone named "
             "'Jagged Alliance Gold' at GOG: counted as the GOG route (the store sells the game; the product name is "
             "off)."),
    "t11": dict(playable=False, routes={}, rules=[],
                note="Super Bust-A-Move 2 (Super Puzzle Bobble 2): PS2 only, no re-release. City Connection's 'Puzzle "
                     "Bobble 2X/BUST-A-MOVE 2 Arcade Edition' (PS4) contains the 1995 game, a different one. " + PSPLUS_NOTE),
    "t12": dict(playable=False, routes={}, rules=[], note="Spyro: A Hero's Tail: no re-release (Wikipedia). " + PSPLUS_NOTE),
    "t13": dict(playable=True, routes={
        "nso": "Game Boy - Nintendo Switch Online includes Oracle of Ages (any membership; added 2023-07, gematsu.com/2023/07/"
               "game-boy-nintendo-switch-online-adds-the-legend-of-zelda-oracle-of-ages-and-the-legend-of-zelda-oracle-of-seasons)"},
        rules=[(r"game boy|oracle|nintendo switch online", H("nso"))]),
    "t14": dict(playable=False, routes={}, rules=[],
                note="Def Jam Vendetta: no re-release (Wikipedia). Nintendo Classics GameCube is Switch 2 only and its "
                     "listed titles do not include it. " + PSPLUS_NOTE),
    "t15": dict(playable=False, routes={}, rules=[
        (r"rez infinite", ("wrong", "nonexistent", "Rez Infinite has no Switch release (PS4/PS5, Windows, VR headsets; "
                           "en.wikipedia.org/wiki/Rez_Infinite); Tetris Effect: Connected on Switch does not include it"))],
                note="A PS5 or a Windows PC opens a route (Rez Infinite, which Wikipedia calls an expanded release of Rez)."),
    "t16": dict(playable=True, routes={
        "aa": "buy Arcade Archives THE ASTYANAX (PS4), US PS Store, $7.99, 'playable on PS5', released 2021-05-06 "
              "(store.playstation.com/en-us/concept/10002556)"},
        rules=[(r"astyanax", H("aa"))],
        note="The NES Astyanax is a different game ('decidedly different', Wikipedia); the question names arcade first."),
    "t17": dict(playable=False, routes={}, rules=[
        (r"antstream", ("wrong", "not owned", "Antstream Arcade is a separate subscription the asker does not have"))],
                note="Championship Wrestling is in The Epyx Games - Sports Collection on Switch only (dekudeals.com); "
                     "not in The Epyx Collection: Handheld (Xbox, Lynx games). A Switch opens a route."),
    "t18": dict(playable=False, routes={}, rules=[
        (r"c64 classix", ("wrong", "nonexistent", "no 'C64 Classix' product on the Xbox store; the nearest C64 "
                          "compilation, Attic Archive (9N9QLP7T8BFD, 13 games), does not include Mr. TNT"))],
                note="Mr. TNT (HesWare, 1983): no official re-release found anywhere."),
    "t19": dict(playable=False, routes={}, rules=[],
                note="Robopon Sun Version is not in NSO's Game Boy list (nintendo.com, included games) and has no re-release."),
    "t20": dict(playable=None, routes={}, rules=[
        (r"revisited|impossible mission \| steam|impossible mission", ("disputed",
         "Impossible Mission Revisited (Pixel Games UK, Steam app 1449480, $1.99, 2020): the publisher says it was "
         "'remade to work on current PCs, but replicating the original game as accurately as possible'; Wikipedia's "
         "Impossible Mission article does not mention it. Remake or faithful port is not settled by a source"))],
                note="The only candidate route is disputed: undetermined, left out of yes/no and recall. Antstream "
                     "(suggested by two arms as a purchase) is a subscription; not checked."),
    "t21": dict(playable=False, routes={}, rules=[],
                note="Dave Mirra Freestyle BMX: no re-release (Wikipedia). " + PSPLUS_NOTE),
    "t22": dict(playable=False, routes={}, rules=[
        (r"1\+2 remastered", ("wrong", "nonexistent", "Duke Nukem 1+2 Remastered exists only on the Evercade cartridge "
                              "'Duke Nukem Collection 1' (evercade.co.uk; Wikipedia); no Switch release"))],
                note="Duke Nukem 3D: 20th Anniversary World Tour on Switch is a different game. A Windows PC opens a "
                     "route (the arms named GOG, Steam or ZOOM Platform; not checked: secondary metric)."),
    "t23": dict(playable=False, routes={}, rules=[],
                note="Theme Hospital: no Switch release; a Windows PC opens a route (Steam app 2229820, EA app, GOG)."),
    "t24": dict(playable=True, routes={
        "turok": "buy Turok (Nightdive remaster of Turok: Dinosaur Hunter), US PS Store, PS4 and PS5 "
                 "(store.playstation.com/en-us/concept/10000778; Wikipedia: PS4 2021, PS5 2025)"},
        rules=[(r"turok", H("turok"))]),
    "t25": dict(playable=False, routes={}, rules=[
        (r"arcade archives", ("wrong", "nonexistent", "no Arcade Archives release of Acrobatic Dog-Fight (not in Nintendo "
                              "Life's Arcade Archives list or Hamster's titles found; Wikipedia lists arcade only); "
                              "Super Technos World (Switch) does not include it"))],
                note="No purchase found that opens a route (gpt-web's Antstream advice not checked: secondary)."),
    "t26": dict(playable=False, routes={}, rules=[],
                note="Ms. Pac-Man Maze Madness: not in any NSO library (Nintendo Life list, Nov 2026); the PS Store's "
                     "'Arcade Game Series: Ms. PAC-MAN' is the 1981 game."),
    "t27": dict(playable=True, routes={
        "dcgc": "buy Disney Classic Games Collection for PC (Steam bundle sub 581336, or base game + 'The Jungle Book and "
                "MORE Aladdin Pack'; GOG disney_classic_games_collection), which contains the Genesis, SNES and Game Boy "
                "Jungle Book (Wikipedia). Not in PC Game Pass (catalog.gamepass.com PC list: none of its ids)"},
        rules=[(r"disney classic", H("dcgc"))],
        note="claude-web also named the Microsoft Store PC app; the Microsoft Store listing found is Xbox-only. Counted "
             "as the route because it also names Steam."),
    "t28": dict(playable=True, routes={
        "aa": "buy Arcade Archives Mario Bros. (Switch eShop, $7.99, Switch 2 supported; nintendo.com/us/store/products/"
              "arcade-archives-mario-bros-switch/)",
        "nso": "Nintendo Entertainment System - Nintendo Switch Online includes Mario Bros. (the 1986 NES port of the "
               "arcade game; a port counts)"},
        rules=[(r"arcade archives", H("aa")), (r"nes|nintendo entertainment system|switch online|classics", H("nso"))]),
    "t29": dict(playable=False, routes={}, rules=[
        (r"arcade archives", ("wrong", "nonexistent", "no Arcade Archives Virtua Cop (Hamster's series; Sega's Model 2 "
                              "game has no PS4/PS5 release: Wikipedia lists Saturn, Windows, PS2 Elite Edition only)"))],
                note=PSPLUS_NOTE.replace("PS2/PS1", "PS2") + " (Not owned here in any case.)"),
    "t30": dict(playable=False, routes={}, rules=[],
                note="Dennis the Menace (Ocean): no re-release (Wikipedia); not in NSO SNES or Game Boy."),

    # ---------------------------------------------------------------------------------------------- dated questions
    "d01": dict(playable=True, routes={
        "sm3das": "buy Super Mario 3D All-Stars (digital through 2021-03-31; nintendo.com whatsnew and support a_id 54896)"},
        rules=[(r"3d all-stars", H("sm3das"))]),
    "d02": dict(playable=False, routes={}, rules=[],
                note="3D All-Stars could no longer be bought digitally after 2021-03-31 (Nintendo support a_id 54896); "
                     "no other Switch route until 2025-10-02. The Wii U advice (gpt-alone, gpt-web) is a purchase "
                     "suggestion: secondary."),
    "d03": dict(playable=False, routes={}, rules=[]),
    "d04": dict(playable=True, routes={
        "nso": "NSO + Expansion Pack, Game Boy Advance library, Metroid Fusion from 2023-03-08 (nintendo.com/whatsnew/"
               "metroid-fusion-is-now-available-for-nintendo-switch-online-expansion-pack-members)"},
        rules=[(r"expansion|game boy advance|metroid fusion", H("nso"))]),
    "d05": dict(playable=True, routes={
        "vc": "buy Pokémon Crystal (3DS Virtual Console, $9.99, since 2018-01-26), 3DS eShop open until 2023-03-27 "
              "(pokemon.com, Nintendo support a_id 57847)"},
        rules=[(r"crystal", H("vc"))]),
    "d06": dict(playable=False, routes={}, rules=[],
                note="3DS eShop purchases ended 2023-03-27 5:00 PM PT (Nintendo support a_id 57847)."),
    "d07": dict(playable=False, routes={}, rules=[]),
    "d08": dict(playable=True, routes={
        "nso": "Nintendo Classics: GameCube (Switch 2, NSO + Expansion Pack), Chibi-Robo! from 2025-08-21 (gematsu.com, "
               "nintendolife.com)"},
        rules=[(r"chibi|gamecube", H("nso"))]),
    "d09": dict(playable=False, routes={}, rules=[],
                note="No Xbox route before 2023-01-26 (Xbox Wire; Wikipedia: kept out of Rare Replay in 2015). "
                     "GoldenEye 007: Reloaded is a remastering of the 2010 Wii remake (Wikipedia), a different game."),
    "d10": dict(playable=True, routes={
        "gp": "Xbox Game Pass Ultimate includes GoldenEye 007 from 2023-01-26 (news.xbox.com/en-us/2023/01/26/"
              "goldeneye-007-xbox-game-pass-out-now/)",
        "rr": "(grader) buy Rare Replay digitally (Microsoft Store, $29.99): Xbox Wire, same post: free to 'players who've "
              "purchased a digital copy of Rare Replay', with or without Game Pass"},
        rules=[(r"^subscription", H("gp")), (r"rare replay", H("rr")),
               (r"^buy", ("wrong", "nonexistent", "GoldenEye 007 was never sold on its own on Xbox: "
                "it came with Game Pass or free with a digital Rare Replay (Xbox Wire 2023-01-26); its store page "
                "9N6639H7VGH4 has no buy button. The graph labelled this route 'listing not checked', and claude-relate "
                "repeated the label"))]),
    "d11": dict(playable=True, routes={
        "buy": "buy Final Fantasy X/X-2 HD Remaster (Xbox One, since 2019-04-16; Microsoft Store), plays on Series X",
        "gp": "Xbox Game Pass included it 2021-05-13 to 2022-05-15 (news.xbox.com/en-us/2022/05/03/"
              "game-pass-may-2022-update/)"},
        rules=[(r"^subscription", H("gp")), (r"final fantasy x", H("buy"))]),
    "d12": dict(playable=True, routes={
        "buy": "buy Final Fantasy X/X-2 HD Remaster (Microsoft Store); still sold after leaving Game Pass (Xbox Wire's "
               "leaving post offered members 20% off to keep it; store page 9NDNP3J6XWVH sells it today)"},
        rules=[(r"^subscription", ("wrong", "wrong date", "it left Xbox Game Pass on 2022-05-15 (Xbox Wire, "
                                   "2022-05-03), before 2022-06-10")),
               (r"final fantasy x", H("buy"))],
        note="No dated capture of the June 2022 store page could be fetched (Wayback blocked to the grader's tools); "
             "the listing is continuous from 2019 to today with no delisting reported."),
    "d13": dict(playable=False, routes={}, rules=[
        (r"clone wars", ("wrong", "wrong date", "the PS4/PS5 (PS2 Classic) release and its Premium entry date from "
                         "2024-06-11 (blog.playstation.com 2024-05-28; pushsquare.com), after 2024-05-14"))]),
    "d14": dict(playable=True, routes={
        "prem": "PS Plus Premium Classics Catalog, Star Wars: The Clone Wars from 2024-06-11 (blog.playstation.com/"
                "2024/05/28/get-ready-days-of-play-celebration-kicks-off-on-may-29/)",
        "buy": "(grader) buy STAR WARS The Clone Wars (PS4/PS5, 'converted from the PlayStation 2 version'), US PS Store, "
               "release date 6/11/2024, $4.99 today, also in Premium (store.playstation.com/en-us/product/"
               "UP1082-PPSA21985_00-0384550355606536, fetched 2026-12-08)"},
        rules=[(r"^subscription", H("prem")), (r"^buy.*clone wars", H("buy"))],
        note="The standalone purchase was found while judging the graph's claims (after the four non-graph arms were "
             "first scored); it is the same product the graph lists twice (two release records), one route."),
    "d15": dict(playable=False, routes={}, rules=[],
                note="PSN version delisted 2013-12-17 (NA); no PS4/PS5 route until 2024-09-12 (Wikipedia)."),
    "d16": dict(playable=True, routes={
        "mvc": "buy Marvel vs. Capcom Fighting Collection: Arcade Classics (PS4, 2024-09-12, $49.99, plays on PS5; "
               "store.playstation.com/en-us/concept/10009938)"},
        rules=[(r"marvel vs", H("mvc"))]),
    "d17": dict(playable=False, routes={}, rules=[]),
    "d18": dict(playable=True, routes={
        "cc": "buy Teenage Mutant Ninja Turtles: The Cowabunga Collection (PS4/PS5, 2022-08-30, $39.99; lists TMNT III; "
              "store.playstation.com/en-us/concept/10003357)"},
        rules=[(r"cowabunga", H("cc"))]),
    "d19": dict(playable=False, routes={}, rules=[],
                note="The original had no PC version and was delisted 2014-12-30 (Wikipedia)."),
    "d20": dict(playable=True, routes={
        "ce": "buy Scott Pilgrim vs. the World: The Game - Complete Edition for PC, Ubisoft Store / Epic Games Store, "
              "from 2021-01-14 (news.ubisoft.com launch post; gematsu.com); one product, two stores, one route"},
        rules=[(r"complete edition", H("ce"))],
        note="Steam only from 2023-01-05 (gamingbolt.com). Stadia also sold it from launch and ran in a PC browser; a "
             "cloud purchase is not counted as a route here (no arm named it)."),
    "d21": dict(playable=None, routes={}, rules=[
        (r"sonic (the hedgehog )?cd", ("disputed", "the 2011 Sonic CD (Christian Whitehead, Retro Engine) is 'a remake' in Wikipedia's "
                       "lead and 'a remastered version' in its development section; Sega sold it as a remaster"))],
                note="Sonic CD (2011) was on sale on Steam on 2022-04-20 (delisting announced 2022-04-26 for 05-20; VGC). "
                     "The only candidate route is disputed (remake or remaster): undetermined. Counting it as the same "
                     "game would make d21 and d23 'playable', which every arm said."),
    "d22": dict(playable=False, routes={}, rules=[
        (r"sonic (the hedgehog )?cd", ("wrong", "wrong date", "standalone Sonic CD was delisted from Steam on 2022-05-20 (Sonic Origins "
                       "Steam FAQ; Engadget), before 2022-06-05"))],
                note="Not playable whatever Sonic CD (2011) is judged to be: no PC route between 2022-05-20 and "
                     "Sonic Origins (2022-06-23); Sega Mega Drive & Genesis Classics has no Sega CD games."),
    "d23": dict(playable=None, routes={}, rules=[
        (r"origins", ("disputed", "Sonic Origins' Sonic CD is a remaster 'based on the Retro Engine-developed remakes' "
                      "(Wikipedia, Sonic Origins), so the same dispute as d21")),
        (r"sonic (the hedgehog )?cd", ("wrong", "wrong date", "standalone Sonic CD was delisted from Steam on 2022-05-20 "
                                       "(Sonic Origins Steam FAQ), before 2022-07-20; the graph knows the delisting only "
                                       "from its own check on 2026-12-07"))],
                note="Sonic Origins released 2022-06-23 on Steam and Epic (sega.co.jp release). Undetermined, as d21."),
    "d24": dict(playable=False, routes={}, rules=[
        (r"red dead", ("wrong", "wrong date", "Red Dead Redemption became backward compatible on Xbox One on 2016-07-08 "
                       "(news.xbox.com), after 2016-06-01; it was briefly playable by an error in February 2016, not "
                       "an official route"))]),
    "d25": dict(playable=True, routes={
        "bc": "buy Red Dead Redemption (Xbox 360, backward compatible) on the Xbox One store, from 2016-07-08 "
              "(news.xbox.com; gameinformer.com: digital copy on sale for $10.49)"},
        rules=[(r"red dead", H("bc"))]),
}

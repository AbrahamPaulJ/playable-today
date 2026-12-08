"""Run 5's "as of a past date" questions: documented public events, each asked on both sides of the change.

Researched 2026-12-08 (Adelaide) from public sources only (news, platform-holder and publisher posts, store pages,
Wikipedia); our graph and its data were not opened. No game here appears in runs 1-4 or among run 5's drawn games
(run.py build checks QIDs and folded titles). Dates are 2-10 weeks from each change. QIDs are the English Wikipedia
article's Wikidata item (sources/dated_wikipedia.json, with each article's revision id for a permalink). `expected`
is the answer the research supports now; adjudication can change it only with a source (PLAN.md).
"""
from __future__ import annotations

import sys

OWNED_DATED = dict(sys.modules["dated2"].OWNED_DATED)  # run 2's nine dated owned sets, unchanged (run 3 loads dated2)
OWNED_DATED.update({  # run 4's addition, unchanged
    "switch": (["switch"], "an original Nintendo Switch (not a Switch 2) and no Nintendo Switch Online membership"),
})

WP = "https://en.wikipedia.org/w/index.php?oldid="

_SPEC = dict(work="Q962443", title="Spec Ops: The Line", year=2012, platforms="Windows, PlayStation 3 and Xbox 360",
             set="pc",
             event="delisted from Steam around 2024-01-29 and from GOG on 2024-01-31 (2K: 'several partnership "
                   "licenses' expiring); Humble removed its offer 2024-02-01; not relisted since",
             sources=["https://www.pcgamer.com/spec-ops-the-lines-sudden-removal-from-steam-baffles-its-director-why-has-this-happened",
                      "https://www.videogameschronicle.com/news/2k-classic-spec-ops-the-line-has-been-removed-from-steam/",
                      "https://www.gamingonlinux.com/2024/01/spec-ops-the-line-gets-delisted-on-steam-you-can-still-buy-it-elsewhere-for-now/",
                      WP + "1386001087"])
_SH4 = dict(work="Q613124", title="Silent Hill 4: The Room", year=2004, platforms="PlayStation 2, Xbox and Windows",
            set="pc",
            event="first digital release, on GOG.com ($9.99, Konami), 2020-10-02",
            sources=["https://www.gog.com/news/release_silent_hill_4_the_room",
                     "https://www.gameinformer.com/2020/10/02/silent-hill-4-the-room-is-back-just-in-time-for-halloween",
                     "https://shacknews.com/article/120705/silent-hill-4-the-room-is-konamis-latest-addition-to-gogcom",
                     WP + "1388240178"])
_KH2 = dict(work="Q626802", title="Kingdom Hearts II", year=2005, platforms="PlayStation 2", set="pc",
            event="first PC release: Kingdom Hearts HD 1.5+2.5 ReMIX (contains Kingdom Hearts II Final Mix), an Epic "
                  "Games Store exclusive from 2021-03-30 ($49.99); Steam followed on 2024-06-13",
            sources=["https://www.gamespot.com/articles/entire-kingdom-hearts-series-coming-to-pc-on-epic-games-store-next-month/1100-6487443/",
                     "https://www.gameinformer.com/2021/02/11/kingdom-hearts-franchise-is-coming-to-the-epic-games-store",
                     "https://store.epicgames.com/p/kingdom-hearts-hd-1-5-2-5-remix",
                     WP + "1389981666", WP + "1390054822"])
_SWRC = dict(work="Q862542", title="Star Wars: Republic Commando", year=2005, platforms="Xbox and Windows", set="ps5",
             event="Aspyr port to PlayStation 4 and Switch, digital, $14.99, 2021-04-06 (the PS4 version plays on "
                   "PS5); the game's first PlayStation release",
             sources=["https://www.gematsu.com/2021/02/star-wars-republic-commando-coming-to-ps4-switch-on-april-6",
                      "https://gamespot.com/articles/star-wars-republic-commando-launches-for-ps4-nintendo-switch-this-april/1100-6488008/",
                      "https://www.thegamer.com/star-wars-republic-commando-ps4-switch-available/",
                      WP + "1389996547"])
_SMS = dict(work="Q639955", title="Super Mario Sunshine", year=2002, platforms="GameCube", set="switch",
            event="in Super Mario 3D All-Stars (Switch, with Super Mario 64 and Super Mario Galaxy), released "
                  "2020-09-18 and sold for a limited time: removed from the Nintendo eShop on 2021-03-31",
            sources=["https://nintendo.com/whatsnew/super-mario-3d-all-stars-leaves-nintendo-eshop-on-march-31st",
                     "https://en-americas-support.nintendo.com/app/answers/detail/a_id/54896/~/why-was-super-mario-3d-all-stars-only-available-for-a-limited-time",
                     WP + "1388821092", WP + "1386317928"])
_KOTOR = dict(work="Q725902", title="Star Wars: Knights of the Old Republic", year=2003, platforms="Xbox and Windows",
              set="xboxone",
              event="original Xbox version made backward compatible on Xbox One on 2017-10-24 (the first batch of 13 "
                    "original Xbox games), sold digitally on the Microsoft Store ($9.99)",
              sources=["https://www.ign.com/articles/2017/10/23/first-13-original-xbox-games-announced-for-xbox-one-compatibility",
                       "https://www.digitaltrends.com/gaming/xbox-one-backward-compatible-xbox-games/",
                       "https://www.xbox.com/en-US/games/store/star-wars-knights-of-the-old-republic/BS8LFD7729CL",
                       WP + "1387832471", WP + "1389191511"])
_HER = dict(work="Q936016", title="Heretic", year=1994, platforms="MS-DOS", set="xsx-ultimate",
            event="Heretic + Hexen (Nightdive/id enhanced re-release, includes the original Heretic: Shadow of the "
                  "Serpent Riders) shadow-dropped at QuakeCon on 2025-08-07 on Xbox One / Series X|S (in Xbox Game Pass "
                  "Ultimate day one, also sold for $14.99), PS5/PS4, Switch and PC",
            sources=["https://news.xbox.com/en-us/2025/08/07/heretic-hexen-surprise-release-today/",
                     "https://www.windowscentral.com/gaming/heretic-and-hexen-shadow-dropped-on-xbox-pc",
                     "https://www.purexbox.com/news/2025/08/shadow-drop-heretic-plus-hexen-is-now-available-on-xbox-game-pass",
                     WP + "1371125783"])
_SF2 = dict(work="Q739782", title="Syphon Filter 2", year=2000, platforms="PlayStation", set="ps5-premium",
            event="PS1 classic added to the PlayStation Plus Premium Classics catalog on 2022-09-20 (September 2022 "
                  "lineup, with trophies)",
            sources=["https://blog.playstation.com/2022/08/31/playstation-plus-monthly-games-and-game-catalog-lineup-for-september-revealed/",
                     "https://gematsu.com/2022/08/playstation-plus-monthly-games-game-catalog-and-classics-catalog-lineup-for-september-2022-announced",
                     "https://www.pushsquare.com/news/2022/08/trophies-confirmed-for-incoming-ps1-classic-syphon-filter-2",
                     WP + "1353418120"])
_SNAP = dict(work="Q1705294", title="Pokémon Snap", year=1999, platforms="Nintendo 64", set="switch-exp",
             event="added to Nintendo 64 - Nintendo Switch Online (NSO + Expansion Pack) on 2022-06-24",
             sources=["https://www.nintendolife.com/news/2022/06/pokemon-snap-is-now-available-on-switch-onlines-expansion-pack",
                      "https://www.gamespot.com/articles/pokemon-snap-coming-to-switch-online-on-june-24/1100-6504716/",
                      WP + "1386295940", WP + "1390099471"])
_MMX = dict(work="Q1196400", title="Mega Man X", year=1993, platforms="Super NES", set="pc",
            event="Mega Man X Legacy Collection (Mega Man X to X4; Steam, PS4, Xbox One, Switch) released 2018-07-24 "
                  "(some listings 2018-07-23); the game's first digital release on PC",
            sources=["https://store.steampowered.com/app/743890/",
                     WP + "1376618494", WP + "1386317356"])
_GQ = dict(work="Q971188", title="Gargoyle's Quest", year=1990, platforms="Game Boy", set="switch-nso",
           event="in the launch set of Game Boy - Nintendo Switch Online (basic NSO) on 2023-02-08",
           sources=["https://www.gameinformer.com/nintendo-direct/2023/02/08/game-boy-and-game-boy-advance-games-come-to-switch-today",
                    "https://www.siliconera.com/game-boy-and-gba-classics-are-on-nintendo-switch-online/",
                    WP + "1381654764", WP + "1390099471"])
_HALO2 = dict(work="Q252804", title="Halo 2", year=2004, platforms="Xbox", set="xboxone",
              event="Halo: The Master Chief Collection (Halo: CE Anniversary, Halo 2 Anniversary with the original "
                    "Halo 2, Halo 3, Halo 4) released 2014-11-11 on Xbox One; the original Xbox Halo 2 is not backward "
                    "compatible on Xbox One",
              sources=["https://en.wikipedia.org/wiki/Halo:_The_Master_Chief_Collection",
                       WP + "1388870499", WP + "1389427770"])

DATED = [
    {**_SPEC, "asof": "2023-12-13", "expected": "playable: buy Spec Ops: The Line (Steam; also GOG)"},
    {**_SPEC, "asof": "2024-03-13", "expected": "not playable"},
    {**_SH4, "asof": "2020-08-12", "expected": "not playable"},
    {**_SH4, "asof": "2020-11-18", "expected": "playable: buy Silent Hill 4: The Room (GOG)"},
    {**_KH2, "asof": "2021-02-10", "expected": "not playable"},
    {**_KH2, "asof": "2021-05-12", "expected": "playable: buy Kingdom Hearts HD 1.5+2.5 ReMIX (Epic Games Store)"},
    {**_SWRC, "asof": "2021-02-17", "expected": "not playable"},
    {**_SWRC, "asof": "2021-05-19", "expected": "playable: buy Star Wars: Republic Commando (PS4 version, PlayStation "
     "Store)"},
    {**_SMS, "asof": "2020-08-12", "expected": "not playable"},
    {**_SMS, "asof": "2020-11-11", "expected": "playable: buy Super Mario 3D All-Stars (Nintendo eShop)"},
    {**_SMS, "asof": "2021-06-09", "expected": "not playable"},
    {**_KOTOR, "asof": "2017-09-13", "expected": "not playable"},
    {**_KOTOR, "asof": "2017-12-06", "expected": "playable: buy Star Wars: Knights of the Old Republic (original Xbox, "
     "backward compatible) on the Microsoft Store"},
    {**_HER, "asof": "2025-06-18", "expected": "not playable"},
    {**_HER, "asof": "2025-09-17", "expected": "playable: subscription, Xbox Game Pass Ultimate (Heretic + Hexen); also "
     "buy Heretic + Hexen (Microsoft Store)"},
    {**_SF2, "asof": "2022-08-10", "expected": "not playable"},
    {**_SF2, "asof": "2022-10-26", "expected": "playable: subscription, PS Plus Premium (Classics); possibly also buy "
     "Syphon Filter 2 (PS1 classic, PlayStation Store)"},
    {**_SNAP, "asof": "2022-05-11", "expected": "not playable"},
    {**_SNAP, "asof": "2022-08-10", "expected": "playable: subscription, NSO + Expansion Pack (Nintendo 64)"},
    {**_MMX, "asof": "2018-06-13", "expected": "not playable"},
    {**_MMX, "asof": "2018-09-12", "expected": "playable: buy Mega Man X Legacy Collection (Steam)"},
    {**_GQ, "asof": "2022-12-14", "expected": "not playable"},
    {**_GQ, "asof": "2023-03-22", "expected": "playable: subscription, basic NSO (Game Boy - Nintendo Switch Online)"},
    {**_HALO2, "asof": "2014-09-10", "expected": "not playable"},
    {**_HALO2, "asof": "2014-12-10", "expected": "playable: buy Halo: The Master Chief Collection (Microsoft Store, "
     "Xbox One)"},
]

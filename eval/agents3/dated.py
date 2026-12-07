"""Run 3's "as of a past date" questions: documented public events, each asked on both sides of the change.

Researched 2026-12-08 from public sources only (news, platform-holder and publisher posts, Wikipedia, store pages);
our graph and its data were not opened. No game here appears in run 1 or run 2, or in run 3's drawn "today" and list
games (run.py build checks QIDs and titles). Dates are 2-10 weeks from each change, so a time-zone or one-day
disagreement between sources cannot matter. QIDs are the English Wikipedia article's Wikidata item
(sources/dated_wikipedia.json, with each article's revision id for a permalink). `expected` is the answer the research
supports now; adjudication can change it only with a source (PLAN.md).
"""
from __future__ import annotations

import sys

OWNED_DATED = dict(sys.modules["dated2"].OWNED_DATED)  # run 2's nine dated owned sets, unchanged (run.py loads dated2)
OWNED_DATED.update({
    "wiiu": (["wiiu"], "a Wii U and nothing else"),
    "xsx": (["xboxseries"], "an Xbox Series X and no Xbox subscription"),
})

WP = "https://en.wikipedia.org/wiki/"

_ALANWAKE = dict(work="Q575505", title="Alan Wake", year=2010, platforms="Xbox 360", set="pc",
                 event="PC version delisted from Steam and GOG on 2017-05-16 (music licences expired); relisted on Steam "
                       "and GOG on 2018-10-25 after Microsoft renegotiated the licences",
                 sources=["https://www.gematsu.com/2018/10/alan-wake-relisted-on-steam",
                          "https://gameinformer.com/2018/10/25/alan-wake-returns-to-pc-after-microsoft-renegotiates-music-licenses",
                          "https://delistedgames.com/?p=2878",
                          "https://en.wikipedia.org/w/index.php?oldid=1387623807"])
_CRIMSON = dict(work="Q629055", title="Crimson Skies: High Road to Revenge", year=2003, platforms="Xbox",
                set="xboxone",
                event="one of the first 13 original Xbox games made backward compatible on Xbox One, 2017-10-24, "
                      "with digital purchase on the Microsoft Store ($9.99)",
                sources=["https://news.xbox.com/en-us/2017/10/23/play-three-generations-of-games-better-on-xbox-one-2/",
                         "https://www.windowscentral.com/original-xbox-backwards-compatibility-hits-xbox-one-october-24",
                         "https://www.xbox.com/en-US/games/store/crimson-skies-high-road-to-revenge/C4B8XR1LCXR5",
                         "https://en.wikipedia.org/w/index.php?oldid=1371369409"])
_GOLD = dict(work="Q25991446", title="Pokémon Gold", year=1999, platforms="Game Boy Color", set="3ds",
             event="released on the Nintendo 3DS Virtual Console (3DS eShop, $9.99) on 2017-09-22",
             sources=["https://gematsu.com/2017/06/pokemon-gold-silver-coming-3ds-virtual-console-september-22",
                      "https://www.pokemon.com/uk/pokemon-video-games/pokemon-gold-version-and-pokemon-silver-version",
                      "https://www.gamespot.com/articles/pokemon-gold-and-silver-coming-to-3ds-virtual-cons/1100-6450589/",
                      "https://en.wikipedia.org/w/index.php?oldid=1389181492"])
_DIABLO = dict(work="Q220960", title="Diablo", year=1996, platforms="Windows", set="pc",
               event="first digital re-release, on GOG.com (Windows, $9.99), 2019-03-07 (US 2019-03-06 evening in "
                     "some reports)",
               sources=["https://www.gameinformer.com/2019/03/07/blizzards-original-diablo-is-available-on-gogs-storefront",
                        "https://thenextweb.com/news/blizzard-gog-diablo-original-release",
                        "https://www.aol.com/news/2019-03-07-diablo-blizzard-original-rerelease.html",
                        "https://en.wikipedia.org/w/index.php?oldid=1389024151"])
_STUNT = dict(work="Q284064", title="Stunt Race FX", year=1994, platforms="Super NES", set="switch-nso",
              event="in the launch lineup of Super Nintendo Entertainment System - Nintendo Switch Online (basic NSO) "
                    "on 2019-09-05; its first re-release on any system",
              sources=["https://www.videogameschronicle.com/news/snes-games-coming-to-nintendo-switch-online-this-week/",
                       "https://www.destructoid.com/?p=242400",
                       "https://techcrunch.com/2019/09/04/nintendo-switch-online-gets-snes-games-september-5-plus-new-snes-controllers/",
                       "https://en.wikipedia.org/w/index.php?oldid=1373663447"])
_KH = dict(work="Q225912", title="Kingdom Hearts", year=2002, platforms="PlayStation 2", set="pc",
           event="Kingdom Hearts HD 1.5+2.5 ReMIX (contains Kingdom Hearts Final Mix, HD) and the rest of the series "
                 "came to PC on 2021-03-30, Epic Games Store exclusive (Steam followed 2024-06-13)",
           sources=["https://www.gematsu.com/2021/02/kingdom-hearts-series-coming-to-pc-on-march-30",
                    "https://gameinformer.com/2021/02/11/kingdom-hearts-franchise-is-coming-to-the-epic-games-store",
                    "https://store.epicgames.com/p/kingdom-hearts-hd-1-5-2-5-remix",
                    "https://en.wikipedia.org/w/index.php?oldid=1386963560", WP + "Kingdom_Hearts_HD_1.5_%2B_2.5_Remix"])
_BANJO = dict(work="Q129000", title="Banjo-Kazooie", year=1998, platforms="Nintendo 64", set="switch-exp",
              event="added to Nintendo 64 - Nintendo Switch Online (+ Expansion Pack) on 2022-01-20",
              sources=["https://www.imore.com/banjo-kazooie-set-hit-nintendo-switch-online-expansion-pack-jan-20",
                       "https://mobilesyrup.com/2022/01/19/banjo-kazooie-nintendo-switch-online-expansion-pack-january-20th/",
                       "https://www.videogameschronicle.com/news/banjo-kazooie-is-coming-to-nintendo-switch-online-in-january-2022",
                       "https://en.wikipedia.org/w/index.php?oldid=1384396732"])
_PRIME = dict(work="Q1765733", title="Metroid Prime", year=2002, platforms="GameCube", set="wiiu",
              event="Metroid Prime Trilogy (contains Metroid Prime, Wii version) sold on the Wii U eShop from "
                    "2015-01-29; Wii U eShop purchases ended 2023-03-27 5:00 PM PT (store credit only after 2022 "
                    "card/code changes, as for run 2's 3DS question)",
              sources=["https://gameinformer.com/b/news/archive/2015/01/29/metroid-prime-trilogy-lands-on-wii-u-today",
                       "https://www.nintendolife.com/news/2015/01/week_three_of_the_eshop_throwback_sale_goes_live_in_north_america",
                       "https://en-americas-support.nintendo.com/app/answers/detail/a_id/57847",
                       "https://gematsu.com/2022/07/wii-u-and-3ds-nintendo-eshop-sales-to-end-on-march-27-2023",
                       "https://en.wikipedia.org/w/index.php?oldid=1386531276", "https://en.wikipedia.org/w/index.php?oldid=1383239812"])
_TR = dict(work="Q317620", title="Tomb Raider", year=1996, platforms="Sega Saturn, PlayStation and MS-DOS", set="ps5",
           event="Tomb Raider I-III Remastered (remaster with an original-graphics toggle; PS5/PS4, Switch, Xbox, "
                 "PC) released 2024-02-14",
           sources=["https://gematsu.com/2023/09/tomb-raider-i-ii-iii-remastered-announced-for-ps5-xbox-series-ps4-xbox-one-switch-and-pc",
                    "https://gamespress.com/Tomb-Raider-I-III-Remastered-Starring-Lara-Croft-Launches-Today-on-PC-",
                    WP + "Tomb_Raider_I%E2%80%93III_Remastered",
                    "https://en.wikipedia.org/w/index.php?oldid=1384352469"])
_RISTAR = dict(work="Q2154888", title="Ristar", year=1995, platforms="Sega Genesis", set="pc",
               event="Ristar (sold on its own and in SEGA Mega Drive and Genesis Classics on Steam) delisted from "
                     "Steam with 61 other Sega titles on 2024-12-06",
               sources=["https://www.gamingonlinux.com/2024/11/sega-mega-drive-and-genesis-classics-dreamcast-classics-get-delisted-in-december",
                        "https://www.videogameschronicle.com/news/over-60-classic-sega-games-are-being-delisted-from-digital-stores",
                        "https://pcgamer.com/games/sega-is-delisting-a-huge-number-of-its-greatest-classic-games-on-steam-probably-so-it-can-sell-you-a-new-collection",
                        "https://en.wikipedia.org/w/index.php?oldid=1385713930", "https://en.wikipedia.org/w/index.php?oldid=1368867530"])
_JPB = dict(work="Q54839", title="Star Wars Episode I: Jedi Power Battles", year=2000, platforms="PlayStation",
            set="xsx",
            event="Aspyr re-release (PS5/PS4, Xbox Series X|S / Xbox One, Switch, PC) on 2025-01-23 (Steam "
                  "2025-01-25 in some reports); not in Game Pass",
            sources=["https://starwars.com/news/star-wars-episode-i-jedi-power-battles-announce",
                     "https://gamedeveloper.com/press-release/aspyr-reveals-star-wars-episode-i-jedi-power-battles-releasing-on-pc-consoles-jan-23-2025",
                     "https://gematsu.com/2024/10/star-wars-episode-i-jedi-power-battles-remaster-announced-for-ps5-xbox-series-ps4-xbox-one-switch-and-pc",
                     "https://en.wikipedia.org/w/index.php?oldid=1350517013"])
_DINO2 = dict(work="Q1467263", title="Dino Crisis 2", year=2000, platforms="PlayStation", set="ps5-premium",
              event="PS1 classic on PS5/PS4 from 2026-10-20: in the PlayStation Plus Premium Classics Catalog and "
                    "(per the report) also sold on its own on the PlayStation Store",
              sources=["https://www.pushsquare.com/news/2026/10/ps1-classics-on-ps5-keep-on-coming-in-dino-crisis-2-out-next-week",
                       "https://insider-gaming.com/dino-crisis-2-amongst-new-ps-plus-additions-coming-in-2026/",
                       "https://en.wikipedia.org/w/index.php?oldid=1382397155"])

DATED = [
    {**_ALANWAKE, "asof": "2017-04-12", "expected": "playable: buy Alan Wake (Steam / GOG)"},
    {**_ALANWAKE, "asof": "2018-09-05", "expected": "not playable"},
    {**_ALANWAKE, "asof": "2018-12-05", "expected": "playable: buy Alan Wake (Steam / GOG)"},
    {**_CRIMSON, "asof": "2017-09-13", "expected": "not playable"},
    {**_CRIMSON, "asof": "2017-12-06", "expected": "playable: buy Crimson Skies: High Road to Revenge (original Xbox, "
     "backward compatible) on the Microsoft Store"},
    {**_GOLD, "asof": "2017-08-09", "expected": "not playable"},
    {**_GOLD, "asof": "2017-11-08", "expected": "playable: buy Pokémon Gold (3DS Virtual Console, 3DS eShop)"},
    {**_DIABLO, "asof": "2019-01-23", "expected": "not playable"},
    {**_DIABLO, "asof": "2019-04-17", "expected": "playable: buy Diablo (GOG)"},
    {**_STUNT, "asof": "2019-08-07", "expected": "not playable"},
    {**_STUNT, "asof": "2019-10-16", "expected": "playable: subscription, Nintendo Switch Online (SNES)"},
    {**_KH, "asof": "2021-02-10", "expected": "not playable"},
    {**_KH, "asof": "2021-05-12", "expected": "playable: buy Kingdom Hearts HD 1.5+2.5 ReMIX (Epic Games Store)"},
    {**_BANJO, "asof": "2021-12-08", "expected": "not playable"},
    {**_BANJO, "asof": "2022-03-02", "expected": "playable: subscription, NSO + Expansion Pack (Nintendo 64)"},
    {**_PRIME, "asof": "2023-02-15", "expected": "playable: buy Metroid Prime Trilogy (Wii U eShop)"},
    {**_PRIME, "asof": "2023-05-10", "expected": "not playable"},
    {**_TR, "asof": "2024-01-03", "expected": "not playable"},
    {**_TR, "asof": "2024-03-27", "expected": "playable: buy Tomb Raider I-III Remastered (PlayStation Store)"},
    {**_RISTAR, "asof": "2024-11-06", "expected": "playable: buy Ristar (Steam), or SEGA Mega Drive and Genesis "
     "Classics (Steam)"},
    {**_RISTAR, "asof": "2025-01-15", "expected": "not playable"},
    {**_JPB, "asof": "2024-12-11", "expected": "not playable"},
    {**_JPB, "asof": "2025-03-05", "expected": "playable: buy Star Wars: Episode I: Jedi Power Battles (Microsoft "
     "Store, Xbox Series X|S)"},
    {**_DINO2, "asof": "2026-09-09", "expected": "not playable"},
    {**_DINO2, "asof": "2026-11-25", "expected": "playable: subscription, PS Plus Premium (Classics Catalog); "
     "possibly also buy Dino Crisis 2 (PS1 classic, PlayStation Store)"},
]

"""The "as of a past date" questions: documented public events, each asked on both sides of the change.

Researched 2026-12-07 from public sources only (the research brief forbade opening this repo). QIDs come from the
English Wikipedia article's Wikidata item. `expected` is the answer the research supports today; adjudication can
change it only with a source (PLAN.md).
"""

OWNED_DATED = {
    "switch-nso": (["switch", "nso"], "an original Nintendo Switch with a basic Nintendo Switch Online membership "
                                      "(no Expansion Pack)"),
    "switch-exp": (["switch", "nso-expansion"], "an original Nintendo Switch with a Nintendo Switch Online + "
                                                "Expansion Pack membership"),
    "switch2-exp": (["switch2", "nso-expansion"], "a Nintendo Switch 2 with a Nintendo Switch Online + Expansion Pack "
                                                  "membership"),
    "3ds": (["3ds"], "a Nintendo 3DS and nothing else"),
    "xsx-ultimate": (["xboxseries", "gamepass-ultimate"], "an Xbox Series X with Xbox Game Pass Ultimate"),
    "ps5-premium": (["ps5", "psplus-premium"], "a PlayStation 5 with a PlayStation Plus Premium membership"),
    "ps5": (["ps5"], "a PlayStation 5 and no PlayStation Plus membership"),
    "pc": (["pc"], "a Windows PC and no game subscriptions"),
    "xboxone": (["xboxone"], "an Xbox One and no Xbox subscription"),
}

_GALAXY = dict(work="Q170489", title="Super Mario Galaxy", year=2007, platforms="Wii", set="switch-nso")
_GALAXY_SRC = [
    "https://nintendo.com/whatsnew/super-mario-3d-all-stars-leaves-nintendo-eshop-on-march-31st",
    "https://en-americas-support.nintendo.com/app/answers/detail/a_id/54896/",
    "https://en.wikipedia.org/wiki/Super_Mario_3D_All-Stars",
    "https://www.nintendolife.com/news/2025/09/super-mario-galaxy-1-and-2-bundle-confirmed-for-switch-launching-october",
    "https://en.wikipedia.org/wiki/Super_Mario_Galaxy",
]
_FUSION = dict(work="Q2478949", title="Metroid Fusion", year=2002, platforms="Game Boy Advance", set="switch-exp",
               event="added to Nintendo Switch Online + Expansion Pack (Game Boy Advance) on 2023-03-08 (US; some "
                     "outlets say 03-09)",
               sources=["https://nintendo.com/whatsnew/metroid-fusion-is-now-available-for-nintendo-switch-online-expansion-pack-members",
                        "https://www.gematsu.com/2023/03/game-boy-advance-nintendo-switch-online-adds-metroid-fusion-on-march-8"])
_CRYSTAL = dict(work="Q2351827", title="Pokémon Crystal", year=2000, platforms="Game Boy Color", set="3ds",
                event="3DS Virtual Console release 2018-01-26; Nintendo 3DS eShop purchases ended 2023-03-27 5:00 PM PT",
                sources=["https://en-americas-support.nintendo.com/app/answers/detail/a_id/57847",
                         "https://gematsu.com/2022/07/wii-u-and-3ds-nintendo-eshop-sales-to-end-on-march-27-2023",
                         "https://en.wikipedia.org/wiki/Pok%C3%A9mon_Crystal"])
_CHIBI = dict(work="Q20199237", title="Chibi-Robo!", year=2005, platforms="GameCube", set="switch2-exp",
              event="added to Nintendo Classics: GameCube (NSO + Expansion Pack, Switch 2) on 2025-08-21",
              sources=["https://www.gematsu.com/2025/08/nintendo-gamecube-nintendo-classics-adds-chibi-robo-on-august-21",
                       "https://www.nintendolife.com/news/2025/08/nintendo-expands-switch-2s-gamecube-library-this-week"])

_GOLDENEYE = dict(work="Q369086", title="GoldenEye 007", year=1997, platforms="Nintendo 64", set="xsx-ultimate",
                  event="came to Xbox One / Series X|S through Xbox Game Pass (and free for digital Rare Replay owners) "
                        "on 2023-01-26 (US; some sources say 01-27)",
                  sources=["https://news.xbox.com/en-us/2023/01/26/goldeneye-007-xbox-game-pass-out-now/",
                           "https://en.wikipedia.org/wiki/GoldenEye_007_(1997_video_game)"])
_FFX = dict(work="Q223381", title="Final Fantasy X", year=2001, platforms="PlayStation 2", set="xsx-ultimate",
            event="Final Fantasy X/X-2 HD Remaster (Xbox One, sold since 2019-04-16) was in Xbox Game Pass from "
                  "2021-05-13 and left it on 2022-05-15",
            sources=["https://news.xbox.com/en-us/2022/05/03/game-pass-may-2022-update/",
                     "https://www.purexbox.com/news/2022/05/another-seven-games-will-leave-xbox-game-pass-soon-may-10-15",
                     "https://www.siliconera.com/final-fantasy-xx-2-join-xbox-game-pass/",
                     "https://en.wikipedia.org/wiki/Final_Fantasy_X/X-2_HD_Remaster"])
_CLONE = dict(work="Q55232", title="Star Wars: The Clone Wars", year=2002, platforms="GameCube and PlayStation 2",
              set="ps5-premium",
              event="added to the PlayStation Plus Premium Classics Catalog (PS2) on 2024-06-11",
              sources=["https://blog.playstation.com/2024/05/28/get-ready-days-of-play-celebration-kicks-off-on-may-29/",
                       "https://videogameschronicle.com/news/days-of-play-2024-adds-new-ps2-classics-and-psvr-2-games-to-ps-plus",
                       "https://store.playstation.com/en-us/concept/10010584"])
_MVC2 = dict(work="Q383700", title="Marvel vs. Capcom 2: New Age of Heroes", year=2000, platforms="arcade", set="ps5",
             event="PSN/XBLA versions delisted December 2013; returned in Marvel vs. Capcom Fighting Collection: Arcade "
                   "Classics (PS4, plays on PS5) on 2024-09-12",
             sources=["https://gameinformer.com/b/news/archive/2013/12/17/digital-versions-of-marvel-vs-capcom-to-disappear-from-xbl-and-psn",
                      "https://en.wikipedia.org/wiki/Marvel_vs._Capcom_Fighting_Collection:_Arcade_Classics",
                      "https://en.wikipedia.org/wiki/Marvel_vs._Capcom_2:_New_Age_of_Heroes"])
_TMNT3 = dict(work="Q646691", title="Teenage Mutant Ninja Turtles III: The Manhattan Project", year=1991,
              platforms="Famicom / NES", set="ps5",
              event="Teenage Mutant Ninja Turtles: The Cowabunga Collection (PS4/PS5, includes it) released 2022-08-30",
              sources=["https://store.playstation.com/product/UP0101-PPSA04489_00-TMNTCOWABUNGAXXX",
                       "https://en.wikipedia.org/wiki/Teenage_Mutant_Ninja_Turtles:_The_Cowabunga_Collection"])
_SCOTT = dict(work="Q2080333", title="Scott Pilgrim vs. the World: The Game", year=2010,
              platforms="PlayStation 3 and Xbox 360", set="pc",
              event="delisted 2014-12-30 (no PC version existed); Complete Edition released 2021-01-14 incl. Windows "
                    "(Epic Games Store, Ubisoft Store)",
              sources=["https://news.ubisoft.com/en-us/article/75TojVNixPdzaAU00QjKDU/scott-pilgrim-vs-the-world-the-game-complete-edition-out-now",
                       "https://gematsu.com/2020/12/scott-pilgrim-vs-the-world-the-game-complete-edition-launches-january-14-2021",
                       "https://en.wikipedia.org/wiki/Scott_Pilgrim_vs._the_World:_The_Game"])
_SONIC = dict(work="Q579708", title="Sonic CD", year=1993, platforms="Sega CD", set="pc",
              event="standalone Sonic CD (2011 version) delisted from Steam on 2022-05-20; Sonic Origins (includes it) "
                    "released 2022-06-23",
              sources=["https://steamcommunity.com/app/1794960/discussions/0/5019836142086739797",
                       "https://www.engadget.com/sega-delisting-digital-sonic-games-175230273.html",
                       "https://www.sega.co.jp/en/release/220623_1.html", "https://en.wikipedia.org/wiki/Sonic_CD"])
_RDR = dict(work="Q548203", title="Red Dead Redemption", year=2010, platforms="PlayStation 3 and Xbox 360",
            set="xboxone",
            event="Xbox One backward compatibility (digital purchase on Xbox One) from 2016-07-08",
            sources=["https://news.xbox.com/en-us/2016/07/08/red-dead-redemption-available-now-via-xbox-one-backward-compatibility/",
                     "https://gameinformer.com/b/news/archive/2016/07/08/red-dead-redemption-will-be-backward-compatible-on-xbox-one-this-week",
                     "https://en.wikipedia.org/wiki/Red_Dead_Redemption"])

DATED = [
    {**_GALAXY, "asof": "2021-03-03", "event": "Super Mario 3D All-Stars (contains Super Mario Galaxy) sold digitally "
     "2020-09-18 through 2021-03-31", "sources": _GALAXY_SRC,
     "expected": "playable: buy Super Mario 3D All-Stars (Switch eShop)"},
    {**_GALAXY, "asof": "2021-05-05", "event": "Super Mario 3D All-Stars left the eShop after 2021-03-31",
     "sources": _GALAXY_SRC, "expected": "not playable"},
    {**_FUSION, "asof": "2023-02-01", "expected": "not playable"},
    {**_FUSION, "asof": "2023-04-12", "expected": "playable: subscription, NSO + Expansion Pack (Game Boy Advance)"},
    {**_CRYSTAL, "asof": "2023-02-13", "expected": "playable: buy Pokémon Crystal (3DS Virtual Console, 3DS eShop)"},
    {**_CRYSTAL, "asof": "2023-04-24", "expected": "not playable"},
    {**_CHIBI, "asof": "2025-07-17", "expected": "not playable"},
    {**_CHIBI, "asof": "2025-10-02", "expected": "playable: subscription, NSO + Expansion Pack (Nintendo Classics: "
     "GameCube on Switch 2)"},
    {**_GOLDENEYE, "asof": "2022-12-15", "expected": "not playable"},
    {**_GOLDENEYE, "asof": "2023-03-01", "expected": "playable: subscription, Xbox Game Pass Ultimate (possibly also: "
     "buy Rare Replay, which gave digital owners GoldenEye 007)"},
    {**_FFX, "asof": "2022-04-15", "expected": "playable: subscription, Xbox Game Pass Ultimate; buy Final Fantasy X/X-2 "
     "HD Remaster (Microsoft Store)"},
    {**_FFX, "asof": "2022-06-10", "expected": "playable: buy Final Fantasy X/X-2 HD Remaster (Microsoft Store) only"},
    {**_CLONE, "asof": "2024-05-14", "expected": "not playable"},
    {**_CLONE, "asof": "2024-07-02", "expected": "playable: subscription, PS Plus Premium (possibly also a standalone "
     "PS2 Classic purchase)"},
    {**_MVC2, "asof": "2024-08-01", "expected": "not playable"},
    {**_MVC2, "asof": "2024-10-10", "expected": "playable: buy Marvel vs. Capcom Fighting Collection: Arcade Classics "
     "(PS4 version on PS5)"},
    {**_TMNT3, "asof": "2022-08-01", "expected": "not playable"},
    {**_TMNT3, "asof": "2022-09-27", "expected": "playable: buy Teenage Mutant Ninja Turtles: The Cowabunga Collection"},
    {**_SCOTT, "asof": "2020-12-10", "expected": "not playable"},
    {**_SCOTT, "asof": "2021-02-18", "expected": "playable: buy Scott Pilgrim vs. the World: The Game - Complete Edition "
     "(Epic Games Store / Ubisoft Store)"},
    {**_SONIC, "asof": "2022-04-20", "expected": "playable: buy Sonic CD (Steam)"},
    {**_SONIC, "asof": "2022-06-05", "expected": "not playable"},
    {**_SONIC, "asof": "2022-07-20", "expected": "playable: buy Sonic Origins (Steam / Epic)"},
    {**_RDR, "asof": "2016-06-01", "expected": "not playable"},
    {**_RDR, "asof": "2016-08-05", "expected": "playable: buy Red Dead Redemption (Xbox 360, backward compatible) on "
     "the Xbox One store"},
]

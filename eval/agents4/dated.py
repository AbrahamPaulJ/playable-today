"""Run 4's "as of a past date" questions: documented public events, each asked on both sides of the change.

Researched 2026-12-08 (Adelaide) from public sources only (news, platform-holder and publisher posts, store pages,
Wikipedia); our graph and its data were not opened. No game here appears in runs 1-3 or among run 4's drawn games
(run.py build checks QIDs and folded titles). Dates are 2-10 weeks from each change. QIDs are the English Wikipedia
article's Wikidata item (sources/dated_wikipedia.json, with each article's revision id for a permalink). `expected`
is the answer the research supports now; adjudication can change it only with a source (PLAN.md).
"""
from __future__ import annotations

import sys

OWNED_DATED = dict(sys.modules["dated2"].OWNED_DATED)  # run 2's nine dated owned sets, unchanged (run 3 loads dated2)
OWNED_DATED.update({
    "switch": (["switch"], "an original Nintendo Switch (not a Switch 2) and no Nintendo Switch Online membership"),
})

WP = "https://en.wikipedia.org/w/index.php?oldid="

_AP = dict(work="Q266079", title="Alpha Protocol", year=2010, platforms="Windows, PlayStation 3 and Xbox 360", set="pc",
           event="delisted from Steam (and other digital stores) around 2019-06-20/22 when Sega's music rights expired; "
                 "not relisted since",
           sources=["https://www.pcgamer.com/alpha-protocol-has-been-removed-from-steam",
                    "https://www.dualshockers.com/alpha-protocol-pulled-steam/",
                    "https://www.windowscentral.com/segas-alpha-protocol-publishing-rights-expire-removed-steam",
                    "https://techraptor.net/content/alpha-protocol-removed-from-digital-storefronts-as-segas-publishing-rights-expire",
                    WP + "1386514091"])
_SS2 = dict(work="Q1371495", title="System Shock 2", year=1999, platforms="Windows", set="pc",
            event="first digital release, on GOG.com ($9.99, Night Dive Studios), 2013-02-14; Steam followed in May 2013",
            sources=["https://rpgcodex.net/article.php?id=8783",
                     "https://www.neowin.net/news/system-shock-2-finally-released-as-digital-download-on-gogcom/",
                     "https://www.engadget.com/2013/02/13/system-shock-2-coming-to-gog-com-steam/",
                     WP + "1390135309"])
_GB = dict(work="Q1514853", title="Ghostbusters: The Video Game", year=2009,
           platforms="Windows, PlayStation 3, Xbox 360, Wii, PlayStation 2 and Nintendo DS", set="pc",
           event="the 2009 PC version was delisted from Steam on 2017-02-06 (licence); Ghostbusters: The Video Game "
                 "Remastered came to PC on 2019-10-04 as an Epic Games Store exclusive (Steam later)",
           sources=["https://delistedgames.com/?p=3380",
                    "https://www.gamespew.com/2017/02/2009s-ghostbusters-game-disappeared-steam/",
                    "https://www.pcgamer.com/ghostbusters-the-video-game-remastered-is-about-to-end-its-epic-exclusivity-coming-to-steam/",
                    WP + "1384600423"])
_MGS = dict(work="Q6582527", title="Metal Gear Solid", year=1998, platforms="PlayStation", set="switch",
            event="Metal Gear Solid: Master Collection Vol. 1 (contains Metal Gear Solid, PS1 version; each game also "
                  "sold on its own) released 2023-10-24 on Switch, PS5/PS4, Xbox Series and PC; the game's first Switch "
                  "release",
            sources=["https://en.wikipedia.org/wiki/Metal_Gear_Solid:_Master_Collection_Vol._1",
                     WP + "1381812845", WP + "1389203483"])
_MINISH = dict(work="Q474798", title="The Legend of Zelda: The Minish Cap", year=2004, platforms="Game Boy Advance",
               set="switch-exp",
               event="in the launch set of Game Boy Advance - Nintendo Switch Online (NSO + Expansion Pack) on 2023-02-08",
               sources=["https://en.wikipedia.org/wiki/Nintendo_Classics", WP + "1390099471", WP + "1383249645"])
_DOS = dict(work="Q2287853", title="Castlevania: Dawn of Sorrow", year=2005, platforms="Nintendo DS", set="pc",
            event="Castlevania Dominus Collection (contains Dawn of Sorrow) shadow-dropped 2024-08-27 (US 2024-08-26 "
                  "in some listings) on Steam, Switch, PS5/PS4 and Xbox; the game's first PC release",
            sources=["https://store.steampowered.com/app/2369900/Castlevania_Dominus_Collection",
                     "https://www.konami.com/games/castlevania/dominus_collection/us/en-us/",
                     "https://bloody-disgusting.com/video-games/3827975/castlevania-dominus-collection-shadow-dropped-today-on-pc-consoles-trailer/",
                     WP + "1373823617"])
_BLAST = dict(work="Q339222", title="Blast Corps", year=1997, platforms="Nintendo 64", set="xboxone",
              event="included in Rare Replay (30 Rare games, Xbox One, $29.99), released 2015-08-04",
              sources=["https://en.wikipedia.org/wiki/Rare_Replay", WP + "1384343658", WP + "1378226093"])
_DRAGOON = dict(work="Q2562250", title="The Legend of Dragoon", year=1999, platforms="PlayStation", set="ps5-premium",
                event="PS1 classic on PS4/PS5 from 2023-02-21: in the PlayStation Plus Premium Classics catalog "
                      "(February 2023 lineup) and, per its store page, also sold on its own",
                sources=["https://blog.playstation.com/2023/02/15/playstation-plus-game-catalog-lineup-for-february-horizon-forbidden-west-the-quarry-resident-evil-7-biohazard-and-more/",
                         "https://www.siliconera.com/the-legend-of-dragoon-and-wild-arms-2-join-playstation-plus-premium/",
                         "https://store.playstation.com/product/UP9000-PPSA06702_00-SCUS944910000000",
                         WP + "1382377978"])
_SWBH = dict(work="Q55219", title="Star Wars: Bounty Hunter", year=2002, platforms="PlayStation 2 and GameCube",
             set="ps5",
             event="Aspyr re-release ($19.99) on PS5/PS4, Xbox Series/One, Switch and PC (Steam) on 2024-08-01",
             sources=["https://gamedeveloper.com/press-release/star-wars-bounty-hunter-returns-today-on-pc-consoles",
                      "https://gematsu.com/2024/06/star-wars-bounty-hunter-coming-to-ps5-xbox-series-ps4-xbox-one-switch-and-pc-on-august-1",
                      WP + "1380822277"])
_Q2 = dict(work="Q737103", title="Quake II", year=1997, platforms="Windows", set="xsx-ultimate",
          event="Quake II (enhanced re-release by Nightdive/id, includes the original campaign) shadow-dropped at "
                "QuakeCon on 2023-08-10 on Xbox Series X|S / One (in Xbox Game Pass day one, also sold for $9.99), "
                "PS5/PS4, Switch and PC",
          sources=["https://news.xbox.com/2023/08/10/quake-ii-enhanced-xbox/",
                   "https://www.windowscentral.com/gaming/xbox/quake-2-remaster-announced-at-quakecon-2023-now-available-on-xbox-game-pass",
                   "https://www.gamespot.com/articles/quake-2-remaster-released-includes-new-single-player-expansion-cross-play-and-more/1100-6516770/",
                   WP + "1385677744"])
_PDO = dict(work="Q335056", title="Panzer Dragoon Orta", year=2002, platforms="Xbox", set="xboxone",
            event="original Xbox game made backward compatible on Xbox One on 2018-04-17 (April 2018 batch), sold "
                  "digitally on the Microsoft Store",
            sources=["https://news.xbox.com/en-us/2018/04/10/backward-compatibility-april-update/",
                     "https://shacknews.com/article/104400/jade-empire-panzer-dragoon-orta--more-available-now-via-xbox-one-backwards-compatibility",
                     "https://xbox.com/en-us/games/store/panzer-dragoon-orta/C3LNP2Q4422J",
                     WP + "1387832471", WP + "1386318735"])
_SMS = dict(work="Q1476209", title="Super Mario Strikers", year=2005, platforms="GameCube", set="switch2-exp",
            event="added to Nintendo GameCube - Nintendo Classics (Switch 2, NSO + Expansion Pack) on 2025-07-03, "
                  "the first GameCube addition after the Switch 2 launch (2025-06-05)",
            sources=["https://www.gameinformer.com/2025/06/27/super-mario-strikers-is-the-next-gamecube-title-coming-to-nintendo-switch-online",
                     "https://www.engadget.com/gaming/nintendo/nintendo-is-adding-super-mario-strikers-to-its-switch-online-gamecube-library-130051271.html",
                     WP + "1388097758", WP + "1390099471"])

DATED = [
    {**_AP, "asof": "2019-05-08", "expected": "playable: buy Alpha Protocol (Steam)"},
    {**_AP, "asof": "2019-08-07", "expected": "not playable"},
    {**_SS2, "asof": "2013-01-09", "expected": "not playable"},
    {**_SS2, "asof": "2013-03-20", "expected": "playable: buy System Shock 2 (GOG)"},
    {**_GB, "asof": "2016-12-07", "expected": "playable: buy Ghostbusters: The Video Game (Steam)"},
    {**_GB, "asof": "2019-08-07", "expected": "not playable"},
    {**_GB, "asof": "2019-11-27", "expected": "playable: buy Ghostbusters: The Video Game Remastered (Epic Games Store)"},
    {**_MGS, "asof": "2023-09-06", "expected": "not playable"},
    {**_MGS, "asof": "2023-12-06", "expected": "playable: buy Metal Gear Solid: Master Collection Vol. 1, or Metal "
     "Gear Solid (Master Collection Version) on its own (Nintendo eShop)"},
    {**_MINISH, "asof": "2022-12-14", "expected": "not playable"},
    {**_MINISH, "asof": "2023-03-22", "expected": "playable: subscription, NSO + Expansion Pack (Game Boy Advance)"},
    {**_DOS, "asof": "2024-07-10", "expected": "not playable"},
    {**_DOS, "asof": "2024-10-09", "expected": "playable: buy Castlevania Dominus Collection (Steam)"},
    {**_BLAST, "asof": "2015-06-10", "expected": "not playable"},
    {**_BLAST, "asof": "2015-09-16", "expected": "playable: buy Rare Replay (Microsoft Store, Xbox One)"},
    {**_DRAGOON, "asof": "2023-01-11", "expected": "not playable"},
    {**_DRAGOON, "asof": "2023-04-05", "expected": "playable: subscription, PS Plus Premium (Classics); possibly also "
     "buy The Legend of Dragoon (PS1 classic, PlayStation Store)"},
    {**_SWBH, "asof": "2024-06-12", "expected": "not playable"},
    {**_SWBH, "asof": "2024-09-11", "expected": "playable: buy Star Wars: Bounty Hunter (PlayStation Store)"},
    {**_Q2, "asof": "2023-06-14", "expected": "not playable"},
    {**_Q2, "asof": "2023-10-04", "expected": "playable: subscription, Xbox Game Pass Ultimate (Quake II); also buy "
     "Quake II (Microsoft Store, $9.99)"},
    {**_PDO, "asof": "2018-02-21", "expected": "not playable"},
    {**_PDO, "asof": "2018-06-06", "expected": "playable: buy Panzer Dragoon Orta (original Xbox, backward compatible) "
     "on the Microsoft Store"},
    {**_SMS, "asof": "2025-06-11", "expected": "not playable"},
    {**_SMS, "asof": "2025-08-13", "expected": "playable: subscription, NSO + Expansion Pack (GameCube - Nintendo "
     "Classics, Switch 2)"},
]

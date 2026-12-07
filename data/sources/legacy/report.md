# Legacy stores and dated delistings (harvest/legacy.py)

Run: 2026-12-08. Three classes of missing history, each fixed at the source level:

1. **Closed Nintendo stores.** The Wii Shop Channel (closed 2019-01-30), the Wii U eShop and the 3DS eShop (purchases
   ended 2023-03-27) had no data, so a question dated before a closure found no route. Stores `wii-shop`,
   `eshop-wiiu`, `eshop-3ds` (data/curated/services.yaml, with `closed`; no `sells_for`, so nothing is inferred for a
   release without a row here).
2. **Steam / GOG delistings dated only by our own check** (pcstores.py: `until` = 2026-12-07 for every game it found
   unsold), so the graph sold e.g. Sonic CD on Steam in mid-2022.
3. **Xbox 360 / original Xbox backward-compatible titles on the Microsoft Store**: undated delistings (`until` =
   msstore_bc.py's check day 2026-12-08, `from` empty) and titles not on sale today whose earlier sale was lost.

Every row's `source` names the page and says how the date was obtained. A date we only know as "gone by our check"
is never presented as an event: such rows carry `until_is_harvest_day = true`, which build.py turns into the
`until_is_harvest_day` flag on the SELLS edge (so the "delisted" saved query leaves them out).

Re-run: `python -I -m playable.harvest.legacy [--part nintendo|pc|xbox] [--prune]` (caches in data/raw/legacy/ and
data/raw/http/; per-part rows in data/sources/legacy/_state/, merged into the CSVs here). `--prune` removes from
pcstores/ and msstore_bc/ sells.csv exactly the rows replaced here (listed in `_state/*.replaced.tsv`).

## Files written

| file | rows |
|---|---|
| works.csv | 349 |
| releases.csv | 1100 |
| release_of.csv | 1100 |
| runs_on.csv | 1100 |
| sells.csv | 1201 |
| not_listed.csv | 1 |

## Part 1: closed Nintendo stores (Virtual Console, Wii on Wii U, WiiWare)

- `List of Virtual Console games for Wii`: https://en.wikipedia.org/w/index.php?title=List_of_Virtual_Console_games_for_Wii&oldid=1387590508
- `List of Virtual Console games for Wii U`: https://en.wikipedia.org/w/index.php?title=List_of_Virtual_Console_games_for_Wii_U&oldid=1387518888
- `List of Virtual Console games for Nintendo 3DS`: https://en.wikipedia.org/w/index.php?title=List_of_Virtual_Console_games_for_Nintendo_3DS&oldid=1389996911
- `List of Wii games on Wii U eShop`: https://en.wikipedia.org/w/index.php?title=List_of_Wii_games_on_Wii_U_eShop&oldid=1386172081
- `List of WiiWare games`: https://en.wikipedia.org/w/index.php?title=List_of_WiiWare_games&oldid=1389438842

| count | what |
|---|---|
| 190 | List of Virtual Console games for Nintendo 3DS: matched to a work |
| 112 | List of Virtual Console games for Nintendo 3DS: no North American date (unreleased there) |
| 1 | List of Virtual Console games for Nintendo 3DS: promotional only, never sold (footnote) |
| 191 | List of Virtual Console games for Nintendo 3DS: rows with a North American release |
| 3 | List of Virtual Console games for Nintendo 3DS: section of an article -> wp: key |
| 9 | List of Virtual Console games for Nintendo 3DS: series/pair link resolved to the same-name game |
| 10 | List of Virtual Console games for Nintendo 3DS: table 'Game Boy Advance' has no North American column, skipped |
| 4 | List of Virtual Console games for Nintendo 3DS: table 'PC Engine' has no North American column, skipped |
| 1 | List of Virtual Console games for Nintendo 3DS: unmatched (linked item is not a video game or compilation) |
| 311 | List of Virtual Console games for Wii U: matched to a work |
| 171 | List of Virtual Console games for Wii U: no North American date (unreleased there) |
| 312 | List of Virtual Console games for Wii U: rows with a North American release |
| 12 | List of Virtual Console games for Wii U: section of an article -> wp: key |
| 5 | List of Virtual Console games for Wii U: series/pair link resolved to the same-name game |
| 23 | List of Virtual Console games for Wii U: table 'MSX' has no North American column, skipped |
| 1 | List of Virtual Console games for Wii U: unmatched (no single link in the title cell) |
| 424 | List of Virtual Console games for Wii: matched to a work |
| 303 | List of Virtual Console games for Wii: no North American date (unreleased there) |
| 425 | List of Virtual Console games for Wii: rows with a North American release |
| 6 | List of Virtual Console games for Wii: section of an article -> wp: key |
| 2 | List of Virtual Console games for Wii: series/pair link resolved to the same-name game |
| 15 | List of Virtual Console games for Wii: table 'MSX' has no North American column, skipped |
| 1 | List of Virtual Console games for Wii: unmatched (linked item is not a video game or compilation) |
| 30 | List of Wii games on Wii U eShop: matched to a work |
| 5 | List of Wii games on Wii U eShop: no North American date (unreleased there) |
| 30 | List of Wii games on Wii U eShop: rows with a North American release |
| 188 | List of WiiWare games: matched to a work |
| 78 | List of WiiWare games: not released in North America |
| 314 | List of WiiWare games: rows with a North American release |
| 15 | List of WiiWare games: section of an article -> wp: key |
| 2 | List of WiiWare games: series/pair link resolved to the same-name game |
| 21 | List of WiiWare games: table 'Released applications' skipped (applications or discs) |
| 43 | List of WiiWare games: table 'Released games on disc' skipped (applications or discs) |
| 6 | List of WiiWare games: unmatched (linked item is not a video game or compilation) |
| 119 | List of WiiWare games: unmatched (no single link in the title cell) |
| 1 | List of WiiWare games: unmatched (red link) |
| 46 | listing periods ended by a delisting footnote |
| 12 | products: existing release sold (wiiware, wii-shop) |
| 186 | products: new release (vc, eshop-3ds) |
| 302 | products: new release (vc, eshop-wiiu) |
| 412 | products: new release (vc, wii-shop) |
| 30 | products: new release (wii-on-wiiu, eshop-wiiu) |
| 170 | products: new release (wiiware, wii-shop) |
| 31 | same game twice in one store (kept the first row) |

Unmatched rows: 129 (no work; nothing written). First 40:

- Virtual Console games for Wii | SNES | Super Bonk | linked item is not a video game or compilation
- Virtual Console games for Wii U | TurboGrafx-16 | Image Fight II | no single link in the title cell
- Virtual Console games for Nintendo 3DS | Game Boy Color | Legend of the River King 2 | linked item is not a video game or compilation
- WiiWare games | Released games | "Aha! I Found It!" Hidden Object Game | no single link in the title cell
- WiiWare games | Released games | "Aha! I Got It!" Escape Game | no single link in the title cell
- WiiWare games | Released games | 5 Arcade Gems | no single link in the title cell
- WiiWare games | Released games | 5-in-1 Solitaire | no single link in the title cell
- WiiWare games | Released games | Adventure on Lost Island: Hidden Object Game | no single link in the title cell
- WiiWare games | Released games | ANIMA: Ark of Sinners | no single link in the title cell
- WiiWare games | Released games | Arcade Essentials | no single link in the title cell
- WiiWare games | Released games | Arcade Sports | no single link in the title cell
- WiiWare games | Released games | Around the World | no single link in the title cell
- WiiWare games | Released games | Astro Bugz Revenge | no single link in the title cell
- WiiWare games | Released games | Aya and the Cubes of Light | no single link in the title cell
- WiiWare games | Released games | Big Bass Arcade | no single link in the title cell
- WiiWare games | Released games | Big Town Shoot Out | no single link in the title cell
- WiiWare games | Released games | Bingo Party Deluxe | no single link in the title cell
- WiiWare games | Released games | bittos+ | no single link in the title cell
- WiiWare games | Released games | Blood Beach | no single link in the title cell
- WiiWare games | Released games | Bloons | linked item is not a video game or compilation
- WiiWare games | Released games | Bobby Carrot Forever | linked item is not a video game or compilation
- WiiWare games | Released games | Brain Drain | no single link in the title cell
- WiiWare games | Released games | Burn the Rope | no single link in the title cell
- WiiWare games | Released games | Bust-a-Move Plus! 'NA' | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Big Ben Burglary | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Case of the Crumbling Cathedral | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Great Gateway Grab | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Island of Diamonds | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Lady Liberty Larceny | no single link in the title cell
- WiiWare games | Released games | Carnival King | no single link in the title cell
- WiiWare games | Released games | Chess Challenge! | no single link in the title cell
- WiiWare games | Released games | Cocoto Fishing Master | linked item is not a video game or compilation
- WiiWare games | Released games | Copter Crisis | no single link in the title cell
- WiiWare games | Released games | Cruise Party | no single link in the title cell
- WiiWare games | Released games | Dart Rage | no single link in the title cell
- WiiWare games | Released games | Deer Captor | no single link in the title cell
- WiiWare games | Released games | Derby Dogs | no single link in the title cell
- WiiWare games | Released games | Diatomic | no single link in the title cell
- WiiWare games | Released games | Doc Clock: The Toasted Sandwich of Time | no single link in the title cell
- WiiWare games | Released games | Doc Louis's Punch-Out!! (Club Nintendo reward in North America) | no single link in the title cell


## Part 2: dated Steam / GOG delistings

Input: `data/sources/pcstores/sells.csv` rows whose `until` is the pcstores check day (2026-12-07): 218.

- delistedgames.com (WordPress REST search; the entry title must equal the release, work or Steam store name; the latest dated delisting that names Steam / GOG, with no later relisting there).
- No Wayback Machine bound: tried and dropped. Captures of a Steam page keep a purchase block after the game is delisted (packages and bundles that include it): the Sonic CD page (app 200940, delisted 2022-05-20) shows one in captures from February-March 2026, so 'price on the page' would date its delisting four years late. Rows with no delistedgames.com date keep pcstores.py's check day (flagged as a harvest day by build.py), i.e. 'gone by 2026-12-07'.
- `from` = the Steam store's own release date (appdetails, as pcstores.py) when known.

| count | what |
|---|---|
| 63 | dated by delistedgames.com |
| 155 | no date found (pcstores row kept: until = its check day, flagged as harvest day) |

| store | release | title | how | until | evidence |
|---|---|---|---|---|---|
| steam | Q105104043 | Missile Command: Recharged | delistedgames | 2022-10-28 | https://delistedgames.com/missile-command-recharged/ |
| steam | Q123108131 | Wings! - Remastered Edition | delistedgames | 2023-12-22 | https://delistedgames.com/wings-remastered-edition/ |
| steam | Q138341511 | ClassiCube | delistedgames | 2023-03-08 | https://delistedgames.com/classicube/ |
| steam | Q3808216 | Jet Set Radio HD | delistedgames | 2025-01-26 | https://delistedgames.com/jet-set-radio/ |
| steam | Q17042687 | Pac-Man Museum | delistedgames | 2020-07-09 | https://delistedgames.com/pac-man-museum/ |
| steam | Q1989077 | Grand Theft Auto: Episodes from Liberty City | delistedgames | 2020-03-19 | https://delistedgames.com/grand-theft-auto-episodes-from-liberty-city/ |
| steam | Q4039657 | Grand Theft Auto IV: Complete Edition | delistedgames | 2020-01-10 | https://delistedgames.com/grand-theft-auto-iv/ |
| steam | Q37123@pc | Sonic the Hedgehog | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-the-hedgehog/ |
| steam | Q1470515@pc | Jet Set Radio | delistedgames | 2025-01-26 | https://delistedgames.com/jet-set-radio/ |
| steam | Q35627@pc | Sonic the Hedgehog 2 | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-the-hedgehog-2/ |
| steam | Q40166@pc | Assassin's Creed III | delistedgames | 2019-03-29 | https://delistedgames.com/assassins-creed-iii/ |
| steam | Q40177@pc | Sonic & Knuckles | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-knuckles/ |
| steam | Q94671@pc | Grand Theft Auto: Vice City | delistedgames | 2021-10-13 | https://delistedgames.com/grand-theft-auto-vice-city/ |
| steam | Q134138@pc | The Lion King | delistedgames | 2019-06-14 | https://delistedgames.com/disneys-the-lion-king/ |
| steam | Q149106@pc | Grand Theft Auto III | delistedgames | 2021-10-13 | https://delistedgames.com/grand-theft-auto-iii/ |
| steam | Q203310@pc | Doom 3 | delistedgames | 2022-08-10 | https://delistedgames.com/doom-3/ |
| gog | Q579105@pc | The Suffering | delistedgames | 2024-09-01 | https://delistedgames.com/the-suffering/ |
| steam | Q579708@pc | Sonic the Hedgehog CD | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-cd/ |
| steam | Q604461@pc | Dark Void | delistedgames | 2024-05-08 | https://delistedgames.com/dark-void/ |
| steam | Q627877@pc | Unreal Tournament | delistedgames | 2022-12-14 | https://delistedgames.com/unreal-tournament-game-of-the-year-edition/ |
| steam | Q755186@pc | Doom II | delistedgames | 2024-08-08 | https://delistedgames.com/doom-ii/ |
| gog | Q755186@pc | Doom II | delistedgames | 2024-08-08 | https://delistedgames.com/doom-ii/ |
| steam | Q861203@pc | BloodRayne 2 | delistedgames | 2020-11-20 | https://delistedgames.com/bloodrayne-2/ |
| steam | Q892286@pc | Bone: Out from Boneville | delistedgames | 2019-05-23 | https://delistedgames.com/bone-out-from-boneville/ |
| gog | Q936008@pc | Republic: The Revolution | delistedgames | 2011-01-10 | https://delistedgames.com/republic-the-revolution/ |
| steam | Q940775@pc | Kingdoms of Amalur: Reckoning | delistedgames | 2020-07-09 | https://delistedgames.com/kingdoms-of-amalur-reckoning/ |
| steam | Q962443@pc | Spec Ops: The Line | delistedgames | 2024-01-29 | https://delistedgames.com/spec-ops-the-line/ |
| steam | Q973159@pc | Fable III | delistedgames | 2013-12-05 | https://delistedgames.com/fable-iii/ |
| steam | Q1130980@pc | Sam & Max Save the World | delistedgames | 2020-11-09 | https://delistedgames.com/sam-max-save-the-world/ |
| steam | Q1140712@pc | Resident Evil: Operation Raccoon City | delistedgames | 2021-11-09 | https://delistedgames.com/resident-evil-operation-raccoon-city/ |
| steam | Q1166232@pc | Dark Souls | delistedgames | 2018-05-08 | https://delistedgames.com/dark-souls-prepare-to-die-edition/ |
| steam | Q1514853@pc | Ghostbusters: The Video Game | delistedgames | 2017-02-06 | https://delistedgames.com/ghostbusters-the-video-game/ |
| steam | Q1974580@pc | The Jungle Book | delistedgames | 2019-07-03 | https://delistedgames.com/disneys-the-jungle-book/ |
| steam | Q1988780@pc | Driver: San Francisco | delistedgames | 2016-12-09 | https://delistedgames.com/driver-san-francisco/ |
| steam | Q2025168@pc | The Chronicles of Narnia: Prince Caspian | delistedgames | 2015-05-19 | https://delistedgames.com/the-chronicles-of-narnia-prince-caspian/ |
| steam | Q2250560@pc | Battlestations: Pacific | delistedgames | 2021-02-25 | https://delistedgames.com/battlestations-pacific/ |
| gog | Q2264793@pc | Slender: The Arrival | delistedgames | 2017-10-31 | https://delistedgames.com/slender-the-arrival/ |
| steam | Q2314853@pc | Midnight Club II | delistedgames | 2018-02-12 | https://delistedgames.com/midnight-club-ii/ |
| steam | Q2316701@pc | Duke Nukem: Manhattan Project | delistedgames | 2015-12-31 | https://delistedgames.com/duke-nukem-manhattan-project/ |
| steam | Q2368168@pc | Jurassic Park: The Game | delistedgames | 2018-11-14 | https://delistedgames.com/jurassic-park-the-game/ |
| steam | Q2420689@pc | Lost Planet 2 | delistedgames | 2021-11-09 | https://delistedgames.com/lost-planet-2/ |
| steam | Q2634628@pc | Operation Flashpoint: Red River | delistedgames | 2018-10-23 | https://delistedgames.com/operation-flashpoint-red-river/ |
| steam | Q2927389@pc | Bubble Ghost | delistedgames | 2024-10-17 | https://delistedgames.com/bubble-ghost/ |
| steam | Q3312841@pc | Might & Magic: Clash of Heroes | delistedgames | 2023-04-27 | https://delistedgames.com/might-magic-clash-of-heroes/ |
| steam | Q3621830@pc | Arctic Adventure | delistedgames | 2015-12-31 | https://delistedgames.com/arctic-adventure/ |
| steam | Q4691868@pc | Age of Booty | delistedgames | 2015-09-23 | https://delistedgames.com/age-of-booty/ |
| steam | Q4973485@pc | Broken Sword: Shadow of the Templars – The Director's Cut | delistedgames | 2024-11-06 | https://delistedgames.com/broken-sword-directors-cut/ |
| steam | Q5459950@pc | Flock! | delistedgames | 2024-05-08 | https://delistedgames.com/flock/ |
| steam | Q5557323@pc | Ghostbusters: Sanctum of Slime | delistedgames | 2017-02-06 | https://delistedgames.com/ghostbusters-sanctum-of-slime/ |
| steam | Q6730529@pc | Magic: The Gathering – Duels of the Planeswalkers 2012 | delistedgames | 2020-11-25 | https://delistedgames.com/magic-the-gathering-duels-of-the-planeswalkers-2012/ |
| steam | Q6730531@pc | Magic: The Gathering – Duels of the Planeswalkers 2013 | delistedgames | 2020-11-25 | https://delistedgames.com/magic-the-gathering-duels-of-the-planeswalkers-2013/ |
| steam | Q7283778@pc | Raiden IV | delistedgames | 2022-07-26 | https://delistedgames.com/raiden-iv/ |
| steam | Q7800668@pc | Ticket to Ride | delistedgames | 2023-10-03 | https://delistedgames.com/ticket-to-ride-classic-edition/ |
| steam | Q16267595@pc | Magic 2014 — Duels of the Planeswalkers | delistedgames | 2020-11-24 | https://delistedgames.com/magic-2014-duels-of-the-planeswalkers/ |
| steam | Q16982737@pc | Grid Autosport | delistedgames | 2020-07-01 | https://delistedgames.com/grid-autosport/ |
| steam | Q17457242@pc | F1 2014 | delistedgames | 2022-03-11 | https://delistedgames.com/f1-2014/ |
| steam | Q17494453@pc | Disney's Aladdin | delistedgames | 2019-06-14 | https://delistedgames.com/disneys-aladdin/ |
| steam | Q20031743@pc | Rocket League | delistedgames | 2020-09-23 | https://delistedgames.com/rocket-league/ |
| steam | Q28401316@pc | Toybox Turbos | delistedgames | 2025-03-14 | https://delistedgames.com/toybox-turbos/ |
| steam | Q1035505@pc | Heretic: Shadow of the Serpent Riders | delistedgames | 2025-08-07 | https://delistedgames.com/heretic-shadow-of-the-serpent-riders/ |
| gog | Q1035505@pc | Heretic: Shadow of the Serpent Riders | delistedgames | 2025-08-07 | https://delistedgames.com/heretic-shadow-of-the-serpent-riders/ |
| steam | Q1423930@pc | Hexen: Beyond Heretic | delistedgames | 2025-08-07 | https://delistedgames.com/hexen-beyond-heretic/ |
| gog | Q1423930@pc | Hexen: Beyond Heretic | delistedgames | 2025-08-07 | https://delistedgames.com/hexen-beyond-heretic/ |
| steam | Q122377869 | Head Over Heels | none |  |  |
| steam | Q123995749 | Real Myst | none |  |  |
| steam | Q7446152 | Sega Mega Drive Classic Collection | none |  |  |
| steam | Q4049308 | Serious Sam: Gold Edition | none |  |  |
| steam | Q65502565 | Duke Nukem 3D: Megaton Edition | none |  |  |
| steam | Q120795108 | Westward Collection | none |  |  |
| steam | Q135449100 | Strong Bad's Cool Game for Attractive People: Season 1 | none |  |  |
| steam | Q131906486 | Burnout: Paradise - The Ultimate Box | none |  |  |
| gog | Q136385693 | The Incredible Machine Mega Pack | none |  |  |
| gog | Q189784@pc | Doom | none |  |  |
| steam | Q4104@pc | Need for Speed: Shift | none |  |  |
| steam | Q55607@pc | Bonanza Bros. | none |  |  |
| steam | Q83265@pc | Grand Theft Auto: San Andreas | none |  |  |
| steam | Q94460@pc | Grand Theft Auto 2 | none |  |  |
| steam | Q195280@pc | Toy Story 3 | none |  |  |
| steam | Q389215@pc | Afterlife | none |  |  |
| gog | Q389215@pc | Afterlife | none |  |  |
| steam | Q427050@pc | Witchaven | none |  |  |
| gog | Q427050@pc | Witchaven | none |  |  |
| gog | Q477882@pc | Wing Commander: Prophecy | none |  |  |
| steam | Q532743@pc | I Am Alive | none |  |  |
| steam | Q535940@pc | Final Fantasy VI | none |  |  |
| steam | Q593781@pc | Flicky | none |  |  |
| steam | Q626822@pc | Phantasy Star IV | none |  |  |
| steam | Q642107@pc | Deus Ex: Human Revolution | none |  |  |
| steam | Q660148@pc | Condemned: Criminal Origins | none |  |  |
| steam | Q665135@pc | Brave | none |  |  |
| steam | Q676563@pc | Battlefield: Bad Company 2 | none |  |  |
| steam | Q684690@pc | Neighbours from Hell 2: On Vacation | none |  |  |
| steam | Q714782@pc | Sniper Elite V2 | none |  |  |
| steam | Q721001@pc | Phantasy Star II | none |  |  |
| steam | Q787462@pc | Golden Axe II | none |  |  |
| steam | Q794367@pc | Beyond Good & Evil | none |  |  |
| steam | Q900305@pc | Final Fantasy V | none |  |  |
| steam | Q914286@pc | Street Fighter IV | none |  |  |
| steam | Q942588@pc | Armed and Dangerous | none |  |  |
| gog | Q942588@pc | Armed and Dangerous | none |  |  |
| gog | Q951384@pc | Total Annihilation | none |  |  |
| steam | Q968138@pc | Grid 2 | none |  |  |
| steam | Q979080@pc | Bolt | none |  |  |
| steam | Q1046574@pc | Golden Axe | none |  |  |
| steam | Q1051980@pc | Unreal Tournament 3 | none |  |  |
| steam | Q1068778@pc | Tom Clancy's Rainbow Six | none |  |  |
| steam | Q1069752@pc | Gunstar Heroes | none |  |  |
| steam | Q1112940@pc | Columns | none |  |  |
| steam | Q1114671@pc | Leisure Suit Larry: Magna Cum Laude | none |  |  |
| steam | Q1114985@pc | Comix Zone | none |  |  |
| steam | Q1134672@pc | Alien Soldier | none |  |  |
| steam | Q1139272@pc | Crazy Taxi | none |  |  |
| steam | Q1143285@pc | Streets of Rage | none |  |  |
| gog | Q1166314@pc | Darksiders II | none |  |  |
| steam | Q1206683@pc | The King of Fighters XIII | none |  |  |
| steam | Q1264434@pc | Duke Nukem II | none |  |  |
| steam | Q1274056@pc | Shadow Man | none |  |  |
| steam | Q1275724@pc | Beyond Oasis | none |  |  |
| gog | Q1339030@pc | Limbo | none |  |  |
| steam | Q1355850@pc | Altered Beast | none |  |  |
| steam | Q1472780@pc | Fuel | none |  |  |
| steam | Q1486269@pc | Gods | none |  |  |
| steam | Q1855957@pc | Nights into Dreams | none |  |  |
| steam | Q1929072@pc | Shining Force | none |  |  |
| steam | Q1971610@pc | Ecco the Dolphin | none |  |  |
| steam | Q1979057@pc | Operation Flashpoint: Dragon Rising | none |  |  |
| steam | Q1979142@pc | Light Crusader | none |  |  |
| steam | Q1986123@pc | Toy Story Mania! | none |  |  |
| steam | Q2022824@pc | Saboteur | none |  |  |
| steam | Q2118860@pc | Pure | none |  |  |
| steam | Q2154888@pc | Ristar | none |  |  |
| steam | Q2160091@pc | Alien Storm | none |  |  |
| steam | Q2216367@pc | Sam & Max Beyond Time and Space | none |  |  |
| steam | Q2239210@pc | Sonic the Hedgehog Spinball | none |  |  |
| gog | Q2334324@pc | Sacred 2: Fallen Angel | none |  |  |
| steam | Q2337304@pc | Marvel: Ultimate Alliance | none |  |  |
| steam | Q2362073@pc | Dr. Robotnik's Mean Bean Machine | none |  |  |
| steam | Q2378952@pc | Vectorman | none |  |  |
| steam | Q2388752@pc | Sega Bass Fishing | none |  |  |
| steam | Q2410458@pc | Virtua Fighter 2 | none |  |  |
| steam | Q2412291@pc | NBA 2K12 | none |  |  |
| steam | Q2468652@pc | American McGee's Grimm | none |  |  |
| steam | Q2527245@pc | Call of Juarez: The Cartel | none |  |  |
| steam | Q2569030@pc | Streets of Rage 2 | none |  |  |
| steam | Q2615485@pc | Dirt: Showdown | none |  |  |
| steam | Q2627580@pc | Marvel: Ultimate Alliance 2 | none |  |  |
| steam | Q2628345@pc | Shining in the Darkness | none |  |  |
| gog | Q2630217@pc | Guilty Gear Isuka | none |  |  |
| steam | Q2638825@pc | Shinobi III: Return of the Ninja Master | none |  |  |
| steam | Q2656891@pc | Dynamite Headdy | none |  |  |
| steam | Q2660069@pc | Sword of Vermilion | none |  |  |
| steam | Q2702192@pc | Disney Universe | none |  |  |
| steam | Q2712152@pc | The Darkness | none |  |  |
| steam | Q2738582@pc | Shining Force II | none |  |  |
| steam | Q2745925@pc | The Revenge of Shinobi | none |  |  |
| steam | Q2785213@pc | Streets of Rage 3 | none |  |  |
| steam | Q2889334@pc | Kid Chameleon | none |  |  |
| gog | Q2982637@pc | Colin McRae Rally 2005 | none |  |  |
| steam | Q3120813@pc | Gunbird | none |  |  |
| steam | Q3358567@pc | OutRun 2006: Coast 2 Coast | none |  |  |
| steam | Q3492578@pc | Space Harrier II | none |  |  |
| steam | Q3530319@pc | ToeJam & Earl in Panic on Funkotron | none |  |  |
| steam | Q3555668@pc | Venus The Flytrap | none |  |  |
| steam | Q4037828@pc | ESWAT: City Under Siege | none |  |  |
| steam | Q4043591@pc | Magic: The Gathering – Duels of the Planeswalkers | none |  |  |
| steam | Q4047672@pc | Puzzle Quest 2 | none |  |  |
| steam | Q4657581@pc | A Kingdom for Keflings | none |  |  |
| steam | Q4895987@pc | Ford Racing 3 | none |  |  |
| steam | Q4943317@pc | Bookworm | none |  |  |
| steam | Q4959236@pc | BreakThru | none |  |  |
| gog | Q4959236@pc | BreakThru | none |  |  |
| steam | Q4964441@pc | Brian Lara International Cricket 2007 | none |  |  |
| steam | Q5152196@pc | Commander Keen in Keen Dreams | none |  |  |
| steam | Q7112096@pc | Outland | none |  |  |
| steam | Q7413089@pc | Samurai Aces | none |  |  |
| steam | Q7450594@pc | Sengoku Blade | none |  |  |
| gog | Q7800668@pc | Ticket to Ride | none |  |  |
| steam | Q11315414@pc | Sol Divide | none |  |  |
| steam | Q11680710@pc | Chicken Little | none |  |  |
| steam | Q16259302@pc | Strikers 1945 III | none |  |  |
| steam | Q16259348@pc | Super Thunder Blade | none |  |  |
| steam | Q16850104@pc | Cabela's Dangerous Hunts 2013 | none |  |  |
| steam | Q16970498@pc | Adventure Time: The Secret of the Nameless Kingdom | none |  |  |
| steam | Q20675858@pc | Disney's Chicken Little: Ace in Action | none |  |  |
| gog | Q22019785@pc | INSIDE | none |  |  |
| steam | Q42328578@pc | Zyconix | none |  |  |
| gog | Q43541160@pc | Human: Fall Flat | none |  |  |
| steam | Q59535090@pc | The Outer Worlds | none |  |  |
| gog | Q59535090@pc | The Outer Worlds | none |  |  |
| steam | Q901405@pc | RollerCoaster Tycoon 3 | none |  |  |
| steam | Q3059230@pc | Eternal Champions | none |  |  |
| steam | Q17452@pc | Grand Theft Auto V | none |  |  |
| steam | Q590516@pc | ARMA: Armed Assault | none |  |  |
| steam | Q590699@pc | Leisure Suit Larry in the Land of the Lounge Lizards | none |  |  |
| steam | Q625305@pc | Golden Axe III | none |  |  |
| gog | Q804859@pc | Baldur's Gate II: Shadows of Amn | none |  |  |
| steam | Q851032@pc | Gain Ground | none |  |  |
| steam | Q853541@pc | Sonic 3D Blast | none |  |  |
| steam | Q1584992@pc | Wonder Boy in Monster World | none |  |  |
| steam | Q1837963@pc | Vectorman 2 | none |  |  |
| steam | Q1967427@pc | Ecco: The Tides of Time | none |  |  |
| steam | Q2313010@pc | Alex Kidd in the Enchanted Castle | none |  |  |
| steam | Q2417526@pc | Leisure Suit Larry Goes Looking for Love (in Several Wrong Places) | none |  |  |
| steam | Q2527532@pc | Leisure Suit Larry 6: Shape Up or Slip Out! | none |  |  |
| steam | Q2623667@pc | Leisure Suit Larry 5: Passionate Patti Does a Little Undercover Work | none |  |  |
| steam | Q2742747@pc | Crack Down | none |  |  |
| steam | Q2904000@pc | Bio-Hazard Battle | none |  |  |
| steam | Q3020979@pc | DecapAttack | none |  |  |
| steam | Q3046920@pc | Ecco Jr. | none |  |  |
| steam | Q3067167@pc | Fatal Labyrinth | none |  |  |
| steam | Q3084448@pc | Phantasy Star III | none |  |  |
| steam | Q3569784@pc | Wonder Boy III: Monster Lair | none |  |  |
| steam | Q5985049@pc | Columns III | none |  |  |
| steam | Q7460497@pc | Shadow Dancer: The Secret of Shinobi | none |  |  |
| steam | Q10373364@pc | Sonic 3 & Knuckles | none |  |  |
| gog | Q11287334@pc | The Incredible Machine 3 | none |  |  |
| steam | Q15630929@pc | Hitman | none |  |  |
| steam | Q135448928@pc | Homestar Ruiner | none |  |  |


## Part 3: Xbox 360 / original Xbox backward compatibility on the Microsoft Store

Backward-compatibility dates come from `data/checklists/ms-store-bc.csv` (xbox.py: the enwiki list 'List of backward-compatible games for Xbox One and Series X/S', revision 1387832471, date added per title); the `bc` RUNS_ON rows in data/sources/xbox/ already start on that date, and titles on sale today already have `from` = that date (msstore_bc). Fixed here:

| count | what |
|---|---|
| 11 | harvest-day delisting: date still unknown (flagged until_is_harvest_day) |
| 1 | harvest-day delisting: dated by delistedgames.com |
| 1 | harvest-day delisting: delisted on or before its BC date (row removed, never sold as BC) |
| 53 | not listed today, list format 'Disc Only': skipped (never sold digitally) |
| 5 | not listed today, list format 'Removed from store': no dated Xbox delisting found |
| 2 | not listed today, list format 'XBLA (Delisted)': delisted on or before its BC date (never sold as backward compatible) |
| 33 | not listed today, list format 'XBLA (Delisted)': no dated Xbox delisting found |
| 6 | not listed today, list format 'XBLA (Delisted)': sold from the BC date to a dated delisting |
| 13 | not listed today, list format 'XBLA': no dated Xbox delisting found |
| 1 | not listed today, list format 'XBLA': sold from the BC date to a dated delisting |
| 29 | not listed today, list format 'blank': no dated Xbox delisting found |

| release | title | how | from | until | evidence |
|---|---|---|---|---|---|
| Q4687629@xbox360 | Aegis Wing | unknown (flagged) | 2016-01-21 | 2026-12-08 |  |
| Q20874475@xbox360 | Blood of the Werewolf | unknown (flagged) | 2015-11-12 | 2026-12-08 |  |
| Q1046574@xbox360 | Golden Axe | removed: delisted before BC | 2015-11-12 | 2012-05-30 | https://delistedgames.com/golden-axe/ |
| local:jeremy-mcgrath-s-offroad@xbox360 | Jeremy McGrath's Offroad | unknown (flagged) | 2016-01-21 | 2026-12-08 |  |
| Q6773079@xbox360 | Mars: War Logs | unknown (flagged) | 2016-06-30 | 2026-12-08 |  |
| Q18880898@xbox360 | Phantom Breaker: Battle Grounds | unknown (flagged) | 2015-11-12 | 2026-12-08 |  |
| Q4047672@xbox360 | Puzzle Quest 2 | unknown (flagged) | 2016-10-04 | 2026-12-08 |  |
| Q4047674@xbox360 | Puzzle Quest: Galactrix | unknown (flagged) | 2016-10-04 | 2026-12-08 |  |
| Q4918670@xbox360 | Runner2 | unknown (flagged) | 2016-05-05 | 2026-12-08 |  |
| Q2468410@xbox360 | Shinobi | unknown (flagged) | 2017-05-23 | 2026-12-08 |  |
| Q2270653@xbox360 | Sonic the Fighters | unknown (flagged) | 2016-04-12 | 2026-12-08 |  |
| Q7800668@xbox360 | Ticket to Ride | unknown (flagged) | 2015-12-17 | 2026-12-08 |  |
| Q2270739@xbox360 | Triggerheart Exelica | delistedgames | 2016-07-28 | 2023-08-31 | https://delistedgames.com/triggerheart-exelica/ |
| Q4927533@xbox360 | BloodRayne: Betrayal | delistedgames (not listed today) | 2015-11-12 | 2021-09-01 | https://delistedgames.com/bloodrayne-betrayal/ |
| Q6730531@xbox360 | Magic: The Gathering - Duels of the Planeswalkers 2013 | delistedgames (not listed today) | 2018-01-18 | 2021-09-01 | https://delistedgames.com/magic-the-gathering-duels-of-the-planeswalkers-2013/ |
| Q16267595@xbox360 | Magic: The Gathering – Duels of the Planeswalkers 2014 | delistedgames (not listed today) | 2018-01-18 | 2021-09-01 | https://delistedgames.com/magic-2014-duels-of-the-planeswalkers/ |
| Q3852007@xbox360 | Matt Hazard: Blood Bath and Beyond | delistedgames (not listed today) | 2017-05-23 | 2025-09-26 | https://delistedgames.com/matt-hazard-blood-bath-and-beyond/ |
| Q1060715@xbox360 | Soulcalibur | delistedgames (not listed today) | 2016-01-21 | 2022-02-14 | https://delistedgames.com/soulcalibur/ |
| Q2366086@xbox360 | Toy Soldiers | delistedgames (not listed today) | 2015-11-12 | 2020-10-01 | https://delistedgames.com/toy-soldiers/ |
| Q3536020@xbox360 | Toy Soldiers: Cold War | delistedgames (not listed today) | 2015-11-12 | 2020-10-01 | https://delistedgames.com/toy-soldiers-cold-war/ |

## Hand checks (27 rows, Dec 8)

Each row below was compared by hand with its source (the cited Wikipedia revision's table row, the delistedgames.com
entry's Delisting block, or the Wikidata item).

| # | row | source says | result |
|---|---|---|---|
| 1 | wii-shop `emu:wii-shop:Q3107409` Pulseman (Genesis) 2009-07-13 -> 2019-01-30 | Wii VC list, NA 2009-07-13 | right |
| 2 | wii-shop World Heroes 2 Jet (Neo Geo) from 2013-02-14 | NA 2013-02-14 | right |
| 3 | wii-shop Enduro Racer (Master System) from 2008-12-15 | NA 2008-12-15 | right |
| 4 | wii-shop The Legend of the Mystical Ninja (SNES) from 2007-04-30 | NA 2007-04-30 | right |
| 5 | wii-shop Bonanza Bros. (Genesis) from 2007-01-29 | NA 2007-01-29 | right |
| 6 | wii-shop Wrecking Crew (NES) from 2007-11-19 | NA 2007-11-19 | right |
| 7 | wii-shop R-Type III (SNES) 2007-01-15 -> 2013-01-02 | NA cell footnote "Delisted on January 2, 2013" | right as written (the list reuses the SimCity footnote for this NA cell) |
| 8 | wii-shop Streets of Rage 2 (Genesis) from 2007-05-21 | NA 2007-05-21 | right |
| 9 | wii-shop Mega Man (NES) from 2008-08-18 | NA 2008-08-18 | right |
| 10 | eshop-3ds "Adventure Island" (Game Boy) from 2011-12-01 | NA 2011-12-01; the title links [[Adventure Island II]] | right; mapped to Adventure Island II as Wikipedia links it (the Game Boy game is a version of it) |
| 11 | eshop-3ds Double Dragon II: The Revenge (NES) from 2014-06-12 | NA 2014-06-12 | right |
| 12 | eshop-wiiu Contra III (SNES) from 2013-11-28 | NA 2013-11-28 | right |
| 13 | eshop-wiiu Super Mario Bros. 3 (NES) from 2014-04-17 | NA 2014-04-17 | right |
| 14 | eshop-wiiu Kirby's Return to Dream Land (Wii download) from 2015-07-30 | Wii-on-Wii U list, NA 2015-07-30 | right |
| 15 | wii-shop Major League Eating (WiiWare) from 2008-07-14 | Wikidata Q13220126 P577 2008-07-14 | right |
| 16 | steam Sonic the Hedgehog CD until 2022-05-20, from 2012-01-19 | delistedgames: "May 20, 2022 - PlayStation 3, Steam, ..." | right |
| 17 | steam Rocket League until 2020-09-23 | "Delisting: September 23, 2020 - Steam" | right |
| 18 | steam Grand Theft Auto III until 2021-10-13 | "October 13, 2021 - PC (Steam)" | right |
| 19 | steam Jet Set Radio (and the HD row, same app 205950) until 2025-01-26 | "January 26, 2025 - Steam" | right |
| 20 | gog The Suffering until 2024-09-01 | "September 01, 2024 – GOG.com" | right (a full date) |
| 21 | steam Fable III until 2013-12-05 | "December 05, 2013 - Steam" | right |
| 22 | gog Colin McRae Rally 2005 (first run: until 2009-07-01) | "Delisting: No earlier than July 01, 2009" | **was wrong** (a lower bound read as the date); fixed: "no earlier than" items are skipped, the row stays undated |
| 23 | ms-store Triggerheart Exelica 2016-07-28 -> 2023-08-31 | "Delisting August 31, 2023" (one-platform page: Xbox 360) | right |
| 24 | ms-store Golden Axe: row removed, not_listed added | "Delisting May 30, 2012" (Xbox 360 only), BC date 2015-11-12 | right: it was never on sale as a backward-compatible title |
| 25 | ms-store BloodRayne: Betrayal until 2021-09-01 (first run: 2021-09-09) | "September 09, 2021 - GOG.com, Steam / September 2021 - Xbox 360" | **was wrong** (the month-only Xbox item was glued to the Steam date); fixed: month-only items are their own, first day used and said so |
| 26 | ms-store Soulcalibur 2016-01-21 -> 2022-02-14 | "February 14, 2022 (NA)" ((JP) and "no later than May 2021 (AU, EU)" items left out) | right |
| 27 | ms-store Matt Hazard: Blood Bath and Beyond until 2025-09-26 | "September 26, 2025 – Xbox 360" | right |

25 of 27 right on the final data; the two errors were parser errors, fixed for the whole class and re-run.

## Notes, known errors and gaps

- **Matching.** Work = the Wikidata item of the title cell's single wikilink (enwiki pageprops). A link to a series
  or a paired-versions article ("[[F-Zero]]", "[[Pokémon Red]]") is resolved to the part (P527) or the
  "<title> (video game)" article with exactly the same name (18 rows). A link into a section is a `wp:` work key,
  spelt as other harvesters already spell it ("wp:Excitebike#Vs. Excitebike"). 129 rows have no usable link
  (mostly WiiWare titles with no article) and are not written.
- **Releases.** A Virtual Console / Wii-on-Wii U product is `emu:<store>:<work>` with RUNS_ON native on the console
  it was sold for, from the NA date (so "your copy" stays true after the closure). Wii Shop products also show on a
  Wii U through the Wii Mode PLAYS rule (the store is ON wii and wiiu). A WiiWare game reuses an existing release of
  the work that runs natively on the Wii (12), else gets `<QID>@wii`.
- **Dates.** `until` is exclusive (routes.cypher: `asof < until`). The eShops stopped taking purchases on
  2023-03-27 (afternoon, Pacific time), so that day itself already reads as closed. Footnotes that give only a month
  ("Delisted in October 2014", "removed ... in August 2013") use the 1st and say so in `source`. WiiWare dates are
  Wikidata's day-precision publication date (Wii or unqualified, not before WiiWare's NA launch 2008-05-12); 
  WiiWare games with no such date have an empty `from`.
- **Delistings per region.** Footnotes that name only Japan / Europe / PAL / Australia are not applied; a
  footnote on a title cell applies to every region unless it names one. delistedgames.com items that list only
  non-NA regions are left out.
- **Not covered.** Retail 3DS / Wii U games sold as eShop downloads (no per-game source says which were);
  DSiWare on the 3DS eShop (the DSiWare list says "nearly the entire" library moved to the 3DS eShop, with
  unnamed exceptions); the 3DS GBA Ambassador titles (never sold); the Xbox 360 Marketplace itself and the
  PS3 / PSP / Vita stores (no store ids added).
- **Steam / GOG.** 155 of 218 delisted pcstores rows still have no event date (no delistedgames.com entry with the
  same title, e.g. the SEGA Genesis classics sold as separate apps). They keep `until` = 2026-12-07, which build.py
  already flags as a harvest day. A Wayback Machine bound was tried and dropped (see Part 2). Republic: The
  Revolution (GOG, delisted 2011-01-10 per delistedgames.com) is in GOG's catalogue data today as an unsold
  product; a later relisting there may be missing from the source.
- **Xbox.** 11 of the 13 undated delistings are still undated (no delistedgames.com entry with that title): they
  keep `until` = 2026-12-08 with `until_is_harvest_day = true` and now start on the BC date instead of having no
  start. 80 titles not on sale today (XBLA, XBLA (Delisted), blank format, original Xbox "Removed from store")
  have no dated Xbox delisting, so no sale period is claimed for them (Red Dead Redemption among them: its
  backward-compatible "your copy" route exists from 2016-07-08, from xbox/runs_on.csv; the store check found no
  purchase offer today and no source dates a delisting).
- **Rows removed elsewhere** (`--prune`; the exact rows are in `_state/*.replaced.tsv`): 63 rows of
  `data/sources/pcstores/sells.csv` (each replaced here by the same store + release with a delistedgames.com date
  and, for Steam, the store's own release date as `from`) and 13 rows of `data/sources/msstore_bc/sells.csv` (12
  replaced, Golden Axe removed for the reason above). Re-running pcstores.py or msstore_bc.py would bring them back;
  run `legacy --prune` after them.

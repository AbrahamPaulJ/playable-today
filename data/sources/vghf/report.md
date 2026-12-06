# VGHF / SPN survey mapped to Wikidata

Generated 2026-12-07 by `src/playable/harvest/vghf.py` from `data/vghf/Survey of Game Reissue Market data.xlsx` (CC BY 4.0, Video Game History Foundation and Software Preservation Network). Labels are as of **2023-04-15**.

Mapping: sheet MobyGames ID -> Wikidata **P11688** (MobyGames numeric game ID; format `^[1-9]\d*$`), found with OR-batched `haswbstatement:P11688=a|P11688=b|...` searches (50 IDs a query) and checked against each item's own P11688 claims. IDs still unmapped were retried as **P1933** (former slug scheme) with the slug from the sheet's MobyGames URL. An ID claimed by more than one item is left unmapped. Suspect mappings are kept but marked in `work_flag` (see Oddities).

## Counts per sheet

| sheet | rows | Y | N | ? | other | no MobyGames ID | with QID | coverage | via P1933 | ambiguous | Y with QID | Y coverage |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Historical games | 1500 | 199 | 1301 | 0 | 0 | 0 | 845 | 56.3% | 7 | 7 | 180 | 90.5% |
| Commodore 64 | 400 | 18 | 382 | 0 | 0 | 0 | 234 | 58.5% | 1 | 3 | 14 | 77.8% |
| Game Boy | 509 | 29 | 480 | 0 | 0 | 6 | 408 | 80.2% | 2 | 11 | 28 | 96.6% |
| Game Boy Color | 442 | 12 | 430 | 0 | 0 | 5 | 319 | 72.2% | 2 | 7 | 11 | 91.7% |
| Game Boy Advance | 922 | 69 | 853 | 0 | 0 | 68 | 628 | 68.1% | 1 | 12 | 59 | 85.5% |
| PlayStation 2 | 400 | 48 | 352 | 0 | 0 | 0 | 367 | 91.8% | 2 | 2 | 46 | 95.8% |
| **all** | 4173 | 375 | | | | | 2801 | 67.1% | | | 338 | 90.1% |

Every sheet's row count and Y count match the deep vet (docs/ideas/deep-playable-today.md section 2).

## Route types of the Y rows

Derived by rules in `route()` from *Source of availability* and the notes. Each Y row records **one** route (the one the labellers cited), not every route. `unknown` means the text does not say; nothing was guessed.

- `store`: buy a release of the game itself; `compilation`: buy a collection that contains it; `remaster`: buy a remaster/HD version (the survey counts derived versions, not remakes); `subscription`: a streaming/emulation catalogue (NSO, Antstream, PS Plus Premium); `bc`: Xbox backward compatibility named in the notes; `free`: freeware or released free by the author.
- `route_platform` uses store/service ids from `data/curated/services.yaml` where they exist (steam, gog, eshop-switch, ps-store, ms-store, nso, nso-expansion, psplus-premium) and new descriptive ids otherwise (antstream, xbox360-marketplace, evercade, epic, battlenet, ios-app-store, google-play, ubisoft-store, zoom-platform, retail, web-store = a publisher or download-shop site). `nso-unknown-tier` = NSO named but the tier could not be read from the sheet or Wikidata P400.
- `forthcoming`: `yes` when the notes say the reissue was forthcoming at the study date; `maybe` for "Available or will be available on Nintendo Switch Online".

| route_type | Y rows | Historical games | Commodore 64 | Game Boy | Game Boy Color | Game Boy Advance | PlayStation 2 |
|---|---|---|---|---|---|---|---|
| store | 192 | 138 | 0 | 1 | 1 | 19 | 33 |
| subscription | 86 | 22 | 18 | 11 | 9 | 25 | 1 |
| compilation | 65 | 22 | 0 | 17 | 1 | 21 | 4 |
| remaster | 17 | 7 | 0 | 0 | 0 | 2 | 8 |
| unknown | 7 | 4 | 0 | 0 | 1 | 2 | 0 |
| free | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| bc | 2 | 0 | 0 | 0 | 0 | 0 | 2 |

| route_platform | Y rows |
|---|---|
| steam | 116 |
| eshop-switch | 42 |
| gog | 39 |
| antstream | 39 |
| nso | 33 |
| unknown | 27 |
| ps-store | 19 |
| ms-store | 16 |
| nso-expansion | 12 |
| web-store | 7 |
| xbox360-marketplace | 6 |
| evercade | 4 |
| ios-app-store | 4 |
| battlenet | 2 |
| xboxseries | 2 |
| google-play | 1 |
| zoom-platform | 1 |
| nso-unknown-tier | 1 |
| ubisoft-store | 1 |
| retail | 1 |
| epic | 1 |
| psplus-premium | 1 |

Forthcoming at the study date: 18 rows `yes`, 26 rows `maybe`.

## Oddities

- Rows with no MobyGames ID: 79: Game Boy!494 InfoGenius Productivity Pak: Berlitz French Translator (cell: N/A); Game Boy!495 InfoGenius Productivity Pak: Berlitz Spanish Translator (cell: N/A); Game Boy!496 InfoGenius Productivity Pak: Frommer's Travel Guide (cell: N/A); Game Boy!497 InfoGenius Productivity Pak: Personal Organizer and Phone Book (cell: N/A); Game Boy!498 InfoGenius Productivity Pak: Spell Checker and Calculator (cell: N/A); Game Boy!501 NIV Bible & the 20 Lost Levels of Joshua (cell: N/A); Game Boy Color!409 Championship Motocross 2001 Featuring Ricky Carmichael (cell: N/A); Game Boy Color!416 Harley-Davidson: Race Across America (cell: N/A); Game Boy Color!422 Mia Hamm Soccer Shootout (cell: N/A); Game Boy Color!430 NHL Blades of Steel (cell: N/A); Game Boy Color!440 Sgt. Rock: On the Frontline (cell: N/A); Game Boy Advance!775 3-In-1 Sports Pack (cell: N/A); Game Boy Advance!779 Aggravation / Scrabble Junior / Sorry! (cell: N/A); Game Boy Advance!788 Backyard Sports: Baseball 2007 (cell: N/A); Game Boy Advance!789 Backyard Sports: Football 2007 (cell: N/A); Game Boy Advance!791 BMX Trick Racer (cell: N/A); Game Boy Advance!793 Bratz: Rock Angelz (cell: N/A); Game Boy Advance!794 Bratz: The Movie (cell: N/A); Game Boy Advance!797 Casper (cell: N/A); Game Boy Advance!798 The Cat in the Hat (cell: N/A); Game Boy Advance!799 Catz (cell: N/A); Game Boy Advance!807 Disney Princess (cell: N/A); Game Boy Advance!808 Disney Princess: Royal Adventure (cell: N/A); Game Boy Advance!809 Disney's Chicken Little (cell: N/A); Game Boy Advance!817 Dogz (cell: N/A); Game Boy Advance!819 Dogz Fashion (cell: N/A); Game Boy Advance!822 Dr. Seuss: The Cat in the Hat (cell: N/A); Game Boy Advance!824 ESPN Winter X-Games Snowboarding 2002 (cell: N/A); Game Boy Advance!826 Evergirl (cell: N/A); Game Boy Advance!827 Family Feud (cell: N/A)
- MobyGames IDs repeated within a sheet: 1: Game Boy!450 Turn and Burn: The F-14 Dogfight Simulator (N) / Game Boy!508 Turn and Burn: The F-14 Dogfight Simulator (N)
- MobyGames IDs repeated across sheets: 178: Historical games!24 Mercenary Force (N) / Game Boy!236 Mercenary Force (N); Historical games!28 Rebelstar: Tactical Command (N) / Game Boy Advance!509 Rebelstar: Tactical Command (N); Historical games!42 Disney Sing It: High School Musical 3 - Senior Year (N) / PlayStation 2!307 Disney Sing It: High School Musical 3 - Senior Year (N); Historical games!43 Spider-Man: Mysterio's Menace (N) / Game Boy Advance!578 Spider-Man: Mysterio's Menace (N); Historical games!53 Disney's Pocahontas (N) / Game Boy!104 Disney's Pocahontas (N); Historical games!59 Star Wars: Episode III - Revenge of the Sith (Y) / PlayStation 2!358 Star Wars: Episode III - Revenge of the Sith (Y); Historical games!91 Battles in Normandy (N) / Commodore 64!73 Battles in Normandy (N); Historical games!108 Kelly Slater's Pro Surfer (N) / PlayStation 2!291 Kelly Slater's Pro Surfer (N); Historical games!135 Mouse Trap Hotel (N) / Game Boy!254 Mouse Trap Hotel (N); Historical games!163 The Pawn (Y) / Commodore 64!244 The Pawn (N); Historical games!165 Loopz (Y) / Game Boy!221 Loopz (N); Historical games!174 Vegas Craps (N) / Commodore 64!22 Vegas Craps (N); Historical games!178 Hard Hitter Tennis (N) / PlayStation 2!58 Hard Hitter Tennis (N); Historical games!197 TOCA Race Driver 2 (N) / PlayStation 2!374 TOCA Race Driver 2 (N); Historical games!199 Hysteria (Y) / Commodore 64!239 Hysteria (Y)
  - of which labelled differently across sheets: 17: Historical games!163 Y / Commodore 64!244 N; Historical games!165 Y / Game Boy!221 N; Historical games!207 Y / Game Boy!226 N / Game Boy Color!188 N; Historical games!415 Y / Game Boy!336 N; Historical games!524 Y / Game Boy!229 N; Historical games!755 Y / Game Boy Advance!236 N; Historical games!933 Y / Game Boy!200 N; Historical games!1248 Y / Commodore 64!138 N; Historical games!1415 Y / Game Boy Advance!613 N; Commodore 64!19 N / Game Boy Advance!134 Y
- MobyGames IDs claimed by several Wikidata items (left unmapped): 42: Historical games!206 Disney•Pixar Ratatouille -> Q137917091;Q2545624; Historical games!411 Mega Man Battle Network 3: Blue Version -> Q3091513;Q65174471; Historical games!879 Nobunaga's Ambition: Lord of Darkness -> Q112572645;Q963231; Historical games!1229 The Miracle Piano Teaching System -> Q15141146;Q716880; Historical games!1254 Real Heroes: Firefighter -> Q111755707;Q7300940; Historical games!1261 Help Wanted: 50 Wacky Jobs -> Q56826735;Q5710130; Historical games!1343 Bad Dudes -> Q113031321;Q798676; Commodore 64!64 Bop'N Wrestle -> Q122310793;Q7354134; Commodore 64!84 Super Cycle -> Q135016314;Q22937529; Commodore 64!190 A.L.C.O.N. -> Q122373449;Q664882; Game Boy!28 Batman: The Video Game -> Q123196063;Q3271336; Game Boy!33 Battletoads -> Q4873265;Q597781; Game Boy!55 Bram Stoker's Dracula -> Q1406611;Q4956075; Game Boy!125 Elevator Action -> Q117075604;Q591171; Game Boy!129 F-1 Race -> Q1090190;Q97654626; Game Boy!190 Joe & Mac: Caveman Ninja -> Q113031341;Q2414730; Game Boy!289 Pac-Man -> Q134965601;Q173626; Game Boy!301 Pokémon Blue Version -> Q25536524;Q637137; Game Boy!302 Pokémon Red Version -> Q25536523;Q637137;Q91030617; Game Boy!389 Taz-Mania -> Q3312139;Q97824482
- QIDs reached from more than one MobyGames ID: 61: Q54846 <- Star Wars: Episode III - Revenge of the Sith (17831), Star Wars: Episode III - Revenge of the Sith (18000); Q2849654 <- Kelly Slater's Pro Surfer (54712), Kelly Slater's Pro Surfer (7431); Q3275498 <- Madden NFL 2001 (2999), Madden NFL 2001 (45364); Q865237 <- Brothers in Arms: Earned in Blood (19450), Brothers in Arms: Earned in Blood (23321); Q3530938 <- Tom and Jerry: Frantic Antics! (40110), Tom and Jerry: Frantic Antics! (44369); Q55239 <- LEGO Star Wars II: The Original Trilogy (23874), LEGO Star Wars II: The Original Trilogy (23947); Q2353071 <- The Lord of the Rings: The Two Towers (12749), The Lord of the Rings: The Two Towers (7716); Q4744050 <- American Idol (13065), American Idol (68675), American Idol (79908); Q2337936 <- Alone in the Dark: The New Nightmare (31000), Alone in the Dark: The New Nightmare (4183); Q3949220 <- Santa Paravia and Fiumaccio (148390), Santa Paravia and Fiumaccio (148396); Q2909731 <- Bomberman Max 2: Blue Advance (10727), Bomberman Max 2: Red Advance (10728); Q18940 <- Wolfenstein 3D (306), Wolfenstein 3D (40324); Q2084001 <- Gauntlet: Dark Legacy (3982), Gauntlet: Dark Legacy (69104); Q7490935 <- Shaun Palmer's Pro Snowboarder (39995), Shaun Palmer's Pro Snowboarder (40629), Shaun Palmer's Pro Snowboarder (49938); Q2326799 <- Test Drive 6 (2882), Test Drive 6 (66646)
- `work_flag` contains `date` (Wikidata's earliest publication date is more than 5 years after the sheet year): 25 rows (1 Y). Some are Wikidata gaps (only a re-release dated), some are wrong P11688 claims on Wikidata (e.g. C64 "War" -> Warcraft Rumble, C64 "Melee" -> Super Smash Bros. Melee). The mapping is kept in labels.csv but not written to works.csv; **the eval should skip rows with a `date` flag** or check them by hand: Historical games!287 "Bocce" (1977) -> Q25409974 "Bowls" (1987); Historical games!388 "Swarm!" (1982) -> Q3978590 "Swarm" (2011); Historical games!465 "The Manhole: New and Enhanced" (1990) -> Q7750193 "The Manhole" (2010); Historical games!551 "Buggy" (1980) -> Q10437504 "Buggy" (1998); Historical games!600 "Dice Game" (1964) -> Q122377904 "DICE GAME" (2022); Historical games!688 "Checkmate!" (1979) -> Q122386147 "Checkmate!" (2018); Historical games!867 "Wordmaster" (2008) -> Q122310495 "WordMaster" (2022); Historical games!1126 "Pathways into Darkness" (1993) -> Q7144890 "Pathways into Darkness" (2000); Historical games!1334 "Military Madness" (1989) -> Q6852071 "Military Madness" (2006); Historical games!1473 "Zillion" (1987) -> Q3282959 "Zillion" (2010); Commodore 64!27 "Bomber Attack" (1983) -> Q124066871 "iBomber Attack" (2012); Commodore 64!92 "Combots" (1990) -> Q135452000 "Combots" (2021); Commodore 64!162 "Mutants" (1987) -> Q122347185 "Mutants" (2023); Commodore 64!164 "Meteor" (1983) -> Q122341265 "Meteor" (2018); Commodore 64!182 "Melee" (1989) -> Q1052131 "Super Smash Bros. Melee" (2001); Commodore 64!235 "African Safari" (1984) -> Q135022551 "African Safari" (2021); Commodore 64!238 "War" (1983) -> Q111820912 "Warcraft Rumble" (2023); Game Boy!115 "Double Dragon" (1990) -> Q3714563 "Double Dragon Advance" (2003); Game Boy!164 "Harvest Moon GB" (1998) -> Q2758069 "Harvest Moon GB" (2012); Game Boy!349 "Speedball 2: Brutal Deluxe" (1991) -> Q1883369 "Speedball 2: Brutal Deluxe" (2007); Game Boy Color!137 "Harvest Moon 3 GBC" (2001) -> Q2758082 "Harvest Moon 3" (2012); Game Boy Color!138 "Harvest Moon GB" (1999) -> Q2758069 "Harvest Moon GB" (2012); Game Boy Color!417 "Harvest Moon 2 GBC" (2000) -> Q2758074 "Harvest Moon 2" (2012); Game Boy Advance!726 "Ultimate Card Games" (2004) -> Q16258817 "Ultimate Card Games" (2011); PlayStation 2!33 "The Thing" (2002) -> Q1753454 "The Thing" (2024)
- `work_flag` contains `label` (Wikidata label shares no word with the sheet title; usually a translated or renamed title, check by hand): 47: Historical games!13 "Tombs & Treasure" -> Q7818702 "Asteka II: Templo del Sol"; Historical games!102 "Bird & Beans" -> Q3411232 "Pyoro"; Historical games!183 "The Chosen: Well of Souls" -> Q110817107 "Frater"; Historical games!188 "Dawn of Discovery" -> Q2851748 "Anno: Create A New World"; Historical games!204 "Space Station Oblivion" -> Q2006183 "Driller"; Historical games!287 "Bocce" -> Q25409974 "Bowls"; Historical games!299 "Fireblade" -> Q1283808 "Fire Blade"; Historical games!302 "Galaxian 3" -> Q5518065 "Galaxian3: Project Dragoon"; Historical games!346 "Space Interceptor" -> Q47035532 "Project Freedom"; Historical games!481 "Axe of Rage" -> Q15121695 "Barbarian II: The Dungeon of Drax"; Historical games!484 "Bonk's Revenge" -> Q65228476 ""; Historical games!505 "Bust-A-Move" -> Q1197521 "Puzzle Bobble"; Historical games!822 "Roll Away" -> Q2707840 "Kula World"; Historical games!868 "BackTrack" -> Q4839183 "Back Track"; Historical games!873 "Mangia'" -> Q3285750 "Mangià"; Historical games!1072 "PO'ed" -> Q7119903 "PO'ed"; Historical games!1187 "Fugitive Hunter: War on Terror" -> Q3754082 "America's 10 Most Wanted"; Historical games!1470 "Checkmate" -> Q108874292 "Chess Champion 2175"; Commodore 64!38 "Power" -> Q25409350 "Critical Mass"; Commodore 64!67 "Soko-Ban" -> Q605445 "Sokoban"; Commodore 64!197 "Blueprint" -> Q4930404 "Blue Print"; Commodore 64!213 "Rad Warrior" -> Q2089719 "The Sacred Armour of Antiriad"; Commodore 64!217 "3-D Brickaway" -> Q5931744 "Breakthru"; Commodore 64!238 "War" -> Q111820912 "Warcraft Rumble"; Commodore 64!347 "Galaxy" -> Q29881763 "Galactic Empires"
- Y rows with an unknown route type or platform: 28: Historical games!144 Glider [free/unknown]; Historical games!411 Mega Man Battle Network 3: Blue Version [unknown/unknown]; Historical games!599 CeeBot-A [free/unknown]; Historical games!747 Experiment 12 [free/unknown]; Historical games!1192 Seal Online [unknown/unknown]; Historical games!1205 Acrobatic Dog-Fight [unknown/unknown]; Historical games!1235 Excitebike 64 [subscription/nso-unknown-tier]; Historical games!1292 Basketbrawl [compilation/unknown]; Historical games!1299 Crime Time [unknown/unknown]; Historical games!1304 Exile II: Crystal Souls [free/unknown]; Historical games!1472 At Wit's End [free/unknown]; Historical games!1498 Dunnet [free/unknown]; Game Boy!38 Bill & Ted's Excellent Game Boy Adventure [compilation/unknown]; Game Boy!90 David Crane's The Rescue of Princess Blobette Starring A Boy and his Blob [compilation/unknown]; Game Boy!228 Maru's Mission [compilation/unknown]; Game Boy Color!399 Xtreme Sports [unknown/unknown]; Game Boy Advance!400 Mega Man Battle Network [compilation/unknown]; Game Boy Advance!401 Mega Man Battle Network 2 [compilation/unknown]; Game Boy Advance!402 Mega Man Battle Network 3: Blue Version [compilation/unknown]; Game Boy Advance!403 Mega Man Battle Network 3: White Version [compilation/unknown]; Game Boy Advance!404 Mega Man Battle Network 4: Blue Moon [compilation/unknown]; Game Boy Advance!405 Mega Man Battle Network 4: Red Sun [compilation/unknown]; Game Boy Advance!406 Mega Man Battle Network 5: Team Colonel [compilation/unknown]; Game Boy Advance!407 Mega Man Battle Network 5: Team Protoman [compilation/unknown]; Game Boy Advance!408 Mega Man Battle Network 6: Cybeast Falzar [compilation/unknown]; Game Boy Advance!409 Mega Man Battle Network 6: Cybeast Gregar [compilation/unknown]; Game Boy Advance!466 Pac-Man [unknown/unknown]; Game Boy Advance!758 Xevious [unknown/unknown]
- Y rows whose cited route was not playable on current hardware at the study date are still labelled Y by the survey (e.g. Xbox 360 Marketplace pages; Historical games!394 notes "not compatible with currently supported systems"). They are kept as labelled.
- The '?' value exists in the workbook's Values sheet but no row in these six sheets uses it.

## Must-pass checks

```
== must-pass checks ==
PASS Historical games: 1500 rows, 199 Y (expected 1500, 199 Y); coverage 845/1500 = 56.3%
PASS Commodore 64: 400 rows, 18 Y (expected 400, 18 Y); coverage 234/400 = 58.5%
PASS Game Boy: 509 rows, 29 Y (expected 509, 29 Y); coverage 408/509 = 80.2%
PASS Game Boy Color: 442 rows, 12 Y (expected 442, 12 Y); coverage 319/442 = 72.2%
PASS Game Boy Advance: 922 rows, 69 Y (expected 922, 69 Y); coverage 628/922 = 68.1%
PASS PlayStation 2: 400 rows, 48 Y (expected 400, 48 Y); coverage 367/400 = 91.8%
coverage overall: 2801/4173 = 67.1%; Y rows 338/375 = 90.1%; 2570 distinct QIDs in works.csv (date-flagged rows excluded: 25, of which Y 1)
route_type (Y rows): store 192, subscription 86, compilation 65, remaster 17, unknown 7, free 6, bc 2
```

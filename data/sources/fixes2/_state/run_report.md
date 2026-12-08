# Fixes after eval run 3 (harvest/fixes2.py)

Run: 2026-12-08. Re-run: `python -I -m playable.harvest.fixes2 [--prune]`.

## Part 1: dated group delistings and relistings (Steam / GOG)

Input: 3251 Steam / GOG rows of pcstores/ and storecheck/ (155 dated only by our check, 2026-12-07).
Announcements and entries: 24 hand-listed (data/sources/fixes2/delistings.csv), 65 [RELISTED] entry/store pairs with dated events.

| count | what |
|---|---|
| 5 | announced names with no Steam/GOG row of ours left to date (codemasters-2025-03) |
| 11 | announced names with no Steam/GOG row of ours left to date (dataeast-gog-2024) |
| 10 | announced names with no Steam/GOG row of ours left to date (disney-2026-01) |
| 1 | announced names with no Steam/GOG row of ours left to date (disney-2026-01-gog) |
| 11 | announced names with no Steam/GOG row of ours left to date (disney-2026-04) |
| 2 | announced names with no Steam/GOG row of ours left to date (ea-battlefield-2023) |
| 6 | announced names with no Steam/GOG row of ours left to date (psikyo-2025) |
| 4 | announced names with no Steam/GOG row of ours left to date (sega-classics-steam-2024) |
| 1 | announced names with no Steam/GOG row of ours left to date (witchaven-2026) |
| 1 | matched, left as it is (contradicts our check or no change) |
| 92 | rows replaced (announcement) |
| 11 | rows replaced (relisted) |
| 103 | rows replaced from pcstores |
| 63 | rows still dated only by our check |

| store | release | title | evidence | periods |
|---|---|---|---|---|
| steam | Q15260509 | DuckTales: Remastered | relisted:ducktales-remastered | 2013-08-13..2019-08-10; 2020-03-03..open |
| steam | Q7446152 | Sega Mega Drive Classic Collection | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q55607@pc | Bonanza Bros. | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q83265@pc | Grand Theft Auto: San Andreas | gta-trilogy-2021 | 2008-01-04..2021-10-13 |
| steam | Q389215@pc | Afterlife | disney-2026-01 | 2018-11-16..2026-01-15 |
| gog | Q389215@pc | Afterlife | disney-2026-01-gog | ?..2026-01-15 |
| steam | Q427050@pc | Witchaven | witchaven-2026 | 2021-06-17..2026-06-15 |
| steam | Q575505@pc | Alan Wake | relisted:alan-wake | 2012-02-16..2017-05-16; 2018-10-25..open |
| gog | Q575505@pc | Alan Wake | relisted:alan-wake | 2012-05-08..2017-05-16; 2018-10-25..open |
| steam | Q593781@pc | Flicky | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q626822@pc | Phantasy Star IV | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q648980@pc | Alice: Madness Returns | relisted:alice-madness-returns | 2011-06-17..2016-09-07; 2022-02-28..2022-06-16; 2022-06-20..open |
| steam | Q660148@pc | Condemned: Criminal Origins | condemned-2025 | 2006-04-11..2025-10-31 |
| steam | Q665135@pc | Brave | disney-2026-04 | 2014-10-06..2026-04-14 |
| steam | Q676563@pc | Battlefield: Bad Company 2 | ea-battlefield-2023 | 2010-03-02..2023-04-28 |
| steam | Q721001@pc | Phantasy Star II | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q787462@pc | Golden Axe II | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q794367@pc | Beyond Good & Evil | bge-steam-2024 | 2008-05-13..2024-06-18 |
| steam | Q914286@pc | Street Fighter IV | capcom-gfwl-2021 | 2009-07-07..2021-11-09 |
| steam | Q942588@pc | Armed and Dangerous | disney-2026-01 | 2009-07-08..2026-01-15 |
| gog | Q942588@pc | Armed and Dangerous | disney-2026-01-gog | ?..2026-01-15 |
| steam | Q979080@pc | Bolt | disney-2026-04 | 2015-02-24..2026-04-14 |
| steam | Q1046574@pc | Golden Axe | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q1069752@pc | Gunstar Heroes | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q1076519@pc | R.U.S.E. | relisted:r-u-s-e | 2010-09-09..2015-12-09; 2026-05-05..open |
| steam | Q1112940@pc | Columns | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q1114985@pc | Comix Zone | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q1134672@pc | Alien Soldier | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q1139272@pc | Crazy Taxi | sega-classics-steam-2024 | 2011-03-04..2024-12-09 |
| steam | Q1143285@pc | Streets of Rage | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q1206683@pc | The King of Fighters XIII | kof13-2025 | 2013-09-13..2025-01-23 |
| steam | Q1264434@pc | Duke Nukem II | duke2-2015 | ?..2015-12-31 |
| steam | Q1275724@pc | Beyond Oasis | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| gog | Q1339030@pc | Limbo | playdead-gog-2025 | ?..2025-07-17 |
| steam | Q1355850@pc | Altered Beast | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q1855957@pc | Nights into Dreams | sega-classics-steam-2024 | 2012-12-17..2024-12-09 |
| steam | Q1929072@pc | Shining Force | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q1971610@pc | Ecco the Dolphin | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q1979057@pc | Operation Flashpoint: Dragon Rising | codemasters-2025-03 | 2009-10-06..2025-03-14 |
| steam | Q1979142@pc | Light Crusader | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q1986123@pc | Toy Story Mania! | disney-2026-01 | 2014-10-06..2026-01-15 |
| steam | Q2082291@pc | Lego The Lord of the Rings | relisted:lego-the-lord-of-the-rings | 2012-11-27..2019-01-01; 2020-04-24..open |
| steam | Q2154888@pc | Ristar | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q2160091@pc | Alien Storm | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q2239210@pc | Sonic the Hedgehog Spinball | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q2260930@pc | Baseball Stars 2 | relisted:baseball-stars-2 | 2016-04-27..2020-06-25; 2020-07-07..open |
| steam | Q2337304@pc | Marvel: Ultimate Alliance | mua-2018 | 2016-07-26..2018-07-26 |
| steam | Q2362073@pc | Dr. Robotnik's Mean Bean Machine | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q2378952@pc | Vectorman | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q2388752@pc | Sega Bass Fishing | sega-classics-steam-2024 | 2011-03-04..2024-12-09 |
| steam | Q2410458@pc | Virtua Fighter 2 | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q2569030@pc | Streets of Rage 2 | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q2627580@pc | Marvel: Ultimate Alliance 2 | mua2-2018 | 2016-07-26..2018-07-26 |
| steam | Q2628345@pc | Shining in the Darkness | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q2630217@pc | Guilty Gear Isuka | relisted:guilty-gear-isuka | 2014-01-16..2016-08-01; 2017-01-06..open |
| steam | Q2638825@pc | Shinobi III: Return of the Ninja Master | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q2656891@pc | Dynamite Headdy | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q2660069@pc | Sword of Vermilion | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q2702192@pc | Disney Universe | disney-2026-04 | 2014-10-06..2026-04-14 |
| steam | Q2738582@pc | Shining Force II | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q2745925@pc | The Revenge of Shinobi | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q2785213@pc | Streets of Rage 3 | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q2889334@pc | Kid Chameleon | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q3120813@pc | Gunbird | psikyo-2025 | ?..2025-10-31 |
| steam | Q3492578@pc | Space Harrier II | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q3530319@pc | ToeJam & Earl in Panic on Funkotron | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q3555668@pc | Venus The Flytrap | venus-2025 | 2023-03-23..2025-05-27 |
| steam | Q4035752@pc | Call of Juarez: Gunslinger | relisted:call-of-juarez-gunslinger | 2013-05-22..2018-03-30; 2018-04-28..open |
| steam | Q4037828@pc | ESWAT: City Under Siege | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| gog | Q4959236@pc | BreakThru | dataeast-gog-2024 | ?..2024-04-30 |
| steam | Q7112096@pc | Outland | outland-steam | 2014-09-29..2018-12-19; 2020-10-09..2024-04-23 |
| steam | Q7413089@pc | Samurai Aces | psikyo-2025 | 2020-05-20..2025-10-31 |
| steam | Q7450594@pc | Sengoku Blade | psikyo-2025 | 2020-06-21..2025-10-31 |
| steam | Q11315414@pc | Sol Divide | psikyo-2025 | ?..2025-10-31 |
| steam | Q11680710@pc | Chicken Little | disney-2026-04 | 2015-02-24..2026-04-14 |
| steam | Q16259302@pc | Strikers 1945 III | psikyo-2025 | 2020-06-29..2025-10-31 |
| steam | Q16259348@pc | Super Thunder Blade | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q18880898@pc | Phantom Breaker: Battle Grounds | relisted:phantom-breaker-battle-grounds | 2015-01-23..2024-03-04; 2025-07-14..open |
| steam | Q20675858@pc | Disney's Chicken Little: Ace in Action | disney-2026-01 | 2015-02-24..2026-01-15 |
| gog | Q22019785@pc | INSIDE | playdead-gog-2025 | ?..2025-07-17 |
| steam | Q54893516@pc | The Walking Dead: The Final Season | relisted:the-walking-dead-the-final-season | 2018-08-13..2018-09-25; 2020-01-22..open |
| steam | Q59535090@pc | The Outer Worlds | outer-worlds-base-2026 | 2020-10-23..2026-05-27 |
| gog | Q59535090@pc | The Outer Worlds | outer-worlds-base-2026 | ?..2026-05-27 |
| steam | Q901405@pc | RollerCoaster Tycoon 3 | rct3-platinum-2018 | 2008-03-12..2018-05-07 |
| steam | Q3059230@pc | Eternal Champions | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q625305@pc | Golden Axe III | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q851032@pc | Gain Ground | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q853541@pc | Sonic 3D Blast | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q1584992@pc | Wonder Boy in Monster World | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q1837963@pc | Vectorman 2 | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q1967427@pc | Ecco: The Tides of Time | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q2313010@pc | Alex Kidd in the Enchanted Castle | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q2742747@pc | Crack Down | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q2904000@pc | Bio-Hazard Battle | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q3020979@pc | DecapAttack | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q3046920@pc | Ecco Jr. | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q3067167@pc | Fatal Labyrinth | sega-classics-steam-2024 | 2010-09-13..2024-12-09 |
| steam | Q3084448@pc | Phantasy Star III | sega-classics-steam-2024 | 2012-05-02..2024-12-09 |
| steam | Q3569784@pc | Wonder Boy III: Monster Lair | sega-classics-steam-2024 | ?..2024-12-09 |
| steam | Q5985049@pc | Columns III | sega-classics-steam-2024 | 2010-10-26..2024-12-09 |
| steam | Q7460497@pc | Shadow Dancer: The Secret of Shinobi | sega-classics-steam-2024 | 2010-06-01..2024-12-09 |
| steam | Q10373364@pc | Sonic 3 & Knuckles | sonic-standalone-2022 | ?..2022-05-20 |
| steam | Q15630929@pc | Hitman | hitman-2016-2023 | 2016-03-11..2023-01-26 |

Log (matches not applied):

- codemasters-2025-03: steam Q1883608@pc ['Maelstrom'] is on sale by our check (until ''); not changed
- outer-worlds-base-2026: steam Q117316999@pc ['The Outer Worlds: Spacer’s Choice Edition'] is on sale by our check (until ''); not changed
- outer-worlds-base-2026: gog Q117316999@pc ['The Outer Worlds: Spacer’s Choice Edition'] is on sale by our check (until ''); not changed
- outer-worlds-base-2026: steam local:the-outer-worlds-spacers-choice-edition@pc ['The Outer Worlds: Spacer’s Choice Edition'] is on sale by our check (until ''); not changed
- outer-worlds-base-2026: gog local:the-outer-worlds-spacers-choice-edition@pc ['The Outer Worlds: Spacer’s Choice Edition'] is on sale by our check (until ''); not changed
- kof13-2025: steam Q121303884@pc ['The King of Fighters XIII: Global Match'] is on sale by our check (until ''); not changed
- hitman-2016-2023: steam Q129277@pc ['Hitman: Absolution'] is on sale by our check (until ''); not changed
- hitman-2016-2023: steam Q239889@pc ['Hitman: Blood Money'] is on sale by our check (until ''); not changed
- hitman-2016-2023: steam Q600707@pc ['Hitman: Contracts'] is on sale by our check (until ''); not changed
- rct3-platinum-2018: steam Q126956530 ['RollerCoaster Tycoon 3: Complete Edition'] is on sale by our check (until ''); not changed
- bge-steam-2024: steam Q126744144 ['Beyond Good & Evil 20th Anniversary Edition'] is on sale by our check (until ''); not changed
- steam Q59154@pc (['Mafia II']): the source's last event is a delisting but our check found it on sale; row left as it is
- steam Q962645@pc: event +2021-04-08 before the store page's date 2021-04-08, ignored
- steam Q1064927@pc: event +2020-06-04 before the store page's date 2020-06-04, ignored
- steam Q2634205@pc: event -2014-11-26 before the store page's date 2021-03-16, ignored
- steam Q2634205@pc: event +2021-03-16 before the store page's date 2021-03-16, ignored
- gog Q3274141@pc: event +2018-11-20 before the store page's date 2020-05-11, ignored
- gog Q3274141@pc: event +2020-01-22 before the store page's date 2020-05-11, ignored
- gog Q22690912@pc: event +2018-11-20 before the store page's date 2020-05-11, ignored
- gog Q22690912@pc: event +2020-01-22 before the store page's date 2020-05-11, ignored
- gog Q27965050@pc: event +2018-11-20 before the store page's date 2020-05-11, ignored
- gog Q27965050@pc: event +2020-01-22 before the store page's date 2020-05-11, ignored
- steam Q52432849@pc: event -2019-04-16 before the store page's date 2019-04-16, ignored
- gog Q54893516@pc: event -2018-09-25 before the store page's date 2020-05-11, ignored
- gog Q54893516@pc: event +2020-01-22 before the store page's date 2020-05-11, ignored
- steam Q20675858@pc: matched ['disney-2026-01', 'disney-2026-04']; the first is used

## Part 3: catalogue entries keyed by an unresolved Wikipedia link

21 of 32 `...:wp:...` releases linked to the one work with their title.

| release | title | result |
|---|---|---|
| emu:wii-shop:wp:Final Fight (video game)#Super NES (Final Fight and Final Fight Guy) | Final Fight (Virtual Console, SNES, Wii) | -> Q1141946 |
| emu:wii-shop:wp:Uncharted Waters#Uncharted Waters: New Horizons | Uncharted Waters: New Horizons (Virtual Console, SNES, Wii) | no work |
| emu:wii-shop:wp:Street Fighter II: Champion Edition#Mega Drive/Genesis | Street Fighter II: Special Champion Edition (Virtual Console, Genesis, Wii) | -> Q113451506 |
| emu:wii-shop:wp:Kid's Horehore Daisakusen#Re-releases | Cratermaze (Virtual Console, TurboGrafx-16, Wii) | no work |
| emu:wii-shop:wp:Galaga '88#Ports | Galaga '90 (Virtual Console, TurboGrafx-16, Wii) | no work |
| emu:wii-shop:wp:Metal Slug 2#Metal Slug X | Metal Slug X (Virtual Console, Neo Geo, Wii) | several: Q1072820, local:metal-slug-x |
| emu:eshop-wiiu:wp:Excitebike#Vs. Excitebike | Vs. Excitebike (Virtual Console, NES, Wii U) | -> Q108716718 |
| emu:eshop-wiiu:wp:Final Fight (video game)#Super NES (Final Fight and Final Fight Guy) | Final Fight (Virtual Console, SNES, Wii U) | -> Q1141946 |
| emu:eshop-wiiu:wp:Uncharted Waters#Uncharted Waters: New Horizons | Uncharted Waters: New Horizons (Virtual Console, SNES, Wii U) | no work |
| emu:eshop-wiiu:wp:Wrecking Crew (video game)#Sequel | Wrecking Crew '98 (Virtual Console, SNES, Wii U) | -> Q4021021 |
| emu:eshop-wiiu:wp:Contra III: The Alien Wars#Game Boy Advance | Contra Advance: The Alien Wars EX (Virtual Console, GBA, Wii U) | no work |
| emu:eshop-wiiu:wp:Final Fight (video game)#Game Boy Advance (Final Fight One) | Final Fight One (Virtual Console, GBA, Wii U) | -> Q48889033 |
| emu:eshop-wiiu:wp:Harvest Moon: Friends of Mineral Town#Harvest Moon: More Friends of Mineral Town | Harvest Moon: More Friends of Mineral Town (Virtual Console, GBA, Wii U) | no work |
| emu:eshop-wiiu:wp:Kirby's Adventure#Rereleases | Kirby: Nightmare in Dream Land (Virtual Console, GBA, Wii U) | -> Q3057552 |
| emu:eshop-wiiu:wp:Rayman (video game)#Legacy | Rayman Advance (Virtual Console, GBA, Wii U) | no work |
| emu:eshop-wiiu:wp:Super Mario World#Re-releases | Super Mario World: Super Mario Advance 2 (Virtual Console, GBA, Wii U) | -> Q2515386 |
| emu:eshop-wiiu:wp:Super Street Fighter II Turbo#Super Street Fighter II Turbo Revival | Super Street Fighter II Turbo Revival (Virtual Console, GBA, Wii U) | no work |
| emu:eshop-wiiu:wp:Yoshi's Island#Release | Yoshi's Island: Super Mario Advance 3 (Virtual Console, GBA, Wii U) | -> Q9383518 |
| emu:eshop-3ds:wp:Mario Tennis#Handheld version | Mario Tennis (Virtual Console, Game Boy Color, 3DS) | -> Q2397985 |
| emu:eshop-3ds:wp:Pokémon Red, Blue, and Yellow#Pokémon Yellow | Pokémon Yellow (Virtual Console, Game Boy Color, 3DS) | -> Q1988120 |
| emu:eshop-3ds:wp:Final Fight (video game)#Super NES (Final Fight and Final Fight Guy) | Final Fight (Virtual Console, SNES, 3DS) | -> Q1141946 |
| emu:nso-expansion:wp:Dr. Mario & Puzzle League | Dr. Mario & Puzzle League | -> Q3038423 |
| emu:nso-expansion:wp:Street Fighter II': Special Champion Edition | Street Fighter II': Special Champion Edition | -> Q113451506 |
| emu:nso-expansion:wp:Super Mario World: Super Mario Advance 2 | Super Mario World: Super Mario Advance 2 | -> Q2515386 |
| emu:nso-expansion:wp:Yoshi's Island: Super Mario Advance 3 | Yoshi's Island: Super Mario Advance 3 | -> Q9383518 |
| emu:nso:wp:BurgerTime#Sequels | BurgerTime Deluxe | -> Q122575363 |
| emu:nso:wp:Excitebike#Vs. Excitebike | Vs. Excitebike | -> Q108716718 |
| emu:nso:wp:Kirby's Star Stacker#Kirby no Kirakira Kids | Kirby's Star Stacker | -> Q2619421 |
| emu:nso:wp:Nobunaga's Ambition: Lord of Darkness | Nobunaga's Ambition: Lord of Darkness | no work |
| emu:nso:wp:Uncharted Waters: New Horizons | Uncharted Waters: New Horizons | no work |
| emu:nso:wp:Wrecking Crew '98 | Wrecking Crew '98 | -> Q4021021 |
| emu:ps-store:wp:Gravity Crash Portable | Gravity Crash Portable (PSP Classic, PS4/PS5) | -> local:gravity-crash-portable |

## Part 4: compilation contents (data/sources/fixes2/collections.csv)

20 compilations, 146 `includes` rows, 3 new works (Wikidata label/year).

| compilation | article | games | releases | rows |
|---|---|---|---|---|
| Q116784268 | Mega Man Battle Network Legacy Collection | 6 | 3 | 18 |
| Q24866529 | Mega Man Legacy Collection | 6 | 2 | 12 |
| Q47392598 | Mega Man Legacy Collection | 4 | 2 | 8 |
| Q126723238 | Ace Attorney Investigations Collection | 2 | 4 | 8 |
| Q92111420 | Phoenix Wright: Ace Attorney Trilogy | 3 | 3 | 9 |
| Q18844761 | Borderlands: The Handsome Collection | 2 | 1 | 2 |
| Q94579909 | Command & Conquer Remastered Collection | 2 | 1 | 2 |
| Q17182448 | Halo: The Master Chief Collection | 3 | 2 | 6 |
| Q1150627 | Metal Slug Anthology | 6 | 2 | 12 |
| Q16258856 | Midway Arcade Origins | 27 | 1 | 27 |
| Q6128329 | Silent Hill HD Collection | 2 | 1 | 2 |
| Q47474004 | Street Fighter 30th Anniversary Collection | 11 | 1 | 11 |
| Q75666592 | Temple of Apshai Trilogy | 1 | 3 | 3 |
| Q11704437 | The Sly Collection | 3 | 1 | 3 |
| Q108482649 | Uncharted: Legacy of Thieves Collection | 2 | 1 | 2 |
| Q20059613 | Uncharted: The Nathan Drake Collection | 3 | 1 | 3 |
| Q131923100 | Yu-Gi-Oh! Early Days Collection | 6 | 2 | 12 |
| local:art-of-fighting-anthology | Art of Fighting Anthology | 3 | 1 | 3 |
| local:the-king-of-fighters-collection-the-orochi-saga | The King of Fighters Collection: The Orochi Saga | 1 | 1 | 1 |
| local:ico-classics-hd | Ico and Shadow of the Colossus Collection | 2 | 1 | 2 |

## Part 2: hand-written rows (data/sources/fixes2/manual/)

- offers.csv: 7 rows
- release_of.csv: 4 rows
- releases.csv: 3 rows
- runs_on.csv: 8 rows
- sells.csv: 11 rows
- works.csv: 1 rows


# Store-listing coverage (storecheck) report

Run: 2026-12-08 (US stores). Harvester: `src/playable/harvest/storecheck.py` (method in its docstring).

## Before and after (this folder's rows left out / included)

A release counts on a platform when it runs there (native or backward-compatible) and is linked to a work. "No store data" = no sells or not_listed row from that platform's store (PC: Steam or GOG). "Listing not checked" = the subset that routes.cypher turns into a "buy (listing not checked)" route.

| platform | releases with no store data, before | after | 'listing not checked', before | after |
|---|---|---|---|---|
| switch | 625 | 595 | 413 | 395 |
| switch2 | 103 | 100 | 82 | 82 |
| ps4 | 1616 | 1176 | 1441 | 1015 |
| ps5 | 793 | 605 | 682 | 524 |
| xboxone | 1201 | 699 | 985 | 561 |
| xboxseries | 417 | 286 | 351 | 242 |
| pc | 13708 | 12771 | - | - |
| total | 18463 | 16232 | 3954 | 2819 |

## Rows written

- `sells.csv`: 3146
- `not_listed.csv`: 252
- `runs_on.csv`: 754
- `releases.csv`: 662

## Decisions

| part | store | decision | how | pairs |
|---|---|---|---|---|
| extension | eshop-switch | listed | search | 21 |
| extension | eshop-switch | listed | wikidata id | 357 |
| extension | eshop-switch | not | search | 277 |
| extension | eshop-switch | not | search, page not sold | 1 |
| extension | eshop-switch | not | wikidata id, page not sold | 1 |
| extension | eshop-switch | unsure | search | 63 |
| extension | eshop-switch | unsure | wikidata id | 308 |
| extension | eshop-switch2 | listed | search | 6 |
| extension | eshop-switch2 | listed | wikidata id | 2 |
| extension | eshop-switch2 | not | search | 335 |
| extension | eshop-switch2 | unsure | search | 220 |
| extension | eshop-switch2 | unsure | wikidata id | 910 |
| extension | ms-store | listed | search | 57 |
| extension | ms-store | listed | wikidata id | 804 |
| extension | ms-store | not | search | 267 |
| extension | ms-store | not | search, Game Pass only: no purchase offer on displaycatalog | 1 |
| extension | ms-store | not | wikidata id, no purchase offer | 172 |
| extension | ms-store | unsure | search | 152 |
| extension | ms-store | unsure | wikidata id | 582 |
| extension | ps-store | listed | search | 24 |
| extension | ps-store | listed | wikidata id | 842 |
| extension | ps-store | not | search | 253 |
| extension | ps-store | not | wikidata id, page not sold | 8 |
| extension | ps-store | unsure | search | 227 |
| extension | ps-store | unsure | wikidata id | 1318 |
| gap | eshop-switch | listed | search | 1 |
| gap | eshop-switch | listed | wikidata id | 13 |
| gap | eshop-switch | not | search | 1 |
| gap | eshop-switch | unsure | search | 48 |
| gap | eshop-switch2 | unsure | search | 13 |
| gap | gog | listed | catalog title | 95 |
| gap | gog | listed | wikidata id | 351 |
| gap | gog | not | catalog title | 1736 |
| gap | gog | not | wikidata id, not in the US catalog | 13 |
| gap | gog | unsure | catalog title | 40 |
| gap | gog | unsure | wikidata id | 1 |
| gap | ms-store | listed | search | 167 |
| gap | ms-store | listed | wikidata id | 562 |
| gap | ms-store | not | search | 110 |
| gap | ms-store | not | search, Game Pass only: no purchase offer on displaycatalog | 20 |
| gap | ms-store | not | wikidata id, no purchase offer | 83 |
| gap | ms-store | unsure | search | 288 |
| gap | ms-store | unsure | wikidata id | 10 |
| gap | ps-store | listed | wikidata id | 25 |
| gap | ps-store | not | search | 4 |
| gap | ps-store | unsure | search | 101 |
| gap | steam | listed | search | 112 |
| gap | steam | listed | wikidata id | 776 |
| gap | steam | not | search | 918 |
| gap | steam | not | wikidata id, app not sold | 55 |
| gap | steam | unsure | search | 307 |
| gap | steam | unsure | wikidata id | 68 |

## Console listings found for releases the graph did not place on that console

2113 (store, release) pairs before the rows other sources already cover are dropped; every one is in `sells.csv` + `runs_on.csv` (and `releases.csv` for a new `<QID>@<platform>` release). The first 40:

| release | title | store | store title | from | source |
|---|---|---|---|---|---|
| Q103865294 | The Alto Collection | ms-store | The Alto Collection | 2020-11-10 | https://www.xbox.com/en-US/games/store/x/9P9WR52N7432 |
| Q104583509 | Mega Man Zero/ZX Legacy Collection | ms-store | Mega Man Zero/ZX Legacy Collection | 2020-11-10 | https://www.xbox.com/en-US/games/store/x/C46K1SM5WKKL |
| Q104818590 | Final Fantasy XII: The Zodiac Age | ms-store | FINAL FANTASY XII THE ZODIAC AGE | 2020-11-10 | https://www.xbox.com/en-US/games/store/x/BXDH919M16G9 |
| Q104880317 | Capcom Arcade Stadium | ms-store | Capcom Arcade Stadium | 2021-05-25 | https://www.xbox.com/en-US/games/store/x/9N7PQ80B145R |
| Q105104043 | Missile Command: Recharged | ps-store | Missile Command: Recharged | 2022-11-01 | https://store.playstation.com/en-us/product/UP0182-PPSA10081_00-9038267019513532 |
| Q105985875 | Tomb Raider: Definitive Survivor Trilogy | ps-store | Tomb Raider: Definitive Survivor Trilogy | 2021-03-18 | https://store.playstation.com/en-us/product/UP0082-CUSA27687_00-4584232154698924 |
| Q106548072 | The Telltale Batman: Shadows Edition | ms-store | The Telltale Batman Shadows Edition | 2020-11-10 | https://www.xbox.com/en-US/games/store/x/9PJM1TNCGMB0 |
| Q108050278 | Zombie Driver: Immortal Edition | ps-store | Zombie Driver: Immortal Edition | 2020-08-14 | https://store.playstation.com/en-us/product/UP4380-CUSA19206_00-9035241793505542 |
| Q108578775 | Destroy All Humans! 2 – Reprobed | eshop-switch2 | Destroy All Humans! 2 - Reprobed | 2026-09-15 | https://www.nintendo.com/us/store/products/destroy-all-humans-2-reprobed-switch-2/ |
| Q109007175 | Toy Soldiers HD | eshop-switch | Toy Soldiers HD | 2022-12-31 | https://www.nintendo.com/us/store/products/toy-soldiers-hd-switch/ |
| Q109884895 | Myst | ps-store | Myst | 2026-05-19 | https://store.playstation.com/en-us/product/UP0922-PPSA28898_00-0065071705310741 |
| Q110410493 | Horror & Sports Pinball | ps-store | Horror & Sports Pinball | 2024-01-05 | https://store.playstation.com/en-us/product/UP6927-PPSA19894_00-0449560864396378 |
| Q110410493 | Horror & Sports Pinball | ms-store | Horror & Sports Pinball | 2025-01-03 | https://www.xbox.com/en-US/games/store/x/9PC42NK52Z3W |
| Q110493007 | Final Fantasy IV | eshop-switch | FINAL FANTASY IV | 2023-04-19 | https://www.nintendo.com/us/store/products/final-fantasy-iv-switch/ |
| Q110493007 | Final Fantasy IV | ps-store | FINAL FANTASY IV | 2023-04-19 | https://store.playstation.com/en-us/product/UP0082-CUSA33829_00-FF4PS4APPNA00001 |
| Q110493122 | Final Fantasy V | eshop-switch | FINAL FANTASY V | 2023-04-19 | https://www.nintendo.com/us/store/products/final-fantasy-v-switch/ |
| Q110493122 | Final Fantasy V | ps-store | FINAL FANTASY V | 2023-04-19 | https://store.playstation.com/en-us/product/UP0082-CUSA33833_00-FF5PS4APPNA00001 |
| Q110572248 | Pinball Jam | ms-store | Pinball Jam | 2025-12-25 | https://www.xbox.com/en-US/games/store/x/9NQNWJ7M2C18 |
| Q110939018 | Nape Retroverse Collection | eshop-switch | NAPE RETROVERSE COLLECTION | 2022-02-10 | https://www.nintendo.com/us/store/products/nape-retroverse-collection-switch/ |
| Q110939018 | Nape Retroverse Collection | ps-store | NAPE RETROVERSE COLLECTION | 2022-02-10 | https://store.playstation.com/en-us/product/UP3252-PPSA05614_00-JANDUSOFT0000001 |
| Q110939018 | Nape Retroverse Collection | ms-store | NAPE RETROVERSE COLLECTION | 2022-02-10 | https://www.xbox.com/en-US/games/store/x/9N711G30MQBR |
| Q111660808 | Castlevania Anniversary Collection | ms-store | Castlevania Anniversary Collection | 2020-11-10 | https://www.xbox.com/en-US/games/store/x/9PHM9KWZC44F |
| Q111805019 | Unsolved Riddles | ps-store | Unsolved Riddles | 2022-04-02 | https://store.playstation.com/en-us/product/UP1681-CUSA32775_00-RIDDLESBUND0SIEA |
| Q112987852 | Super Toy Cars Collection | eshop-switch | Super Toy Cars Collection | 2022-11-18 | https://www.nintendo.com/us/store/products/super-toy-cars-collection-switch/ |
| Q112987852 | Super Toy Cars Collection | ps-store | Super Toy Cars Collection | 2022-09-09 | https://store.playstation.com/en-us/product/UP1716-CUSA27398_00-STCCOLLECTION000 |
| Q113680197 | Shadowrun Trilogy | ps-store | Shadowrun Trilogy PS4 & PS5 | 2022-06-21 | https://store.playstation.com/en-us/product/UP4139-PPSA04121_00-SHADOWRUNTRI00NA |
| Q113680705 | Steve Jackson's Sorcery! | eshop-switch | Steve Jackson's Sorcery! | 2022-06-23 | https://www.nintendo.com/us/store/products/steve-jacksons-sorcery-switch/ |
| Q113680705 | Steve Jackson's Sorcery! | ps-store | Steve Jackson's Sorcery! | 2022-06-23 | https://store.playstation.com/en-us/product/UP6673-CUSA33861_00-8371637317872829 |
| Q113967929 | QUByte Classics: Zero Tolerance Collection by PIKO | eshop-switch | QUByte Classics: Zero Tolerance Collection by PIKO | 2022-07-07 | https://www.nintendo.com/us/store/products/qubyte-classics-zero-tolerance-collection-by-piko-switch/ |
| Q113967929 | QUByte Classics: Zero Tolerance Collection by PIKO | ps-store | QUByte Classics: Zero Tolerance Collection by PIKO | 2022-07-07 | https://store.playstation.com/en-us/product/UP2158-CUSA32790_00-CLASSICZEROPS4NA |
| Q114228639 | Borderlands Legendary Collection | ms-store | Borderlands Legendary Collection | 2020-11-10 | https://www.xbox.com/en-US/games/store/x/9N951JR9T3FX |
| Q114977033 | Capcom Arcade 2nd Stadium | eshop-switch | Capcom Arcade 2nd Stadium | 2022-07-21 | https://www.nintendo.com/us/store/products/capcom-arcade-2nd-stadium-switch/ |
| Q115257334 | Toree's 3D Platformer Collection | eshop-switch | Toree's 3D Platformer Collection | 2026-01-30 | https://www.nintendo.com/us/store/products/torees-3d-platformer-collection-switch/ |
| Q115299981 | Dungeon Slime Collection | eshop-switch | Dungeon Slime Collection | 2022-07-22 | https://www.nintendo.com/us/store/products/dungeon-slime-collection-switch/ |
| Q115299981 | Dungeon Slime Collection | ps-store | Dungeon Slime Collection PS4 & PS5 | 2022-07-22 | https://store.playstation.com/en-us/product/UP0891-PPSA08553_00-RATADUNGEONSLIME |
| Q115471722 | QUByte Classics: Thunderbolt Collection by PIKO | eshop-switch | QUByte Classics: Thunderbolt Collection by PIKO | 2022-08-04 | https://www.nintendo.com/us/store/products/qubyte-classics-thunderbolt-collection-by-piko-switch/ |
| Q115978612 | Hidden Shapes: Black Skull + Old West | ps-store | Hidden Shapes: Black Skull + Old West | 2022-08-25 | https://store.playstation.com/en-us/product/UP2158-CUSA34420_00-HSSKULLWESTPS4NA |
| Q115988214 | Nexomon + Nexomon: Extinction - Complete Collection | ps-store | Nexomon + Nexomon: Extinction - Complete Collection | 2022-08-25 | https://store.playstation.com/en-us/product/UP4293-CUSA33326_00-NEXO0000COMPLETE |
| Q115988394 | Pac-Man World Re-Pac | eshop-switch | PAC-MAN WORLD Re-PAC | 2022-08-26 | https://www.nintendo.com/us/store/products/pac-man-world-re-pac-switch/ |
| Q116009378 | Commandos 2 HD Remaster | eshop-switch | Commandos 2 - HD Remaster | 2020-12-04 | https://www.nintendo.com/us/store/products/commandos-2-hd-remaster-switch/ |

## Another source's not-listed row contradicted by a listing found through the Wikidata store ID

Both rows are in the graph (the SELLS edge gives the buy route). The other source's row looks wrong; it is not edited here because that source is still being written by its own harvester.

- none

## Unsure on a console the graph already had (no row; the route stays 'listing not checked')

460 pairs. By reason:

- near matches only: 100
- a near-title product is sold: 80
- near: 49
- near matches: 48
- similar names: 30
- store product is the older-generation: 26
- other platform only: 15
- displaycatalog shows no console purchase for the release's generation: 14
- same-title product not sold, but a near-title product is: 12
- store title '...' does not name this game: 12
- same title as local: 7
- concept only: 6
- title names several works; only an edition-suffixed match: 4
- only on Switch 1: 4
- add-ons only: 2
- same title as Q134316494, which the product may belong to: 1
- same title as Q134359681, which the product may belong to: 1
- Resident Evil Veronica: 1
- store product belongs to Q94797: 1
- store product belongs to Q110612415: 1
- store product belongs to Q112116144: 1
- store product belongs to Q63228518: 1
- store product belongs to Q61517648: 1
- same title as Q486233@xboxone, which the product may belong to: 1
- store product belongs to Q14928351: 1
- exact match DOOM but also DOOM + DOOM II | DOOM 64 | DOOM 3 | Doom & Destiny Advanced | Doom & Destiny | Doom & Destiny Worlds - Ultimate Supporter Edition | DOOM Anthology | DOOM Eternal: 1
- same title as Q114074871@xboxone, which the product may belong to: 1
- store product belongs to Q110013785: 1
- store product belongs to Q123221359: 1
- same title as Q110493189, which the product may belong to: 1
- BC release, the store product is a newer one: 1
- store product belongs to Q55210617: 1
- BC release, store product is a newer one: 1
- Riders Republic Premium Edition: 1
- same title as Q133265961@xboxone, which the product may belong to: 1
- store product belongs to Q140448342: 1
- store product belongs to Q107424157: 1
- store product belongs to Q24031560: 1
- store product belongs to Q90135113: 1
- store product belongs to Q83565: 1
- store product belongs to Q24204182: 1
- store product belongs to Q92204067: 1
- store product belongs to Q24255765: 1
- store product belongs to Q122350392: 1
- store product belongs to Q110126688: 1
- store product belongs to Q15725934: 1
- same title as Q116680138, which the product may belong to: 1
- store product belongs to Q24037119: 1
- store product belongs to Q91814463: 1
- store product belongs to Q109556234: 1
- store product belongs to Q91932137: 1
- store product belongs to Q725057: 1
- store product belongs to Q21078985: 1
- store product belongs to Q108459669: 1
- store product belongs to Q96419221: 1
- store product belongs to Q111726105: 1
- store product belongs to Q122452426, Q23680046: 1
- store product belongs to Q122452353: 1
- same title as Q29154231@xboxone, which the product may belong to: 1
- store product belongs to Q19961395: 1
- store product belongs to Q111398846: 1
- store product belongs to Q51956339: 1
- store product belongs to Q106832190: 1
- store product belongs to Q28973576: 1
- store product belongs to Q125768610, Q2320846: 1
- store product belongs to Q219119: 1

The first 60:

- ms-store `Q100984696@xboxone` The Witcher 2: Assassins of Kings Enhanced Edition: store product is the older-generation (BC) version
- eshop-switch `Q103929794` Earth Defense Force 4.1: The Shadow of New Despair: near: Arcade Archives EARTH DEFENSE FORCE (similar title)
- eshop-switch `Q104870057` Puzzle Quest: The Legend Returns: near: Puzzle Quest: Immortal Edition (similar title)
- ms-store `Q105592900@xboxone` Diablo II: Resurrected: a near-title product is sold: Diablo II: Resurrected – Infernal Edition
- ms-store `Q105592900@xboxseries` Diablo II: Resurrected: a near-title product is sold: Diablo II: Resurrected – Infernal Edition
- eshop-switch `Q106401115@switch` Pac-Man 99: near: Arcade Archives PAC-MAN (similar title)
- ps-store `Q107424264@ps5` Saints Row IV: Re-Elected: other platform only: Saints Row IV Re-Elected (PS4)
- eshop-switch `Q110775460` Life is Strange Remastered Collection: near: Life is Strange Remastered (similar title)
- ps-store `Q111271596@ps5` Ghostwire: Tokyo - Prelude: other platform only: Ghostwire: Tokyo - Prelude (PS4/PS5) (PS4)
- eshop-switch2 `Q112231148` Resident Evil 4: title names several works; only an edition-suffixed match: Resident Evil 4 Gold Edition
- ms-store `Q113680705` Steve Jackson's Sorcery!: displaycatalog shows no console purchase for the release's generation
- eshop-switch `Q114284709@switch` Control: Ultimate Edition: near: Control Ultimate Edition - Cloud Version (similar title)
- ms-store `Q117648010@xboxone` Destroy All Humans 2 – Reprobed: Single Player: a near-title product is sold: Destroy All Humans! 2 - Reprobed: Single Player (X1)
- ps-store `Q118645540@ps5` Metal Gear Solid Delta: Snake Eater: similar names: METAL GEAR SOLID Δ: SNAKE EATER Digital Deluxe Edition; METAL GEAR SOLID Δ: SNAKE EATER
- eshop-switch2 `Q123272433` Tomb Raider I–III Remastered: near: Tomb Raider I-III Remastered Starring Lara Croft (similar title)
- ps-store `Q123698368@ps4` Lego Fortnite: similar names: LEGO® Fortnite: Odyssey; LEGO® Fortnite Brick Life
- ps-store `Q123698368@ps5` Lego Fortnite: similar names: LEGO® Fortnite: Odyssey; LEGO® Fortnite Brick Life
- ms-store `Q123698368@xboxone` Lego Fortnite: a near-title product is sold: LEGO® Fortnite: Odyssey; LEGO® Fortnite Brick Life
- ms-store `Q123698368@xboxseries` Lego Fortnite: a near-title product is sold: LEGO® Fortnite: Odyssey; LEGO® Fortnite Brick Life
- ps-store `Q124632391@ps4` Fortnite Festival: other platform only: Fortnite Festival (PS5)
- eshop-switch `Q124632391@switch` Fortnite Festival: near: Fortnite (similar title)
- eshop-switch2 `Q124632391@switch2` Fortnite Festival: near: Fortnite (similar title)
- ps-store `Q127693030` Sam & Max Save The World: Remastered: near matches: Sam & Max Save the World
- ms-store `Q127693030` Sam & Max Save The World: Remastered: near matches only: Sam&Max Save the World; Sam & Max Save the World; Sam & Max Save the World + Beyond Time and Space Bundle
- eshop-switch `Q127693030` Sam & Max Save The World: Remastered: near: Sam & Max Save the World (similar title)
- ms-store `Q127951620@xboxone` Shadow Complex: Remastered: displaycatalog shows no console purchase for the release's generation
- eshop-switch `Q129647247` Kyukyoku Tiger-Heli: near: Toaplan Arcade Garage: Kyukyoku Tiger-Heli (similar title)
- ps-store `Q129647247` Kyukyoku Tiger-Heli: similar names: Kyukyoku TigerHeli -TOAPLAN ARCADE GARAGE-; Kyukyoku TigerHeli - Console Ports + Get Star Pack
- ms-store `Q130360274` Legacy of Kain: Soul Reaver 1-2 Remastered: near matches only: Legacy of Kain™ Soul Reaver 1&2 Remastered
- ms-store `Q130486379` Tomb Raider IV–VI Remastered: near matches only: Tomb Raider IV-VI Remastered; Tomb Raider I-VI Remastered
- ps-store `Q133248554` Alien: Isolation - Nostromo Edition: near matches: Alien: Isolation
- ms-store `Q133248554` Alien: Isolation - Nostromo Edition: near matches only: Alien: Isolation; Alien: Isolation
- ps-store `Q133253420` Alien: Isolation - Ripley Edition: near matches: Alien: Isolation
- ms-store `Q133253420` Alien: Isolation - Ripley Edition: near matches only: Alien: Isolation; Alien: Isolation
- ms-store `Q133262259@xboxone` Lost Planet: Extreme Condition - Colonies Edition: store product is the older-generation (backward-compatible) version, released 2010-01-18
- ms-store `Q133262259@xboxseries` Lost Planet: Extreme Condition - Colonies Edition: store product is the older-generation (backward-compatible) version, released 2010-01-18
- ms-store `Q134316494@xboxseries` MySims: Cozy Bundle: same title as Q134316494, which the product may belong to
- ms-store `Q134359681@xboxseries` Gears of War: Reloaded: same title as Q134359681, which the product may belong to
- eshop-switch2 `Q135678922@switch2` Heretic + Hexen: only on Switch 1: Heretic + Hexen
- eshop-switch2 `Q136438873` Super Mario Galaxy + Super Mario Galaxy 2: only on Switch 1: Super Mario Galaxy™ + Super Mario Galaxy™ 2
- eshop-switch `Q136735825` Resident Evil Revelations Collection: near: Resident Evil Revelations (similar title) | Resident Evil (similar title)
- ps-store `Q137920743@ps5` Grand Theft Auto V: Expanded and Enhanced Edition: similar names: Grand Theft Auto V (PS4™ & PS5™)
- ms-store `Q137920743@xboxseries` Grand Theft Auto V: Expanded and Enhanced Edition: near matches only: Grand Theft Auto V (Xbox One); Grand Theft Auto V (Xbox One & Xbox Series X|S); Grand Theft Auto V and Great White Shark Card Bundle
- ps-store `Q140073669@ps5` Resident Evil Veronica: concept only: Resident Evil Veronica
- eshop-switch2 `Q140073669@switch2` Resident Evil Veronica: Resident Evil Veronica (not purchasable now)
- ms-store `Q140073669@xboxseries` Resident Evil Veronica: same-title product not sold, but a near-title product is: RESIDENT EVIL CODE: Veronica X; Resident Evil
- eshop-switch2 `Q140427639@switch2` Steins;Gate: Octet of Shifting Space: only on Switch 1: STEINS;GATE Octet of Shifting Space
- ps-store `Q141482377@ps4` Tom Clancy's Rainbow Six Siege: Deluxe Edition: similar names: Tom Clancy's Rainbow Six Siege - Ultimate Edition; Tom Clancy's Rainbow Six Siege - Elite Edition; Tom Clancy's Rainbow Six Siege - Free Access
- ps-store `Q141482377@ps5` Tom Clancy's Rainbow Six Siege: Deluxe Edition: similar names: Tom Clancy's Rainbow Six Siege - Ultimate Edition; Tom Clancy's Rainbow Six Siege - Elite Edition; Tom Clancy's Rainbow Six Siege - Free Access
- ps-store `Q141482378@ps4` Tom Clancy's Ghost Recon: Wildlands - Year 2 Gold Edition: near matches: Tom Clancy's Ghost Recon Wildlands
- ms-store `Q141482378@xboxone` Tom Clancy's Ghost Recon: Wildlands - Year 2 Gold Edition: near matches only: Tom Clancy's Ghost Recon Wildlands; Tom Clancy's Ghost Recon Wildlands Definitive Edition; Tom Clancy's Ghost Recon Wildlands Definitive Edit
- ps-store `Q141482380@ps4` Tom Clancy's Ghost Recon: Wildlands - Ultimate Edition: similar names: Tom Clancy's Ghost Recon Wildlands Definitive Edition; Tom Clancy's Ghost Recon Wildlands: Definitive Edition Upgrade; Tom Clancy's Ghost Recon W
- eshop-switch `Q141499660` Dragon Slayer: The Legend of Heroes I & II: near: EGGCONSOLE Dragon Slayer: The Legend of Heroes II PC-8801mkIISR (similar title) | EGGCONSOLE Dragon Slayer: The Legend of Heroes PC-8801mkIISR (similar ti
- ps-store `Q18754068@ps4` Grand Theft Auto V: Enhanced Edition: similar names: Grand Theft Auto V (PS4™ & PS5™)
- ms-store `Q18754068@xboxone` Grand Theft Auto V: Enhanced Edition: near matches only: Grand Theft Auto V (Xbox One); Grand Theft Auto V (Xbox One & Xbox Series X|S); Grand Theft Auto V and Great White Shark Card Bundle
- eshop-switch2 `Q20155152@switch2` Final Fantasy VII Remake: near: FINAL FANTASY VII REMAKE INTERGRADE (similar title) | FINAL FANTASY VII REMAKE INTERGRADE Digital Deluxe Edition (similar title)
- ms-store `Q20155152@xboxseries` Final Fantasy VII Remake: a near-title product is sold: FINAL FANTASY VII REMAKE INTERGRADE; FINAL FANTASY VII Remake Series Trilogy Edition; FINAL FANTASY VII REMAKE INTERGRADE DEMO
- ms-store `Q24866529@xboxone` Mega Man Legacy Collection: store title 'Mega Man X Legacy Collection' does not name this game (wikidata id)
- ms-store `Q4039657` Grand Theft Auto IV: Complete Edition: store product belongs to Q94797
- ms-store `Q47474030@xboxone` Two Point Hospital: a near-title product is sold: Two Point Hospital: JUMBO Edition Upgrade; Two Point Hospital and Two Point Campus Double Pack; Two Point Hospital: JUMBO Edition

## PC unsure, by reason (no row)

- same-title Steam app belongs to another item: 132
- near: 127
- Steam app coming soon, not a game, or not checked: 73
- several or foreign: 39
- publisher differs: 6
- several Steam apps: 3
- store title 'MotoGP™22' does not name this game (wikidata id): 1
- store title 'Sorcery! Part 4' does not name this game (wikidata id): 1
- store title 'SurfsUp' does not name this game (search): 1
- store title 'FTL: 1
- store title 'MotoGP™20' does not name this game (wikidata id): 1
- Steam app released 2024-10-17, before the game (2026): 1
- Steam app released 2018-04-24, before the game (2020): 1
- Steam app released 2020-08-27, before the game (2024): 1
- Steam app released 2022-10-18, before the game (9998): 1
- Steam app released 2011-03-22, before the game (2022): 1
- Steam app released 2022-03-30, before the game (2024): 1
- Steam app released 2025-09-25, before the game (9998): 1
- Steam app released 2013-05-01, before the game (2026): 1
- Steam app released 2012-12-04, before the game (2026): 1
- Steam app released 2014-11-17, before the game (2026): 1
- Steam app released 2016-02-29, before the game (2026): 1
- Steam app released 2021-07-28, before the game (2024): 1
- Steam app released 2021-09-08, before the game (2024): 1
- Steam app released 2021-11-10, before the game (2024): 1
- Steam app released 2022-02-23, before the game (2024): 1
- Steam app released 2022-06-17, before the game (2026): 1
- Steam app released 2020-11-17, before the game (2022): 1
- Steam app released 2023-11-02, before the game (2024): 1
- Steam app released 2020-09-17, before the game (2021): 1
- Steam app released 2024-09-26, before the game (2026): 1
- Steam app released 2024-07-09, before the game (2026): 1
- Steam app released 2017-05-04, before the game (2019): 1
- Steam app released 2024-08-22, before the game (2026): 1
- Steam app released 2026-06-11, before the game (9998): 1
- Steam app released 2016-12-02, before the game (2026): 1
- Steam app released 2017-03-06, before the game (2026): 1
- Steam app released 2023-06-15, before the game (2026): 1
- Steam app released 2023-01-12, before the game (2026): 1
- Steam app released 2020-04-24, before the game (2024): 1
- Steam app released 2009-07-02, before the game (2017): 1
- Steam app released 2016-11-09, before the game (2026): 1

## Hand check

A match counts as right when the store product is the same game as the release (title, platform and publisher or
developer agree, and it is not a sequel, prequel, remake or a different game with the same name), checked against
the store's own product data (displaycatalog / the PlayStation product page / the eShop index / Steam appdetails /
the GOG catalog) on 2026-12-08.

**Final rules, fresh random sample of 25 listed matches** (seed 11, drawn across the five groups; 15 of the 25 are
rows this folder writes, the other 10 are pairs another source wrote first and are skipped here): **25 right, 0
wrong (precision 25/25; with n = 25 the 95% lower bound is about 0.86).**

| # | group | release | store | store product (title / platforms / publisher / date) | verdict |
|---|---|---|---|---|---|
| 1 | extension | `Q73272920@xboxseries` Yooka-Laylee and the Impossible Lair | ms-store | Yooka-Laylee and the Impossible Lair / ['ConsoleGen8', 'ConsoleGen9'] / Team17 Digital Ltd. / Playtonic Games Ltd. / 2019-10-08 / buy=['Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9PGPPZW59JB8)) | right |
| 2 | extension | `Q85863730@xboxseries` Guilty Gear Strive | ms-store | Guilty Gear -Strive- / ['ConsoleGen8', 'ConsoleGen9'] / ARC SYSTEM WORKS / ARC SYSTEM WORKS / 2023-03-07 / buy=['Windows.Desktop', 'Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9MZDL6L34KF2)) | right: Xbox One/Series product, Arc System Works |
| 3 | extension | `Q73272920@switch` Yooka-Laylee and the Impossible Lair | eshop-switch | Yooka-Laylee and the Impossible Lair / ['Nintendo Switch'] / Playtonic Friends / Playtonic Games Ltd. / 2019-10-08 ([page](https://www.nintendo.com/us/store/products/yooka-laylee-and-the-impossible-lair-switch/)) | right |
| 4 | extension | `Q123404655@xboxseries` Headbangers: Rhythm Royale | ms-store | Headbangers: Rhythm Royale / ['ConsoleGen8', 'ConsoleGen9'] / Team17 / Glee-Cheese  / 2023-10-31 / buy=['Windows.Desktop', 'Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9NGRWJ03GR1N)) | right |
| 5 | extension | `Q122374133@xboxone` Hyper Sentinel | ms-store | Hyper Sentinel / ['ConsoleGen8', 'ConsoleGen9'] / Huey Games / Four5Six Pixel / Huey Games / 2018-05-11 / buy=['Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/BRJ6VLLZ4QJ5)) | right |
| 6 | console search | `Q130468192@xboxseries` Great God Grove | ms-store | Great God Grove / ['ConsoleGen9'] / Fellow Traveller / LimboLane / 2024-11-15 / buy=['Windows.Desktop', 'Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9N36BLQF3FX6)) | right |
| 7 | console search | `Q129438259@xboxseries` Revenge of the Savage Planet | ms-store | Revenge of the Savage Planet / ['ConsoleGen9'] / Raccoon Logic Studios Inc. / Raccoon Logic Studios Inc. / 2025-06-09 / buy=['Windows.Desktop', 'Windo ([page](https://www.xbox.com/en-US/games/store/x/9N7HBTQ391VG)) | right |
| 8 | console search | `Q54913528@xboxone` Just Cause 4 | ms-store | Just Cause 4 - Gold Edition / ['ConsoleGen8', 'ConsoleGen9'] / Square Enix / Avalanche Studios / 2019-11-07 / buy=['Windows.Desktop', 'Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9NBL72W4SZLV)) | right: sold as the Gold Edition, same game |
| 9 | console search | `Q39059517@xboxone` Yakuza Kiwami 2 | ms-store | Yakuza Kiwami 2 / ['ConsoleGen8', 'ConsoleGen9'] / SEGA / Ryu Ga Gotoku Studio / 2025-12-08 / buy=['Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9NTS053TCCZ8)) | right: right product; the store's own date (2025-12-08) is later than the 2020 Xbox launch |
| 10 | console search | `Q114661375@xboxone` The Case of the Golden Idol | ms-store | The Case of the Golden Idol / ['ConsoleGen8', 'ConsoleGen9'] / Playstack / Color Gray Games / 2024-07-09 / buy=['Windows.Desktop', 'Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9NBH78WD7XPQ)) | right |
| 11 | console search | `Q111226203@xboxone` Core Keeper | ms-store | Core Keeper / ['ConsoleGen8', 'ConsoleGen9'] / Fireshine Games / Pugstorm / 2024-08-27 / buy=['Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9PKW4GMX4J8K)) | right |
| 12 | console search | `Q126696011@xboxone` Return to Grace | ms-store | Return to Grace / ['ConsoleGen8', 'ConsoleGen9'] / Creative Bytes Studios / Creative Bytes Studios / 2024-02-20 / buy=['Windows.Desktop', 'Windows.Xbo ([page](https://www.xbox.com/en-US/games/store/x/9MWZF0Q94B8L)) | right |
| 13 | console search | `Q122826161@xboxone` Techtonica (Game Preview) | ms-store | Techtonica (Game Preview) / ['ConsoleGen8', 'ConsoleGen9'] / Fire Hose Games / Fire Hose Games / 2023-07-18 / buy=['Windows.Desktop', 'Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9NR1RVDK9T78)) | right |
| 14 | console id | `Q110513677@xboxseries` Serious Sam: Siberian Mayhem | ms-store | Serious Sam: Siberian Mayhem / ['ConsoleGen9'] / Devolver Digital / Croteam / 2022-10-06 / buy=['Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9P2W3XCT75V2)) | right |
| 15 | console id | `Q107217236@xboxone` Jurassic World Evolution 2 | ms-store | Jurassic World Evolution 2 / ['ConsoleGen8', 'ConsoleGen9'] / Frontier Developments / Frontier Developments / 2021-11-09 / buy=['Windows.Desktop', 'Wi ([page](https://www.xbox.com/en-US/games/store/x/9MWHMJ0SRBXV)) | right |
| 16 | console id | `Q88903310@xboxone` Bug Fables: The Everlasting Sapling | ms-store | Bug Fables: The Everlasting Sapling / ['ConsoleGen8', 'ConsoleGen9'] / DANGEN Entertainment / Moonsprout Games / 2020-05-29 / buy=['Windows.Desktop',  ([page](https://www.xbox.com/en-US/games/store/x/9PNNV537W2SN)) | right |
| 17 | console id | `Q104586761@xboxone` Xeno Crisis | ms-store | Xeno Crisis / ['ConsoleGen8', 'ConsoleGen9'] / Reef Entertainment Ltd / Bitmap Bureau Ltd. / 2019-10-30 / buy=['Windows.Desktop', 'Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/9PNBGZTL0Z1S)) | right |
| 18 | console id | `Q3932528@xboxone` The Banner Saga | ms-store | The Banner Saga / ['ConsoleGen8', 'ConsoleGen9'] / Versus Evil / Stoic / 2016-01-12 / buy=['Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/BSRVV8TJGVVZ)) | right |
| 19 | console id | `Q57270@xboxone` BioShock | ms-store | BioShock Remastered / ['ConsoleGen8', 'ConsoleGen9'] / 2K / 2K Boston, 2K Australia, Blind Squirrel / 2016-09-13 / buy=['Windows.Xbox'] ([page](https://www.xbox.com/en-US/games/store/x/BNCBCS5RJWH7)) | right: the Xbox One release is BioShock Remastered, same game |
| 20 | pc search | `local:saints-row-iv-re-elected@pc` Saints Row IV: Re-Elected | gog | Saints Row IV: Re-Elected / 2017.04.20 ([page](https://www.gog.com/en/game/saints_row_iv_reelected)) | right |
| 21 | pc search | `local:ultima-underworld-2@pc` Ultima Underworld 2 | gog | Ultima™ Underworld II / 2026.11.05 ([page](https://www.gog.com/en/game/ultima_underworld_2)) | right |
| 22 | pc search | `local:paw-patrol-dino-world@pc` PAW Patrol: Dino World | steam | PAW Patrol™: Dino World / game / ['Outright Games Ltd.'] / ['3DClouds'] / Jul 31, 2026 ([page](https://store.steampowered.com/app/3525790/)) | right |
| 23 | pc search | `Q66770729` Resident Evil HD Remaster | gog | Resident Evil HD REMASTER / 2025.10.30 ([page](https://www.gog.com/en/game/resident_evil_hd_remaster)) | right |
| 24 | pc id | `Q124717664@pc` Postal 2: Complete | steam | POSTAL 2 / game / ['Running With Scissors'] / ['Running With Scissors'] / Nov 2, 2012 ([page](https://store.steampowered.com/app/223470/)) | right: Steam sells POSTAL 2 (app 223470), which is the Complete package |
| 25 | pc id | `Q94653192@pc` Panzer Corps 2 | gog | Panzer Corps 2 / 2020.03.19 ([page](https://www.gog.com/en/game/panzer_corps_2)) | right |

**Earlier rounds (rules as they were then).** Each error found was fixed for its whole class, then the log was
re-decided:

- Round 1, 26 matches (20 from the gap, 6 extensions): 24 right. Wrong: *Apocalyptica* (2003, Konami) matched a 2026
  Steam game of the same name; fixed by the PC publisher rule (no shared publisher/developer word and a listing more
  than 5 years after the game -> unsure; it also drops Marble Drop, Chicken Run and Alias look-alikes). *Rebel
  Galaxy* -> *Rebel Galaxy Outlaw* on the eShop through a Wikidata ID filed on the wrong item; fixed by the
  title rule for work-level ID matches (a longer store title must add an edition name, platform words, a subtitle
  after a separator or a brand in front). One more found by reading the round-1 sample: PlayStation pages whose only
  button is the PS Plus catalogue ("Included") were counted as purchasable; `ps_page` now needs a priced
  ADD_TO_CART without a PS Plus upsell, and 2,339 PlayStation pairs were re-decided.
- Round 3, 12 item-less catalogue releases (`local:` keys, which the strict ownership rule had blocked until a
  same-title exemption): 11 right. Wrong: *Dead Space* (the 2023 remake on Game Pass) matched GOG's *Dead Space
  (2008)*; fixed by the year-in-title rule (a year the store names must be the release's or its work's).
- Found while reading decisions before the hand check, all fixed as classes: Super Stardust HD -> Super Stardust
  Portable and Steins;Gate -> Steins;Gate 0 (Wikidata IDs on the wrong item: the title rule, and a store title may
  not add a number other than 1 or a year); Final Fantasy VI (SNES port) -> the Pixel Remaster's product (another
  release of the graph with the same title on that console: unsure); Sam & Max (Xbox 360, backward compatible) ->
  the 2021 remaster (a BC release never takes a newer product); ACA NEOGEO / Arcade Archives titles called "not
  listed" because the prefix flooded the search (both forms are searched now and the bare title is decided).

**Not-listed rows.** Console not-listed rows come from the existing harvesters' decision code (a search that answers
with nothing plausible on that console) plus two added cases: a Wikidata store ID whose product page exists but
cannot be bought, and a Microsoft Store product that is Game Pass only (no purchase offer on displaycatalog, and no
near-title edition sold). Read by hand: GoldenEye 007 (Xbox, Rare Replay / Game Pass only), Killer Instinct Classic
and KI2 Classic (bonus items), Minecraft Preview, The Sims 4 EA Play Edition, For Honor Marching Fire Edition,
Diablo III Ultimate Evil Edition: all are products the US store shows but does not sell. Diablo II: Resurrected is
not called not-listed because its Infernal Edition is sold. PC not-listed rows are written only when a Wikidata
Steam/GOG ID settles them (a title search that finds nothing is weak evidence and opens no route on PC anyway).

## The gap as first measured (store built from HEAD 6231ad7-era sources, 2026-12-08 03:56 Adelaide)

Before the coverage, subs_history and legacy sources landed, a store built with `playable.build --out <scratch>`
had 1,782 (release, platform) pairs on current platforms with no SELLS / NOT_LISTED edge from that platform's store,
369 of them giving a "buy (listing not checked)" route. Priority pairs (compilations, remasters, editions, anything
derived): switch 15, switch2 9, ps4 21, ps5 12, xboxone 31, xboxseries 24, pc 253. The same 1,782 pairs now:

| platform | pairs then | still no store data | settled by this folder | 'not checked' then | 'not checked' now |
|---|---|---|---|---|---|
| switch | 63 | 48 | 15 | 38 | 31 |
| switch2 | 13 | 13 | 0 | 6 | 6 |
| ps4 | 97 | 81 | 16 | 56 | 46 |
| ps5 | 36 | 28 | 8 | 27 | 20 |
| xboxone | 169 | 118 | 51 | 137 | 88 |
| xboxseries | 137 | 75 | 62 | 105 | 63 |
| pc | 1267 | 1066 | 201 | - | - |
| total | 1782 | 1429 | 353 | 369 | 254 |

Most of what was left of that first gap is the store harvesters' own "unsure" rows (they had already been searched
once); the larger gains are on releases added later the same day (the Game Pass / PS Plus history) and the console
releases found through Wikidata store IDs (table "Console listings found ..." above).

## Known errors and gaps

- **Store dates.** `from` is the store's own date. Microsoft's displaycatalog sometimes carries a re-release date
  (Yakuza Kiwami 2 on Xbox: 2025-12-08 although it came out in 2020; PAYDAY 2 Crimewave 2024-09-30), so such a
  route starts too late. GOG dates are GOG's own release dates, not the game's. A date before the console existed
  is raised to the console's launch. 10 sells rows have no date (the store gave none; no Wikipedia fallback was
  added).
- **Recall over precision.** 460 console pairs the graph already had stay unsure (near titles, editions with other
  names, products the strict ownership rule ties to another item); these remain "listing not checked". Hamster
  reissues whose store title drops a subtitle ("ACA NEOGEO REAL BOUT FATAL FURY 2" for "...: THE NEWCOMERS") are
  among them.
- **Extension by Wikidata ID only for plain works.** A work is placed on a new console only through its own store
  ID; compilations, remasters and remakes keyed by their own QID are also searched by title, with a publisher check.
- **Moving graph.** Other sources (coverage, subs_history, legacy) landed while this ran, so the "before" column above
  is the graph at the time of the last rewrite (2026-12-08 ~09:30 Adelaide). Pairs another source covers by now are
  skipped, except that a listing found through the release's own Wikidata store ID is still written when the other
  source has only a not-listed row (see the conflict list above).
- **Overlap with the coverage source.** Many console releases are checked by both harvesters; this folder writes a
  pair only when no other folder has a row for it at write time.

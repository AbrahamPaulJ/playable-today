# PlayStation Store (US) listing check

Run: 2026-12-07. Input: `data/checklists/ps-store.csv` (1001 PS4/PS5 releases).

## Method

- One search per release on the US store through the store's own GraphQL endpoint (`web.np.playstation.com/api/graphql/v1/op`, persisted query `getSearchResults`, hash `4df6284f982e...`, captured from the requests `store.playstation.com/en-us/search/<term>` makes; 48 results a page). When the first page settles nothing and the search has more results, up to 192 results are read (franchise names bury the game under add-ons). A title with no plausible hit is searched once more in normalised form.
- Hand review of every not-listed row against the store's own results found games sold under another name (two more were found by the spot-check below); they are searched by that name (`ALIASES`: Totally Accurate Battle Simulator -> TABS; ZombiU -> ZOMBI; Runner2 -> BIT.TRIP Presents... Runner2: Future Legend of Rhythm Alien; The Walking Dead: Season One -> The Walking Dead: The Complete First Season; Fahrenheit -> Indigo Prophecy; ADK Tamashii -> ADK Damashii) and must still pass the match rules. Three renamed or replaced games are unsure instead (`RENAMED`: Hitman 3: now sold as HITMAN World of Assassination; Call of Duty: Warzone 2.0: now Call of Duty: Warzone (PS5 product only); Super Stardust HD: the PS4 game is Super Stardust Ultra).
- Names are compared after lower-casing, dropping accents, trademark signs and punctuation, '&' -> 'and'. Allowed differences: edition and platform suffixes (Deluxe / Gold / Complete / Game of the Year / Cross-Gen Edition, 'PS4 & PS5') and the Hamster 'Arcade Archives' / 'ACA NEOGEO' prefixes. A trailing '(PS2 Classic, PS4/PS5)' note in the checklist title is dropped before searching.
- **listed** (`sells.csv`): a FULL_GAME or PREMIUM_EDITION product with that name (or a GAME_BUNDLE product with exactly that name: the store files some single games and compilations that way), sold on one of the release's platforms, with a price or marked free. `from` is the product page's release date.
- Several products with that name: one game's SKUs are fine; when two checklist works share the title (a PS1 classic and its remake), a classic product (its ID carries the original disc serial, e.g. `SCUS94227`) goes to the port and the other to the remake, else the store release year must equal the release year, else unsure.
- **not listed** (`not_listed.csv`): nothing plausibly matching, or the matching game's product is not purchasable ('Unavailable': a delisted page).
- **unsure** (no row): only near matches (the title plus other words, e.g. 'Remastered'), only a concept page, only a demo or add-ons, the matching game only on the other platform, or several same-name games that could not be told apart.

## Counts

| decision | releases |
|---|---|
| listed (`sells.csv`) | 797 (793 with a store release date) |
| not listed (`not_listed.csv`) | 66 (of which product page exists but unavailable: 0) |
| unsure (no row) | 138 |
| total | 1001 |

By reason:

- listed: exact: 749
- listed: exact (classic serial): 1
- listed: exact (editions): 29
- listed: exact (not the classic): 1
- listed: exact (several SKUs): 11
- listed: store name (hand-checked alias): 6
- not_listed: no match: 66
- searches: extra pages read: 346
- unsure: add-ons only (1): 2
- unsure: add-ons only (4): 1
- unsure: concept only: 3
- unsure: demo/trial only: 1
- unsure: near matches: 77
- unsure: other platform only: 17
- unsure: renamed on the store (hand review): 5
- unsure: similar names: 32

## Not listed although a product page exists (not purchasable)

- none

## Unsure (no row written)

- Q133248554 Alien: Isolation - Nostromo Edition (ps4, compilation): near matches: Alien: Isolation
- Q133253420 Alien: Isolation - Ripley Edition (ps4, compilation): near matches: Alien: Isolation
- Q211735@ps4 Assassin's Creed II (ps4, port): similar names: Assassin’s Creed® Unity - Helix Credit Pack 2 of 2; Assassin’s Creed Mirage Master Assassin Upgrade Bundle 2; Assassin's Creed Odyssey: Legacy of the First Blade Episode 2
- Q40166@ps4 Assassin's Creed III (ps4, port): near matches: Assassin's Creed III: Remastered
- Q141481614 Assassin's Creed Origins: Season Pass (ps4, compilation): near matches: Assassin's Creed Origins
- Q739654@ps4 Assassin's Creed: Revelations (ps4, port): similar names: LittleBigPlanet™ 3 Assassin's Creed® Revelations Costume
- Q746228@ps4 Batman: Arkham Asylum (ps4, port): similar names: Batman: Return to Arkham - Arkham Asylum
- Q57270@ps4 BioShock (ps4, port): near matches: BioShock Remastered; BioShock: The Collection; BioShock Infinite: The Complete Edition
- Q2074746@ps4 BioShock Infinite (ps4, original): near matches: BioShock Infinite: The Complete Edition
- Q539018@ps5 Blood Omen 2 (ps5, port): near matches: Blood Omen 2: Legacy of Kain
- Q539018@ps4 Blood Omen 2 (ps4, port): near matches: Blood Omen 2: Legacy of Kain
- Q893422@ps4 Borderlands 2 (ps4, port): near matches: Borderlands 2 VR
- Q62714274 Borderlands: Game of the Year Edition Enhanced (ps4, remaster): near matches: Borderlands: Game of the Year Edition
- Q1016838@ps4 Burnout Paradise (ps4, port): near matches: Burnout™ Paradise Remastered
- Q89123612 Call of Duty: Modern Warfare 2 Campaign Remastered (ps4, remaster): similar names: Call of Duty®: Modern Warfare® II - Cross-Gen Bundle
- Q113991290@ps5 Call of Duty: Warzone 2.0 (ps5, original): renamed on the store (hand review): now Call of Duty: Warzone (PS5 product only)
- Q113991290@ps4 Call of Duty: Warzone 2.0 (ps4, original): renamed on the store (hand review): now Call of Duty: Warzone (PS5 product only)
- Q640567@ps4 Castle Crashers (ps4, port): near matches: Castle Crashers Remastered
- Q277377@ps4 Catherine (ps4, port): near matches: Catherine: Full Body
- Q116995799@ps5 Cities: Skylines II (ps5, port): similar names: Cities: Skylines - Season Pass 2; Cities: Skylines - Radio Station 2; Cities: Skylines - Premium Edition 2
- Q124287645 Cotton Guardian Force Saturn Tribute (ps4, compilation): similar names: Guardian Force - Saturn Tribute
- Q1166232@ps4 Dark Souls (ps4, port): near matches: DARK SOULS™: REMASTERED
- Q1166313@ps4 Darksiders (ps4, port): near matches: Darksiders Genesis; Darksiders Warmastered Edition; Darksiders: Fury's Collection - War and Death
- Q1166314@ps4 Darksiders II (ps4, port): near matches: Darksiders II Deathinitive Edition
- Q141480019 Dead Island 2: Expansion Pass (ps5;ps4, compilation): near matches: Dead Island 2; Dead Island 2; Dead Island 2 Ultimate Edition
- Q119726642 Digimon Story Cyber Sleuth: Complete Edition (ps5;ps4, compilation): near matches: Digimon Story: Cyber Sleuth - Hacker's Memory
- Q71693825@ps5 Disco Elysium (ps5, port): near matches: Disco Elysium - The Final Cut
- Q71693825@ps4 Disco Elysium (ps4, port): near matches: Disco Elysium - The Final Cut
- Q141479297 Dishonored: Complete Collection (ps4, compilation): near matches: Dishonored® Definitive Edition
- Q111509850@ps5 Dome Keeper (ps5, port): concept only: Dome Keeper
- Q81288@ps5 Dragon Quest III (ps5, original): near matches: DRAGON QUEST III HD-2D Remake
- Q141221343@ps5 Dumpster Gang (ps5, port): concept only: Dumpster Gang
- Q141482463 Dying Light: Platinum Edition (ps4, compilation): similar names: Dying Light Definitive Edition; Dying Light - Essentials Edition; Dying Light - Standard to Definitive Edition
- Q123219770@ps5 EA Sports UFC 5 (ps5, original): similar names: UFC® 5 - Premium Bundle; UFC® 5 Deluxe Edition; UFC® 5 Ultimate Edition
- Q122234992@ps5 EA Sports WRC (ps5, original): add-ons only (4): EA SPORTS™ WRC 24 Season Expansion Bundle
- Q4980843@ps5 Elite Dangerous (ps5, port): other platform only: Elite Dangerous (PS4)
- Q141479766 Expeditions: A MudRunner Game - Year 1 Pass (ps5;ps4, compilation): near matches: Expeditions: A MudRunner Game - Year 1 Edition (PS4 & PS5); Expeditions: A MudRunner Game (PS4 & PS5)
- Q141479322 Far Cry 5 Season Pass (ps4, compilation): near matches: Far Cry 5
- Q141480235 Farming Simulator 25: Year 1 Season Pass (ps5, compilation): near matches: Farming Simulator 25
- Q141480825 Farming Simulator 25: Year 2 Season Pass (ps5, compilation): near matches: Farming Simulator 25
- Q131303213 Final Fantasy I-VI Collection Anniversary Edition (ps4, compilation): near matches: FINAL FANTASY
- Q20155152@ps5 Final Fantasy VII Remake (ps5, port): other platform only: FINAL FANTASY VII REMAKE (PS4), FINAL FANTASY VII REMAKE Digital Deluxe Edition (PS4)
- Q112663549@ps4 Final Fantasy VII Remake Intergrade (ps4, port): other platform only: FINAL FANTASY VII REMAKE INTERGRADE (PS5), FINAL FANTASY VII REMAKE INTERGRADE Digital Deluxe Edition (PS5)
- Q223381@ps4 Final Fantasy X (ps4, port): similar names: FINAL FANTASY X/X-2 HD Remaster
- Q327594@ps4 Final Fantasy XII (ps4, port): near matches: Final Fantasy XII The Zodiac Age
- Q2036643@ps4 Fire Shark (ps4, port): similar names: Toaplan Arcade Garage: Flying Fire Shark; Flying Fire Shark Console versions + Wardner DLC
- Q1450279@ps4 Flying Shark (ps4, port): similar names: Toaplan Arcade Garage: Flying Fire Shark; Flying Fire Shark Console versions + Wardner DLC
- Q141481910 For Honor: Assassin's Creed Shadows Hero Skin Bundle (ps4, compilation): similar names: Assassin's Creed Shadows Hero Skin Bundle – FOR HONOR; Assassin’s Creed Shadows; Assassin's Creed Shadows Digital Deluxe Edition
- Q141482360 For Honor: Marching Fire Edition (ps4, compilation): near matches: FOR HONOR – Ultimate Edition; FOR HONOR – Gold Edition
- Q141482116 For Honor: The Oni's Hunt Deluxe - Hero Skin Bundle (ps4, compilation): near matches: FOR HONOR – Ultimate Edition; FOR HONOR – Gold Edition
- Q141480494 For Honor: Violet King & Crucible Lord - Hero Skin Bundle (ps4, compilation): near matches: FOR HONOR – Ultimate Edition; FOR HONOR – Ultimate Edition; FOR HONOR – Gold Edition
- Q349375@ps4 Fortnite (ps4, original): other platform only: Fortnite (PS5)
- Q50822580@ps4 Fortnite Battle Royale (ps4, original): other platform only: Fortnite Battle Royale (PS5)
- Q124632391@ps4 Fortnite Festival (ps4, original): other platform only: Fortnite Festival (PS5)
- Q55577848@ps4 Fortnite: Save the World (ps4, original): other platform only: Fortnite Save the World (PS5), Fortnite Save the World (PS5)
- Q847471@ps4 Full Throttle (ps4, port): near matches: Full Throttle Remastered
- Q5530293@ps4 Gekido Advance: Kintaro's Revenge (ps4, port): similar names: Gekido Kintaro's Revenge
- Q65059474@ps4 Genshin Impact (ps4, original): other platform only: Genshin Impact (PS5)
- Q111271596@ps5 Ghostwire: Tokyo - Prelude (ps5, original): other platform only: Ghostwire: Tokyo - Prelude (PS4/PS5) (PS4)
- Q3099937@ps5 Glover (ps5, port): near matches: Glover (QUByte Classics)
- Q3099937@ps4 Glover (ps4, port): near matches: Glover (QUByte Classics)
- Q592507@ps4 Grim Fandango (ps4, port): near matches: Grim Fandango Remastered
- Q15630929@ps4 Hitman (ps4, original): near matches: Hitman HD Enhanced Collection; Hitman GO: Definitive Edition
- Q54856541@ps4 Hitman 2 (ps4, original): add-ons only (1): HITMAN 2 – Haven Island
- Q96216496@ps5 Hitman 3 (ps5, original): renamed on the store (hand review): now sold as HITMAN World of Assassination
- Q96216496@ps4 Hitman 3 (ps4, original): renamed on the store (hand review): now sold as HITMAN World of Assassination
- Q29300592@ps5 Hollow Knight (ps5, port): near matches: Hollow Knight Voidheart Edition; Hollow Knight: Silksong
- Q29300592@ps4 Hollow Knight (ps4, port): near matches: Hollow Knight Voidheart Edition; Hollow Knight: Silksong
- Q1070953@ps4 Intelligent Qube (ps4, port): similar names: I.Q Intelligent Qube
- Q141479489 Kingdom Come: Deliverance - DLC Collection (ps4, compilation): near matches: Kingdom Come: Deliverance; Kingdom Come: Deliverance - Royal Edition
- Q141480498 Kingdom Come: Deliverance II - Expansion Pass (ps5, compilation): near matches: Kingdom Come: Deliverance II
- Q129647247 Kyukyoku Tiger-Heli (ps4, compilation): similar names: Kyukyoku TigerHeli -TOAPLAN ARCADE GARAGE-; Kyukyoku TigerHeli - Console Ports + Get Star Pack
- Q130360274 Legacy of Kain: Soul Reaver 1-2 Remastered (ps5;ps4, remaster): similar names: Legacy of Kain™ Soul Reaver 1&2 Remastered PS4 & PS5
- Q123698368@ps5 Lego Fortnite (ps5, original): similar names: LEGO® Fortnite: Odyssey; LEGO® Fortnite Brick Life
- Q123698368@ps4 Lego Fortnite (ps4, original): similar names: LEGO® Fortnite: Odyssey; LEGO® Fortnite Brick Life
- Q110775572@ps4 Life is Strange Remastered (ps4, original): add-ons only (1): Life is Strange Remastered Collection 'Zombie Crypt' Outfit
- Q110775577@ps4 Life is Strange: Before the Storm Remastered (ps4, original): similar names: Life is Strange: Before the Storm Deluxe Edition
- Q141482222 Lords of the Fallen: Game of the Year Edition (ps4, compilation): near matches: Lords of the Fallen Complete Edition (2014)
- Q141483688 Marvel's Spider-Man: Miles Morales - Ultimate Launch Edition (ps5, compilation): similar names: Marvel's Spider-Man: Miles Morales Ultimate Edition; Marvel's Spider-Man: Miles Morales PS4 & PS5; Marvel's Spider-Man: Game of the Year Edition
- Q118645540@ps5 Metal Gear Solid Delta: Snake Eater (ps5, original): similar names: METAL GEAR SOLID Δ: SNAKE EATER Digital Deluxe Edition; METAL GEAR SOLID Δ: SNAKE EATER
- Q125686797 Mirror's Edge™ Catalyst Runner Kit Bundle (ps4, compilation): near matches: Mirror's Edge™ Catalyst
- Q21170302@ps4 Ni no Kuni: Wrath of the White Witch (ps4, port): near matches: Ni no Kuni: Wrath of the White Witch Remastered
- Q730466@ps4 Ninja Gaiden Sigma 2 (ps4, port): near matches: Arcade Archives NINJA GAIDEN
- Q113957008@ps5 OddBallers (ps5, port): other platform only: ODDBALLERS (PS4)
- Q1064350@ps4 Oddworld: Abe's Oddysee (ps4, port): near matches: Oddworld: Abe's Oddysee (PS1 Emulation)
- Q48835284@ps5 Oddworld: Soulstorm (ps5, original): near matches: Oddworld: Soulstorm Enhanced Edition; Oddworld: Soulstorm Enhanced Edition
- Q48835284@ps4 Oddworld: Soulstorm (ps4, original): near matches: Oddworld: Soulstorm Enhanced Edition
- Q2014577@ps4 Odin Sphere (ps4, port): near matches: Odin Sphere Leifthrasir
- Q1565343@ps4 Q*bert (ps4, port): near matches: Q*Bert: Rebooted
- Q66770729 Resident Evil HD Remaster (ps4, remaster): near matches: Resident Evil
- Q140073669@ps5 Resident Evil Veronica (ps5, original): concept only: Resident Evil Veronica
- Q1050284@ps4 Resident Evil – Code: Veronica (ps4, port): near matches: Resident Evil
- Q129011564@ps5 RetroRealms: Halloween (ps5, original): similar names: RetroRealms Double Feature: Halloween and Ash vs Evil Dead
- Q129011564@ps4 RetroRealms: Halloween (ps4, original): similar names: RetroRealms Double Feature: Halloween and Ash vs Evil Dead
- Q693311@ps4 Rez (ps4, port): near matches: Rez Infinite
- Q141484476 RoadCraft: Rebuild Edition (ps5, compilation): near matches: RoadCraft
- Q925438@ps4 Rogue Trooper (ps4, port): near matches: Rogue Trooper Redux
- Q985099@ps5 Romancing SaGa (ps5, port): near matches: Romancing SaGa -Minstrel Song- Remastered International; Romancing SaGa -Minstrel Song- Remastered PS4 & PS5
- Q985099@ps4 Romancing SaGa (ps4, port): near matches: Romancing SaGa -Minstrel Song- Remastered International; Romancing SaGa -Minstrel Song- Remastered PS4 & PS5
- Q13060351@ps4 Saints Row IV (ps4, original): near matches: Saints Row IV Re-Elected
- Q127693030 Sam & Max Save The World: Remastered (ps4, remaster): near matches: Sam & Max Save the World
- Q2276233@ps4 Shadow Complex (ps4, port): near matches: Shadow Complex Remastered
- Q654354@ps4 Shenmue (ps4, port): near matches: Shenmue I & II
- Q609139@ps4 Shenmue II (ps4, port): similar names: Shenmue I & II
- Q1067771@ps4 Shin Megami Tensei III: Nocturne (ps4, port): near matches: Shin Megami Tensei III Nocturne HD Remaster
- Q11315414@ps4 Sol Divide (ps4, port): near matches: SOL DIVIDE -SWORD OF DARKNESS-
- Q37123@ps4 Sonic the Hedgehog (ps4, port): similar names: PAC-MAN WORLD 2 Re-PAC - Sonic the Hedgehog Collaboration Set; PAC-MAN WORLD 2 Re-PAC - Sonic the Hedgehog Collaboration Content; SONIC X SHADOW GENERATIONS: Sonic the Hedgehog 3 Movie Pack
- Q23013817@ps5 Stardew Valley (ps5, port): other platform only: Stardew Valley (PS4)
- Q482494@ps4 Steins;Gate (ps4, port): near matches: STEINS;GATE ELITE; STEINS;GATE: My Darling's Embrace
- Q914286@ps4 Street Fighter IV (ps4, port): similar names: Ultra Street Fighter IV; Ultra Street Fighter IV Femme Fatale Horror Pack; Ultra Street Fighter IV Challengers Horror Pack 1
- Q3504299 Super Stardust HD (ps4, remaster): renamed on the store (hand review): the PS4 game is Super Stardust Ultra
- Q332697@ps5 Terraria (ps5, port): other platform only: Terraria – PlayStation®4 Edition (PS4)
- Q2572697@ps4 The Bard's Tale (ps4, port): near matches: The Bard's Tale: Remastered and Resnarkled
- Q113586393@ps4 The Finals (ps4, original): other platform only: THE FINALS (PS5), THE FINALS - Year 1 Deluxe Edition (PS5)
- Q122914946@ps4 The First Descendant (ps4, original): other platform only: The First Descendant (PS5)
- Q61455660@ps5 The Settlers: New Allies (ps5, original): other platform only: The Settlers®: New Allies (PS4), The Settlers®: New Allies Deluxe Edition (PS4)
- Q106548072 The Telltale Batman: Shadows Edition (ps4, compilation): similar names: Telltale Batman Shadows Edition
- Q27965050@ps4 The Walking Dead: A New Frontier (ps4, original): near matches: The Walking Dead: A New Frontier - Season Pass
- Q22690912@ps4 The Walking Dead: Michonne (ps4, original): near matches: The Walking Dead: Michonne - Ep. 1, In Too Deep; The Walking Dead: Michonne - A Telltale Miniseries
- Q54893516@ps4 The Walking Dead: The Final Season (ps4, original): demo/trial only: The Walking Dead: The Final Season - Demo
- Q141482215 The Witcher 3: Wild Hunt - Game of the Year Edition (ps4, compilation): near matches: The Witcher 3: Wild Hunt — Remastered
- Q3285256@ps4 Tiger-Heli (ps4, port): similar names: Kyukyoku TigerHeli -TOAPLAN ARCADE GARAGE-; Kyukyoku TigerHeli - Console Ports + Get Star Pack
- Q141479373 Tom Clancy's Ghost Recon: Breakpoint - Year 1 Pass (ps4, compilation): near matches: Tom Clancy's Ghost Recon® Breakpoint
- Q141482432 Tom Clancy's The Division 2: Warlords of New York - Ultimate Edition (ps4, compilation): near matches: Tom Clancy’s The Division 2 - Elite Edition; Tom Clancy’s The Division 2 - Legendary Edition; Tom Clancy’s The Division 2
- Q141479486 Tom Clancy's The Division 2: Warlords of New York Edition (ps4, compilation): near matches: Tom Clancy’s The Division 2 - Elite Edition; Tom Clancy’s The Division 2 - Legendary Edition; Tom Clancy’s The Division 2
- Q317620@ps5 Tomb Raider (ps5, port): other platform only: Tomb Raider: Definitive Edition (PS4)
- Q123272433 Tomb Raider I–III Remastered (ps5;ps4, compilation): near matches: Tomb Raider I-III Remastered Starring Lara Croft; Tomb Raider: Definitive Edition
- Q195280@ps4 Toy Story 3 (ps4, port): similar names: Disney•Pixar Toy Story 3 Complete Edition; Disney•Pixar Toy Story: Retro Roundup! + Toy Story 3 Complete Edition Double Pack; LittleBigPlanet™ 3 Toy Story Alien Costume
- Q2632229@ps4 Trine 2 (ps4, port): near matches: Trine 2: Complete Story
- Q108479466@ps5 Uncharted 4: A Thief's End Remastered (ps5, original): similar names: UNCHARTED 4: A Thief’s End
- Q108482681@ps5 Uncharted: The Lost Legacy Remastered (ps5, original): similar names: UNCHARTED: The Lost Legacy
- Q110726215@ps5 Vampire Survivors — First Survivaton (ps5, port): near matches: Vampire Survivors
- Q110726215@ps4 Vampire Survivors — First Survivaton (ps4, port): near matches: Vampire Survivors
- Q1633410@ps4 Wasteland 2 (ps4, port): near matches: Wasteland™ 2: Director's Cut
- Q113586305@ps5 Where Winds Meet (ps5, port): near matches: Where Winds Meet (F2P)
- Q92203796 Wolfenstein: The Two-Pack (ps5, compilation): other platform only: Wolfenstein: The Two-Pack (PS4)
- Q680816@ps4 Worms World Party (ps4, port): near matches: Worms World Party [PS1 Emulation]; Worms World Party [PS1 Emulation]
- Q5931905@ps4 Zero Escape: Virtue's Last Reward (ps4, port): similar names: RESEARCH and DESTROY - Zero Escape: Virtue's Last Reward Costume Pack; RESEARCH and DESTROY - Zero Escape: Virtue's Last Reward Costume Pack PS5

## Hand spot-check

2026-12-07. 20 decisions drawn at random (seed 20261207) from the output before the last two aliases were
added: 10 from `sells.csv`, 10 from `not_listed.csv`. Each real store page was opened in a browser (headless
Chromium, page text read): the product page for a listed row; for a not-listed row the store's search page for
the query used and for its first two words.

| # | release | decision | what the store page shows | right? |
|---|---|---|---|---|
| 1 | Q109358628@ps4 Cybattler | listed | Arcade Archives CYBATTLER, PS4, $7.99, Add to Cart | yes |
| 2 | Q207986@ps5 Call of Duty: Black Ops | listed | Call of Duty: Black Ops, PS4/PS5, $39.99, Add to Cart (a 2026 re-release) | yes |
| 3 | Q94587084@ps4 Tony Hawk's Pro Skater 1 + 2 | listed | same name, PS4, $39.99, Add to Cart | yes |
| 4 | Q114284709@ps4 Control: Ultimate Edition | listed | CONTROL Ultimate Edition, PS4/PS5, $39.99, Add to Cart | yes |
| 5 | Q54935655@ps4 Control | listed | the same Ultimate Edition product (base game + both expansions); the store sells Control only as this edition, so `from` is the edition's date (2021), not 2019 | yes (edition rule) |
| 6 | Q29097946 The Disney Afternoon Collection | listed | same name, PS4, $19.99 (on sale), Add to Cart | yes |
| 7 | Q137857713@ps5 Kiln | listed | Kiln, PS5, $7.99, Add to Cart | yes |
| 8 | Q141482414 Immortals Fenyx Rising: Gold Edition | listed | Immortals Fenyx Rising Gold Edition PS4 & PS5, $59.99, Add to Cart | yes |
| 9 | Q99397854@ps4 Hogwarts Legacy | listed | Hogwarts Legacy: Digital Deluxe Edition, PS4/PS5, Add to Cart | yes (edition rule) |
| 10 | Q2294466@ps5 Blood Omen: Legacy of Kain | listed | same name, PS4/PS5, $9.99 (also in PS Plus Premium), Add to Cart | yes |
| 11 | Q99467153 Aleste Collection | not listed | 128 results, none Aleste | yes |
| 12 | Q1125773@ps4 Congo Bongo | not listed | 1 result, a Fishing Planet add-on | yes |
| 13 | Q15725931 Kingdom Hearts HD 2.5 Remix | not listed | only the KINGDOM HEARTS HD 1.5 + 2.5 ReMIX bundle | yes (bundle rule) |
| 14 | Q1327449@ps4 Fahrenheit | not listed | "No results found"; but the US store sells it as INDIGO PROPHECY (PS4, $14.99, PS2 classic SLUS21196) | **no** |
| 15 | Q109240155@ps5 Grand Theft Auto: San Andreas - The Definitive Edition | not listed | only The Trilogy - The Definitive Edition bundle | yes (bundle rule) |
| 16 | Q4651139 ADK Tamashii | not listed | ADK DAMASHII, PS4, $14.99: the same PS2 compilation under another romanisation | **no** |
| 17 | Q2627580@ps4 Marvel: Ultimate Alliance 2 | not listed | no Marvel: Ultimate Alliance product (delisted) | yes |
| 18 | Q87432781 Cyber Troopers Virtual-On Masterpiece 1995-2001 | not listed | no match (a Japan-only release) | yes |
| 19 | Q109238093@ps5 Grand Theft Auto III - The Definitive Edition | not listed | only the Trilogy bundle | yes (bundle rule) |
| 20 | Q83265@ps4 Grand Theft Auto: San Andreas (port) | not listed | no San Andreas product (the PS2 classic was withdrawn in 2021) | yes |

**Result: listed 10/10 right; not listed 8/10 right (20% wrong).** Both misses are games the US store sells
under another name (US title, other romanisation). Both are fixed (they are now `ALIASES` and listed), but
the sample says the rest of `not_listed.csv` likely has a similar rate of name-variant misses: treat a
not-listed row as "not found under this name", and expect around 1 in 5 to be sold under a different name.
The listed side has no error in this sample; its main known weakness is the edition rule (a base-game release
counts as sold when only a Deluxe / Ultimate edition is, as in #5 and #9).

## Findings

- Not found on the US store (most were delisted): the GTA III / Vice City / San Andreas PS2 classics and ports (and the
  separate Definitive Editions, now sold only as The Trilogy), FIFA 18, NBA Live 18, NHL 18, Marvel: Ultimate
  Alliance 1 and 2, Crash Twinsanity, AirMech, Minecraft Starter Collection, WWE SmackDown vs. Raw 2010.
- Only inside a bundle: Assassin's Creed: Brotherhood (Ezio Collection), Hitman: Absolution / Blood Money (HD
  Enhanced Collection), Kingdom Hearts HD 2.5 Remix and 0.2, Nine Hours, Nine Persons, Nine Doors (Nonary Games).
- Renamed (unsure): Hitman 3 is now HITMAN World of Assassination; Call of Duty: Warzone 2.0 is now Call of
  Duty: Warzone (a PS5-only product).
- Re-releases as PS4/PS5 products: Call of Duty: Black Ops and Black Ops II (2026 PS4/PS5 products), Fallout 4
  and Fallout 76 (newer PS5 SKUs), GTA V (cross-gen bundle). For a few, a PS5 product is the only one on sale
  and the store tags it PS4 too (Mafia: Definitive Edition: the PS4 product is "Unavailable", the "for PS5"
  product lists PS4 and PS5), so the ps4 release counts as listed by the store's own platform tags.
- Cross-gen: 17 releases are unsure because the matching game is only offered on the other console (e.g.
  Final Fantasy VII Remake is a PS4 product; the PS5 game is Intergrade; Fortnite and Genshin Impact list PS5
  only).
- `from` is the date part of the store's UTC release timestamp; the store page in another time zone can show
  the next day (Blood Omen: 2024-11-19 here, 11/20/2024 on the page viewed from Australia).
- Search limit: the first page is often all add-ons for franchise names; 346 extra pages were read, and no
  extra listing turned up.

# Nintendo eShop (US) harvester report

Run: 2026-12-07. Source: the nintendo.com/us store search, which is Algolia (app `U3B6GR4UA3`, index `store_game_en_us`; the public search-only key is read from nintendo.com's own search-page JavaScript). Only facts are stored: product URL, release date, listed or not.

## Method

- Input: `data/checklists/eshop-switch.csv` (Switch releases) and `eshop-switch2.csv` (Switch 2 releases).
- One query per release title (GET, cached in `data/raw/http/`, only the needed fields), 0.6 s apart. Every hit is a product in the US store index; a hit is on a platform when `corePlatforms` names it.
- **listed** (`sells.csv`): exactly one full game product on the release's platform whose title matches after normalising case, punctuation, (TM)/(R), Roman numerals, "&"/"and", edition suffixes ("Nintendo Switch (2) Edition", "Deluxe", "Gold Edition", "Director's Cut", ...) and single-game reissue prefixes (Arcade Archives, ACA NEOGEO, SEGA AGES, Console Archives, EGGCONSOLE). The product must be purchasable now (`eshopDetails.isPurchasable`). "ROM Bundle" products count (the game sold with its DLC; for some games the only way it is sold); multi-product "Bundle"s, DLC, upgrade packs, cloud versions and demos do not. `from` = the store's release date.
- **not listed** (`not_listed.csv`): the search answered and nothing plausibly matches on that platform, or the only match is a product page with no availability and no price (no longer sold; `source` is then that page). For a release whose remaster is its own checklist row (BioShock vs BioShock Remastered), the remaster's product belongs to the remaster, so the original port is not listed.
- **unsure** (no row): several different matches, a near match only, a cloud version or upgrade pack, a product not yet purchasable, a Switch 2 release whose game is only sold as the Switch 1 product, or a title that names several works where the match is only an edition-suffixed title.

## Counts

| store | rows read | listed | not listed (no match) | not listed (page, no longer sold) | unsure |
|---|---|---|---|---|---|
| eshop-switch | 657 | 502 | 82 | 6 | 67 |
| eshop-switch2 | 103 | 74 | 10 | 0 | 19 |

Listed under a reissue prefix (Arcade Archives, ACA NEOGEO, SEGA AGES, ...): 87.

## No longer sold (product page exists, no price or availability)

- eshop-switch `Q109238093@switch` Grand Theft Auto III – The Definitive Edition: https://www.nintendo.com/us/store/products/grand-theft-auto-iii-the-definitive-edition-switch/
- eshop-switch `Q109240155@switch` Grand Theft Auto: San Andreas – The Definitive Edition: https://www.nintendo.com/us/store/products/grand-theft-auto-san-andreas-the-definitive-edition-switch/
- eshop-switch `Q109240477@switch` Grand Theft Auto: Vice City – The Definitive Edition: https://www.nintendo.com/us/store/products/grand-theft-auto-vice-city-the-definitive-edition-switch/
- eshop-switch `Q110775572@switch` Life is Strange Remastered: https://www.nintendo.com/us/store/products/life-is-strange-remastered-switch/
- eshop-switch `Q110775577@switch` Life is Strange: Before the Storm Remastered: https://www.nintendo.com/us/store/products/life-is-strange-before-the-storm-remastered-switch/
- eshop-switch `Q140427639@switch` Steins;Gate: Octet of Shifting Space: https://www.nintendo.com/us/store/products/steins-gate-octet-of-shifting-space-switch/

## Unsure (no row written)

- eshop-switch `Q17191831@switch` Azure Striker Gunvolt: near: Azure Striker Gunvolt Trilogy Enhanced (similar title) | Azure Striker GUNVOLT 3 (similar title)
- eshop-switch `Q1201014@switch` Balloon Fight: near: Arcade Archives VS. BALLOON FIGHT (similar title) | Balloon Flight (similar title)
- eshop-switch `Q57270@switch` BioShock: near: BioShock Infinite: The Complete Edition (similar title)
- eshop-switch `Q2074746@switch` BioShock Infinite: near: BioShock Infinite: The Complete Edition (similar title)
- eshop-switch `Q5002372@switch` Butasan: near: Arcade Archives Buta san (similar title)
- eshop-switch `Q54935655@switch` Control: near: Control Ultimate Edition - Cloud Version (similar title) | Mob Control (similar title) | Poison Control (similar title) | Mob Control: Champions Edition (similar title)
- eshop-switch `Q114284709@switch` Control: Ultimate Edition: near: Control Ultimate Edition - Cloud Version (similar title)
- eshop-switch `Q124287645` Cotton Guardian Force Saturn Tribute: near: Guardian Force - Saturn Tribute (similar title)
- eshop-switch `Q1180940@switch` Deadly Premonition: near: Deadly Premonition Origins (similar title) | Deadly Premonition 2: A Blessing In Disguise (similar title)
- eshop-switch `Q3283936@switch` Dokapon Kingdom: near: Dokapon Kingdom Connect (similar title)
- eshop-switch `Q189784@switch` Doom: exact match DOOM but also DOOM + DOOM II | Doom & Destiny Advanced | Doom & Destiny | Doom & Destiny Worlds - Ultimate Supporter Edition | DOOM Anthology | DOOM Eternal: The Ancient Gods - Part Two | DOOM® Eternal: The Ancient Gods Expansion Pass | DOOM Eternal: The Ancient Gods -  Part One | Doom & Destiny Worlds | DOOM II (Classic) | DOOM (1993) | Legion of Doom | Days of Doom | Gloom and Doom | Tunnel of Doom
- eshop-switch `Q755186@switch` Doom II: near: DOOM II (Classic) (similar title) | DOOM + DOOM II (similar title)
- eshop-switch `Q81288@switch` Dragon Quest III: near: DRAGON QUEST III: The Seeds of Salvation (similar title)
- eshop-switch `Q141499660` Dragon Slayer: The Legend of Heroes I & II: near: EGGCONSOLE Dragon Slayer: The Legend of Heroes II PC-8801mkIISR (similar title) | EGGCONSOLE Dragon Slayer: The Legend of Heroes PC-8801mkIISR (similar title)
- eshop-switch `Q2731304@switch` Earth Defense Force 2017: near: Arcade Archives EARTH DEFENSE FORCE (similar title)
- eshop-switch `Q103929794` Earth Defense Force 4.1: The Shadow of New Despair: near: Arcade Archives EARTH DEFENSE FORCE (similar title)
- eshop-switch `Q146124@switch` Excitebike: near: Arcade Archives EXCITEBIKE (Arcade Archives release may be the Vs. arcade version, also in the checklist)
- eshop-switch `Q141479766` Expeditions: A MudRunner Game - Year 1 Pass: near: Expeditions: A MudRunner Game - Year 1 Pass (same title but the store lists it as Bundle)
- eshop-switch `Q1074008@switch` Fatal Fury: King of Fighters: near: ACA NEOGEO FATAL FURY (similar title)
- eshop-switch `Q535940@switch` Final Fantasy VI: same title as Q110493189, which gets the store product
- eshop-switch `Q2036643@switch` Fire Shark: near: Toaplan Arcade Garage: Flying Fire Shark (similar title)
- eshop-switch `Q124632391@switch` Fortnite Festival: near: Fortnite (store title is a shorter form, also a separate release in the checklist)
- eshop-switch `Q5530293@switch` Gekido Advance: Kintaro's Revenge: near: Gekido Kintaro's Revenge (similar title)
- eshop-switch `Q15984890@switch` Goat Simulator: near: Goat Simulator 3 Bundle (Game + Digital Downgrade) (similar title) | Boat Simulator (similar title)
- eshop-switch `Q1486269@switch` Gods: near: Gods Will Fall (similar title) | Gods With Guns - Loki Edition (similar title) | Gods With Guns - Deluxe Edition (similar title) | Gods Will Fall - Valiant Edition (similar title)
- eshop-switch `Q96216496@switch` Hitman 3: near: HITMAN 3 - Cloud Version (similar title)
- eshop-switch `Q44346@switch` James Pond 2: Codename: RoboCod: near: James Pond Codename Robocod (similar title)
- eshop-switch `Q129647247` Kyukyoku Tiger-Heli: near: Toaplan Arcade Garage: Kyukyoku Tiger-Heli (similar title)
- eshop-switch `Q141483383` Legend of Keepers: Deluxe Edition: near: Legend of Keepers: Career of a Dungeon Manager (similar title) | Legend of Keepers Collection (similar title)
- eshop-switch `Q110775460` Life is Strange Remastered Collection: near: Life is Strange Remastered (store title is a shorter form, also a separate release in the checklist)
- eshop-switch `Q2323709@switch` Mother: near: Mother Russia Bleeds (similar title) | Mother Simulator (similar title)
- eshop-switch `Q6497116@switch` Myst: near: Myst House (similar title)
- eshop-switch `Q106401115@switch` Pac-Man 99: near: Arcade Archives PAC-MAN (similar title)
- eshop-switch `Q149998@switch` Paper Mario: near: Paper Mario™: The Origami King (similar title)
- eshop-switch `Q1198484@switch` Pikmin: near: Pikmin™ 4 (similar title) | Pikmin™ 1+2 Bundle (similar title) | Pikmin™ 2 (similar title)
- eshop-switch `Q7194870@switch` Pinball Quest: near: JALECOlle Famicom Ver. Pinball Quest (similar title)
- eshop-switch `Q104870057` Puzzle Quest: The Legend Returns: near: Puzzle Quest: Immortal Edition (similar title)
- eshop-switch `Q2255492@switch` Rayman Legends: title names several works; only an edition-suffixed match: Rayman® Legends Definitive Edition
- eshop-switch `Q24577667@switch` Resident Evil 7: Biohazard: near: Resident Evil 7 biohazard Cloud (similar title)
- eshop-switch `Q136735825` Resident Evil Revelations Collection: near: Resident Evil Revelations (store title is a shorter form, also a separate release in the checklist) | Resident Evil (store title is a shorter form, also a separate release in the checklist)
- eshop-switch `Q121555599` Rolling Sky Collection: near: Rolling Sky (similar title)
- eshop-switch `Q985099@switch` Romancing SaGa: near: Romancing SaGa 2: Revenge of the Seven (similar title) | Romancing SaGa -Minstrel Song- Remastered International (similar title) | Romancing SaGa -Minstrel Song- Remastered (similar title) | Romancing SaGa 3 (similar title)
- eshop-switch `Q13060351@switch` Saints Row IV: near: Saints Row IV®: Re-Elected™ (similar title)
- eshop-switch `Q127693030` Sam & Max Save The World: Remastered: near: Sam & Max Save the World (similar title)
- eshop-switch `Q110013785` Sam & Max: Beyond Time and Space Remastered: near: Sam & Max: Beyond Time and Space (store title is a shorter form, also a separate release in the checklist)
- eshop-switch `Q60743293` Samurai Shodown: several matches: SAMURAI SHODOWN | ACA NEOGEO SAMURAI SHODOWN
- eshop-switch `Q1209867@switch` Samurai Shodown: several matches: SAMURAI SHODOWN | ACA NEOGEO SAMURAI SHODOWN
- eshop-switch `Q2736827@switch` Samurai Shodown II: several matches: SAMURAI SHODOWN!2 | ACA NEOGEO SAMURAI SHODOWN II
- eshop-switch `Q3121514@switch` Samurai Shodown IV: Amakusa's Revenge: near: ACA NEOGEO SAMURAI SHODOWN IV (similar title) | SAMURAI SHODOWN (store title is a shorter form, also a separate release in the checklist) | ACA NEOGEO SAMURAI SHODOWN (store title is a shorter form, also a separate release in the checklist)
- eshop-switch `Q7450594@switch` Sengoku Blade: near: ACA NEOGEO SENGOKU (store title is a shorter form, also a separate release in the checklist)
- eshop-switch `Q1067771@switch` Shin Megami Tensei III: Nocturne: near: Shin Megami Tensei III Nocturne HD Remaster Digital Deluxe Edition (similar title)
- eshop-switch `Q4817991@switch` Spinmaster: near: ACA NEOGEO SPIN MASTER (similar title)
- eshop-switch `Q11168@switch` Super Mario Bros.: near: Super Mario Bros.™ Wonder (similar title)
- eshop-switch `Q141479403` Syberia 3: The Complete Journey: near: Syberia 3 (similar title)
- eshop-switch `Q71910@switch` Tetris: near: Tetris® Effect: Connected (similar title) | TETRIS® THE GRAND MASTER 4 -ABSOLUTE EYE- (similar title) | Tetris® Forever (similar title) | Tetris® 99 + Big Block DLC + Nintendo Switch Online Individual Membership (12 Months)  (similar title)
- eshop-switch `Q127952586` The Bard's Tale - Remastered and Resnarkled: near: The Bard's Tale ARPG: Remastered and Resnarkled (similar title)
- eshop-switch `Q2592213@switch` The Immortal: near: The Immortal John Triptych (similar title)
- eshop-switch `Q12395@switch` The Legend of Zelda: near: The Legend of Zelda™: Breath of the Wild (similar title) | The Legend of Zelda™: Tears of the Kingdom (similar title) | The Legend of Zelda™: Echoes of Wisdom (similar title) | The Legend of Zelda™: Link’s Awakening (similar title)
- eshop-switch `Q54893516@switch` The Walking Dead: The Final Season: near: The Walking Dead: The Final Season - Season Pass (similar title)
- eshop-switch `Q3285256@switch` Tiger-Heli: near: Toaplan Arcade Garage: Kyukyoku Tiger-Heli (similar title)
- eshop-switch `Q317620@switch` Tomb Raider: title names several works; only an edition-suffixed match: Tomb Raider: Definitive Edition
- eshop-switch `Q123272433` Tomb Raider I–III Remastered: near: Tomb Raider I-III Remastered Starring Lara Croft (similar title)
- eshop-switch `Q141479711` Train Valley Collection: near: Train Valley: Console Edition (similar title)
- eshop-switch `Q2431467@switch` Turok: Dinosaur Hunter: near: Turok (similar title)
- eshop-switch `Q3553822@switch` Valis: The Fantasm Soldier: several matches: Valis: The Fantasm Soldier | VALIS: The Fantasm Soldier (MSX)
- eshop-switch `Q108716718@switch` Vs. Excitebike: near: Arcade Archives EXCITEBIKE (store title is a shorter form, also a separate release in the checklist)
- eshop-switch `Q3282885@switch` Zombie Nation: near: Abarenbo Tengu & Zombie Nation (similar title)
- eshop-switch2 `Q20155152@switch2` Final Fantasy VII Remake: near: FINAL FANTASY VII REMAKE INTERGRADE Digital Deluxe Edition (similar title)
- eshop-switch2 `Q124632391@switch2` Fortnite Festival: near: Fortnite (store title is a shorter form, also a separate release in the checklist)
- eshop-switch2 `Q120336447` Game Boy Advance – Nintendo Classics: only on Switch 1: Game Boy™ Advance – Nintendo Classics  
- eshop-switch2 `Q116741356` Game Boy – Nintendo Classics: only on Switch 1: Game Boy™ – Nintendo Classics  
- eshop-switch2 `Q135678922@switch2` Heretic + Hexen: only on Switch 1: Heretic + Hexen
- eshop-switch2 `Q109594929` Nintendo 64 – Nintendo Classics: only on Switch 1: Nintendo 64™ – Nintendo Classics  
- eshop-switch2 `Q60986256` Nintendo Entertainment System – Nintendo Classics: only on Switch 1: Nintendo Entertainment System™ – Nintendo Classics  
- eshop-switch2 `Q54920200` Resident Evil 2: title names several works; only an edition-suffixed match: Resident Evil 2 Deluxe Edition
- eshop-switch2 `Q112231148` Resident Evil 4: title names several works; only an edition-suffixed match: Resident Evil 4 Gold Edition
- eshop-switch2 `Q24577667@switch2` Resident Evil 7: Biohazard: title names several works; only an edition-suffixed match: Resident Evil 7 biohazard Gold Edition
- eshop-switch2 `Q140073669@switch2` Resident Evil Veronica: Resident Evil Veronica (not purchasable now)
- eshop-switch2 `Q99316640@switch2` Riders Republic: Riders Republic Premium Edition (not purchasable now); Riders Republic (not purchasable now)
- eshop-switch2 `Q109605181` Sega Genesis – Nintendo Classics: only on Switch 1: SEGA Genesis™ – Nintendo Switch Online
- eshop-switch2 `Q140427639@switch2` Steins;Gate: Octet of Shifting Space: only on Switch 1: STEINS;GATE Octet of Shifting Space
- eshop-switch2 `Q136438873` Super Mario Galaxy + Super Mario Galaxy 2: only on Switch 1: Super Mario Galaxy™ + Super Mario Galaxy™ 2
- eshop-switch2 `Q85871945` Super Nintendo Entertainment System – Nintendo Classics: only on Switch 1: Super Nintendo Entertainment System™ – Nintendo Classics  
- eshop-switch2 `Q123272433` Tomb Raider I–III Remastered: near: Tomb Raider I-III Remastered Starring Lara Croft (similar title)
- eshop-switch2 `Q135672201@switch2` Well Dweller: only on Switch 1: Well Dweller
- eshop-switch2 `Q114435352@switch2` Wild Hearts: near: WILD HEARTS S (similar title) | Sayonara Wild Hearts - Nintendo Switch 2 Edition (similar title)

## Spot-check (by hand, 2026-12-07)

How: seeded random samples of 10 listed and 10 not-listed decisions. **Listed**: opened the product page and read
the page's own product record (name, `gamePlatform`, current price, availability), then judged whether it is the same
game as the checklist release (its Wikidata item). **Not listed**: searched the store's other index, the one behind
the nintendo.com search box (`store_all_products_en_us`), with the first two words of the title and read every hit;
doubtful cases were opened as product pages. (The search page itself is rendered by JavaScript from that index.)

The check was run four times. Rounds 1 to 3 each found errors; the rule was fixed and the harvester rerun before the
next round. All rounds are reported.

### Round 4 (final rules, seed 404)

| decision | release | checklist title | store evidence | right? |
|---|---|---|---|---|
| listed | Q108305084 | Collection of SaGa: Final Fantasy Legend | page "COLLECTION of SaGa FINAL FANTASY LEGEND", Switch, $19.99, available | yes |
| listed | Q2088341@switch | Syberia II | page "Syberia 2", Switch, $12.99 | yes |
| listed | Q2017137@switch | 3 Count Bout | page "ACA NEOGEO 3 COUNT BOUT", Switch, $7.99 | yes |
| listed | Q29300592@switch2 | Hollow Knight | page "Hollow Knight – Nintendo Switch 2 Edition", Switch 2, $15 | yes |
| listed | Q59594323@switch | Crash Team Racing Nitro-Fueled | page "Crash Team Racing Nitro-Fueled", Switch, $39.99 | yes |
| listed | Q3003794@switch | Crossed Swords | page "ACA NEOGEO CROSSED SWORDS", Switch, $7.99 | yes |
| listed | Q135398480 | SNK vs. Capcom: Card Fighters' Clash | page "SNK VS. CAPCOM: CARD FIGHTERS' CLASH", Switch, $7.99 | yes |
| listed | Q474573@switch | Final Fantasy IX | page "FINAL FANTASY IX", Switch, $20.99 | yes |
| listed | Q170489@switch | Super Mario Galaxy | page "Super Mario Galaxy", Switch, $39.99 | yes |
| listed | Q109358628@switch | Cybattler | page "Arcade Archives CYBATTLER", Switch, $7.99 | yes |
| not | Q131493765 | ACA NEOGEO Selection Vol. 3 | only single ACA NEOGEO games; "NEOGEO Selection" finds only the Pocket Color volumes | yes |
| not | Q63494596 | The Walking Dead: The Telltale Definitive Series | only the separate seasons on Switch | yes |
| not | Q118124790@switch | VCTR-SCTR | no matching hit | yes |
| not | Q7228930@switch | Pop'n TwinBee | only "Arcade Archives TwinBee" (the 1985 game) | yes |
| not | Q124254764@switch | Buckshot Roulette | no matching hit | yes |
| not | Q122235824@switch | Ship of Harkinian | no matching hit (a fan PC port) | yes |
| not | Q130243352 | ACA NEOGEO Selection Vol. 1 | as Vol. 3 | yes |
| not | Q30138107@switch | FIFA 18 | only EA Sports FC 26/27 | yes |
| not | Q3020041@switch | Twin Cobra | no standalone product | yes |
| not | Q5230754@switch | Street Fighter III: 3rd Strike | only inside Street Fighter 30th Anniversary Collection (a bundle) | yes |

Round 4: 20/20 right.

### Rounds 1 to 3 (earlier rules)

- **Round 1** (seed 20261207): listed 10/10 right (GrimGrimoire OnceMore, Darkest Dungeon II: Oblivion Edition, ACA
  NEOGEO Garou, Game Boy Advance – Nintendo Classics, RollerCoaster Tycoon 3 Complete Edition, ACA NEOGEO Puzzled,
  Pokémon Let's Go Eevee!, Clone Drone in the Danger Zone, Assassin's Creed: The Rebel Collection, CLANNAD). Not
  listed 8/10 right; wrong: **Sorcerian** (sold as "EGGCONSOLE SORCERIAN PC-8801mkIISR"; the EGGCONSOLE prefix was not
  recognised) and **Sam & Max: Beyond Time and Space Remastered** (the store title drops "Remastered", and the product
  had been given to the same-named original release). Right: Sega Mega Drive Classic Collection (not in the US
  store), Dumpster Gang, GTA Vice City DE (page exists, `prices: null`, empty availability: only the Trilogy is sold),
  Dragon Slayer: The Legend of Heroes I & II, Pop'n TwinBee, Toshinden Collection, SnowRunner 5-Year Anniversary
  Edition on Switch 1 (store has it on Switch 2 only), Fire Emblem: The Blazing Blade.
  Fixes: EGGCONSOLE prefix and the trailing computer name; a store title that is a shorter form of ours and equals
  another checklist row now makes ours unsure.
- **Round 2** (seed 7121): listed 10/10 right (RuneScape: Dragonwilds S2, Game Boy – Nintendo Classics, Date
  Everything!, Mummy Pinball, DOOM Eternal, Echo Weaver S2, Hogwarts Legacy S2, FF X/X-2 HD Remaster, Digimon Story
  Cyber Sleuth: Complete Edition, Yakuza Kiwami). Not listed 7/10 right; wrong: **Zombie Nation** (sold as "Abarenbo
  Tengu & Zombie Nation", the Japanese and US versions together), **Kyukyoku Tiger-Heli** (sold as "Toaplan Arcade
  Garage: Kyukyoku Tiger-Heli"), **Expeditions: A MudRunner Game - Year 1 Pass** (that exact title is sold, but indexed
  as a bundle). Fixes: a store title that ends with ours, and an exact title indexed as DLC or a bundle, now give unsure.
- **Round 3** (seed 99): listed 10/10 right. Not listed 8/10 right; wrong: **Sega Genesis – Nintendo Classics** (the
  store still calls the app "SEGA Genesis – Nintendo Switch Online") and **Vs. Excitebike** ("Arcade Archives
  EXCITEBIKE" is the arcade Vs. version, and it had been given to the NES Excitebike row). Fixes: the old app name is
  an alias; both Excitebike rows are now unsure.

### Full read of non-identical listings

Outside the samples, all ~130 listed rows whose store title differed from the checklist title were read by eye. Two
were wrong and are fixed: **Tomb Raider** (1996, Q317620) had matched "Tomb Raider: Definitive Edition" (the 2013
game); titles that name several works now need an exact title. **Final Fantasy VI** (the SNES port Q535940@switch)
had been given the Pixel Remaster's product; a port row is now unsure when a same-titled release with its own item is
in the checklist.

### Error rate

- Listed: 0 wrong in 40 sampled (all rounds), plus 2 wrong of ~130 non-identical titles found by the full read
  (fixed). Expect at most a few percent wrong in `sells.csv`.
- Not listed: 7 wrong in 30 sampled under the earlier rules (23%), 0 in 10 under the final rules. The fixes target
  each failure seen, but the remaining risk is the same kind: a store name far from the Wikidata title (regional names,
  series prefixes not in the list). A fair estimate for `not_listed.csv` is 5 to 15% wrong; treat a "not listed" as
  "not found under this name" rather than proof.

## Hand corrections

- Removed `Q3362873@switch` (Paper Airplane Chase -> "Paper Plane", an unrelated 2025 Pix Arts game matched on the European title). Found by the came-back hand check (eval/came-back-check.md), Dec 7.

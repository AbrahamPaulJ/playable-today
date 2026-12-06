# Microsoft Store (Xbox, US) harvester report (2026-12-07)

## Method

- Input: `data/checklists/ms-store.csv` (Xbox One / Series X|S releases from Wikidata).
- Search: one request per distinct title to `https://www.xbox.com/en-US/search/results/games?q=<title>` (the xbox.com games search page). The page server-renders its results into `window.__PRELOADED_STATE__`; the harvester reads the ordered product IDs (`core2.channels`) and each product's kind, title, platforms (`availableOn`), purchasable prices, Game Pass membership and release date (`core2.products.productSummaries`). Up to 25 results.
- Second chance (rows not matched on the first search): the same search without punctuation, then the store autosuggest (`https://displaycatalog.mp.microsoft.com/v7.0/productFamilies/autosuggest`), whose Game hits are read on displaycatalog. The xbox.com search returns nothing for some punctuated titles ("Void/Breaker"); autosuggest finds them.
- Match: titles compared after removing (TM)/(R)/(C), case, punctuation, `&`/and, platform suffixes (Xbox One, Xbox Series X|S, Windows, `(Xbox Version)` ...), a trailing year, and one edition suffix (Standard/Deluxe/Ultimate/Premium/Gold/Complete/GOTY/Xbox One Edition ...). Definitive, Enhanced, Remastered, Anniversary and Legendary editions are not stripped (Wikidata keeps them apart). A year in the store title must agree with the release's year. Demos, trials, betas and add-ons never count.
- Confirm: every chosen product is re-read on displaycatalog.mp.microsoft.com (v7.0, US): it must be a `Game` with a `Purchase` availability on `Windows.Xbox` and a console generation (`ConsoleGen8` = Xbox One, `ConsoleGen9` = Series X|S) among the release's platforms. A product released before the Xbox One launch (2013-11-22) is the backward-compatible older version, so the row goes to unsure.
- `from` is displaycatalog `OriginalReleaseDate` (raised to 2020-11-10 for Series X|S releases, since nothing was sold for Series before its launch); `source` is the xbox.com product page.
- Near matches (title prefix/suffix of the other, same words reordered, first 4+ words shared, similarity >= 0.85, or a clashing year) never become rows: with no same-title product they make the row unsure, and a would-be `not_listed` row is also left unsure when a near-title product is sold for the console.
- `not_listed` means: the search page answered and no same-title game exists for the release's consoles, or it exists but has no purchase offer (delisted / unreleased). Products for PC only count as not listed.
- Caches (trimmed, git-ignored): `data/raw/msstore/search.json`, `products.json`, `decisions.json`.

## Counts

- checklist rows read: 1102 (913 distinct queries)
- listed (`sells.csv`): 898
- not listed (`not_listed.csv`): 37
- unsure (neither file): 167
- search failed (neither file): 0
- listed products that run on both Xbox One and Series X|S (one product, both generations): 668

### By reason

- listed: same title, purchasable: 898
- not listed: no matching title in the results: 25
- not listed: product exists for the console but is not purchasable: 7
- not listed: same title only for PC/other devices: 3
- not listed: same title sold only for the other Xbox generation: 2
- unsure: Game Pass only (no purchase offer): 35
- unsure: displaycatalog shows no console purchase for the release's generation: 6
- unsure: hand check: renamed: Hitman 3 is sold as HITMAN World of Assassination (xbox.com search, Dec 7, 2026): 2
- unsure: near matches only: 75
- unsure: same title, products of different years, release year unknown: 4
- unsure: same-title product not sold, but a near-title product is: 19
- unsure: store product is the older-generation (backward-compatible) version: 26

## Unsure (left out of both files)

| release | title | reason | store candidates |
|---|---|---|---|
| Q141480088 | 4-in-1 Award Winning Indie Gems | near matches only | 4-in-1 Award Winning Bundle |
| Q2502055@xboxone | Alan Wake's American Nightmare | store product is the older-generation (backward-compatible) version, released 2012-02-22 | Alan Wake's American Nightmare ® |
| Q133248554 | Alien: Isolation - Nostromo Edition | near matches only | Alien: Isolation; Alien: Isolation |
| Q133253420 | Alien: Isolation - Ripley Edition | near matches only | Alien: Isolation; Alien: Isolation |
| Q211735@xboxone | Assassin's Creed II | store product is the older-generation (backward-compatible) version, released 2010-09-28 | Assassin's Creed II |
| Q40166@xboxone | Assassin's Creed III | same-title product not sold, but a near-title product is | Assassin's Creed® III Remastered; Assassin's Creed; Assassin's Creed II |
| Q141481614 | Assassin's Creed Origins: Season Pass | near matches only | Assassin's Creed Origins; Assassin's Creed Origins - Deluxe Edition; Assassin's Creed Origins - Gold Edition; Assassin's Creed Origins |
| Q4869948@xboxseries | BattleBlock Theater | store product is the older-generation (backward-compatible) version, released 2013-04-03 | BattleBlock Theater |
| Q4869948@xboxone | BattleBlock Theater | store product is the older-generation (backward-compatible) version, released 2013-04-03 | BattleBlock Theater |
| Q791569@xboxone | Bayonetta | same title, products of different years, release year unknown | BAYONETTA; Bayonetta |
| Q57270@xboxone | BioShock | near matches only | BioShock: The Collection; BioShock Remastered; BioShock Infinite; BioShock (XBOX 360) |
| Q2074746@xboxone | BioShock Infinite | store product is the older-generation (backward-compatible) version, released 2013-03-26 | BioShock Infinite |
| Q62714274 | Borderlands: Game of the Year Edition Enhanced | near matches only | Borderlands; Borderlands: Game of the Year Edition |
| Q1016838@xboxseries | Burnout Paradise | same-title product not sold, but a near-title product is | Burnout™ Paradise Remastered |
| Q207986@xboxone | Call of Duty: Black Ops | store product is the older-generation (backward-compatible) version, released 2010-11-09 | Call of Duty®: Black Ops |
| Q64083878@xboxone | Call of Duty: Modern Warfare | Game Pass only (no purchase offer) | Call of Duty®: Modern Warfare® |
| Q486233@xboxone | Call of Duty: Modern Warfare 3 | same title, products of different years, release year unknown | Call of Duty®: Modern Warfare® 3; Call of Duty®: Modern Warfare® III; Call of Duty®: Modern Warfare® III - Cross-Gen Bundle |
| Q110206584@xboxseries | Call of Duty: Modern Warfare II | store product is the older-generation (backward-compatible) version, released 2009-11-10 | Call of Duty®: Modern Warfare® 2; Call of Duty®: Modern Warfare® II; Call of Duty®: Modern Warfare® II - Cross-Gen Bundle |
| Q110206584@xboxone | Call of Duty: Modern Warfare II | store product is the older-generation (backward-compatible) version, released 2009-11-10 | Call of Duty®: Modern Warfare® 2; Call of Duty®: Modern Warfare® II; Call of Duty®: Modern Warfare® II - Cross-Gen Bundle |
| Q121295422@xboxseries | Call of Duty: Modern Warfare III | store product is the older-generation (backward-compatible) version, released 2011-11-08 | Call of Duty®: Modern Warfare® 3; Call of Duty®: Modern Warfare® III; Call of Duty®: Modern Warfare® III - Cross-Gen Bundle |
| Q121295422@xboxone | Call of Duty: Modern Warfare III | store product is the older-generation (backward-compatible) version, released 2011-11-08 | Call of Duty®: Modern Warfare® 3; Call of Duty®: Modern Warfare® III; Call of Duty®: Modern Warfare® III - Cross-Gen Bundle |
| Q113991290@xboxseries | Call of Duty: Warzone 2.0 | near matches only | Call of Duty®: Warzone™; Call of Duty® |
| Q113991290@xboxone | Call of Duty: Warzone 2.0 | near matches only | Call of Duty®: Warzone™; Call of Duty® |
| Q126414311@xboxone | Candy, Please! | displaycatalog shows no console purchase for the release's generation | Candy, Please! |
| Q640567@xboxone | Castle Crashers | same-title product not sold, but a near-title product is | Castle Crashers Remastered; Castle Crashers & Pit People Bundle |
| Q18205884@xboxone | CastleStorm | store product is the older-generation (backward-compatible) version, released 2013-05-29 | CastleStorm |
| Q1166232@xboxone | Dark Souls | same-title product not sold, but a near-title product is | DARK SOULS™: REMASTERED; DARK SOULS™ III; DARK SOULS™ II: Scholar of the First Sin; DARK SOULS™ III - Deluxe Edition |
| Q141480019 | Dead Island 2: Expansion Pass | near matches only | Dead Island 2; Dead Island 2 (Windows) |
| Q105592900@xboxone | Diablo II: Resurrected | Game Pass only (no purchase offer) | Diablo® II: Resurrected™ |
| Q105592900@xboxseries | Diablo II: Resurrected | Game Pass only (no purchase offer) | Diablo® II: Resurrected™ |
| local:diablo-iii-reaper-of-souls-ultimate-evil-edition@xboxone | Diablo III: Reaper of Souls – Ultimate Evil Edition | Game Pass only (no purchase offer) | Diablo III: Reaper of Souls – Ultimate Evil Edition |
| Q71693825@xboxone | Disco Elysium | near matches only | Disco Elysium - The Final Cut |
| Q71693825@xboxseries | Disco Elysium | near matches only | Disco Elysium - The Final Cut |
| Q323264@xboxone | Dishonored | near matches only | Dishonored®: Death of the Outsider™ Deluxe Bundle; Dishonored® Definitive Edition; Dishonored 2; Dishonored®: Death of the Outsider™ |
| Q189784@xboxone | Doom | same title, products of different years, release year unknown | DOOM; DOOM |
| Q81288@xboxseries | Dragon Quest III | near matches only | DRAGON QUEST III HD-2D Remake |
| Q141482463 | Dying Light: Platinum Edition | near matches only | Dying Light |
| local:ea-sports-college-football-25@xboxseries | EA SPORTS College Football 25 | Game Pass only (no purchase offer) | EA SPORTS™ College Football 25 |
| local:ea-sports-fc-25-xbox-one@xboxone | EA SPORTS FC 25 Xbox One | Game Pass only (no purchase offer) | EA SPORTS FC™ 25 Xbox One; EA SPORTS FC™ 25 Xbox Series X/S; EA SPORTS FC™ 25 Standard Edition Xbox One & Xbox Series X/S |
| local:ea-sports-fc-25-xbox-series-x-s@xboxseries | EA SPORTS FC 25 Xbox Series X/S | Game Pass only (no purchase offer) | EA SPORTS FC™ 25 Xbox Series X/S; EA SPORTS FC™ 25 Standard Edition Xbox One & Xbox Series X/S; EA SPORTS FC™ 25 Xbox One |
| Q123219770@xboxseries | EA Sports UFC 5 | near matches only | UFC® 5; EA SPORTS FC™ 24 Xbox Series X/S; EA SPORTS FC™ 27 XBOX Series X/S; EA SPORTS FC™ 24 Xbox One |
| Q122234992@xboxseries | EA Sports WRC | Game Pass only (no purchase offer) | EA SPORTS™ WRC |
| Q141479766 | Expeditions: A MudRunner Game - Year 1 Pass | near matches only | Expeditions: A MudRunner Game - Year 1 Edition; Expeditions: A MudRunner Game - Year 1 Edition (Windows); Expeditions: A MudRunner Game; Expeditions: A MudRunne |
| Q124679947@xboxone | F1 24 | Game Pass only (no purchase offer) | F1® 24 |
| Q124679947@xboxseries | F1 24 | Game Pass only (no purchase offer) | F1® 24 |
| Q221164@xboxone | Fallout 3 | store product is the older-generation (backward-compatible) version, released 2010-03-02 | Fallout 3 |
| Q141479322 | Far Cry 5 Season Pass | near matches only | Far Cry® 5; Far Cry® 5 |
| Q141480235 | Farming Simulator 25: Year 1 Season Pass | near matches only | Farming Simulator 25: Year 1 Bundle; Farming Simulator 25: Year 1 Bundle (PC); Farming Simulator 25; Farming Simulator 25 (PC) |
| Q141480825 | Farming Simulator 25: Year 2 Season Pass | near matches only | Farming Simulator 25; Farming Simulator 25 (PC); Farming Simulator 25: Year 1 Bundle; Farming Simulator 25: Year 1 Bundle (PC) |
| Q474573@xboxseries | Final Fantasy IX | displaycatalog shows no console purchase for the release's generation | FINAL FANTASY IX |
| Q474573@xboxone | Final Fantasy IX | displaycatalog shows no console purchase for the release's generation | FINAL FANTASY IX |
| Q20155152@xboxseries | Final Fantasy VII Remake | near matches only | FINAL FANTASY VII REMAKE INTERGRADE; FINAL FANTASY VII Remake Series Trilogy Edition; FINAL FANTASY VII REMAKE INTERGRADE DEMO; FINAL FANTASY VII |
| Q327594@xboxone | Final Fantasy XII | near matches only | FINAL FANTASY XII THE ZODIAC AGE; FINAL FANTASY XII THE ZODIAC AGE; FINAL FANTASY IX; FINAL FANTASY VII |
| local:for-honor-marching-fire-edition@xboxone | FOR HONOR : MARCHING FIRE EDITION | Game Pass only (no purchase offer) | FOR HONOR : MARCHING FIRE EDITION |
| Q141481910 | For Honor: Assassin's Creed Shadows Hero Skin Bundle | near matches only | FOR HONOR |
| Q141482360 | For Honor: Marching Fire Edition | Game Pass only (no purchase offer) | FOR HONOR : MARCHING FIRE EDITION |
| Q141482116 | For Honor: The Oni's Hunt Deluxe - Hero Skin Bundle | near matches only | FOR HONOR |
| Q141480494 | For Honor: Violet King & Crucible Lord - Hero Skin Bundle | near matches only | FOR HONOR |
| Q141479555 | Forza Horizon 5: Expansions Bundle | near matches only | Forza Horizon; Forza Horizon 4 Expansions Bundle; Forza Horizon 5 |
| Q141480083 | Garten of Banban 1 + 2 + 3 + 4 + 6 + 7 | near matches only | Garten of Banban 1 |
| Q636219@xboxone | Gears of War | store product is the older-generation (backward-compatible) version, released 2009-12-29 | Gears of War |
| Q21190163@xboxone | Gears of War: Ultimate Edition | store product is the older-generation (backward-compatible) version, released 2009-12-29 | Gears of War |
| Q3099937@xboxseries | Glover | near matches only | Glover (QUByte Classics) |
| Q3099937@xboxone | Glover | near matches only | Glover (QUByte Classics) |
| Q369086@xboxone | GoldenEye 007 | Game Pass only (no purchase offer) | GoldenEye 007 |
| Q109238093@xboxseries | Grand Theft Auto III – The Definitive Edition | Game Pass only (no purchase offer) | Grand Theft Auto III – The Definitive Edition |
| Q109238093@xboxone | Grand Theft Auto III – The Definitive Edition | Game Pass only (no purchase offer) | Grand Theft Auto III – The Definitive Edition |
| Q94797@xboxone | Grand Theft Auto IV | store product is the older-generation (backward-compatible) version, released 2008-04-29 | Grand Theft Auto IV |
| Q4039657 | Grand Theft Auto IV: Complete Edition | store product is the older-generation (backward-compatible) version, released 2008-04-29 | Grand Theft Auto IV |
| Q17452@xboxseries | Grand Theft Auto V | Game Pass only (no purchase offer) | Grand Theft Auto V (Xbox One); Grand Theft Auto V (Xbox Series X/S) |
| Q17452@xboxone | Grand Theft Auto V | same-title product not sold, but a near-title product is | Grand Theft Auto IV; Grand Theft Auto V (Xbox One & Xbox Series X/S) |
| Q109240155@xboxseries | Grand Theft Auto: San Andreas – The Definitive Edition | Game Pass only (no purchase offer) | Grand Theft Auto: San Andreas – The Definitive Edition |
| Q109240155@xboxone | Grand Theft Auto: San Andreas – The Definitive Edition | Game Pass only (no purchase offer) | Grand Theft Auto: San Andreas – The Definitive Edition |
| Q109240477@xboxseries | Grand Theft Auto: Vice City – The Definitive Edition | Game Pass only (no purchase offer) | Grand Theft Auto: Vice City – The Definitive Edition |
| Q109240477@xboxone | Grand Theft Auto: Vice City – The Definitive Edition | Game Pass only (no purchase offer) | Grand Theft Auto: Vice City – The Definitive Edition |
| Q252804@xboxseries | Halo 2 | near matches only | Halo 2: Anniversary |
| Q252804@xboxone | Halo 2 | near matches only | Halo 2: Anniversary |
| Q276217@xboxseries | Halo: Combat Evolved | near matches only | Halo: Combat Evolved Anniversary; Halo: Combat Evolved Anniversary |
| Q276217@xboxone | Halo: Combat Evolved | near matches only | Halo: Combat Evolved Anniversary; Halo: Combat Evolved Anniversary |
| Q15630929@xboxone | Hitman | same-title product not sold, but a near-title product is | HITMAN WOA Free Demo ft. Bawma; HITMAN World of Assassination; HITMAN World of Assassination Deluxe Edition; Hitman: Absolution |
| Q96216496@xboxseries | Hitman 3 | hand check: renamed: Hitman 3 is sold as HITMAN World of Assassination (xbox.com search, Dec 7, 2026) |  |
| Q96216496@xboxone | Hitman 3 | hand check: renamed: Hitman 3 is sold as HITMAN World of Assassination (xbox.com search, Dec 7, 2026) |  |
| Q129277@xboxone | Hitman: Absolution | store product is the older-generation (backward-compatible) version, released 2013-02-26 | Hitman: Absolution |
| Q239889@xboxone | Hitman: Blood Money | store product is the older-generation (backward-compatible) version, released 2010-03-30 | Hitman: Blood Money |
| Q29300592@xboxone | Hollow Knight | near matches only | Hollow Knight: Voidheart Edition; Hollow Knight: Silksong; Hollow |
| Q29300592@xboxseries | Hollow Knight | near matches only | Hollow Knight: Voidheart Edition; Hollow Knight: Silksong; Hollow |
| Q141479764 | Kaiju Wars + Legend of Keepers: Monsters & Demons Bundle | near matches only | Kaiju Wars + Legend of Keepers - Monsters & Demons Deluxe Bundle; Kaiju Wars |
| local:killer-instinct-2-classic@xboxone | Killer Instinct 2 Classic | Game Pass only (no purchase offer) | Killer Instinct 2 Classic |
| local:killer-instinct-classic@xboxone | Killer Instinct Classic | Game Pass only (no purchase offer) | Killer Instinct Classic |
| Q6410670@xboxone | Kinect: Disneyland Adventures | near matches only | Disneyland Adventures |
| Q141479489 | Kingdom Come: Deliverance - DLC Collection | same-title product not sold, but a near-title product is | Kingdom Come: Deliverance |
| Q141480498 | Kingdom Come: Deliverance II - Expansion Pass | near matches only | Kingdom Come: Deliverance II; Kingdom Come: Deliverance; Kingdom Come: Deliverance II - Royal Edition; Kingdom Come: Deliverance |
| Q130360274 | Legacy of Kain: Soul Reaver 1-2 Remastered | near matches only | Legacy of Kain™ Soul Reaver 1&2 Remastered |
| Q123698368@xboxseries | Lego Fortnite | near matches only | LEGO® Fortnite: Odyssey; Fortnite; LEGO® Fortnite Brick Life |
| Q123698368@xboxone | Lego Fortnite | near matches only | LEGO® Fortnite: Odyssey; Fortnite; LEGO® Fortnite Brick Life |
| Q110775572@xboxseries | Life is Strange Remastered | same-title product not sold, but a near-title product is | Life is Strange Remastered Collection; Life Is Strange |
| Q110775572@xboxone | Life is Strange Remastered | same-title product not sold, but a near-title product is | Life is Strange Remastered Collection; Life Is Strange |
| Q110775577@xboxseries | Life is Strange: Before the Storm Remastered | same-title product not sold, but a near-title product is | Life is Strange: Before the Storm Complete Season; Life is Strange: Before the Storm Deluxe Edition; Life is Strange: Before the Storm Episode 1; Life Is Strang |
| Q110775577@xboxone | Life is Strange: Before the Storm Remastered | same-title product not sold, but a near-title product is | Life is Strange: Before the Storm Complete Season; Life is Strange: Before the Storm Deluxe Edition; Life is Strange: Before the Storm Episode 1; Life Is Strang |
| Q141482222 | Lords of the Fallen: Game of the Year Edition | same-title product not sold, but a near-title product is | Lords of the Fallen (2014); Lords of the Fallen Complete Edition (2014) |
| local:madden-nfl-25-xbox-one@xboxone | Madden NFL 25 Xbox One | Game Pass only (no purchase offer) | Madden NFL 25 Xbox One; Madden NFL 25 Xbox Series X/S |
| local:madden-nfl-25-xbox-series-x-s@xboxseries | Madden NFL 25 Xbox Series X/S | Game Pass only (no purchase offer) | Madden NFL 25 Xbox Series X/S; Madden NFL 25 Xbox One |
| Q275960@xboxone | Mass Effect | store product is the older-generation (backward-compatible) version, released 2009-08-06 | Mass Effect |
| Q20113552@xboxone | Mass Effect: Andromeda | Game Pass only (no purchase offer) | Mass Effect™: Andromeda |
| Q118645540@xboxseries | Metal Gear Solid Delta: Snake Eater | near matches only | METAL GEAR SOLID Δ: SNAKE EATER |
| local:minecraft-preview@xboxone | Minecraft Preview | Game Pass only (no purchase offer) | Minecraft Preview |
| Q141479371 | Minecraft Starter Collection | near matches only | Minecraft Ultimate Collection; Minecraft |
| Q125686797 | Mirror's Edge™ Catalyst Runner Kit Bundle | near matches only | Mirror's Edge™ Catalyst; Mirror's Edge™ Catalyst; Mirror's Edge™; Mirror's Edge |
| Q1750429@xboxseries | MySims | Game Pass only (no purchase offer) | MySims™ |
| Q1037628@xboxseries | MySims Kingdom | Game Pass only (no purchase offer) | MySims™ Kingdom |
| Q129676209@xboxseries | NHL 25 | Game Pass only (no purchase offer) | NHL® 25 Xbox Series X/S |
| Q17513672@xboxone | Ori and the Blind Forest | same-title product not sold, but a near-title product is | Ori and the Blind Forest: Definitive Edition |
| Q173626@xboxone | Pac-Man | store product is the older-generation (backward-compatible) version, released 2006-08-09 | PAC-MAN |
| Q4047343@xboxone | Prey | store product is the older-generation (backward-compatible) version, released 2010-07-06 | Prey; Prey; Prey®: Digital Deluxe Edition |
| Q99194148@xboxseries | Prince of Persia: The Sands of Time Remake | near matches only | Prince of Persia The Forgotten Sands™; Prince of Persia; Prince of Persia; Prince of Persia: The Sands of Time |
| Q99194148@xboxone | Prince of Persia: The Sands of Time Remake | near matches only | Prince of Persia The Forgotten Sands™; Prince of Persia; Prince of Persia; Prince of Persia: The Sands of Time |
| Q125877463@xboxone | Quiet Christmas | displaycatalog shows no console purchase for the release's generation | Quiet Christmas |
| Q3171670@xboxseries | Radical Rex | near matches only | Radical Rex (QUByte Classics) |
| Q3171670@xboxone | Radical Rex | near matches only | Radical Rex (QUByte Classics) |
| Q2255492@xboxone | Rayman Legends | store product is the older-generation (backward-compatible) version, released 2013-09-03 | Rayman® Legends; Rayman Legends |
| Q78059950 | Resident Evil 3 | near matches only | RESIDENT EVIL 3 for Xbox; RESIDENT EVIL 3 for Xbox; RESIDENT EVIL 3 for Windows; Resident Evil 3: Raccoon City Demo |
| Q66770729 | Resident Evil HD Remaster | near matches only | Resident Evil |
| Q140073669@xboxseries | Resident Evil Veronica | same-title product not sold, but a near-title product is | RESIDENT EVIL CODE: Veronica X; Resident Evil |
| Q1050284@xboxone | Resident Evil – Code: Veronica | near matches only | RESIDENT EVIL CODE: Veronica X; Resident Evil Veronica; Resident Evil |
| Q134532029@xboxone | Retro Classics | Game Pass only (no purchase offer) | Retro Classics |
| Q134532029 | Retro Classics | Game Pass only (no purchase offer) | Retro Classics |
| Q141484476 | RoadCraft: Rebuild Edition | near matches only | RoadCraft |
| Q13060351@xboxone | Saints Row IV | store product is the older-generation (backward-compatible) version, released 2013-08-23 | Saints Row IV |
| Q127693030 | Sam & Max Save The World: Remastered | near matches only | Sam&Max Save the World; Sam & Max Save the World; Sam & Max Save the World + Beyond Time and Space Bundle |
| Q110013785 | Sam & Max: Beyond Time and Space Remastered | near matches only | Sam&Max Beyond Time...; Sam & Max: Beyond Time and Space |
| Q20113718@xboxone | Sea of Thieves | near matches only | Sea of Thieves: 2026 Edition; Sea of Thieves Insider; Sea of Thieves Insider; Sea of Thieves: X Edition |
| Q20113718@xboxseries | Sea of Thieves | near matches only | Sea of Thieves: 2026 Edition; Sea of Thieves Insider; Sea of Thieves Insider; Sea of Thieves: X Edition |
| Q78418853@xboxseries | Senua's Saga: Hellblade II | near matches only | Hellblade II: Senua's Saga |
| Q2264793@xboxseries | Slender: The Arrival | same title, products of different years, release year unknown | Slender: The Arrival (2014); Slender: The Arrival (2015); Slender: The Arrival |
| Q2264793@xboxone | Slender: The Arrival | same-title product not sold, but a near-title product is | Slender: The Arrival (2014); Slender: The Arrival (2015) |
| Q11315414@xboxseries | Sol Divide | near matches only | SOL DIVIDE -SWORD OF DARKNESS- |
| Q11315414@xboxone | Sol Divide | near matches only | SOL DIVIDE -SWORD OF DARKNESS- |
| Q37123@xboxone | Sonic the Hedgehog | same-title product not sold, but a near-title product is | SONIC THE HEDGEHOG™ 4 Episode I; Sonic the Hedgehog Legacy Bundle |
| Q133427@xboxone | State of Decay | near matches only | State of Decay 3; State of Decay 2: Juggernaut Edition; State of Decay: Year-One; State Of Decay 2: Ultimate Edition |
| Q24807151@xboxone | State of Decay 2 | same-title product not sold, but a near-title product is | State of Decay 2: Juggernaut Edition |
| Q62668715@xboxone | State of Decay: Year-One | Game Pass only (no purchase offer) | State of Decay: Year-One |
| Q113680705 | Steve Jackson's Sorcery! | displaycatalog shows no console purchase for the release's generation | Steve Jackson's Sorcery! |
| Q39045530@xboxone | Super Lucky's Tale | Game Pass only (no purchase offer) | Super Lucky's Tale |
| Q323862@xboxseries | The Elder Scrolls V: Skyrim | near matches only | The Elder Scrolls V: Skyrim Special Edition; The Elder Scrolls V: Skyrim Anniversary Edition; The Elder Scrolls V: Skyrim Special Edition (PC); The Elder Scroll |
| Q323862@xboxone | The Elder Scrolls V: Skyrim | near matches only | The Elder Scrolls V: Skyrim Special Edition; The Elder Scrolls V: Skyrim Anniversary Edition; The Elder Scrolls V: Skyrim Special Edition (PC); The Elder Scroll |
| local:the-sims-4-ea-play-edition@xboxone | The Sims 4 EA Play Edition | Game Pass only (no purchase offer) | The Sims™ 4 EA Play Edition |
| Q27965050@xboxone | The Walking Dead: A New Frontier | same-title product not sold, but a near-title product is | The Walking Dead: A New Frontier - Episode 1; The Walking Dead: A New Frontier - The Complete Season (Episodes 1-5); The Walking Dead |
| Q939588@xboxone | The Walking Dead: Season One | near matches only | The Walking Dead: Season Two; The Walking Dead; The Walking Dead: Season Two; The Walking Dead: Season 1 |
| Q54893516@xboxone | The Walking Dead: The Final Season | Game Pass only (no purchase offer) | The Walking Dead: The Final Season |
| Q141482215 | The Witcher 3: Wild Hunt - Game of the Year Edition | near matches only | The Witcher 3: Wild Hunt — Remastered |
| Q2528180@xboxseries | TimeSplitters: Future Perfect | store product is the older-generation (backward-compatible) version, released 2005-03-21 | TimeSplitters Future Perfect |
| Q141479373 | Tom Clancy's Ghost Recon: Breakpoint - Year 1 Pass | near matches only | Tom Clancy's Ghost Recon Breakpoint; Tom Clancy's Ghost Recon® Breakpoint Gold Edition; Tom Clancy's Ghost Recon® Breakpoint; Tom Clancy's Ghost Recon Breakpoin |
| Q907508@xboxone | Tom Clancy's Splinter Cell: Conviction | store product is the older-generation (backward-compatible) version, released 2010-04-13 | Tom Clancy's Splinter Cell® Conviction™ |
| Q141482432 | Tom Clancy's The Division 2: Warlords of New York - Ultimate Edition | near matches only | Tom Clancy’s The Division 2; Tom Clancy's The Division® Premium Credits Edition; Tom Clancy’s The Division - Definitive Edition; Tom Clancy’s The Division 2 |
| Q141479486 | Tom Clancy's The Division 2: Warlords of New York Edition | near matches only | Tom Clancy’s The Division 2; Tom Clancy's The Division® Premium Credits Edition; Tom Clancy’s The Division - Definitive Edition; Tom Clancy’s The Division 2 |
| Q317620@xboxseries | Tomb Raider | near matches only | Tomb Raider: Definitive Edition; Rise of the Tomb Raider; Tomb Raider Underworld; Tomb Raider:Legend |
| Q317620@xboxone | Tomb Raider | near matches only | Tomb Raider: Definitive Edition; Rise of the Tomb Raider; Tomb Raider Underworld; Tomb Raider:Legend |
| Q130486379 | Tomb Raider IV–VI Remastered | near matches only | Tomb Raider I-VI Remastered; Tomb Raider IV-VI Remastered |
| Q123272433 | Tomb Raider I–III Remastered | near matches only | Tomb Raider I-VI Remastered; Tomb Raider IV-VI Remastered |
| Q47474030@xboxone | Two Point Hospital | same-title product not sold, but a near-title product is | Two Point Hospital: JUMBO Edition Upgrade; Two Point Hospital and Two Point Campus Double Pack; Two Point Hospital: JUMBO Edition |
| Q125878013@xboxone | Vacation Vexation | displaycatalog shows no console purchase for the release's generation | Vacation Vexation |
| Q110726215@xboxone | Vampire Survivors — First Survivaton | near matches only | Vampire Survivors |
| Q110726215@xboxseries | Vampire Survivors — First Survivaton | near matches only | Vampire Survivors |
| Q1633410@xboxone | Wasteland 2 | near matches only | Wasteland 2: Director's Cut; Wasteland 3; Wasteland 3 (PC) |
| Q4346194@xboxseries | Yosumin! | near matches only | Yosumin! LIVE |
| Q4346194@xboxone | Yosumin! | near matches only | Yosumin! LIVE |
| Q8075215@xboxone | Zuma's Revenge! | store product is the older-generation (backward-compatible) version, released 2012-07-11 | Zuma's Revenge! |

<!-- SPOT-CHECK -->
## Notes

- **Smart Delivery is the norm.** 668 of the 898 listed rows point at one product that runs on both Xbox One
  (`ConsoleGen8`) and Series X|S (`ConsoleGen9`); the `@xboxone` and `@xboxseries` releases of a work then share one
  `source`. Some publishers still sell separate products per generation ("Battlefield 2042 Xbox One",
  "STAR WARS Jedi: Survivor Xbox One", "Call of Duty: Black Ops 6 - Cross-Gen Bundle"); the matcher reads those suffixes.
- **Delisted games show up as products without a purchase offer** (FIFA 18, NHL 18, Hitman 2, Marvel: Ultimate
  Alliance 2, Counter-Strike: GO, Sonic Generations, Cities: Skylines II for console). Those are `not_listed`.
  When the base game is gone but a renamed or upgraded edition is sold (Ori and the Blind Forest -> Definitive Edition,
  State of Decay 2 -> Juggernaut Edition, Castle Crashers -> Remastered), the row is left unsure, not `not_listed`.
- **Backward-compatible products**: 26 rows match a store product dated before the Xbox One launch (the Xbox 360 or
  original Xbox version, sold through backward compatibility). They are unsure here; the BC sale itself is already in
  `data/sources/xbox/sells.csv` for the `@xbox360` / `@xbox` releases. No release of this checklist is in that file.
- **Wikidata over-claims some platforms**: Outbound and Marvel Cosmic Invasion are sold for Series X|S only although
  Wikidata lists Xbox One; Halo 2 Anniversary is sold on console only inside the Master Chief Collection.
- `from` is in the future for 1 pre-order and empty for 14 products with no usable store date (9998-12-30 placeholders).
  61 Series X|S rows have `from` raised to the Series launch (2020-11-10).
- Free-to-play games (World of Tanks: HEAT, Overwatch) count as listed: the store offers them with a `Purchase` action at $0.
- Two hand-checked exceptions live in the code: ZombiU is matched to its Xbox One re-release "ZOMBI" (`ALIASES`), and
  Hitman 3 (sold as HITMAN World of Assassination) is left unsure (`HAND_UNSURE`).

## Hand spot-check (Dec 7, 2026)

Method: `random.Random(seed).sample` of 10 `sells.csv` rows and 10 `not_listed.csv` rows. For each listed row the
xbox.com product page (`source`) was loaded and its title, platforms, purchasable prices, developer and release date
were compared with the release; for each not-listed row the xbox.com search was repeated with the full title and with
a shorter query (the title before `:`/`-`) and the results were read by hand.

### Sample 1 (seed 2026, first full run): 2 errors in 20 (10%), both fixed afterwards

| # | decision | release | page / search | right? |
|---|---|---|---|---|
| 1 | listed | Q124254764@xboxone Buckshot Roulette | Buckshot Roulette, Xbox One + Series, $2.99 | yes |
| 2 | listed | Q125341011@xboxseries Gears of War: E-Day | Gears of War: E-Day, Series, $69.99 | yes |
| 3 | listed | Q115988099@xboxone Nexomon | Nexomon, Xbox One + Series, $9.99 | yes |
| 4 | listed | Q130249600 Night Slashers: Remake | Night Slashers: Remake, $9.99 | yes |
| 5 | listed | Q113680190@xboxone Shadowrun: Dragonfall - Director's Cut | same title, $19.99 | yes |
| 6 | listed | Q54913467@xboxone Wolfenstein: Youngblood | same title, $19.99 | yes |
| 7 | listed | Q140881993@xboxseries Blood Dungeon | same title, Series, $9.99 | yes |
| 8 | listed | Q189784@xboxone Doom (the 1993 game; no year in the checklist) | "DOOM", id Software, released 2016-05-13 | **no**: that is Doom (2016). Fixed: same-title products of different years with no release year are now unsure |
| 9 | listed | Q96216515@xboxseries Resident Evil Village | same title, $39.99 | yes |
| 10 | listed | Q133765634@xboxseries RuneScape: Dragonwilds | same title, Series, $29.99 | yes |
| 11 | not listed | Q118124790@xboxseries VCTR-SCTR | no results for "VCTR-SCTR" or "VCTR" (autosuggest empty too) | yes |
| 12 | not listed | Q125253271@xboxseries Rocket Racing | no product (a Fortnite mode) | yes |
| 13 | not listed | Q5931905@xboxone Zero Escape: Virtue's Last Reward | only Zero Time Dilemma and The Nonary Games | yes |
| 14 | not listed | Q113638785 Sokocat: Combo | only the single Sokocat games | yes |
| 15 | not listed | Q7446152 Sega Mega Drive Classic Collection | only SEGA Genesis Classics / Vintage Collections, none purchasable | yes |
| 16 | not listed | Q45028@xboxone Halo 4 | console "Halo 4" has no purchase offer; PC one does | yes |
| 17 | not listed | Q141480088 4-in-1 Award Winning Indie Gems | "4-in-1 Award Winning Bundle" is sold | **no** (probably the same bundle renamed): should be unsure. Fixed: titles sharing their first 4+ words are near matches |
| 18 | not listed | Q54856541@xboxone Hitman 2 | only HITMAN World of Assassination products | yes |
| 19 | not listed | Q116995799@xboxseries Cities: Skylines II | console product exists, no purchase offer | yes |
| 20 | not listed | Q842146@xboxone Counter-Strike: Global Offensive | "Counter-Strike: GO" has no purchase offer | yes |

### Sample 2 (seed 1207, final output): 0 errors in 20

| # | decision | release | page / search | right? |
|---|---|---|---|---|
| 1 | listed | local:symphonia@xboxone Symphonia | same title, Xbox One + Series, $19.99 | yes |
| 2 | listed | Q24705346@xboxone STEEP | same title, $29.99 | yes |
| 3 | listed | Q96417649@xboxone Among Us | same title, Xbox One + Series, $4.99 | yes |
| 4 | listed | local:assassins-creed-rogue-remastered@xboxone Assassin's Creed Rogue Remastered | same title, $29.99 | yes |
| 5 | listed | Q133851061@xboxseries Void/Breaker | VOID/BREAKER, Series, $29.99 (found through autosuggest) | yes |
| 6 | listed | local:firefighting-simulator-ignite@xboxseries Firefighting Simulator: Ignite | same title, Series, $34.99 | yes |
| 7 | listed | local:world-of-tanks-heat@xboxseries World of Tanks: HEAT | same title, free ($0 purchase offer) | yes |
| 8 | listed | Q113585920@xboxseries Dune: Awakening | same title, Series, $49.99 | yes |
| 9 | listed | local:beatdown-city-survivors@xboxone Beatdown City Survivors | same title, $9.99 | yes |
| 10 | listed | Q62668715 State of Decay: Year-One Survival Edition | same title, $19.99 | yes |
| 11 | not listed | Q5931905@xboxone Zero Escape: Virtue's Last Reward | only in The Nonary Games | yes |
| 12 | not listed | Q5230754@xboxone Street Fighter III: 3rd Strike | only inside Street Fighter 30th Anniversary Collection | yes |
| 13 | not listed | Q125253271@xboxone Rocket Racing | no product | yes |
| 14 | not listed | Q55724822@xboxone Halo 2: Anniversary | standalone product is PC only | yes |
| 15 | not listed | Q2642466@xboxone Halo: Combat Evolved Anniversary | console product has no purchase offer | yes |
| 16 | not listed | Q141479297 Dishonored: Complete Collection | other Dishonored products and bundles only | yes |
| 17 | not listed | Q118124790@xboxseries VCTR-SCTR | no results | yes |
| 18 | not listed | Q54856541@xboxone Hitman 2 | only World of Assassination | yes |
| 19 | not listed | Q7450594@xboxseries Sengoku Blade | only ACA NEOGEO SENGOKU 1-3 and unrelated games | yes |
| 20 | not listed | Q969764@xboxseries Sonic Generations | "Sonic Generations" has no purchase offer; SONIC X SHADOW GENERATIONS is a different release | yes |

Error rate: 2/20 (10%) on the first run, 0/20 on the final output (40 decisions checked in all; the not-listed
samples overlap because that file has only 37 rows). With 0 errors in 10 listed rows, the listed error rate is
plausibly a few percent, not zero. The known weak spot is a yearless checklist title that matches a same-named newer
game; the unsure list above is where remaining doubts were parked.

# Microsoft Store check of backward-compatible titles (2026-12-08)

Being on the backward-compatibility list is not being on sale, so each title the enwiki list says runs on Xbox One / Series X|S is looked up in the US Microsoft Store (see the module docstring of `src/playable/harvest/msstore_bc.py`).

## Method

- Input: `data/checklists/ms-store-bc.csv` (xbox.py part 1: release, list title, year, date added to backward compatibility, and the list's format column: XBLA, XBLA (Delisted), Disc Only, blank; original Xbox: 'Removed from store' or blank).
- Search: `https://www.xbox.com/en-US/search/results/games?q=<title>`, the same without punctuation, and `https://displaycatalog.mp.microsoft.com/v7.0/productFamilies/autosuggest` (as msstore.py).
- Confirm: `https://displaycatalog.mp.microsoft.com/v7.0/products` (US). A backward-compatible product has a package family name starting `Xbox360BackwardCompatibil.`; its release date must fit the release's generation (original Xbox up to 2008, Xbox 360 from 2005). Titles match after msstore.py's normalisation, or when the store abbreviates the subtitle to initials ("Castlevania: SOTN") or drops an edition subtitle ("Skullgirls" for "Skullgirls: Encore"), or drops the subtitle ("Condemned" for "Condemned: Criminal Origins") when no other list title shares the main title and only one backward-compatible product has it. Listed = a `Purchase` availability on `Windows.Xbox`.
- A row with no matching product is unsure, not 'not listed', when one of the first eight results is a backward-compatible product whose title starts with the same word (the store abbreviates: "PAC-MAN CE DX+", "Monkey Island 2: SE").
- Delisting dates: `https://delistedgames.com/wp-json/wp/v2/posts?search=<title>` (delistedgames.com), exact title only; the latest delisting that names Xbox 360 or Xbox One with no later Xbox relisting.
- `from` of a listing = the date the title was added to backward compatibility (the list's column), since that is when the Xbox One store could sell it.

## Counts

- checklist rows: 684
- `sells.csv`: 486 (444 on sale now, 29 delisted with a date, 13 delisted at an unknown date)
- `not_listed.csv`: 142
- unsure (neither file; the route stays 'listing not checked'): 56

### By reason

- (matched with the subtitle dropped by the store): 21
- delisted: dated by delistedgames.com: 29
- delisted: list says XBLA, no purchase offer now, date unknown: 13
- listed: backward-compatible product with a purchase offer: 444
- not listed: backward-compatible product has no purchase offer (list format 'Disc Only'): 50
- not listed: backward-compatible product has no purchase offer (list format 'Removed from store'): 1
- not listed: backward-compatible product has no purchase offer (list format 'XBLA (Delisted)'): 35
- not listed: backward-compatible product has no purchase offer (list format 'blank'): 1
- not listed: no backward-compatible product found (list format 'Disc Only'): 3
- not listed: no backward-compatible product found (list format 'Removed from store'): 4
- not listed: no backward-compatible product found (list format 'XBLA (Delisted)'): 6
- not listed: no backward-compatible product found (list format 'XBLA'): 14
- not listed: no backward-compatible product found (list format 'blank'): 28
- unsure: backward-compatible products with the same first word: 11
- unsure: near-title backward-compatible products only: 45

### What the list's format column said vs the store today

| list format | on sale now | not on sale now |
|---|---|---|
| Disc Only | 2 | 72 |
| Removed from store | 0 | 8 |
| XBLA | 203 | 52 |
| XBLA (Delisted) | 0 | 62 |
| blank | 239 | 46 |

## Delisted with a date

| release | title | from | until | source |
|---|---|---|---|---|
| Q481741@xbox360 | Ace Combat 6: Fires of Liberation | 2019-01-16 | 2019-02-18 | https://delistedgames.com/ace-combat-6-fires-of-liberation/ |
| Q4691868@xbox360 | Age of Booty | 2016-01-21 | 2024-03-27 | https://delistedgames.com/age-of-booty/ |
| Q40166@xbox360 | Assassin's Creed III | 2017-05-23 | 2023-03-27 | https://delistedgames.com/assassins-creed-iii/ |
| Q794367@xbox360 | Beyond Good & Evil HD | 2015-11-12 | 2024-06-18 | https://delistedgames.com/beyond-good-evil-hd/ |
| Q546444@xbox360 | Boom Boom Rocket | 2016-07-26 | 2026-06-18 | https://delistedgames.com/boom-boom-rocket/ |
| Q538821@xbox360 | Crysis 3 | 2018-10-16 | 2023-09-07 | https://delistedgames.com/crysis-3/ |
| Q1326048@xbox360 | Daytona USA | 2017-03-21 | 2023-02-07 | https://delistedgames.com/daytona-usa/ |
| wp:Doom 3#BFG Edition@xbox360 | Doom 3: BFG Edition | 2016-04-14 | 2019-07-26 | https://delistedgames.com/doom-3-bfg-edition/ |
| Q755186@xbox360 | Doom II: Hell on Earth | 2015-11-12 | 2024-08-08 | https://delistedgames.com/doom-ii/ |
| Q16982737@xbox360 | Grid Autosport | 2018-06-26 | 2025-03-14 | https://delistedgames.com/grid-autosport/ |
| Q13427164@xbox360 | Halo: Spartan Assault | 2015-11-12 | 2020-12-18 | https://delistedgames.com/halo-spartan-assault/ |
| Q747836@xbox360 | Halo Wars | 2016-03-28 | 2020-12-18 | https://delistedgames.com/halo-wars/ |
| Q2368168@xbox360 | Jurassic Park: The Game | 2016-10-11 | 2018-11-14 | https://delistedgames.com/jurassic-park-the-game/ |
| Q940775@xbox360 | Kingdoms of Amalur: Reckoning | 2018-11-29 | 2020-07-09 | https://delistedgames.com/kingdoms-of-amalur-reckoning/ |
| Q2141683@xbox360 | Ms. Pac-Man | 2015-12-17 | 2022-03-31 | https://delistedgames.com/ms-pac-man/ |
| Q5479090@xbox360 | NBA Jam: On Fire Edition | 2015-11-12 | 2022-05-16 | https://delistedgames.com/nba-jam-on-fire-edition/ |
| Q3233977@xbox360 | New Rally-X | 2016-08-02 | 2019-01-30 | https://delistedgames.com/new-rally-x/ |
| Q640226@xbox360 | Overlord II | 2018-07-10 | 2022-10-03 | https://delistedgames.com/overlord-2/ |
| Q17042687@xbox360 | Pac-Man Museum | 2016-07-21 | 2020-07-09 | https://delistedgames.com/pac-man-museum/ |
| Q766633@xbox360 | Skullgirls: Encore | 2016-01-21 | 2023-09-25 | https://delistedgames.com/skullgirls/ |
| Q40177@xbox360 | Sonic & Knuckles | 2016-05-05 | 2022-05-20 | https://delistedgames.com/sonic-knuckles/ |
| Q579708@xbox360 | Sonic CD | 2015-11-12 | 2022-05-20 | https://delistedgames.com/sonic-cd/ |
| Q969764@xbox360 | Sonic Generations | 2018-04-10 | 2024-07-29 | https://delistedgames.com/sonic-generations/ |
| Q37123@xbox360 | Sonic the Hedgehog | 2015-11-12 | 2022-05-23 | https://delistedgames.com/sonic-the-hedgehog/ |
| Q35627@xbox360 | Sonic the Hedgehog 2 | 2015-11-12 | 2022-05-20 | https://delistedgames.com/sonic-the-hedgehog-2/ |
| Q856562@xbox360 | Sonic the Hedgehog 3 | 2015-11-12 | 2022-05-20 | https://delistedgames.com/sonic-the-hedgehog-3/ |
| Q962443@xbox360 | Spec Ops: The Line | 2018-01-30 | 2024-02-01 | https://delistedgames.com/spec-ops-the-line/ |
| Q28401316@xbox360 | Toybox Turbos | 2018-05-29 | 2021-10-30 | https://delistedgames.com/toybox-turbos/ |
| Q7883825@xbox360 | Undertow | 2017-09-14 | 2022-12-09 | https://delistedgames.com/undertow/ |

## Unsure (left out of both files)

| release | title | reason | store candidates |
|---|---|---|---|
| Q806592@xbox360 | Banjo-Kazooie: Nuts & Bolts | near-title backward-compatible products only | Banjo-Kazooie; Banjo-Kazooie |
| Q57270@xbox360 | BioShock | near-title backward-compatible products only | BioShock Infinite; BioShock (XBOX 360); BioShock 2 |
| Q4920558@xbox360 | Black College Football: BCFX: The Xperience | near-title backward-compatible products only | BLACK™ |
| Q979080@xbox360 | Bolt | near-title backward-compatible products only | Disney Bolt |
| Q2909721@xbox360 | Bomberman Live: Battlefest | near-title backward-compatible products only | Bomberman Battlefest |
| Q2450232@xbox360 | Cabela's Alaskan Adventures | near-title backward-compatible products only | Alaskan Adventures |
| Q2940422@xbox360 | Cars Mater-National Championship | near-title backward-compatible products only | Cars: Mater-National |
| Q11680710@xbox | Chicken Little | near-title backward-compatible products only | Disney's Chicken Little |
| Q899188@xbox360 | Command & Conquer 3: Kane's Wrath | backward-compatible products with the same first word (store abbreviations) | Command & Conquer Red Alert 3: Commander's Challenge; Command & Conquer 3: Tiberium Wars; Command & Conquer™ Red Alert™ 3 |
| Q5152215@xbox360 | Commanders: Attack of the Genos | near-title backward-compatible products only | Commanders: Attack |
| Q3020568@xbox | Dead or Alive Ultimate | near-title backward-compatible products only | DEAD OR ALIVE 2 Ultimate; DEAD OR ALIVE 1 Ultimate |
| wp:Dead Rising 2#Case Zero@xbox360 | Dead Rising 2: Case Zero | near-title backward-compatible products only | DEAD RISING 2: CASE WEST |
| Q1119301@xbox360 | Deadliest Warrior: The Game | near-title backward-compatible products only | Deadliest Warrior |
| Q5247061@xbox360 | DeathSpank: Thongs of Virtue | backward-compatible products with the same first word (store abbreviations) | DeathSpank: T.O.V.; DeathSpank: T.O.V. |
| wp:Deus Ex: Human Revolution#Director's Cut@xbox360 | Deus Ex: Human Revolution Director's Cut | near-title backward-compatible products only | DEUS EX: HUMAN REVOLUTION |
| Q130578@xbox360 | Divinity II | near-title backward-compatible products only | Divinity II - DKS |
| Q2316701@xbox360 | Duke Nukem: Manhattan Project | near-title backward-compatible products only | Duke Nukem - Manhattan |
| Q83565@xbox360 | Epic Mickey 2: The Power of Two | near-title backward-compatible products only | Disney Epic Mickey 2: The Power of Two |
| wp:Final Fight (video game)#Final Fight: Double Impact@xbox360 | Final Fight: Double Impact | near-title backward-compatible products only | Final Fight: DblImpact |
| Q18705896@xbox360 | Geometry Wars 3: Dimensions | near-title backward-compatible products only | Geometry Wars™ 3: Dimensions Evolved |
| Q5535519@xbox360 | Geometry Wars: Retro Evolved 2 | near-title backward-compatible products only | Geometry Wars Evolved² |
| Q1514853@xbox360 | Ghostbusters: The Video Game | near-title backward-compatible products only | Ghostbusters |
| Q2169010@xbox360 | Guardian Heroes | near-title backward-compatible products only | GUARDIAN HEROES (TM) |
| Q12252310@xbox360 | Hydro Thunder Hurricane | near-title backward-compatible products only | Hydro Thunder |
| wp:Jet Set Radio#High-definition remaster@xbox360 | Jet Set Radio HD | near-title backward-compatible products only | Jet Set Radio |
| wp:Lost Planet: Extreme Condition#Lost Planet: Colonies@xbox360 | Lost Planet: Colonies | backward-compatible products with the same first word (store abbreviations) | Lost Planet: Extreme Condition Colonies Edition; Lost Planet 3; Lost Planet 2; Lost Odyssey |
| Q2081437@xbox360 | Lost Planet: Extreme Condition | near-title backward-compatible products only | Lost Planet: Extreme Condition Colonies Edition |
| Q6726573@xbox360 | Madballs in Babo: Invasion | near-title backward-compatible products only | Madballs Babo:Invasion |
| Q4043591@xbox360 | Magic: The Gathering - Duels of the Planeswalkers | near-title backward-compatible products only | Magic: The Gathering |
| Q6730529@xbox360 | Magic: The Gathering - Duels of the Planeswalkers 2012 | near-title backward-compatible products only | Magic: The Gathering |
| Q2641836@xbox360 | Marathon 2: Durandal | near-title backward-compatible products only | Marathon: Durandal |
| Q16742954@xbox360 | Marlow Briggs and the Mask of Death | near-title backward-compatible products only | Marlow Briggs and the Mask of the Death |
| Q1514674@xbox360 | Midnight Club: Los Angeles | near-title backward-compatible products only | Midnight Club: Los Angeles Complete |
| Q631367@xbox360 | Mortal Kombat vs. DC Universe | near-title backward-compatible products only | Mortal Kombat (2011) |
| Q1979057@xbox360 | Operation Flashpoint: Dragon Rising | backward-compatible products with the same first word (store abbreviations) | Operation Flashpoint: Red River |
| Q3270488@xbox360 | Pac-Man Championship Edition | near-title backward-compatible products only | PAC-MAN |
| Q7121845@xbox360 | Pac-Man Championship Edition DX | backward-compatible products with the same first word (store abbreviations) | PAC-MAN CE DX+; PAC-MAN MUSEUM |
| Q2557419@xbox360 | Peter Jackson's King Kong | near-title backward-compatible products only | King Kong |
| Q4047361@xbox360 | Prince of Persia Classic | near-title backward-compatible products only | Prince of Persia; Prince of Persia |
| Q2735116@xbox360 | Puzzle Quest: Challenge of the Warlords | near-title backward-compatible products only | Puzzle Quest; Warlords |
| Q2216367@xbox360 | Sam & Max Beyond Time and Space | near-title backward-compatible products only | Sam&Max Beyond Time... |
| local:sega-vintage-collection-toejam-earl@xbox360 | Sega Vintage Collection: ToeJam & Earl | backward-compatible products with the same first word (store abbreviations) | Sega Vintage Collection: Streets of Rage; Sega Vintage Collection: Golden Axe; Sega Vintage Collection: Monster World; Sega Vintage Collection: Alex Kidd & Co. |
| Q2067832@xbox360 | SoulCalibur II HD Online | near-title backward-compatible products only | SOULCALIBUR II HD; SOULCALIBUR |
| Q55295@xbox | Star Wars Jedi Knight: Jedi Academy | backward-compatible products with the same first word (store abbreviations) | STAR WARS Jedi Knight II Jedi Outcast; STAR WARS Jedi Starfighter |
| Q74669@xbox | Star Wars Knights of the Old Republic II: The Sith Lords | near-title backward-compatible products only | STAR WARS™ - Knights of the Old Republic™ |
| Q1302248@xbox360 | Super Street Fighter IV | near-title backward-compatible products only | STREET FIGHTER IV |
| Q7679260@xbox360 | Tales from Space: Mutant Blobs Attack | near-title backward-compatible products only | Mutant Blobs Attack |
| wp:The King of Fighters '98 Ultimate Match#Ultimate Match@xbox360 | The King of Fighters '98 Ultimate Match | backward-compatible products with the same first word (store abbreviations) | THE KING OF FIGHTERS XIII |
| wp:The King of Fighters 2002#Unlimited Match@xbox360 | The King of Fighters 2002 Unlimited Match | backward-compatible products with the same first word (store abbreviations) | THE KING OF FIGHTERS XIII |
| Q2087449@xbox360 | The Misadventures of P.B. Winterbottom | near-title backward-compatible products only | Winterbottom |
| Q22690912@xbox360 | The Walking Dead: Michonne | near-title backward-compatible products only | The Walking Dead: Michonne - Episode 1 |
| Q377242@xbox | Tom Clancy's Splinter Cell | near-title backward-compatible products only | Tom Clancy's Splinter Cell: Chaos Theory |
| Q878492@xbox | Tom Clancy's Splinter Cell: Double Agent | backward-compatible products with the same first word (store abbreviations) | Tom Clancy's Splinter Cell: Chaos Theory |
| Q1053110@xbox | Tom Clancy's Splinter Cell: Pandora Tomorrow | backward-compatible products with the same first word (store abbreviations) | Tom Clancy's Splinter Cell: Chaos Theory |
| Q580667@xbox360 | Tomb Raider: Anniversary | near-title backward-compatible products only | Tomb Raider: Anniv. |
| wp:Street Fighter IV#Ultra Street Fighter IV@xbox360 | Ultra Street Fighter IV | near-title backward-compatible products only | STREET FIGHTER IV |

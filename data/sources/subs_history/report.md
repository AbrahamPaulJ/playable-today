# Subscription catalogue history: Xbox Game Pass 2017-2026, PlayStation Plus Extra/Premium 2022-2026

Written by `src/playable/harvest/subs_history.py` (`python -I -m playable.harvest.subs_history [--part gamepass|psplus|all]`):
the method text and the hand spot checks are kept in the module, the counts are generated. Raw responses are cached
under `data/raw/http/subs_history/` (the PlayStation page captures only as their extracted lists).

## Why

The live feeds start on our first harvest (2026-12-07): before this folder every Game Pass offer began that day, and
PlayStation Plus Extra (Game Catalog) had no rows at all. The graph could not answer "could I play X on Game Pass in
March 2023?" or "was X in PS Plus Extra in 2024?".

## Sources

| part | source | gives |
|---|---|---|
| Game Pass | "Complete Game Pass Master List" Google Sheet by u/ABattleVet (r/XboxGamePass), kept since 2017: https://docs.google.com/spreadsheets/d/1kspw-4paT-eE5-mrCrc4R9tg70lH2ZTFrJOUmOtOytg/edit , read Dec 8, 2026 through its public gviz JSON | per game: the day it joined and left (the sheet *shows* "Mar 2023", the cells hold the day), systems (Xbox / PC), the day it joined Standard (now Premium) and Core (now Essential), and owner's notes with earlier stints ("Returning title: Joined 2/25/21, left 8/31/22") and platform days ("Joined PC 1/21/26") |
| Game Pass tiers | Xbox Wire: PC Game Pass (beta) and Ultimate opened June 9, 2019 (https://news.xbox.com/en-us/2019/06/09/how-to-experience-xbox-game-pass-for-pc/ , https://news.xbox.com/en-us/2019/06/09/xbox-game-pass-ultimate-now-available/); Core became Essential and Standard became Premium, both gaining PC, on Oct 1, 2025 (https://news.xbox.com/en-us/2025/10/01/xbox-game-pass-ultimate-premium-essential-plans) | tier boundaries |
| PS Plus, Jun 2022 - Sep 2024 | monthly Wayback captures of the official page https://www.playstation.com/en-us/ps-plus/games/ , whose HTML then carried the full A-Z Game Catalog and Classics Catalog lists | which games were listed each month |
| PS Plus, Sep 2024 - today | the JSON lists that page has loaded since Sept 2024, https://www.playstation.com/bin/imagic/gameslist?locale=en-us&categoryList=plus-games-list (and `plus-classics-list`): one Wayback capture a month (the first on or after the 22nd, just after the monthly update on the third Tuesday) plus the live list of Dec 8, 2026 | which games were listed, with PS4/PS5 device flags |
| PS Plus join days | PlayStation.Blog monthly Game Catalog posts (tag feed https://blog.playstation.com/tag/playstation-plus/feed/ pages 1-15, cached by the PlayStation harvester; its availability-date rule) | the day a game joined, when a post announcing it falls between the last capture without it and the first with it |

The Game Pass sheet is a community source, not Microsoft's. It is the only source found with a dated join *and* leave
for every title since 2017 (enwiki has no Game Pass list; Xbox Wire announces joins and leaves in ~400 differently
written posts). The spot checks at the end test it against Xbox Wire and news posts.

## Tier mapping (Game Pass)

Our service ids model today's tiers (`data/curated/services.yaml`); no service id was added. History maps like this:

| historical tier | dates | our service id | why |
|---|---|---|---|
| Xbox Game Pass (console; the only tier) | Jun 1, 2017 - Jun 8, 2019 | `gamepass-ultimate` (console releases) | It is the full console catalogue that every later full-catalogue tier (Game Pass for Console 2019-2024, Ultimate) kept. "With Game Pass in March 2018" means this catalogue. The node is named Ultimate, which did not exist yet: a naming compromise instead of a new id whose catalogue would be identical. |
| Xbox Game Pass for Console | Jun 2019 - Sep 2024 | `gamepass-ultimate` (console) | the same catalogue as Ultimate on console |
| Xbox Game Pass Ultimate | Jun 9, 2019 - | `gamepass-ultimate` (console and `@pc`) | same tier |
| (Xbox) PC Game Pass | Jun 9, 2019 - | `pc-gamepass`, and `gamepass-ultimate` on the `@pc` release | Ultimate includes the PC catalogue; the live feed writes both, so history does too |
| Game Pass Core | Sep 14, 2023 - Sep 30, 2025, console only | `gamepass-essential` (console) | renamed Essential on Oct 1, 2025 |
| Game Pass Standard | Sep 12, 2024 - Sep 30, 2025, console only | `gamepass-premium` (console) | renamed Premium on Oct 1, 2025 |
| Essential / Premium on PC | Oct 1, 2025 - | `gamepass-essential` / `gamepass-premium` on `@pc` | so a PC row of these tiers never starts before Oct 1, 2025 |

A PC row never starts before June 9, 2019: a game marked "Xbox / PC" whose only day is earlier (console first, PC day
unknown) gets no PC row rather than a made-up day. Retro Classics games (Atari 2600, DOS, Amiga, ... inside the
Retro Classics app) get one emulated release each, `emu:retro-classics:<work>`.

## How the rows meet the live feed (build.py, live.py)

`build.py` does not merge offers: every CSV row becomes its own `OFFERS` edge, and the route query takes any edge with
`from <= asof < until`. History and the live feed therefore sit side by side on the same `(service, release)`, and
**no builder change was needed**. One rule keeps the nightly job unchanged: every Game Pass history row is closed by
2026-12-07, the day the live feed's rows start. A stint still running then gets `until = 2026-12-07`, which
`build.harvest_day()` flags (`until_is_harvest_day`), so the "left a subscription" query never shows it as a departure.

- `live.py` diffs only *open* Game Pass edges against `data/sources/xbox/offers.csv`; history adds none. Checked:
  `python -I -m playable.live --dry-run` on a store built with this folder reports the same 2,762 open offers and
  0 joins / 0 leaves as a store without it.
- The nightly "live store answers like a rebuild" check is unaffected for the same reason.
- History lands on the release the live feed uses when the work is in the feed (the edge continues on the same node),
  else on an existing `<QID>@xboxone` / `@xboxseries` / `@xbox360` / `@pc` release, else on a release created here.

PlayStation has no live feed: its rows end where the lists end (no `until` = still listed on Dec 8, 2026).

## Dates: exact, and "seen by"

- Game Pass: every date is a sheet day value; a stint still running at our first harvest ends 2026-12-07 (flagged).
- PS Plus joins: June 13, 2022 (North American launch) for games in the launch-day capture; the PlayStation.Blog
  availability day when a post announcing the game falls between the captures; otherwise the first capture that
  lists it, with `from_is_harvest_day = true` (only when the archive saw it).
- PS Plus leaves: the first capture that no longer lists it, always `until_is_harvest_day = true` (Sony does not post
  removals; the real day lies between the two captures, usually the third Tuesday of that month). Saved "joined" /
  "left" queries leave flagged dates out; as-of routes use them (the Antstream convention). The two optional columns
  are read by `build.harvest_day()`.
- One missing capture between two that list a game is bridged (a re-spelt title or a page glitch, not a leave).
- PS3 games (cloud streaming only) are on the HTML lists but not in the JSON lists that replaced them: their history
  stops at the last HTML capture (Sept 1, 2024), and a game still listed there stays open.

## Matching titles to works

In order, each accepted only if unambiguous: (1) an existing work or release with the same folded title (and a year
within one of the game's release year when both are known), preferring Wikidata keys; (2) the enwiki article of the
title, "<title> (video game)" or "<title> (<year> video game)", accepted for a game item (P31) with an Xbox/PC (or
PlayStation) platform (P400) whose label or article title is the title and whose first release is not after the
game's; (3) an exact Wikidata English label or alias (SPARQL, 80 titles a query) with the same checks; (4) the same
with shouty capitals normalised and a trailing "...: <words> Edition / Cut" dropped. Anything else keeps a
`local:<slug>` key (the scheme the Xbox live feed uses, so the two meet on the same node).

# Subscription catalogue history (generated 2026-12-08)

## Xbox Game Pass

Source: the Complete Game Pass Master List (u/ABattleVet) https://docs.google.com/spreadsheets/d/1kspw-4paT-eE5-mrCrc4R9tg70lH2ZTFrJOUmOtOytg/edit, read 2026-12-08 through its public gviz JSON (exact cell dates). Rows: 1886 Game Pass rows (441 Games with Gold rows skipped).

Title matching: existing work, same title 1605, enwiki title + Wikidata checks 72, Wikidata label/alias + checks 54, no safe match 119, capitalisation / edition variant + checks 34.

| service | year joined | offers |
|---|---|---|
| gamepass-essential | 2023 | 39 |
| gamepass-essential | 2024 | 5 |
| gamepass-essential | 2025 | 56 |
| gamepass-essential | 2026 | 35 |
| gamepass-premium | 2024 | 464 |
| gamepass-premium | 2025 | 714 |
| gamepass-premium | 2026 | 286 |
| gamepass-ultimate | 2017 | 151 |
| gamepass-ultimate | 2018 | 112 |
| gamepass-ultimate | 2019 | 279 |
| gamepass-ultimate | 2020 | 440 |
| gamepass-ultimate | 2021 | 445 |
| gamepass-ultimate | 2022 | 348 |
| gamepass-ultimate | 2023 | 248 |
| gamepass-ultimate | 2024 | 267 |
| gamepass-ultimate | 2025 | 571 |
| gamepass-ultimate | 2026 | 348 |
| pc-gamepass | 2019 | 119 |
| pc-gamepass | 2020 | 204 |
| pc-gamepass | 2021 | 253 |
| pc-gamepass | 2022 | 188 |
| pc-gamepass | 2023 | 117 |
| pc-gamepass | 2024 | 135 |
| pc-gamepass | 2025 | 289 |
| pc-gamepass | 2026 | 175 |

Unmatched titles (kept under a `local:` key, 119): ACA NeoGeo Metal Slug X; ANVIL: Vault Breaker (Game Preview); Activision Prototype #1; Aerial_Knight's DropShot; All You Need Is Help; Amnesia: Collection; Assassin's Creed IV Black Flag: Freedom Cry; Assassin's Creed Liberation HD; Atlantis II; Barbie Horse Trails; Bard's Gold; Baseball; Battlefleet Gothic: Armada II; Bloody Human Freeway; Bratz: Rhythm & Style; Breathedge; Bridge; Broforce Forever; Climber 5; Clone Drone in the Danger Zone; Comic Jumper; Commando; Crysis Trilogy: Remastered; DJMax Respect V; DOOM; DOOM II: Hell on Earth; Decathlon; Depersonalization; Destiny 2: Forsaken, Shadowkeep, Beyond Light; Diluvion: Resubmerged; Disney Epic Mickey 2: The Power of Two; Dovetail Games: Euro Fishing; Dragon Quest XI S: Echoes of an Elusive Age - Definitive Edition; DreamWorks Gabby's Dollhouse: Ready to Party; Edge of Eternity; FreeStyle Football 2; Frog Detective: The Entire Mystery; Ghostlore; GoNNER2; Guacamelee! Super Turbo Championship Edition; Halo 2: Anniversary; Halo: Combat Evolved - Anniversary; Hard Head; He Is Coming (Game Preview); Hellblade II: Senua’s Saga; Just Cause 4: Reloaded; Kabobber; Kill It With Fire! 2; Killer Instinct (2013): Anniversary Edition; Kingdom Hearts HD I.5 + II.5 ReMix; Kyub; Let's Build A Zoo; Lonely Mountain: Snow Riders; Maldita Castilla EX: Cursed Castilla; Medal of Honor: Allied Assault - War Chest; Menace (2026) (Game Preview); Metal Gear Solid HD Edition: 2 & 3; Metal Slug XX; Monsters are Coming! Rock & Road; Moonsweeper; Mørkredd; NBA LIVE 18: The One Edition; NieR Automata: Become as Gods Edition; Ninja Gaiden II: Black; Nowhere Prophet; Okie Dokie; Overwatch 2; Overwhelm; PlayerUnknown's Battlegrounds; Police Quest; Race With Ryan; Remnant II; Renowned Explorers: International Society; Research and Destroy; River Raid II; Robin Hood: Sherwood Builders; Saints Row IV: Re-Elected; Secret Neighbor; Shadowrun Trilogy; Shootin' Gallery; Silence: The Whispered World 2; Skeleton+; Skiing; Sky Force: Anniversary; Sky Force: Reloaded; Solar Storm; Space Quest 2; Space Treat Deluxe; Star Wars Battlefront (Classic); Star Wars Battlefront II (Classic); Star Wars Galactic Battlegrounds: Saga; Star Wars Rogue Squadron 3D; Stealth Bastard Deluxe; Subterranea; Supraland: Six Inches Under; Surgeon Simulator 2: Access All Areas; Taiko no Tatsujin: The Drum Master; The Escapists: The Walking Dead; The Grinch 2: Saving Christmas; The King of Fighters '98 Ultimate Match (KOF98UM); The Last Door: Season 2 - Collector's Edition; The Lord of the Rings: Adventure Card Game; The Talos Principle 2: Road to Elysium; The Walking Dead: The Complete First Season; This War of Mine: The Little Ones; Thwocker; Title Match Pro Wrestling; Ultima Underworld 1; Ultima Underworld 2; Undungeon; Va-11 Hall-A: Cyberpunk Bartender Action; Vault Assault; Visage; WRC 5: FIA World Rally Championships; Wing War; World War Z: Aftermath; World of Van Helsing: Deathtrap; Zork I: The Great Underground; Zork Zero: The Revenge of Megaboz

## PlayStation Plus Extra (Game Catalog) and Premium (Classics)

Sources: 28 monthly Wayback captures of https://www.playstation.com/en-us/ps-plus/games/ (A-Z lists in the HTML, 2022-06-13 to 2024-09-01); then the JSON list that page loads (https://www.playstation.com/bin/imagic/gameslist?locale=en-us&categoryList=plus-games-list / plus-classics-list), one Wayback capture a month, and the live list on 2026-12-08; PlayStation.Blog posts (https://blog.playstation.com/tag/playstation-plus/feed/, pages 1-15) for exact join days.

Title matching: existing work, same title 772, enwiki title + Wikidata checks 476, Wikidata label/alias + checks 149, capitalisation / edition variant + checks 95, no safe match 310, same folded title as a matched spelling 30.

| service | year joined | offers |
|---|---|---|
| psplus-extra | 2022 | 529 |
| psplus-extra | 2023 | 349 |
| psplus-extra | 2024 | 185 |
| psplus-extra | 2025 | 167 |
| psplus-extra | 2026 | 205 |
| psplus-premium | 2022 | 409 |
| psplus-premium | 2023 | 42 |
| psplus-premium | 2024 | 78 |
| psplus-premium | 2025 | 20 |
| psplus-premium | 2026 | 29 |

Unmatched titles (kept under a `local:` key, 280): ADR1FT (catalog); ANNO: Mutationem Collector's Edition (catalog); Adr1ft (catalog); Anno 1800 Console Edition - Standard (catalog); Arcana Heart 3 LOVE MAX!!!!! (classics); Asdivine Hearts (classics); Assassin's Creed Rogue Remastered (catalog); Assassin’s Creed Rogue Remastered (catalog); Atari Flashback Classics Vol. 1 (classics); Atari Flashback Classics Vol. 2 (classics); Atelier Meruru - The Alchemist of Arland 3 - (classics); Atelier Rorona Plus: The Alchemist of Arland (classics); Attouteki yuugi MUGEN SOULS (classics); BATTLE OF TILES EX (classics); BIOHAZARD: The Darkside Chronicles (classics); BIT.TRIP Presents... Runner2: Future Legend of Rhythm Alien (classics); BLADESTORM: Nightmare (classics); Baja: Edge of Control HD (classics); Bassmaster Fishing (catalog); Batman: Return to Arkham - Arkham Asylum (classics); Batman: Return to Arkham - Arkham City (classics); Battlefield of Maidens 2 (classics); Bellator MMA Onslaught (classics); Bloodrayne Crimson Slayer (SIEA:  BloodRayne: Betrayal) (classics); CAPCOM ARCADE CABINET : ALL-IN-ONE PACK (classics); CHAOS;HEAD NOAH (classics); CRISIS CORE –FINAL FANTASY VII– REUNION (catalog); CROSSING THESIS OF GODS AND DESTINY AWAKENING (classics); Chicken Police (catalog); Chime Super Deluxe (classics); Chocobo's Mystery Dungeon EVERY BUDDY! (catalog); Chronos: Before the Ashes (catalog); Class of Heroes 2G (classics); Class of Heroes 3 (classics); Clouds & Sheep 2 (catalog); Comet Crash: Bionic Bundle (classics); ConnecTank (catalog); Cricket 26 - The Official Game of the Ashes (catalog); Cuboid Ultimate Bundle (classics); DEADCRAFT (catalog); DISGAEA 5: ALLIANCE OF VENGEANCE (catalog); DOOM (catalog); DRAGON QUEST HEROES II Explorer's Edition (catalog); DRAGON QUEST III HD-2D Remake (catalog); DYNASTY WARRIORS 7 Empires (classics); DYNASTY WARRIORS 7: Xtreme Legends (classics); Daisenryaku DaitouaKouboushi (classics); Daisenryaku Daitouakouboushi 3 (classics); Daisenryaku Exceed 2 (classics); Daisenryaku Perfect (classics); Damascus Gear: Operation Tokyo HD Edition (catalog); Damascus Gear: Operation Tokyo HD Edtion (catalog); Dark Cloud 2 (SIEE: Dark Chronicle) (classics); De-Exit (catalog); Deception IV: The Nightmare Princess (classics); Derrick the Deathfin (classics); Destiny 2: Legacy Collection (2024) (catalog); Destiny 2: Legacy Collection (2025) (catalog); Destroy all Humans! (classics); Disney Epic Mickey 2: The Power of Two (classics); Doc Clock: The Toasted Sandwich of Time (classics); Dragon's Crown Pro (classics); Dragon's Lair (classics); Dynasty Warriors 6 Empires (classics); Dynasty Warriors 8: Xtreme Legends (classics); EA SPORTS Madden NFL 26 (catalog); EA SPORTS PGA TOUR (catalog); EARTH DEFENSE FORCE:WORLD BROTHERS (catalog); Earth Defense Force 2025 (SIEJ:  Earth Defense Forces 4) (classics); Echochrome: Prelude (classics); F.E.A.R. FIRST ENCOUNTER ASSAULT RECON (classics); FIGHTING EX LAYER (Standard Version) (catalog); FIGHTING EX LAYER - Standard Version (catalog); FLUSTER CLUCK (catalog); Final Fantasy XII The Zodiac Age (catalog); Firefighting Simulator: Ignite (catalog); Football Manager 2024 Console (catalog); Football Manager 26 Console (catalog); Fuel Overdose (classics); GAL GUNVOLT BURST (catalog); GAL*GUNVOLT BURST (catalog); GRADIATOR VS (classics); Gabbuchi (catalog); Ghostbusters: Spirits Unleashed Ecto Edition (catalog); Gigantosaurus The Game (catalog); GinseiIgo2 NEXT GENERATION (classics); Gloomhaven Mercenaries Edition (catalog); God of War HD (classics); God of War II HD (classics); Gravity Crash Portable (classics); Green Hell PS4 + PS5 Free Upgrade (catalog); Hakuoki: Stories of the Shinsengumi (classics); Hogwarts Legacy PS4 Version (catalog); Hogwarts Legacy PS5 Version (catalog); How to Survive 2 (catalog); ICO Classics HD (classics); Insurgency: Sandstorm [PS4 & PS5] (catalog); JETT: The Far Shore + Given Time (catalog); Jetpack Joyride Deluxe (classics); Journey To The Savage Planet: Employee Of The Month (catalog); Judge Dee - The City God Case (classics); Just Cause 4: Reloaded (catalog); KINGDOM HEARTS HD 1.5 +2.5 ReMIX (catalog); KINGDOM HEARTS HD 2.8 FINAL CHAPTER PROLOGUE (catalog); KOEITECMO the Best Majantaikai Ⅳ (classics); KentoMahoutoGakuenmono. 2G (classics); Key of Heaven (classics); LEGO NINJAGO Movie Video Game (catalog); Learning with the PooYoos - Episode 1 (classics); Legendary Fishing (catalog); Leo's Fortune - HD Edition (catalog); Life is Strange 2 Complete Season (catalog); Life is Strange Complete Season (catalog); Life is Strange: Before the Storm Complete Season (catalog); Lost Planet (classics); METROPOLIS DEFENDERS (classics); MOBILE SUIT GUNDAM EXTREME VS. MAXIBOOST ON (catalog); Mahjong (catalog); Mahjong Haoh Dankyu Battle 3 (classics); Marvel Puzzle Quest: Dark Reign (catalog); Meikyu touro Legasista (classics); MemoriesOff6 Complete (classics); Moemoe daisensou gendaiba-n ++ (plus plus) (classics); Monster Energy Supercross 25 - The Official Video Game (catalog); Monster Jam Steel Titans (catalog); MotoGP™23 (catalog); MotoGP™24 (catalog); MotoGP™25 (catalog); Mr Moskeeto (classics); MudRunner [PS4 & PS5] (catalog); Mystic Pillars - Remastered (catalog); Mystic Pillars X Kantara (catalog); NBA 2K24 Kobe Bryant Edition (catalog); NEW MONOPOLY (catalog); NEW WORLD: AETERNUM (catalog); NOT HAREM HEAVEN, IT IS YANNDERE HELL. (classics); New Todaishogi (classics); OKABU (classics); Onee Chanbara Origin (catalog); Outcast - Second Contact (classics); Overpass 2 (catalog); PHANTOMBREAKER EXTRA (classics); Paradox of Gods and Destiny Revolution (classics); Penny Arcade Adventures: On the Rain-Slick Precipice of Darkness, Episode One (classics); Penny Arcade Adventures: On the Rain-Slick Precipice of Darkness, Episode Two (classics); Pile Up! Box by Box (catalog); PixelJunk Eden Encore (classics); PixelJunk Monsters Encore (classics); PixelJunk Racers 2nd Lap (classics); Poppy Playtime: Chapter 1 (catalog); Poppy Playtime: Chapter 2 (catalog); Port Royale 3 (classics); Prismatic Solid (classics); RESIDENT EVIL 2 (catalog); RIDGE RACER (classics); RUNE FACTORY OCEANS (SIEA: Rune Factory: Tides of Destiny) (classics); Rabbids Invasion (catalog); Rad Rodgers (catalog); Rag Doll Kung Fu: Fists of Plastic (classics); Raiden IV: OverKill (classics); Ratchet & Clank 2: Going Commando (classics); Ratchet & Clank: Deadlocked (classics); Realms Of Ancient War (classics); Red Faction: Guerilla Re-MARS-tered (classics); Red Johnson's Chronicles - One Against All (classics); Reel Fishing: Road Trip Adventure (catalog); Remnant II - Standard Edition (catalog); Resident Evil (classics); Resident Evil 5 Gold Edition (Alternative Edition) (classics); Resident Evil Code: Veronica X (classics); Resident Evil Director's Cut (classics); Resident Evil Director’s Cut (classics); Romance of The Three Kingdoms 13 (catalog); SAIKYOSHOGI GEKISASHI13 (classics); SAMURAI WARRIORS 2 Empires HD Version (classics); SAMURAI WARRIORS 3 Empires (classics); SILENT HILL 2 (catalog); STAR OCEAN First Departure R (catalog); STEINS;GATE Senkeikousoku no Phenogram (classics); STORY OF SEASONS: A Wonderful life (catalog); STORY OF SEASONS: Pioneers of Olive Town (catalog); STORY OF SEASONS: Pioneers of Olive Town + Expansion Pass Set (catalog); STRIDER (classics); STRONG BAD'S COOL GAME FOR ATTRACTIVE PEOPLE - EPISODE 1: HOMESTAR RUINER (classics); STRONG BAD'S COOL GAME FOR ATTRACTIVE PEOPLE - EPISODE 2: STRONG BADIA THE FREE (classics); STRONG BAD'S COOL GAME FOR ATTRACTIVE PEOPLE - EPISODE 3: BADDEST OF THE BANDS (classics); STRONG BAD'S COOL GAME FOR ATTRACTIVE PEOPLE - EPISODE 4: DANGERESQUE 3: THE CRIMINAL PROJECTIVE (classics); STRONG BAD'S COOL GAME FOR ATTRACTIVE PEOPLE - EPISODE 5: 8-BIT IS ENOUGH (classics); SWORD ART ONLINE Last Recollection (catalog); Sacred 3 Gold (classics); Sam & Max BTS: Episode 1 - Ice Station Santa (classics); Sam & Max BTS: Episode 2 - Moai Better Blues (classics); Sam & Max BTS: Episode 3 - Night of the Raving Dead (classics); Sam & Max BTS: Episode 4 - Chariots of the Dogs (classics); Sam & Max BTS: Episode 5 - What's New Beelzebub? (classics); Sam & Max The Devil's Playhouse Episode 1: The Penal Zone (classics); Sam & Max The Devil's Playhouse Episode 2 The Tomb of Sammun-Mak (classics); Sam & Max The Devil's Playhouse Episode 3 They Stole Max's Brain (classics); Sam & Max The Devil's Playhouse Episode 4: Beyond Alley of Dolls (classics); Sam & Max The Devil's Playhouse Episode 5: The City That Dares Not Sleep (classics); Sangokuhime - Senkou no Taika Akatsukino Haryuu - (classics); Sangokuhime 2nd (classics); Secret Neighbor (catalog); Sekai Saikyo Ginsei Igo Hybrid Monte Carlo (classics); Sekai Saikyo Ginsei Shougi Fuun Ryuuko Raiden (classics); Sengokuhime 5th (classics); Sengokuhime3 Tenkawokirisaku Hikaritokage (classics); Sengokuhime4th (classics); Shadow Warrior 3: Definitive Edition | (catalog); Sine Mora X (catalog); Sky Fighter (classics); SkyDrift Infinity (catalog); Spelunker Collection (classics); Star Ocean First Departure R (catalog); Star Wars: The Force Unleashed Ultimate Sith Edition (classics); StarDrone (classics); Street Fighter III: Third Strike Online Edition (classics); Super Puzzle Fighter II Turbo HD Remix (classics); TEKKEN DARK RESURRECTION (classics); TENCHO no IGO (classics); THE LEGEND OF HEROES SORA NO KISEKI FC: KAI HD EDITION (classics); THE LEGEND OF HEROES SORA NO KISEKI SC: KAI HD EDITION (classics); THE LEGEND OF HEROES SORA NO KISEKI THE 3RD: KAI HD EDITION (classics); Taiheiyouno arashi - Senkanyamato, akatsukini shuugekisu! - (classics); Tears to Tiara II haou no matsuei AQUAPRICE2800 (classics); The Council - The Complete Season (catalog); The Crew Motorfest Cross-Gen Bundle (catalog); The Elder Scrolls Online: Tamriel Unlimited (catalog); The Guided Fate Paradox Full Game (classics); The Last of Us: Left Behind Stand Alone (classics); The Sims 4 City Living (catalog); The Sims 4 Island Living (catalog); The Wonderful 101: Remastered (catalog); Tiny Tina's Wonderlands: Next-Level Edition (catalog); ToHeart2 DX PLUS AQUAPRICE2800 (classics); Tom Clancy's Rainbow Six Siege PS5 Upgrade Edition (catalog); TopSpin 2K25 Cross-Gen Digital Edition (catalog); Toro to MorMori (classics); TorqueL (catalog); Touchshot! -Love Application- (classics); Touhou Genso Rondo: Bullet Ballet (catalog); Toukiden: Kiwami (classics); Tour De France 2023 (catalog); Truck Racer (classics); Twisted Metal (classics); Twisted Metal World Tour (classics); UNO (catalog); Ultra Dimension NeptuneV (classics); Ultra Street Fighter IV (classics); Uno (catalog); Until Dawn 2015 (catalog); Velocibox (catalog); Velocibox (classics); VelocityUltra (classics); Victor Vran Overkill Edition (catalog); Voodoo Chronicles: The First Sign (classics); WAY OF THE SAMURAI 4 PlUS (classics); WHITE ALBUM-TUZURARERUFUYU NO OMOIDE-AQUAPRICE2800 (classics); WHITE ALBUM2 shiawase no mukougawa aquaprice2800 (classics); WRC 10 FIA World Rally Championship (catalog); WRC Generations – The FIA WRC Official Game (catalog); Warlords (classics); Warriors Orochi Z (classics); Way of the Samurai 3 Plus (classics); Wheel of Fortune (catalog); Whispering Willows (Game and Theme) (catalog); Wild Guns Reloaded (catalog); WipEout: Omega Collection (classics); Wizardry The Prisoners of the Lost City (classics); World War Z: Aftermath (catalog); Worms Pinball (classics); Wreckfest PlayStation5 Version (catalog); Y School Heroes: Bustlin’ School life (catalog); Yet Another Zombie Defense (catalog); Yet Another Zombie Defense HD (catalog); Z/X (classics); gendaidaisenryaku2016 (classics); motto!sonicomi (classics); theHunter: Call of the Wild (catalog); 【For PS Plus】RESIDENT EVIL 3 (catalog)


## Rows written

- works.csv: 1733
- releases.csv: 2810
- release_of.csv: 2810
- runs_on.csv: 3456
- offers.csv: 8202

## Counts

- Game Pass sheet rows (Game Pass only): 1886
- Game Pass: Retro Classics titles (one emulated release per game): 88
- Game Pass: earlier stints read from the owner's notes: 64
- PS Plus catalog: captures used (page to 2024-09-01, then JSON list, then live 2026-12-08): 56
- PS Plus classics: captures used (page to 2024-09-01, then JSON list, then live 2026-12-08): 55
- PS Plus: blog Game Catalog / Classics lines read: 546
- PS Plus: distinct Classics games: 653
- PS Plus: distinct Game Catalog games: 991
- PS Plus: join = first capture listing it (no blog post found; flagged): 504
- PS Plus: join day from a PlayStation.Blog post: 375
- PS Plus: one-capture gaps bridged: 56
- PS Plus: stints from launch day (in the 2022-06-13 capture): 763
- PS Plus: stints that ended (until = first capture without it; flagged): 726

## Skipped

- 227 x Game Pass sheet: status 'GwG Permanent' (Games with Gold, not Game Pass)
- 214 x Game Pass sheet: status 'GwG Temporary' (Games with Gold, not Game Pass)
- 1 x Game Pass: Xbox 360 / original Xbox game with no backward-compatibility release on file
- 3 x Game Pass: earlier stint in the notes with its end before its start
- 82 x Game Pass: gamepass-ultimate on PC, joined before PC Game Pass existed (PC date unknown)
- 2 x Game Pass: join date before Game Pass launched (June 1, 2017): not a Game Pass date
- 26 x Game Pass: joined on or after our first harvest (the live feed has it)
- 82 x Game Pass: pc-gamepass on PC, joined before PC Game Pass existed (PC date unknown)
- 117 x PS Plus: Classics title whose original platform is unknown (no row)

## Offers per service and year joined

| service | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gamepass-essential |  |  |  |  |  |  | 39 | 5 | 56 | 35 | 135 |
| gamepass-premium |  |  |  |  |  |  |  | 464 | 714 | 286 | 1464 |
| gamepass-ultimate | 151 | 112 | 279 | 440 | 445 | 348 | 248 | 267 | 571 | 348 | 3209 |
| pc-gamepass |  |  | 119 | 204 | 253 | 188 | 117 | 135 | 289 | 175 | 1480 |
| psplus-extra |  |  |  |  |  | 529 | 349 | 185 | 167 | 205 | 1435 |
| psplus-premium |  |  |  |  |  | 409 | 42 | 78 | 20 | 29 | 578 |

## Games in each catalogue on January 1 (these rows only; from 2026-12-07 the live feed's rows)

| service | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| gamepass-essential | 0 | 0 | 0 | 0 | 0 | 0 | 39 | 43 | 52 |
| gamepass-premium | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 417 | 542 |
| gamepass-ultimate | 157 | 189 | 272 | 410 | 499 | 517 | 502 | 527 | 698 |
| pc-gamepass | 0 | 0 | 116 | 262 | 382 | 415 | 405 | 429 | 598 |
| psplus-extra | 0 | 0 | 0 | 0 | 0 | 429 | 498 | 388 | 393 |
| psplus-premium | 0 | 0 | 0 | 0 | 0 | 402 | 415 | 436 | 443 |

## Spot checks (by hand, Dec 8, 2026)

Each row below was compared with a source outside the one it came from (Xbox Wire, PlayStation.Blog, or a news post
quoting Microsoft's or Sony's "leaving soon" lists). "Bracket" means our flagged `until` is the first capture without
the game and the real day falls between that capture and the one before it, as designed.

| # | row (service, release, from -> until) | checked against | result |
|---|---|---|---|
| 1 | gamepass-ultimate, Red Dead Redemption 2 @xboxone, 2020-05-07 -> 2020-09-07 (console only) | GameSpot "Red Dead Redemption 2 Out Now On Xbox Game Pass" (May 7, 2020, console only); Pure Xbox "Reminder: Red Dead Redemption 2 leaves Xbox Game Pass today" (Sept 7, 2020) | match |
| 2 | gamepass-ultimate, Final Fantasy XV, until 2021-01-29 | Pure Xbox "These 8 games are leaving Xbox Game Pass today (Jan 29)" (2021) | match (some outlets first said Jan 31) |
| 3 | gamepass-ultimate, Life is Strange: True Colors, from 2022-04-12, until 2023-04-15 | Twinfinite "Xbox Game Pass adds MLB The Show 22, Life is Strange: True Colors ... in April" (2022); Pure Xbox "Seven Games Are Leaving Xbox Game Pass Today (April 15)" (2023) | match |
| 4 | gamepass-ultimate / pc-gamepass, Stellaris, until 2026-07-15 | Xbox Wire, July 7, 2026 wave 1 post, "Leaving July 15" (https://news.xbox.com/en-us/2026/07/07/xbox-game-pass-july-2026-wave-1/) | match |
| 5 | gamepass-essential, Stellaris, from 2025-12-03 | Pure Xbox "Three Games Are Available Today With Xbox Game Pass Essential (December 3)" (2025) | match |
| 6 | pc-gamepass, Galactic Civilizations III @pc, until 2024-02-15 (PC only) | Pure Xbox "Reminder: Xbox Game Pass is losing two games this week (February 15)" (2024): PC | match |
| 7 | gamepass-ultimate, Elite Dangerous, earlier stint 2021-02-25 -> 2022-08-31 (from the owner's note), console only | Pure Xbox "10 major games are leaving Xbox Game Pass today (August 31)" (2022): console + cloud, no PC | leave day and console-only match; join day not found in the results |
| 8 | pc-gamepass, RoadCraft @pc, from 2026-01-21 (owner's note "Joined PC 1/21/26") | Xbox Wire Jan 20, 2026 wave 2 post; XboxEra Jan 21, 2026 "RoadCraft ... joins PC Game Pass" | match |
| 9 | gamepass-ultimate, LEGO City Undercover, 2019-07-11 -> 2020-01-01 | Windows Central "Just Cause 3 and Lego City Undercover leave Xbox Game Pass soon" | not confirmed: leaving at the turn of 2019/2020, no day found |
| 10 | gamepass-ultimate, DOOM (2016 sheet row), until 2024-08-20 | Microsoft Store: DOOM + DOOM II replaced the separate releases on Aug 8, 2024 | not confirmed (sheet day unverified) |
| 11 | gamepass-ultimate, Farming Simulator 19, 2021-07-15 -> 2022-05-31 | Pure Xbox (June 2021) "heading to Xbox Game Pass" in July 2021; reports of an end-of-May 2022 exit | months match, days not confirmed |
| 12 | psplus-extra / psplus-premium, launch-day rows from 2022-06-13 | PlayStation.Blog May 16, 2022 (https://blog.playstation.com/2022/05/16/20220516-psplus/): North and South America on June 13 | match |
| 13 | psplus-extra, Red Dead Redemption 2 @ps4, 2022-06-13 -> 2022-10-02 (flagged) | Push Square "Reminder: Red Dead Redemption 2 is removed from PS Plus Extra tomorrow" (Sept 2022), GameRant: Sept 20, 2022 | bracket (Sept 12 capture lists it, Oct 2 does not) |
| 14 | psplus-extra, Grand Theft Auto V, 2023-12-19 -> 2024-07-01 (flagged) | PlayStation.Blog Dec 13, 2023 post (available Dec 19); Push Square / GTA BOOM: left June 18, 2024 | join match; leave bracket |
| 15 | psplus-extra, Red Dead Redemption 2, 2024-05-21 -> 2024-11-26 (flagged) | PlayStation.Blog May 15, 2024 post; Digital Trends: removal Nov 19, 2024 | join match; leave bracket |
| 16 | psplus-extra, Grand Theft Auto V and Red Dead Redemption 2, until 2026-11-22 (flagged) | Push Square "11 PS Plus Extra game removals for November 2026 confirmed": Nov 17, 2026 | bracket |
| 17 | psplus-extra, Horizon Forbidden West, from 2023-02-21 | PlayStation.Blog Feb 15, 2023 post: "All games will be available on Tuesday February 21" | match |
| 18 | psplus-premium, Jak and Daxter: The Precursor Legacy and Ape Escape 2 (emu:ps-store), from 2022-06-13 | the 2022-06-13 capture of the official page lists both in the Classics Catalog (they replace undated rows, see below) | match |
| 19 | psplus-extra, Back 4 Blood, from 2023-01-17 | PlayStation.Blog Jan 11, 2023 Game Catalog post (available Jan 17) | match |
| 20 | psplus-extra, Horizon Forbidden West, second stint from 2026-10-27 | PlayStation.Blog Oct 14, 2026 post | posts with staggered days get the latest day named in the intro (the PlayStation harvester's rule): may be up to a week late for the post's other games |

Result: of 11 Game Pass rows, 8 match an outside source, 3 could not be confirmed to the day, none is contradicted.
All 9 PS Plus rows match (joins) or bracket the reported day (leaves). One PS Plus row is doubtful: the PS3 streaming
Demon's Souls leaves the HTML Classics list in June 2023, but no report of a removal was found (see below).

## Known errors and gaps

- **EA Play** (inside Ultimate since Nov 10, 2020 on console, Dec 15, 2020 on PC) is not covered: the sheet keeps it on
  a separate tab with no leave dates. Two master-list rows with EA Access dates from before Game Pass existed (NHL 17,
  NBA Live 16) are skipped.
- **Re-runs on Game Pass** are only known where the sheet's owner noted the earlier stint (64 stints); a game that
  left and came back without a note has only its latest stint.
- **PC before June 9, 2019**: 82 "Xbox / PC" games joined on console before PC Game Pass existed; their PC day is
  unknown, so they have no PC history row (the live feed has them from 2026-12-07 if still offered).
- **Game Pass on Xbox 360 / original Xbox**: 10 backward-compatible games have no BC release in the graph to hang the
  offer on; they are skipped.
- **PS Plus leave days** are "gone by" the first capture without the game (flagged); with roughly monthly captures the
  real day is up to a month earlier. Join days without a blog post are "listed by" the first capture (flagged).
- **PS Plus blog days**: a post naming several days ("one game today, the rest on the 21st") gives every game the latest
  day in its intro (the PlayStation harvester's rule), so a few joins are up to a week late.
- **PS3 streaming games** are not in the JSON lists the page has used since Sept 2024: their history stops at the
  last HTML capture (Sept 1, 2024) and a game still listed then stays open.
- **117 Classics entries** whose original platform could not be told (no Wikidata platform, no "(PS1/PS4)" hint, no
  streaming star) have no row.
- **US lists only**: the Game Pass sheet and the PlayStation page are the US catalogues; other regions differ.
- The Game Pass sheet is a community list; Xbox Wire was used only to check it (spot checks above).
- **The HTML Classics list went stale**: from Aug 2023 to Sept 2024 every capture shows the same 464 Classics entries,
  while the Game Catalog list kept changing. A classic added in that window is first seen in the Sept 25, 2024 JSON
  list (its join day then comes from a PlayStation.Blog post since Aug 2023 when there is one, else it is flagged);
  a classic removed in that window keeps a flagged `until` of 2024-09-25, so it may be overstated by up to a year.

- **PS3 leaves are weak evidence**: a PS3 title missing from one HTML list may be a page edit, not a removal (Demon's
  Souls, gone from the list in June 2023, has no removal report). Rows from other sources that keep such a game open
  are left alone.
- **Remakes**: a Game Catalog title is matched only to a work with a PS4/PS5 release or platform, so the PS5 Demon's
  Souls is not filed under the 2009 PS3 game; a remake whose Wikidata item lacks PS4/PS5 stays `local:`.

## Rows removed from another source: data/sources/playstation/offers.csv (38 of 147)

Allowed by the coverage brief (rule 4: remove rows that are wrong). The PlayStation harvester is not changed, so a
re-run of it would bring these rows back; drop them again or have it read this folder.

- 33 `psplus-premium` rows with **no start date** (PS2 classics from the undated enwiki list): an empty `from` means
  "always", but Premium opened on June 13, 2022. Each now has dated rows here from the official lists: Q1166163,
  Q1166169, Q1265969, Q1584849, Q1605942, Q1619582, Q1784103, Q1909600, Q2058722, Q2059122, Q2109752, Q2135987,
  Q2336501, Q2441816, Q2471974, Q2500418, Q2711226, Q3542870, Q3735513, Q3888350, Q40627, Q4117112, Q526700, Q55219,
  Q55229, Q55232, Q618121, Q644793, Q665785, Q7335957, Q7601148, Q7750358, Q960458 (all `emu:ps-store:<QID>`).
- 5 rows **still open although the official lists dropped the game**, where our dated rows cover the same start:
  Toy Story 3 (Q195280, gone by 2026-09-29), Soulcalibur: Broken Destiny (Q2635263, by 2025-03-24), Toy Story 2: Buzz
  Lightyear to the Rescue (Q2709135, by 2026-09-29), Buzz Lightyear of Star Command (Q5003536, by 2026-10-19), Kingdom
  of Paradise (Q6412638, by 2024-09-25).
- Kept: `stream:psplus-premium:Q1153708` (Demon's Souls, PS3 streaming, open from 2022-06-13), see above.

# Coverage source report (2026-12-08)

Harvester: `src/playable/harvest/coverage.py`. Sources: Wikidata (CC0) through the query service; English Wikipedia (CC BY-SA 4.0) leads, infoboxes and compilation articles, each row citing the revision read (`oldid`); the Microsoft Store, PlayStation Store and Nintendo eShop for listings.

## 1. Why games were missing

`wikidata.py` never asks Wikidata for "all games". Its works are a seed set: every QID another source already names
(store, catalogue and subscription sources), a 46-game test set, and 300 pre-2010 games from the enwiki "List of
best-selling ... video games" pages; from those seeds it follows only remaster/remake/port links (P144, P4969,
P5059). There was no platform, sitelink or VGHF filter beyond that: the seed set was the filter. A game no store or
catalogue source named and no best-seller list showed (Chibi-Robo!, Scott Pilgrim vs. the World: The Game, Panzer
Dragoon Saga) could not enter the graph. A second gap: sources added after the Wikidata harvest ran (subscription
history, closed Nintendo stores, Arcade Archives) name QIDs whose other Wikidata platforms were never written.

## 2. Selection rule (the notability threshold)

A Wikidata item becomes a work when it

1. is a video game: P31 video game / video game remaster / remake / edition, or a class whose English label says
   "video game" and is not a series, franchise, mechanic, term, genre, developer, hardware, unfinished project, mod
   ... (`NOT_GAME` in the harvester: "parallax scrolling" is a *video game term*, not a game);
2. has an **English Wikipedia article** (the notability threshold: someone wrote it up, with sources); and
3. lists in P400 at least one platform we model (`data/curated/platforms.yaml`).

Each such work gets one `<QID>@<platform>` release per modelled P400 platform (`original`/`port`, the
platform-qualified P577 date), exactly as `wikidata.py` writes them (its helpers are reused). Works already in another
source keep that source's rows; works a later source added get the `<QID>@<platform>` releases they lack.

## 3. Compilations

Candidates on current platforms (Switch, Switch 2, PS4, PS5, Xbox One, Xbox Series, PC): Wikidata P31 compilation or
bundle; a game item whose P527 lists two or more full games (episodes and series excluded); an item whose enwiki lead
opens "is a ... compilation/collection" (Atari 50); the compilations the compilations source already has; and items
with no enwiki article whose label looks like a collection, read through the redirect their label makes (Disney
Classic Games: Aladdin and The Lion King is a section of *Disney's Aladdin (Genesis video game)*).

Contents: Wikidata P527 / inverse P361; the enwiki lead ("It is a high-definition remaster of *Final Fantasy X* and
*Final Fantasy X-2*"); for compilations new to the graph, the compilations source's own table/list parser; for a
compilation described in a section of another article, that section's sentences (in a broader section such as
"Later releases" only the sentences that name the compilation; the article's own game counts as inside it). A part
released after the compilation is dropped.

**Contents added later.** Sentences saying an update, DLC or later edition added games are read with their date (the
release date in the sentence; else, when the sentence says games were added or the one before it speaks of the later
edition, the latest release date in the two sentences before it). Those games go into a dated release
`<QID>+<YYYY-MM-DD>` of the compilation that runs on its current platforms from that date (`later_additions.csv`), and
are kept out of the launch contents even when the article's game list shows them. A section headed by a sibling's
title (*Capcom Arcade 2nd Stadium* inside the *Capcom Arcade Stadium* article) is not read as this compilation's.

A collection whose lead says it holds remakes (Another Code: Recollection) gets no contents: its originals are linked
as `remake`, which routes do not follow.

## 4. Remasters, ports, editions

For a derived work with a current-platform release: Wikidata P144 based on, P4969 derivative work (stated on the
original), P8646 expansion of, P5059 modified version of, P629 edition of; then the enwiki lead of every game in the
graph ("is a remake of", "is an enhanced version of", "is a port of", "It includes remakes of"). The relation must be
about the article's subject ("..., which was an updated version of *Fatal Fury 2*" is skipped) and only the object of
"of" counts ("a remake of *The Journeyman Project*, using some of the actors from *Buried in Time*" links only the
first). Kinds: remaster, port, edition, remake, compilation, expansion (P8646, not followed as the same game) and
derivative (Wikidata says only "based on"; build.py's title rule decides). A lead's specific kind replaces a bare
Wikidata `derivative`. Pairs another source already states are left to it.

**Missing platforms from the infobox.** Wikidata P400 often lacks a later port. For every game and compilation article
read, current platforms in the infobox `platforms` field that the graph lacks are added with the earliest date the
`released` field gives for that platform ('''Switch''', '''Xbox One''' {{Vgrelease|JP|April 11, 2019|...}}). Not added:
Switch 2 / PS5 / Xbox Series with no date (often only backward compatibility) and "PC" before 1995 (DOS, not Windows).

**Store listings** for the new console releases (released no earlier than the console, not already listed or
checked by another source): the store harvesters' own search and decision code, as `editions.py` uses it. Listed ->
`sells.csv` (the listing's own release date); not listed -> `not_listed.csv` (check date); unsure -> neither, so the
release shows as "listing not checked".

## 5. How rows match our ids

- Works and releases use Wikidata QIDs; a release is `<QID>@<platform>` (as `wikidata.py`), a compilation's release
  is its QID (as `compilations.py`), a later-contents release `<QID>+<YYYY-MM-DD>`.
- An enwiki title becomes a QID through the page's `wikibase_item` (redirects followed); a linked title counts only if
  its item passes the video-game test (a console, a company or a character link is dropped there).
- Every row's `source` is the Wikidata item (`https://www.wikidata.org/wiki/Q...`), the enwiki revision it was read
  from (`...&oldid=...`) or the store page/search.

## 6. Counts

- items with an enwiki article and a modelled P400 platform: 27504; already in the graph: 6851; not a video game class: 2089
- new works: 19034 (18475 by the selection rule, the rest reached through links: originals of remasters, games inside compilations)
- releases: 43377 (97 compilation releases, 4 of them dated later-contents releases); 4446 are releases added to works another source added after the Wikidata harvest
- platforms from infoboxes: pc 361, ps4 638, ps5 330, switch 778, switch2 119, xboxone 731, xboxseries 220 (works); pc 5, ps4 6, ps5 7, switch 11, switch2 6, xboxone 8, xboxseries 4 (compilations)
- compilation contents: 438 rows in 99 compilations (246 from Wikidata, 192 from enwiki); later additions: 44 games (`later_additions.csv`)
- derived links: 909 (derivative 294, edition 234, remake 173, remaster 137, expansion 59, port 12); 105 from enwiki leads; pairs already stated by another source left to it: 557
- store checks: eshop-switch2: listed 266, eshop-switch2: not 71, eshop-switch2: unsure 78, eshop-switch: listed 2453, eshop-switch: not 366, eshop-switch: unsure 480, ms-store: listed 2783, ms-store: not 483, ms-store: unsure 590, not checked: dated later-contents release 18, not checked: release older than the console 111, not_listed rows 1545, ps-store: listed 2630, ps-store: not 625, ps-store: unsure 815, sells rows 8132, to check 11640

Skips and other counts from the last run:

- already in the graph: 6851
- article skipped: redirect to a broader page without a section: 57
- compilation (contents below): 89
- compilation articles read whole: 140
- compilation parts added (Wikidata): 246
- compilation parts added (enwiki): 148
- compilation platform from infobox: pc: 5
- compilation platform from infobox: ps4: 6
- compilation platform from infobox: ps5: 7
- compilation platform from infobox: switch: 11
- compilation platform from infobox: switch2: 6
- compilation platform from infobox: xboxone: 8
- compilation platform from infobox: xboxseries: 4
- compilation skipped: another source has it as a single game: 17
- compilation skipped: no game found inside it (kept as a game): 28
- compilations found from the lead's first sentence: 34
- compilations on current platforms (Wikidata class or 2+ has-part games): 528
- compilations read from a section of another article: 30
- current-platform items without an enwiki sitelink whose label looks like a compilation: 805
- derived derivative via P144: 267
- derived derivative via P4969: 50
- derived derivative via P5059: 4
- derived edition via P144: 2
- derived edition via P629: 217
- derived edition via enwiki lead: 15
- derived expansion via P8646: 56
- derived port via P144: 3
- derived port via P4969: 2
- derived port via enwiki lead: 5
- derived remake via P144: 77
- derived remake via P4969: 15
- derived remake via enwiki lead: 53
- derived remake via enwiki lead (collection of remakes): 7
- derived remaster via P144: 128
- derived remaster via P4969: 7
- derived remaster via enwiki lead: 1
- derived: already stated by another source (P144): 338
- derived: already stated by another source (P4969): 130
- derived: already stated by another source (P629): 37
- derived: already stated by another source (P8646): 3
- derived: already stated by another source (enwiki lead): 49
- derived: kind from P8646 replaces 'derivative': 3
- derived: kind from enwiki lead (collection of remakes) replaces 'derivative': 2
- derived: kind from enwiki lead replaces 'derivative': 22
- enwiki leads read: 25887
- game items turned compilations: 11
- items with an enwiki article and a modelled P400: 27504
- later additions (dated release): 44
- lead relation skipped: an end is not a single video game: 1
- lead relation skipped: no current-platform release: 168
- lead relation: compilation contents: 13
- lead relation: no linked single video game: 87
- link skipped: an end is not a single video game with a label (P144): 1
- link skipped: derived work has no current-platform release (P144): 257
- link skipped: derived work has no current-platform release (P4969): 99
- link skipped: derived work has no current-platform release (P5059): 3
- link skipped: derived work has no current-platform release (P629): 150
- link skipped: derived work has no current-platform release (P8646): 14
- link skipped: not two video games (P144): 1574
- link skipped: not two video games (P4969): 751
- link skipped: not two video games (P5059): 4
- link skipped: not two video games (P629): 81
- link skipped: not two video games (P8646): 3204
- new works: derived work of a linked game: 494
- new works: enwiki article + modelled platform: 18475
- new works: game a later edition/update added: 7
- new works: game inside a compilation: 34
- new works: original (enwiki lead): 3
- new works: original of a derived work: 32
- part dated later by the article (in the dated release instead): 34
- part skipped: released after the compilation: 25
- releases added to works already in the graph (their Wikidata platforms): 4446
- remake collection: has-part not used as contents: 4
- section skipped: not found or not about a collection: 30
- section skipped: shared by several compilations (volumes): 10
- section: broader section, only sentences naming the compilation: 42
- section: no game found: 16
- skipped: not a video game class: 2089
- work platform from infobox: pc: 361
- work platform from infobox: ps4: 638
- work platform from infobox: ps5: 330
- work platform from infobox: switch: 778
- work platform from infobox: switch2: 119
- work platform from infobox: xboxone: 731
- work platform from infobox: xboxseries: 220
- works in the graph before (QIDs): 9009
- wrong contents rows found in other sources: 0

## 7. Wrong rows removed from other sources

`wrong_contents.csv` (6 rows), deleted from the other sources' `release_of.csv` with `--remove-wrong`:

| compilation | "game" removed | why | source |
|---|---|---|---|
| Q114564469 | parallax scrolling (Q119906) | not a video game on Wikidata (instance of: computer graphics, theatrical property, animation technique, video game term) | https://www.wikidata.org/wiki/Q119906 |
| Q20899594 | ragdoll physics (Q1151299) | not a video game on Wikidata (instance of: video game mechanic) | https://www.wikidata.org/wiki/Q1151299 |
| Q20899594 | first-person view (Q1299049) | not a video game on Wikidata (instance of: video game perspective) | https://www.wikidata.org/wiki/Q1299049 |
| Q20899594 | character creation (Q5073735) | not a video game on Wikidata (instance of: game mechanic, video game feature, gameplay experience) | https://www.wikidata.org/wiki/Q5073735 |
| Q28406508 | Wipeout Pure (Q3009561) | Wipeout Omega Collection holds Wipeout HD (with HD Fury) and Wipeout 2048; Wipeout Pure is not in it (its tracks were remade inside Wipeout HD) | https://en.wikipedia.org/w/index.php?title=Wipeout_Omega_Collection&oldid=1373812036 |
| Q28406508 | Wipeout Pulse (Q2539345) | Wipeout Omega Collection holds Wipeout HD (with HD Fury) and Wipeout 2048; Wipeout Pulse is not in it (its tracks were remade inside Wipeout HD) | https://en.wikipedia.org/w/index.php?title=Wipeout_Omega_Collection&oldid=1373812036 |

## 8. Hand checks

62 rows read by hand against their source (Wikidata item, the enwiki revision cited, or the store page): 49 right, 8 wrong and fixed in the harvester before the final run, 5 with a remaining issue.

| what | row | verdict | note |
|---|---|---|---|
| derived | Mafia: Definitive Edition (Q94628102) -> Mafia (Q213217) remake | ok | enwiki oldid 1388781702: "It is a remake of the 2002 video game Mafia"; title rule would follow it, so it is in same_game.yaml |
| derived | Ninja Gaiden 3: Razor's Edge -> Ninja Gaiden 3 edition | ok | enwiki lead: an enhanced version of Ninja Gaiden 3 |
| derived | Lode Runner: The Legend Returns -> Lode Runner remake | ok | enwiki lead: remake of the 1983 game |
| derived | Perfect Dark (2010) -> Perfect Dark (2000) remaster | ok | enwiki lead: remaster of the N64 game; same game |
| derived | Ultra Street Fighter II -> Super Street Fighter II Turbo edition | ok | enwiki lead: updated version of Super Street Fighter II Turbo |
| derived | Cossacks 3 -> Cossacks: European Wars remake | ok | enwiki lead: remake of the 2000 game |
| derived | Fatal Fury 3 -> Fatal Fury 2 edition | fixed | the lead's "which was an updated version of Fatal Fury 2" is about Fatal Fury Special; relative clauses are now skipped and the row is gone |
| derived | Worms Battlegrounds -> Worms: Clan Wars port | ok | enwiki lead: console port of Clan Wars |
| derived | Planet M.U.L.E. -> M.U.L.E. remake | ok | enwiki lead: remake of M.U.L.E. |
| derived | Lunar: Silver Star Story Complete -> Lunar: The Silver Star remake | ok | enwiki lead: remake of the 1992 game |
| derived | Super DX-Ball Deluxe -> Super DX-Ball edition | ok | Wikidata P629 edition of |
| derived | Mafia III: Definitive Edition -> Mafia III derivative | ok | Wikidata P144; build.py's title rule follows it as the same game (it is the same game with DLC) |
| derived | Reanimal: Digital Deluxe Edition -> Reanimal edition | ok | Wikidata P629; a launch SKU, same game |
| derived | The Settlers: New Allies - Deluxe Edition -> The Settlers: New Allies edition | ok | Wikidata P629 |
| derived | Cel Damage HD -> Cel Damage remaster | ok | Wikidata P144 and the title |
| derived | Team Fortress 2 Classified -> Team Fortress 2 derivative | ok | a community project based on TF2; not followed as the same game |
| derived | Metro 2033 Redux -> Metro 2033 derivative | ok | Wikidata P144; title rule ("Redux") follows it as the same game: it is the remaster |
| derived | SiN: Reloaded -> SiN remaster | ok | Wikidata P144; Nightdive remaster |
| derived | Hoshizora no Memoria: Eternal Heart -> Hoshizora no Memoria derivative | ok | fan disc / sequel; related only |
| derived | Two Worlds II: Pirates of the Flying Fortress -> Two Worlds II expansion | ok | Wikidata P8646; not followed as the same game |
| derived | Persona 5: Dancing in Starlight -> Persona 5 derivative | ok | spin-off; related only |
| derived | The Exit 8 VR -> The Exit 8 derivative | issue | a VR version of the same game; "derivative" so not followed (understated) |
| derived | PICO PARK: Classic Edition -> Pico Park edition | ok | Wikidata P629 |
| derived | Spider-Man Remastered -> Spider-Man (2018) remaster | ok | Wikidata P144 and title |
| derived | Area 51 (2005) -> Area 51 (1996) remake | ok | Wikidata: a different game of the same name; related only |
| derived | The Journeyman Project: Pegasus Prime -> Buried in Time remake | fixed | "a remake of The Journeyman Project, using some of the actors from Buried in Time": only the object of "of" is read now |
| derived | Project CARS - Pagani Edition -> Project CARS edition | issue | Wikidata P629; it is a free cut-down standalone release, so "same game" overstates it |
| derived | Strife: Veteran Edition -> Strife remake | issue | Wikidata calls it a "2014 video game remake"; it is an enhanced re-release (title rule follows it anyway) |
| derived | World of Final Fantasy Maxima -> World of Final Fantasy derivative | issue | an enhanced edition; derivative so not followed (understated) |
| compilation | Final Fantasy X/X-2 HD Remaster includes Final Fantasy X and X-2 | ok | enwiki oldid 1388635112: "It is a high-definition remaster of Final Fantasy X (2001) and Final Fantasy X-2 (2003)" |
| compilation | Disney Classic Games: Aladdin and The Lion King includes Disney's Aladdin (Genesis) | ok | section of Disney's Aladdin (Genesis video game) oldid 1390096866 |
| compilation | Disney Classic Games +2021-11-09 includes The Jungle Book and SNES Aladdin | ok | same revision: "an expanded collection was announced for release on November 9, 2021 ... adds the previously omitted SNES Aladdin ... and includes multiple versions of The Jungle Book" |
| compilation | Sonic Origins +2023-06-23 includes the Game Gear Sonic games | ok | Sonic Origins oldid 1384347583: Sonic Origins Plus "released on June 23, 2023" adds emulations of the 12 Game Gear games |
| compilation | Atari 50 +2023-12-05 includes Bowling / Double Dunk / Maze Craze ... | ok | Atari 50 oldid 1387752193: "A free update ... released on December 5, 2023, adding twelve games" |
| compilation | Atari 50 includes Astrosmash at launch | fixed | the article's game list shows Expanded Edition games; games the article dates later are now kept out of the launch contents |
| compilation | Contra Anniversary Collection includes Contra 4 | fixed | the Contra article's "Later releases" section speaks of several compilations; only sentences naming the compilation are read now |
| compilation | Capcom Arcade Stadium +2022-07-22 includes SonSon | fixed | the sentence is in the Capcom Arcade 2nd Stadium section; sibling sections are skipped now |
| compilation | Daytona USA: Championship Circuit Edition includes Sega Rally Championship | fixed | "an extended version of Daytona USA, and runs on ... Sega Rally Championship": now an edition of Daytona USA only |
| compilation | Overcooked! All You Can Eat includes Overcooked | ok | section of the Overcooked article |
| compilation | Collection of Mana includes Trials of Mana | ok | section of the Mana (series) article |
| compilation | Suikoden I & II includes Suikoden II | ok | enwiki article |
| compilation | Resident Evil: Origins Collection includes Resident Evil (2002) | ok | the remake of Resident Evil is in the collection |
| compilation | The Binding of Isaac: Rebirth Complete Bundle includes Rebirth | ok | Wikidata P527 |
| compilation | Far Cry Bundle (2022) includes Far Cry 4 and Far Cry Primal | ok | Wikidata P527 |
| compilation | Toaplan Arcade Shoot 'Em Up Ultimate Collection includes Dogyuun | ok | Wikidata P527 |
| compilation | Space Quest Collection (2006) includes Space Quest II | ok | Wikidata P527 |
| compilation | Another Code: Recollection includes Two Memories and R | fixed | "it is a remake of two point-and-click adventure games": now remake links, not contents |
| infobox platform | Mafia: Definitive Edition on PS5 / Xbox Series from 2026-08-14 | ok | infobox oldid 1388781702 |
| infobox platform | Doom II on PS4 from 2019-07-26 | ok | infobox |
| infobox platform | Resident Evil 6 on Switch from 2019-10-29 | ok | infobox |
| infobox platform | NASCAR 26 on PS5 from 2026-09-15 | ok | infobox |
| infobox platform | The King of Fighters '98 Ultimate Match on PS4 from 2022-06-21 | ok | infobox |
| infobox platform | Super Dodge Ball on pc from 1990-03-30 | fixed | a DOS release; "PC" before 1995 is no longer read as Windows |
| infobox platform | Nioh 3 on Xbox Series from 2027-01-28 | issue | an announced date; the route opens only from that date |
| store | Taxi Chaos on the Switch eShop | ok | listing page matches |
| store | Harry Potter: Quidditch Champions on the Switch eShop from 2024-11-08 | ok | listing page matches |
| store | Sky: Children of the Light on the Switch eShop | ok | listing page matches |
| store | Lego Harry Potter: Years 1-4 not on the Switch eShop | ok | only the Lego Harry Potter Collection is sold on Switch |
| store | Dead Rising on the PS Store (PS4) from 2016-09-13 | ok | the 2016 remaster's listing |
| store | New Game! The Challenge Stage! not on the US PS Store | ok | a Japan-only release |
| store | Plague Inc: Evolved on the Microsoft Store from 2015-09-18 | ok | listing page matches |
| store | BloodRayne: ReVamped on the Microsoft Store | ok | listing page matches |

## 9. Before and after (built stores, same other sources)

| measure | before | after |
|---|---|---|
| store size (relate clone compacted; built Dec 8 from the same other sources, before = without this source and with the 6 removed rows restored) | 2.9 MB | 7.2 MB |
| works | 10,423 | 29,516 |
| releases | 24,113 | 66,504 |
| releases running natively on a current platform | 10,621 | 39,350 |
| works with a native current-platform release | 5,176 | 16,926 |
| works that reach a current-platform release through same-game links | 5,629 | 17,457 |
| works with a live store listing on the way (SELLS without an end date) | 3,709 | 6,938 |
| store listings (SELLS) / checked not-listed (NOT_LISTED) | 10,315 / 570 | 18,447 / 2,130 |
| compilations with contents | 347 | 448 |
| compilation contents edges (DERIVED_FROM compilation) | 1,853 | 2,285 |
| same-game derived links (remaster, port, edition, title-rule) | 174 | 599 |
| not-same derived links (remake, derivative, expansion) | 492 | 971 |
| relationships | 74,656 | 172,636 |
| example: playable "Final Fantasy X" --own switch,xboxone --asof 2026-12-08 | no route | buy on the Microsoft Store (Xbox One) and the Switch eShop, via Final Fantasy X/X-2 HD Remaster |
| example: playable Q2080333 (Scott Pilgrim vs. the World: The Game) --own xboxseries --asof 2026-12-08 | no route (the work had only a PS Plus history row) | buy on the Microsoft Store (Complete Edition listing, from 2021-01-14), Xbox One release on Series X/S |
| example: playable Q1974580 (Disney's The Jungle Book) --own switch --asof 2026-12-08 (and --asof 2021-06-01) | no route | buy on the Switch eShop (listing not checked) via the Disney Classic Games release with the games added 2021-11-09; still no route as of 2021-06-01 |

## Known errors and gaps

- **Notability = enwiki article.** Games with only another language's article, or no P400, are not added. Wikidata
  P400 over-claims (a 2001 game listed for Xbox Series): the route query ignores a native release older than its
  console, and the store checks skip them.
- **Same-year Deluxe/Gold editions** (P629) are added as editions (the same game); `editions.py` leaves them out. A
  bought Deluxe edition does play the game, but they are near-duplicates.
- **Later additions** are found only where the article links the added games and dates them (Sonic Origins Plus,
  Atari 50's 2023 update and 2024 Expanded Edition, Disney Classic Games Collection). SNK 40th Anniversary
  Collection's 2018 DLC names its games without links and is missed. Atari 50's two 2024 timelines are both dated
  2024-11-08 (the later date in the text; "The Wider World of Atari" came on 2024-09-26): six weeks late, never early.
- **Lead parse** reads the first two lead paragraphs only; a lead that calls a remake a "remaster" is taken at its
  word (`tools/audit_same_game.py` is the check, section "Same-game audit").
- **Infobox dates** are the earliest date the infobox gives for that platform (often Japan's). A 2027 date in an
  infobox (an announced release) is kept: the route appears only from that date.
- **Section-described compilations** list only games the section links; the article's own game is assumed inside.
- **Store checks**: "unsure" writes neither row, so those releases show as "listing not checked" on consoles. PC
  releases are not checked here. A not-listed row says only that the US store search found no purchasable match.
- `compilations.py` still accepts any class whose label says "video game"; rerunning it would bring back the four
  mechanic/term rows removed below until it uses a stricter test.


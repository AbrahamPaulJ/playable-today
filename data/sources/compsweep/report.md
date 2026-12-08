# compsweep: compilation contents as a class (Dec 8)

Harvester: `src/playable/harvest/compsweep.py` (`python -I -m playable.harvest.compsweep [--no-steam]`), test
`tests/test_compsweep.py`. Run 4 (`eval/agents4`) found that the graph's largest remaining gap was games sold today
only inside a compilation, or inside one of its paid add-on packs. This source fixes that class, not the five run-4
games: it walks every compilation we have, reads its contents and its Steam add-ons, and adds what is missing.

## What was harvested

1. **Compilation units.** Every release of kind `compilation`, every release that already has `includes` rows, every
   work whose Wikidata P31 is video game compilation (Q16070115, one SPARQL for the class), and works whose title
   looks like a collection (contents only when a source says so), keeping those with a release on a current platform:
   **888 units** (444 Wikidata compilations; 307 title-only). A unit is the work plus all its releases (`<QID>`,
   `<QID>@<platform>`, dated `<QID>+<date>` releases, catalogue entries).
2. **Compilations missing from our data.** SPARQL: Q16070115 items on a current platform (none missing: the coverage
   source already had them) plus video games on a current platform whose English label reads like a collection (295
   not in our data). Added only when a source gives contents and Wikidata or the article lead says it is a
   compilation: 2 added (Wikidata P527). Top Racer Collection (P31 video game, no structured contents) and QUByte
   Classics - The Humans by PIKO (no Wikidata item) are hand rows (`manual.csv`).
3. **Contents**, in this order, never replacing what another source already has:
   - Wikidata P527 (has parts): parts that are full games released no later than the compilation (32 rows);
   - the compilation's English Wikipedia article at a fixed revision (oldid in every row): game tables, lists and
     timelines through the compilations source's parser, but only in the lead and in sections headed like a contents
     list (Games, Overview, Contents, Included ...), with list templates ({{columns-list}}, {{ubl}} ...) unwrapped
     and series timelines dropped. The article must be about the compilation itself: 34 sitelinks that redirect to a
     series or list article (Uncharted, Star Wars video games, Devil May Cry, Prince of Persia ...) or to the article
     of one game with the same name (The Sims 2) are skipped. Subsections headed by a sibling compilation (Capcom
     Arcade 2nd Stadium inside Capcom Arcade Stadium) are cut. If the lead says how many games the compilation holds
     and the links we already had reach that number (or the new ones would exceed it), the new links go to
     `unsure.csv`;
   - unlinked titles in game tables, matched to our works by exact title only when the row also names one of the
     game's platforms and, if the row has a year, its year (2 rows; 74 near-misses in unsure.csv);
   - for compilations with no contents at all: an enwiki search for the compilation's exact name; a result that is one
     of our games and has a sentence naming the compilation (exact name, not a sibling volume) with an inclusion verb
     ("included in", "as part of", "re-released in", "alongside") and no negation, future tense, prototype, video or
     demo wording counts that game as inside, plus other games the sentence links under their own title (46 rows;
     the sentence is quoted in each row);
   - hand rows where only prose describes the compilation (`contents.csv` 13 rows, `manual.csv` 10 rows): GEX
     Trilogy, Fighting Force Collection, Batman: Arkham Trilogy, Devil May Cry HD Collection, Battlefront Classic
     Collection (II), Kilrathi Saga (WC II), Top Racer Collection, QUByte Classics - The Humans, and the two Steam
     volumes of Mega Man Battle Network Legacy Collection. Each row quotes its page;
   - `exclude.csv`: rows a hand check found wrong (below); never written.
4. **Steam** (Wikidata P1733; appdetails, US store; cached in `data/raw/compsweep/steam.json`; 826 calls):
   - a compilation with contents but no Steam row gets its listing on its PC release (or a new `<QID>@pc` release
     running on PC from the Steam date): **14 listings** (Atari 50, Space Quest Collection, Homeworld Remastered
     Collection, Ace Attorney Investigations Collection, Yu-Gi-Oh! Early Days, Tetris Forever, Suikoden I & II HD,
     Mega Man Star Force Legacy Collection ...). A compilation with several Steam apps (Battle Network Legacy
     Collection Vol. 1 and Vol. 2) gets no whole-compilation row, since each volume sells part of it; hand rows give
     each volume its own release and contents.
   - **Add-ons.** Every add-on (Steam `dlc`) of a compilation's app becomes its own release
     `<QID>+<Steam date>+dlc<appid>` (title "<add-on name> (add-on for <compilation>)"), running on PC from the
     add-on's Steam date and sold on Steam from that date, so buying the add-on is the route. Its `includes` come
     from, in order: the compilation article's game-table notes ('Included in "The Wider World of Atari" DLC': Atari 50,
     three packs, 34 games, dated by Steam 2024-09-26 / 2024-11-07 / 2025-11-13); a one-game add-on whose name is the
     title of one of the compilation's games or of one of our works (with a Wikidata label/alias search for regional
     names: "Tatakai no Banka" = Trojan, "Savage Bees" = Exed Exes, "Hissatsu Buraiken" = Avengers), and among several
     works with that title the one on the platform of the compilation's games (arcade for Capcom Arcade Stadium). A
     title match is trusted only in a collection sold game by game (3+ one-game add-ons) or when the game is on the
     platform of the collection's other games; a game two add-ons claim by a shortened title goes to unsure.csv.
     **57 add-on releases, 88 includes**: Capcom Arcade Stadium 23, Capcom Arcade 2nd Stadium 23, Atari 50 3 packs
     (34 games), Halo: The Master Chief Collection 6 (Halo games sold as add-ons on Steam), RetroRealms 2. Frames,
     music, filters and feature unlocks are recognised and skipped.

## Counts

| | |
|---|---|
| compilation units seen (current platform) | 888 |
| units given new contents | 41 (26 of them had none before) |
| `includes` rows | 195 (181 distinct compilation-or-pack / game pairs): add-ons 88, game-article sentences 46, Wikidata P527 32, article lists + contents.csv 16, manual.csv 10, unlinked table titles 2 |
| add-on / pack releases (PC, Steam) | 57 |
| compilation Steam listings added | 14, plus the 2 Battle Network volumes by hand |
| compilations new to the graph | 4: 2 from Wikidata P527, Top Racer Collection (PC), QUByte Classics - The Humans (PS4, Switch) |
| unsure.csv | 185 rows (none in the graph) |

Rows: release_of 199, releases 64, runs_on 66, sells 75, works 4. Tests: 99 passed. `eval/iterate.py` on a store
built with this source: **212/215** (agents 39/39, agents2 48/51, agents3 125/125; unchanged).

## Before / after (CLI, as of 2026-12-08)

| game | owns | before | after |
|---|---|---|---|
| Atari Video Cube | pc | no route | buy on Steam: Atari 50: The Wider World of Atari (add-on) |
| Berzerk | pc | no route | buy on Steam: Atari 50: The Wider World of Atari (add-on) |
| Air Raiders | pc | no route | buy on Steam: Atari 50: The First Console War (add-on) |
| Ghosts 'n Goblins | pc | no route | buy on Steam: Capcom Arcade Stadium：Ghosts 'n Goblins (add-on) |
| Mega Man Battle Network | pc | no route | buy on Steam: Mega Man Battle Network Legacy Collection Vol. 1 |
| Mega Man Battle Network 5 | pc | no route | buy on Steam: Mega Man Battle Network Legacy Collection Vol. 2 |
| Top Gear (SNES) | pc | no route | buy on Steam: Top Racer Collection |
| Gex | switch | no route | buy on the eShop: GEX Trilogy |
| Fighting Force | ps5 | no route | buy on the PS Store: Fighting Force Collection |
| Devil May Cry 2 | ps5 | no route | buy on the PS Store: Devil May Cry HD Collection |
| Etrian Odyssey | switch | no route | buy on the eShop: Etrian Odyssey Origins Collection |
| The Humans | ps5 | Atari 50 only | also QUByte Classics - The Humans by PIKO (PS Store, PS4 version) |
| Halo 3 | pc | MCC | also the Halo 3 add-on for MCC on Steam |

## Hand checks (against the cited page)

| row | verdict |
|---|---|
| Atari Video Cube in "The Wider World of Atari" (Steam 2775650, 2024-09-26) | ok: Atari 50 oldid 1387752193, table row 'Included in "The Wider World of Atari" DLC'; Steam add-on name and date |
| Air Raiders, Astrosmash in "The First Console War" | ok: table rows; Steam 3101170 dated Nov 7, 2024 (the article gives Nov 8, the console date) |
| Galaga, Galaxian, Dig Dug, Xevious, Pac-Man in "The Namco Legendary Pack" | ok: table rows; Steam 3793940 names the five games |
| Ghosts 'n Goblins, Capcom Arcade Stadium add-on 1556690 | ok: Steam "Add Ghosts 'n Goblins to your Capcom Arcade Stadium game line-up!" |
| "Tatakai no Banka" = Trojan | ok: Trojan's Japanese title (Wikidata alias) |
| "Savage Bees" = Exed Exes; "Hissatsu Buraiken" = Avengers | ok: regional titles (Wikidata aliases) |
| Halo 3 add-on 1064271 for MCC | ok: Steam add-on "Halo 3", full game MCC |
| Top Gear in Top Racer Collection | ok: Top Gear oldid 1388188328 ("also known as Top Racer in Japan"; "released ... under the name Top Racer Collection on March 7, 2024"); Steam 2214000 |
| Top Gear 2 in Top Racer Collection | ok: Steam "Top Racer, Top Racer 2, Top Racer 3000"; Top Gear 2 oldid 1377340058 "released as Top Racer 2 in Japan" |
| The Humans, QUByte Classics (PS4) | ok: PS Store concept 10003858 (PS4, 2022-02-03, $7.99; read Dec 8) |
| Battle Network Vol. 1 = BN 1-3, Vol. 2 = BN 4-6 | ok: Steam 1798010 / 1798020 descriptions |
| Gex, Enter the Gecko, Deep Cover Gecko in GEX Trilogy | ok: quotes from the three articles |
| Fighting Force 1 and 2 in Fighting Force Collection | ok: "the game and its sequel in Fighting Force Collection" |
| Arkham Asylum, City, Knight in Arkham Trilogy | ok: Arkham Asylum oldid 1390048681 |
| Devil May Cry 1-3 in HD Collection | ok: DMC3 oldid 1380429731, section "Devil May Cry HD Collection" |
| Etrian Odyssey I-III in Origins Collection | ok: "alongside remasters of Etrian Odyssey II and Etrian Odyssey III in the Etrian Odyssey Origins Collection" |
| Pac & Pal, Pac-Attack, Super Pac-Man, Pac-Land, Battle Royale, Pac 'n Roll in Pac-Man Museum+ | ok after a fix: the first run matched "Pac-Man Museum" (2014) sentences because the normalised name dropped the "+"; the exact name is required now and each row quotes a "Pac-Man Museum+" sentence |
| Capcom Arcade Cabinet: Avengers, Black Tiger, Commando, Vulgus | ok: each article's sentence |
| Sonic Heroes in Sonic PC Collection | ok: "rereleased through the Sonic PC Collection for Windows on October 2, 2009" |
| SkiFree, JezzBall, Chip's Challenge, FreeCell in Best of Microsoft Entertainment Pack | ok: each article's sentence |
| Phantasmagoria in Roberta Williams Anthology | wrong (only its first chapter): excluded |
| Namco Collection: Sky Kid, Final Lap, The Legend of Valkyrie | wrong: the sentence is about "Namco Collection Vol. 1" and "Sky Kid Deluxe" redirects to Sky Kid; sibling volumes and redirected links are refused now |
| Halo 2: Anniversary has Halo: CE; Namco Museum 50th has Namco Museum Essentials; R-Type and R-Type II has R-Type III | wrong: excluded (exclude.csv) |
| Dead or Alive Ultimate has DOA 1 / 2 | left out: its versions were rebuilt; a person should decide |
| POSTAL 2 add-on "Paradise Lost" matched an unrelated game "Paradise Lost" | wrong: a title match now needs 3+ one-game add-ons or the collection's platform; refused |
| Street Fighter II' Hyper Fighting add-on matched Street Fighter II by its short title | refused: two add-ons claimed the game by the short title (both in unsure.csv) |

## Not changed, and why

- **Kid Dracula (run 4, l07.4).** The question was the 1993 Game Boy *Kid Dracula* (Q2636763). Castlevania
  Anniversary Collection contains the 1990 Famicom game (Q4033647; the article links "Kid Dracula (1990 video
  game)"), which the graph already links. They are different games, so no row was added: the graph's "no route" for
  the Game Boy game looks right and the run-4 truth may be the error.
- Console add-ons: the Capcom Arcade Stadium and Atari 50 add-ons are also sold on the eShop, PS Store and Microsoft
  Store; only Steam was read, so console owners see only the base compilation (and coverage's dated Atari 50
  releases).

## Still missing

- 174 compilation units still have no contents: mostly editions and bundles of modern games (GOTY / Complete
  editions, season passes), Nintendo Classics apps (the nintendo source models them as services), and retro
  collections with no list anywhere we read (Atari Flashback Classics on Switch, Shenmue I & II, Psikyo Memories,
  Namco Museum 50th Anniversary, Cyber Troopers Virtual-On Masterpiece, Final Fantasy I-VI Collection, Collection of
  Mana, Castlevania Dominus Collection, whose article redirects to "List of Castlevania media").
- 50 Steam add-ons unmatched (unsure.csv): Capcom Arcade 2nd Stadium titles with no work in our data (Pnickies,
  Capcom Sports Club, Gan Sumoku), Street Fighter II variants, packs whose store text names no titles.
- 74 unlinked table titles with one same-titled work but no platform or year in the row (unsure.csv), e.g. Activision
  Anthology and Intellivision Lives! rows.
- Steam listings of works added after the pcstores run (pcstores ran before coverage added about 4,400 works): out of
  scope here, but the same gap had left Battle Network Legacy Collection unbuyable on PC.

## Edits outside this folder

None. New files only: `src/playable/harvest/compsweep.py`, `tests/test_compsweep.py`, `data/sources/compsweep/`.
Note for the coverage source: its dated release `Q115932648+2024-11-08` puts both Atari 50 packs under one date; the
article says "The Wider World of Atari" came out digitally on September 26, 2024. The Steam add-on releases here carry
each pack's own PC date.

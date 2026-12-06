# Antstream harvester report (2026-12-07)

Service `antstream` (Antstream Arcade). Catalogue from Antstream's own games list: Internet Archive snapshots and today's site. See the module docstring of `src/playable/harvest/antstream.py` for method.

## Snapshots

| date | source | read | entries (title + platform) | also listed today |
|---|---|---|---|---|
| 2019-11-17 | https://web.archive.org/web/20191117071731/https://www.antstream.com/gameslist | 512 items | 705 | 445 |
| 2023-07-14 | https://web.archive.org/web/20230714181411/https://www.antstream.com/games | 1469 table cells | 1468 | 1081 |
| 2024-06-18 | https://web.archive.org/web/20240618135107/https://www.antstream.com/games | 1349 table cells | 1321 | 1153 |
| 2024-10-05 | https://web.archive.org/web/20241005161013/https://www.antstream.com/games | 1358 table cells | 1349 | 1184 |
| 2026-12-07 (today) | https://www.antstream.com/gameslist (catalogue module of the live site) | 1498 items | 1498 | - |

No full list was archived between 2020-08 and 2023-07, so the closest list after the survey date (2023-04-15) is 2023-07-14. A game first seen there gets `from` 2023-07-14 unless an earlier dated game-page capture exists.

Game-page captures before 20230714: 253 game ids, 194 resolved through today's catalogue (the rest are games no longer listed, skipped).

Entries per platform (snapshot columns: entries; a list that only shows titles is matched to today's entries by normalised title + platform):

| platform | 2019-11-17 | 2023-07-14 | 2024-06-18 | 2024-10-05 | 2026-12-07 |
|---|---|---|---|---|---|
| Commodore 64 | 220 | 358 | 294 | 294 | 313 |
| ZX Spectrum | 229 | 350 | 289 | 291 | 307 |
| Arcade | 123 | 293 | 291 | 294 | 261 |
| Amiga | 114 | 201 | 168 | 171 | 179 |
| Mega Drive | 19 | 57 | 48 | 49 | 68 |
| SNES | 0 | 42 | 47 | 49 | 60 |
| Amstrad CPC | 0 | 35 | 39 | 42 | 56 |
| NES | 0 | 33 | 32 | 34 | 45 |
| Atari 8-bit | 0 | 28 | 36 | 36 | 38 |
| Atari 2600 | 0 | 28 | 26 | 27 | 37 |
| MSX | 0 | 14 | 14 | 17 | 32 |
| PlayStation | 0 | 2 | 8 | 12 | 31 |
| Intellivision | 0 | 0 | 0 | 0 | 17 |
| MS-DOS | 0 | 5 | 6 | 7 | 13 |
| Game Boy | 0 | 5 | 6 | 8 | 12 |
| Atari 7800 | 0 | 11 | 11 | 11 | 8 |
| Atari Lynx | 0 | 5 | 5 | 6 | 6 |
| Game Boy Advance | 0 | 0 | 0 | 0 | 6 |
| Windows | 0 | 0 | 0 | 0 | 4 |
| Game Boy Color | 0 | 0 | 0 | 0 | 3 |
| Atari 5200 | 0 | 1 | 1 | 1 | 1 |
| Console 8 | 0 | 0 | 0 | 0 | 1 |

## Wikidata mapping

2004 distinct entries (title + platform) across all snapshots.

- 8 x local key: ambiguous (2 video game items, year does not separate them)
- 4 x local key: name matches, but no video game (P31 Q7889) item on this platform
- 883 x local key: no Wikidata item with this title on this platform
- 1099 x mapped: one video game item with this title on this platform
- 10 x mapped: several video game items, one with the catalogue's year

Aliases count as names, so a match follows Wikidata's own aliases: e.g. Antstream's MSX "Super Lode Runner" maps to Lode Runner (Q1197566), which lists that alias and MSX.

Works: 1716 (822 Wikidata, 894 `local:`). 11 works are missing from a middle snapshot but listed again later; they are treated as offered throughout (the title-only tables are sometimes spelled differently).

Platforms with no id in `data/curated/platforms.yaml` (ZX Spectrum, Amiga, Amstrad CPC, Atari, MSX, Intellivision) are left out of `orig_platforms`; the Wikidata check still uses them.

## Rows

| file | rows written |
|---|---|
| works.csv | 1716 |
| releases.csv | 1716 |
| release_of.csv | 1716 |
| offers.csv | 1716 |

Offers: 1716; 404 with `until` (no longer listed today); 698 active on 2023-04-15.

Caveat: 83 works are in the 2019-11-17 list but not in the 2023-07-14 one. Their removal date lies somewhere in between; following the rule (`until` = first snapshot missing it) they get `until` 2023-07-14, so they count as offered on 2023-04-15 although some may have left earlier.

Skipped or merged while reading:

- 2019-11-17: 1 x duplicate entry (same title and platform)
- 2019-11-17: 7 x matched an earlier entry by a name in or before parentheses
- 2023-07-14: 1 x duplicate entry (same title and platform)
- 2023-07-14: 35 x matched an earlier entry by a name in or before parentheses
- 2024-06-18: 28 x duplicate entry (same title and platform)
- 2024-06-18: 32 x matched an earlier entry by a name in or before parentheses
- 2024-10-05: 9 x duplicate entry (same title and platform)
- 2024-10-05: 27 x matched an earlier entry by a name in or before parentheses
- links: 59 x skipped: game id not in today's catalogue

## Must-pass check: VGHF games credited to Antstream

`data/sources/vghf/labels.csv` rows with `route_platform` = antstream and available = Y: 39 (35 with a QID, 34 distinct QIDs).

**Active Antstream offer on 2023-04-15: 16 of 35 rows with a QID (15 of 34 distinct QIDs).** In any snapshot at all: 31 rows; listed on 2023-07-14 (the first list after the survey date): 30 rows.

| sheet | title | QID | status | Antstream entries for this QID |
|---|---|---|---|---|
| Historical games | Brutal Sports Football | Q2721014 | active | Brutal Football (Amiga); Brutal Sports Football (Amiga) |
| Historical games | Lunar Lander | Q2590391 | first seen 2023-07-14 (after the survey date) | Lunar Lander (Arcade) |
| Historical games | Hysteria | Q3788019 | active | Hysteria (ZX Spectrum); Hysteria (Commodore 64) |
| Historical games | Marble Madness | Q582642 | not in any Antstream snapshot (by QID) | - |
| Historical games | Wizard of Wor | Q488692 | not in any Antstream snapshot (by QID) | - |
| Historical games | Todd's Adventures in Slime World | Q3530239 | first seen 2023-07-14 (after the survey date) | Todd's Adventures In Slime World (Mega Drive); Todd's Adventures In Slime World (Atari Lynx) |
| Historical games | Side Pocket | Q2034580 | active | Side Pocket (Arcade) |
| Historical games | Axe of Rage | Q15121695 | first seen 2023-07-14 (after the survey date) | Barbarian 2 / Axe of Rage (ZX Spectrum) |
| Historical games | Growl | Q285065 | first seen 2023-07-14 (after the survey date) | Growl (Arcade) |
| Historical games | Law of the West | Q6503495 | active | Law of the West (Commodore 64) |
| Historical games | Zool 2 | Q3576040 | active | Zool 2 (Amiga) |
| Historical games | Bloody Wolf | Q2907026 | active | Bloody Wolf (Arcade) |
| Historical games | The Games: Summer Edition | Q55587341 | active | The Games: Summer Edition (Amiga) |
| Historical games | Mega lo Mania | Q939597 | active | Mega lo Mania (Mega Drive); Mega Lo Mania (Amiga); Mega Lo Mania (SNES) |
| Historical games | Top Gear | Q2721899 | not in any Antstream snapshot (by QID) | - |
| Historical games | Stormlord | Q3499848 | active | Stormlord (Amiga); Stormlord (ZX Spectrum); Stormlord (Commodore 64); Stormlord (Mega Drive); Stormlord (Amstrad CPC) |
| Historical games | Shackled | Q65673166 | not in any Antstream snapshot (by QID) | - |
| Historical games | Uridium | Q1665169 | active | Uridium (Commodore 64); Uridium (ZX Spectrum) |
| Commodore 64 | Crush, Crumble and Chomp! | Q5190179 | first seen 2023-07-14 (after the survey date) | Crush Crumble and Chomp (Commodore 64) |
| Commodore 64 | Impossible Mission | Q457957 | active | Impossible Mission (Commodore 64) |
| Commodore 64 | Super Cycle | - | no QID in labels.csv | - |
| Commodore 64 | Space Doubt | Q58181072 | first seen 2023-07-14 (after the survey date) | Space Doubt (Commodore 64) |
| Commodore 64 | Doc the Destroyer | Q28126641 | first seen 2023-07-14 (after the survey date) | Doc the Destroyer (Commodore 64); Doc the Destroyer (ZX Spectrum) |
| Commodore 64 | Silicon Warrior | - | no QID in labels.csv | - |
| Commodore 64 | Force 7 | - | no QID in labels.csv | - |
| Commodore 64 | Rad Warrior | Q2089719 | first seen 2023-07-14 (after the survey date) | Rad Warrior (Commodore 64) |
| Commodore 64 | Flip and Flop | Q1428892 | first seen 2023-07-14 (after the survey date) | Flip And Flop (Atari 8-bit); Flip And Flop (Commodore 64) |
| Commodore 64 | Zig-Zag | Q100320013 | first seen 2023-07-14 (after the survey date) | Zig Zag (Commodore 64) |
| Commodore 64 | Hysteria | Q3788019 | active | Hysteria (ZX Spectrum); Hysteria (Commodore 64) |
| Commodore 64 | Artura | Q3624491 | active | Artura (ZX Spectrum); Artura (Commodore 64) |
| Commodore 64 | The Great Escape | Q1984093 | active | The Great Escape (ZX Spectrum); The Great Escape (Commodore 64) |
| Commodore 64 | Pitstop II | Q3905849 | active | Pitstop II (Commodore 64) |
| Commodore 64 | Frightmare | Q28451737 | active | Frightmare (ZX Spectrum); Frightmare (Commodore 64) |
| Commodore 64 | Lode Runner | Q1197566 | first seen 2026-12-07 (after the survey date) | Super Lode Runner (MSX) |
| Commodore 64 | Legend of the Knucker-Hole Starring Jet-Boot Jack | - | no QID in labels.csv | - |
| Commodore 64 | Championship Wrestling | Q2191592 | first seen 2023-06-04 (after the survey date) | Championship Wrestling (Commodore 64) |
| Game Boy | Fortified Zone | Q3748752 | first seen 2023-06-04 (after the survey date) | Fortified Zone (Game Boy) |
| Game Boy | Jeep Jamboree: Off Road Adventure | Q6172914 | first seen 2023-07-14 (after the survey date) | Jeep Jamboree: Off Road Adventure (Game Boy) |
| Game Boy | Super Hunchback | Q7642440 | first seen 2023-07-14 (after the survey date) | Super Hunchback (Game Boy) |

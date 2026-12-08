# Fixes after eval run 3 (fixes2)

Run: 2026-12-08. Harvester `src/playable/harvest/fixes2.py` (`python -I -m playable.harvest.fixes2 [--prune]`); audit
`tools/audit_store_match.py` (`--apply` removes or reassigns rows reviewed as wrong); test
`tests/test_store_match_audit.py`. The harvester's run log (every matched row, every skipped match) is
`_state/run_report.md`, regenerated on each run. Caches: `data/raw/fixes2/`, `data/raw/http/`.

## 1. Undated delistings and relistings (Steam / GOG)

Input: the 155 Steam / GOG rows of `pcstores/` dated only by our check (`until` = 2026-12-07), and every open Steam /
GOG row of `pcstores/` and `storecheck/` (3,251 rows) for relistings.

- **Group and single delistings**, `delistings.csv` (one row per announcement: stores, dated events, the titles as
  the page names them, the page). Every announced name must occur in the cached page text or the run stops.
  Sega's Steam removal of the Mega Drive & Genesis Classics bundle and every individually sold title (Sega named
  2024-12-06; delistedgames.com: Steam pages went 2024-12-09, used), standalone Sonic games (2022-05-20), GTA trilogy
  originals (2021-10-13), Capcom GFWL titles (2021-11-09), Disney's January and April 2026 removals ("gone by" the
  report day), Psikyo's twelve Steam titles (licence expiry, 2025-10-31), Data East Retro Classix on GOG
  (2024-04-30), EA Battlefield 1943 / Bad Company 1-2 (2023-04-28), Codemasters (2025-03-14), Playdead on GOG
  (2025-07-17), The Outer Worlds base edition (2026-05-27), KOF XIII Steam Edition (2025-01-23), Venus the Flytrap,
  Witchaven, and entries whose single undated Delisting line covers every listed store (Condemned, Duke Nukem II,
  Marvel: Ultimate Alliance 1 and 2, Outland incl. its 2020 relisting, Hitman (2016), RollerCoaster Tycoon 3:
  Platinum, Beyond Good & Evil).
- **Relistings**: the 103 delistedgames.com entries titled "[RELISTED]" (one REST search), their dated Delisting /
  Relisting lines naming Steam or GOG, applied to rows whose release / work / Steam name equals the entry title. A
  relisting is a new SELLS row: Alan Wake (Steam, GOG) 2012..2017-05-16 and 2018-10-25..; also DuckTales Remastered,
  Alice: Madness Returns, LEGO The Lord of the Rings, R.U.S.E., Baseball Stars 2, Call of Juarez: Gunslinger, Guilty
  Gear Isuka, Phantom Breaker: Battle Grounds, The Walking Dead: The Final Season.
- **Mechanism**: legacy's `--prune` (`prune`, `source_rows`, `save_replaced` in harvest/legacy.py now take a `state`
  folder; defaults keep legacy's behaviour). Replaced input rows: `_state/pcstores.replaced.tsv`; `--prune` removed
  those 103 rows from `pcstores/sells.csv`.

| count | what |
|---|---|
| 92 | rows dated by an announcement (55 by Sega's December 2024 removal) |
| 11 | rows split by a dated relisting |
| 127 | SELLS rows written for those 103 input rows |
| 63 | rows still dated only by our check (no dated source: Leisure Suit Larry series "leaving soon", Final Fantasy V/VI 2014 ports, Cabela's (month only), ...) |
| 3 | Sega Mega Drive Classic Collection console listings added (PS4, Xbox One 2018-05-29, Switch 2018-12-06; until 2024-12-06) |

Not used: Data East on Steam and Witchaven on GOG ("probably" / second-hand), Psikyo's KM-BOX re-releases from
2025-12-16 (new store pages not checked), month-only dates in relisted entries.

## 2. Wrong game matched to a store listing

`tools/audit_store_match.py` flags SELLS / OFFERS rows of non-emulated, non-compilation releases:
- **high**: another work with the same normalised title came out 5+ years after the matched work, is not one of its
  editions / remasters / ports (derived.csv, same_game.yaml), and the listing is dated 0-3 years after it;
- **medium**: a native release on a platform launched 10+ years after the work, under the work's own title.

Before review: 65 high (a first, looser rule gave 298), 616 medium. Every high row was read; verdicts in
`store_match_reviewed.csv` (65 keys: 38 wrong, 19 ok, 8 unsure, left alone). `--apply` removed the wrong listings
from their sources and moved each to the later work's release on that platform when that release lacked it
(`store_match_removed.csv`: every removed row, where it was, why, where it went). After: **high 25, all reviewed,
0 unreviewed; medium 643** (ranked subset read: the 28 Xbox 360 rows, which found Lode Runner). The test fails if a
source adds an unreviewed high-risk row or brings back a row reviewed as wrong.

Rows removed from other sources (rule 4; details in `store_match_removed.csv`):

| source | rows | what |
|---|---|---|
| coverage/sells.csv | 18 | Live A Live, YU-NO, Ib, Overwatch (from 2022-10-04 = Overwatch 2), Cave Story+, Star Wars Battlefront (2015) / II (2017), Wizardry, Trials of Mana, Until Dawn, Who's Your Daddy?! listings on the old works |
| psstore/sells.csv | 4 | Tomb Raider (2014 Definitive Edition of the reboot), God of War (2018), Destroy All Humans! (2020 remake), Resident Evil 4 (2023 remake) |
| storecheck/sells.csv | 6 | Secret of Mana (2018), Shadow of the Colossus (2018), SW Battlefront / II on Xbox, Destroy All Humans! on Xbox Series |
| msstore/sells.csv | 3 | Killer Instinct (2013), Myst (2021) x2 |
| nintendo/sells.csv | 3 | Super Mario RPG, Paper Mario: TTYD, Mario vs. Donkey Kong Switch remakes (moved to the remake works) |
| subs_history/offers.csv | 5 | Battletoads (2020) on Game Pass x4 (moved to Q55210617), MediEvil (2019) on PS Plus Extra (moved to Q60099491) |
| msstore_bc/sells.csv; xbox/releases, release_of, runs_on | 1; 1, 1, 3 | the Xbox 360 Lode Runner is Lode Runner (2009, Tozai; Wikidata Q78649215): release moved to that work |

7 removed listings have no new home (the later work has no release on that platform: Ib on PS4/PS5/Switch, YU-NO
on PS4, Who's Your Daddy?! on PS4, Destroy All Humans! (2020) on Xbox Series).

## 3. Missing collection links and catalogue entries

- **Compilation contents** (`collections.csv`): a scan found 84 sold, current-platform works titled collection /
  anthology / trilogy / origins with no `includes` row (about 45 real compilations). For 20 the contained games were
  read from the English Wikipedia article; every one must be linked there at the cited revision (checked by the
  run) and resolves to Wikidata through the article's pageprops. 146 `includes` rows on every release of each:
  MMBN Legacy Collection (1-6), Mega Man Legacy Collection 1 and 2, Ace Attorney Investigations Collection, Phoenix
  Wright Trilogy, Midway Arcade Origins (27), Street Fighter 30th Anniversary (11), Metal Slug Anthology, Yu-Gi-Oh!
  Early Days, Silent Hill HD, Sly, Uncharted (both), Halo MCC (2-4), Borderlands Handsome, C&C Remastered, Temple of
  Apshai Trilogy, Art of Fighting Anthology, KOF Orochi Saga ('94 only: the article links no other), ICO Classics
  HD. Neighbours back From Hell (2020 remaster of both Neighbours from Hell games, per Wikipedia oldid 1388031190):
  compilation on PC / Switch / PS4 / Xbox One, no store listing (a "listing not checked" route).
- **Catalogue entries keyed by an unresolved Wikipedia link** (`emu:<service>:wp:<link>`, a redirect to a section):
  21 of 32 linked to the one work with that title, e.g. Nintendo Classics GBA entries Super Mario World: Super Mario
  Advance 2 and Yoshi's Island: Super Mario Advance 3, Dr. Mario & Puzzle League, Street Fighter II': SCE, Virtual
  Console Final Fight One, Kirby: Nightmare in Dream Land, Pokemon Yellow. The other 11 have no unique work (listed
  in `_state/run_report.md`). The nintendo source's GBA list matched Nintendo's; the gap was this key.
- **Store entries**: Dino Crisis 2 on PS4/PS5, sold separately and in PS Plus Premium from 2026-10-20 (Push Square;
  Wikipedia's PS1 download list, revision 1384131667, has no PS4/PS5 date for it); Robotech: The Macross Saga HD
  Edition on Switch from 2021-03-04 (Nintendo store page; Anime News Network) as a Switch release of the GBA game.

Still missing: contents of about 25 other compilations (Atari Flashback Classics 1-2, Sega Vintage Collection
volumes, Ninja Gaiden Master Collection, Grandia HD, Serious Sam Collection: no enwiki article or no per-game links);
PS1/PSP classics sold standalone after the Wikipedia revision (no systematic source; only Dino Crisis 2 added).
Midway Arcade Origins on Xbox only lacked its contents (the Xbox 360 backward-compatible release was there).

## Hand checks (against the source page)

| row | verdict |
|---|---|
| Alan Wake, Steam + GOG: delisted 2017-05-16, relisted 2018-10-25 | ok: entry "Delisting May 16, 2017 - GOG, Steam ... Relisting October 25, 2018 - GOG, Steam" |
| Ristar, Steam until 2024-12-09 | ok: in Sega's Steam list on the entry; Steam removal December 9 |
| Sonic the Hedgehog Spinball = "Sonic Spinball" | ok: Sega list name for the same Steam app |
| GTA San Andreas, Steam 2021-10-13 | ok: entry "October 13, 2021 - PC (Steam)" (legacy missed it: a PS3 region note on the same line) |
| Condemned: Criminal Origins, Steam 2025-10-31 | ok: one undated delisting; releases Xbox 360 and Steam |
| Battlefield: Bad Company 2, Steam 2023-04-28 | ok: EA/DICE post |
| Outland, Steam three periods | ok: entry Steam delistings December 19, 2018 and April 23, 2024; relisting October 09, 2020 |
| Street Fighter IV, Steam 2021-11-09 | ok: entry |
| KOF XIII, Steam 2025-01-23 | ok: SNK announcement quoted |
| Guilty Gear Isuka, Steam 2016-08-01 / 2017-01-06 | ok: entry |
| Limbo / INSIDE, GOG 2025-07-17 | ok: GOG announcement quoted |
| Beyond Good & Evil, Steam app 15130 until 2024-06-18 | ok: entry's PC release "May 13, 2008 - Steam" = the app's date; delisting "June 18, 2024 - Steam" |
| PS Store CUSA00107 TOMBRAIDER on Tomb Raider (1996) | wrong (2014 Definitive Edition of the reboot): removed; the reboot already had it |
| Xbox 360 Lode Runner | wrong: Wikidata Q78649215 "2009 Tozai ... Xbox 360"; release moved |
| PS Store CUSA07408 GODOFWAR (2018-04-20) on God of War (2005) | wrong: removed |
| MediEvil, PS Store 2024 PPSA15811 SCUS94227 | ok: the PS1 classic, left; PS Plus Extra 2022 (the 2019 remake) moved |
| Final Fantasy III (Q535940), FF6PS4APPNA | ok: Q535940 is Final Fantasy VI |
| MMBN Legacy Collection contents | ok: the article links all six games (checked by the run) |
| Neighbours back From Hell | ok: "contains both the first game and the sequel" |
| Dino Crisis 2 PS4/PS5 2026-10-20 | ok per Push Square; the US store page itself was not opened |

The eight other "[RELISTED]" matches were parsed, not read by hand.

## Known errors and limits

- Re-running another harvester brings back rows removed here: `fixes2 --prune` removes the pcstores rows again; the
  store-match removals are caught by `tests/test_store_match_audit.py`; the Lode Runner release in `xbox/` is not.
- Disney 2026 dates are "gone by" the report day, not the removal day.
- Medium-risk audit rows (643) are unread except the Xbox 360 subset; Warlords (Xbox 360) is probably the 2008
  remake but no Wikidata item was found, so it stays.
- antstream maps "Super Lode Runner" (1987) to Lode Runner (Q1197566) in its works.csv; not fixed (emulated
  releases are outside the audit).
- Works rows for MMBN 3, 4 and 6 repeat rows that already exist in legacy/works.csv (harmless duplicates).

# pchistory: historical Steam and GOG listing periods

Run 2026-12-08 (`python -I -m playable.harvest.pchistory [--offline] [--prune]`; method in the harvester's docstring,
`src/playable/harvest/pchistory.py`). Fixes the class eval run 4 found: past PC sales missing from the graph (Alpha
Protocol on Steam 2010-2019, System Shock 2 with no PC route at all). Caches: `data/raw/pchistory/` (gitignored);
run log with every row written and every target skipped: `_state/run_log.json`.

## What was checked

- **Items:** every QID in any `works.csv` and every QID-keyed release (28,140). Their Steam app IDs (P1733) and GOG
  IDs (P2725 slug, P12727 id) come from one batched SPARQL query (chunks of 250): **9,544 items have one**.
- **Targets:** 9,203 Steam apps and 3,226 GOG products. Each is put on the release the store sells, as in `pcstores`
  (the item's own QID when it is a release key, else `<QID>@pc`). A work with a store ID and no PC release gets a new
  `<QID>@pc` release (kind `re-release`, as in `pcplus`): **71 new releases**, with `release_of` and
  `runs_on pc native`. Skipped: 45 Steam apps and 19 GOG products that sit on several of our items, 162 Steam apps
  that are not games, 190 not released yet, 1 reviewed as the wrong game (below).
- **Live status:** Steam's store-browse API (`api.steampowered.com/IStoreBrowseService/GetItems`, US, 100 apps per
  call, 93 calls). It keeps `steam_release_date` (the day the app went on sale on Steam) apart from the game's
  original date; appdetails' `release_date` mixes them (System Shock 2 says 1999 there; its Steam sale began
  2013-05-10). 7,841 apps live, 1,011 gone (not visible, unlisted, or no purchase option). GOG: the US catalogue
  `pcstores` cached on 2026-12-07 (live = in it; `storeReleaseDate`), and `api.gog.com/products/<id>` for the release
  date of a product that is gone.
- **Past periods (Wayback Machine CDX):** exact store-page URLs (`store.steampowered.com/app/<id>/`,
  `www.gog.com/game/<slug>`, `www.gog.com/en/game/<slug>`), one 200 capture per month. A period starts on the first
  capture whose archived page offers the game (Steam: a purchase block; GOG: cart / `isAvailableForSale`, never
  `isAvailableForSale:false`) and ends the day after the last such capture. Steam has served 200 pages for delisted
  apps since about 2021 ("no longer available"), so the last offering month is found by binary search over the
  monthly captures, then that month's later captures are read. A 4+ month hole in the 200 captures splits a period
  only when a capture inside it shows the page gone (404, or a redirect that is not Steam's age check; the redirect
  target of the archived capture is read): 12 such gaps were confirmed.
- **Dates:** a live product's period starts on the store's own release date (Steam `steam_release_date`, GOG
  `storeReleaseDate`). `from` is never earlier than the game's PC release day (Wikidata P577 qualified Windows Q1406,
  as `tools/date_epic.py`, else the release year) or the store's launch (Steam 2003-09-12, GOG 2008-09-23); each raise
  is stated in `source`.
- **Dated delistings / relistings:** the delistedgames.com `[RELISTED]` entries that `harvest/fixes2.py` parses (its
  cache, read only) split 13 Steam products, e.g. Alpha Protocol (Steam 2010-06-01..2019-06-19, again from 2024-06-27).

## Rows written

| file | rows | what |
|---|---|---|
| `sells.csv` | 6,556 | steam 6,100 (5,835 open, 265 past periods) · gog 456 (451 open, 5 past) |
| `releases.csv`, `release_of.csv`, `runs_on.csv` | 71 each | new `<QID>@pc` releases |
| `store_match_reviewed.csv` | 5 | audit verdicts for this source's high-risk rows (below) |

By reason: 6,089 Steam and 451 GOG rows are for products with **no row in any source** (5,830 Steam / 453 GOG
products live today, 245 Steam products sold only in the past); 6 Steam rows replace a `from` before Steam existed;
5 replace an undated delisting; 5 GOG rows are on releases whose rows cite another GOG product. No row repeats a
period another source has: new periods are cut by every other source's intervals for the same (store, release).
`from_is_harvest_day` is never set: every `from` is a store date, a capture date or a raised release date.

## Rows removed from other sources (rule 4)

`pcstores/sells.csv`, 11 rows, each replaced here by a dated row (listed in `_state/pcstores.replaced.tsv`; `--prune`
removes them, also after a pcstores rerun brings them back):
- 5 undated delistings (`from` empty, `until` = our check day, read as "sold until 2026-12-07 since forever"): Gods
  (Steam 2018-12-03..2022-02-01), Saboteur! (2019-04-18..2022-09-12), Zyconix (2021-06-17..2022-12-06), Retro Classix:
  BreakThru (2021-06-24..2022-12-06), Duke Nukem 3D: Megaton Edition app 225140 (2013-09-25..2013-12-16, see gaps).
- 6 Valve rows whose `from` (appdetails' original release date, 1998-2001) predates Steam: Half-Life, Counter-Strike,
  Ricochet, Half-Life: Opposing Force, Half-Life: Blue Shift, Team Fortress Classic now start at Steam's launch.

## Store-match audit

`tests/test_store_match_audit.py` flagged 5 new high-risk rows (a same-title work came out later); each was read:
Death Rally (app 358270 "Death Rally (Classic)", 1996), Shadow Warrior (238070 "Shadow Warrior Classic (1997)"), Rise
of the Triad (358410 "Rise of the Triad: Dark War", 1994), Realms of Arkania: Blade of Destiny (267670 "... Classic",
1992): **ok**. The Black Hole (Q97275692, a 1982 game): Wikidata gives it app 1577350, a 2021 third-person shooter:
**wrong**, excluded in the harvester (`WRONG_IDS`). Verdicts: `store_match_reviewed.csv`; `tools/audit_store_match.py`
now also reads a source's own verdict file (separate commit). The audit tests pass.

## Spot checks (20 rows by hand; archived pages re-read 2026-12-08)

14 past periods (random, seed 11): every cited first and last capture was fetched and shows the game's page with a
purchase block, and the captures after the end show the page gone or are missing:
Cold Fear (2008-05-12..2017-01-09; 302 from 2017-01-10), Bookworm Adventures Deluxe (2008-09-13..2016-05-01; no later
capture), Football Manager 2010 (2009-08-20..2010-11-01; no later capture), Blacklight: Tango Down (2010-07-14..
2019-03-07; 302 from 2019-03-29), Dawn of Magic 2 (2010-06-08..2026-03-06), Face of Mankind (2014-06-10..2015-08-06),
Bio Menace (2014-05-05..2022-09-12; 2023-05-29 page says "no longer available"), Shattered Horizon (2009-11-04..
2014-08-06; 302 from 2014-09-25), BIT.TRIP FLUX (2014-06-05..2020-05-28; 2020-10-01 "no longer available"), Football
Manager 2012 (2011-09-23..2012-12-14), Audition Online (2015-06-03..2023-08-17; 2023-11-28 "no longer available"),
Total War: SHOGUN 2 (2011-01-23..2026-08-24; Steam now reports the app unlisted), Raven's Cry (2015-01-01..2015-06-20;
the first capture, 2014-08-31, was a pre-purchase page, so `from` is the release year; 302 from 2015-06-22),
Survarium (2015-04-02..2022-05-28; 302 from 2022-06-01).
6 live rows against the Steam store API: Rustler (2021-08-31), The Witch's House MV (raised to 2022-01-01 from
Steam's 2018-10-30 because the work's release year is 2022), ReStory (2026-08-06), Super Crate Box (2012-08-29,
free), Guild Wars (app 29720, 2025-12-03: the Reforged release), No Place for Bravery (2022-09-22): all match.
Also Alpha Protocol (delistedgames.com dates) and System Shock 2 (cited captures).

## Before / after (CLI, `--own pc`, stores built with and without this source)

| game, as of | before | after |
|---|---|---|
| Alpha Protocol, 2019-05-08 | no route | Steam (2010-06-01..2019-06-19) |
| Alpha Protocol, 2019-08-07 | no route | no route (right: delisted) |
| Alpha Protocol, 2025-01-01 | GOG | GOG, Steam (relisted 2024-06-27) |
| System Shock 2, 2014-01-01 | no route | Steam (2013-05-10..2025-10-10) |
| Cold Fear, 2012-06-01 | no route | Steam |
| Civilization V, 2015-01-01 | no route | Steam (from 2010-09-21) |
| Blacklight: Tango Down, 2015 / 2020 | none / none | Steam / none (gone 2019) |
| Shattered Horizon, 2012-01-01 | no route | Steam |
| Saboteur!, 2018-01-01 | Steam (undated row) | no route (Steam page from 2019-04-18) |
| Heroes of Might and Magic V, 2010-01-01 | no route | Steam (from 2008-05-12) |
| Cannon Fodder, 2010-06-01 | no route | GOG (from 2009-03-24) |
| Amnesia: The Dark Descent, 2012-01-01 | GOG | GOG, Steam |

## Known errors and gaps

- **Not checked on the Wayback Machine: 797 products** (608 Steam apps, 189 GOG products) that need it (gone today, or
  live with no Steam date) got no row. The Wayback Machine timed out from about 19:58 to 20:50 and the run was stopped
  twice by low memory on the PC, so they wait in `_state/run_log.json` (`report.error`); a rerun resumes from the
  cache. Among them: System Shock 2 on GOG (its classic page gave way to the 2025 remaster) and most GOG products no
  longer in the catalogue. No period was guessed for them.
- 19 products have no archived page that offers the game (closed MMOs such as TERA and Warhammer Online, Championship
  Manager 2007/2008/2010, pages never archived): no row.
- **`until` is a lower bound:** the day after the last archived page offering the game. With sparse captures the real
  delisting can be much later (Duke Nukem 3D: Megaton Edition has two captures, both 2013). Each row cites its capture.
- **Delist gaps inside live products** are found only from a dated delistedgames.com relisting or a hole in the
  captures that shows a redirect / 404. A gap seen only as 200 "no longer available" pages inside a live period is not
  searched (`--gaps` scans live apps for holes but was not run).
- Valve sets `steam_release_date` to the original date for its own 1998-2001 games (raised to Steam's launch).
- A delisted app with no Steam date starts on its first capture offering it, which can be late.
- GOG: a slug that now redirects to a live product no row sells is treated as still sold there (a rename).

Tests: `.venv/Scripts/python -I -m pytest -q tests`: 99 passed. `eval/iterate.py` on a store with this source:
212/215.

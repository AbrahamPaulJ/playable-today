# Legacy stores and dated delistings (harvest/legacy.py)

Run: 2026-12-08. Three classes of missing history, each fixed at the source level:

1. **Closed Nintendo stores.** The Wii Shop Channel (closed 2019-01-30), the Wii U eShop and the 3DS eShop (purchases
   ended 2023-03-27) had no data, so a question dated before a closure found no route. Stores `wii-shop`,
   `eshop-wiiu`, `eshop-3ds` (data/curated/services.yaml, with `closed`; no `sells_for`, so nothing is inferred for a
   release without a row here).
2. **Steam / GOG delistings dated only by our own check** (pcstores.py: `until` = 2026-12-07 for every game it found
   unsold), so the graph sold e.g. Sonic CD on Steam in mid-2022.
3. **Xbox 360 / original Xbox backward-compatible titles on the Microsoft Store**: undated delistings (`until` =
   msstore_bc.py's check day 2026-12-08, `from` empty) and titles not on sale today whose earlier sale was lost.

Every row's `source` names the page and says how the date was obtained. A date we only know as "gone by our check"
is never presented as an event: such rows carry `until_is_harvest_day = true`, which build.py turns into the
`until_is_harvest_day` flag on the SELLS edge (so the "delisted" saved query leaves them out).

Re-run: `python -I -m playable.harvest.legacy [--part nintendo|pc|xbox] [--prune]` (caches in data/raw/legacy/ and
data/raw/http/; per-part rows in data/sources/legacy/_state/, merged into the CSVs here). `--prune` removes from
pcstores/ and msstore_bc/ sells.csv exactly the rows replaced here (listed in `_state/*.replaced.tsv`).

## Files written

| file | rows |
|---|---|
| works.csv | 349 |
| releases.csv | 1100 |
| release_of.csv | 1100 |
| runs_on.csv | 1100 |
| sells.csv | 1138 |
| not_listed.csv | 1 |

## Part 1: closed Nintendo stores (Virtual Console, Wii on Wii U, WiiWare)

- `List of Virtual Console games for Wii`: https://en.wikipedia.org/w/index.php?title=List_of_Virtual_Console_games_for_Wii&oldid=1387590508
- `List of Virtual Console games for Wii U`: https://en.wikipedia.org/w/index.php?title=List_of_Virtual_Console_games_for_Wii_U&oldid=1387518888
- `List of Virtual Console games for Nintendo 3DS`: https://en.wikipedia.org/w/index.php?title=List_of_Virtual_Console_games_for_Nintendo_3DS&oldid=1389996911
- `List of Wii games on Wii U eShop`: https://en.wikipedia.org/w/index.php?title=List_of_Wii_games_on_Wii_U_eShop&oldid=1386172081
- `List of WiiWare games`: https://en.wikipedia.org/w/index.php?title=List_of_WiiWare_games&oldid=1389438842

| count | what |
|---|---|
| 190 | List of Virtual Console games for Nintendo 3DS: matched to a work |
| 112 | List of Virtual Console games for Nintendo 3DS: no North American date (unreleased there) |
| 1 | List of Virtual Console games for Nintendo 3DS: promotional only, never sold (footnote) |
| 191 | List of Virtual Console games for Nintendo 3DS: rows with a North American release |
| 3 | List of Virtual Console games for Nintendo 3DS: section of an article -> wp: key |
| 9 | List of Virtual Console games for Nintendo 3DS: series/pair link resolved to the same-name game |
| 10 | List of Virtual Console games for Nintendo 3DS: table 'Game Boy Advance' has no North American column, skipped |
| 4 | List of Virtual Console games for Nintendo 3DS: table 'PC Engine' has no North American column, skipped |
| 1 | List of Virtual Console games for Nintendo 3DS: unmatched (linked item is not a video game or compilation) |
| 311 | List of Virtual Console games for Wii U: matched to a work |
| 171 | List of Virtual Console games for Wii U: no North American date (unreleased there) |
| 312 | List of Virtual Console games for Wii U: rows with a North American release |
| 12 | List of Virtual Console games for Wii U: section of an article -> wp: key |
| 5 | List of Virtual Console games for Wii U: series/pair link resolved to the same-name game |
| 23 | List of Virtual Console games for Wii U: table 'MSX' has no North American column, skipped |
| 1 | List of Virtual Console games for Wii U: unmatched (no single link in the title cell) |
| 424 | List of Virtual Console games for Wii: matched to a work |
| 303 | List of Virtual Console games for Wii: no North American date (unreleased there) |
| 425 | List of Virtual Console games for Wii: rows with a North American release |
| 6 | List of Virtual Console games for Wii: section of an article -> wp: key |
| 2 | List of Virtual Console games for Wii: series/pair link resolved to the same-name game |
| 15 | List of Virtual Console games for Wii: table 'MSX' has no North American column, skipped |
| 1 | List of Virtual Console games for Wii: unmatched (linked item is not a video game or compilation) |
| 30 | List of Wii games on Wii U eShop: matched to a work |
| 5 | List of Wii games on Wii U eShop: no North American date (unreleased there) |
| 30 | List of Wii games on Wii U eShop: rows with a North American release |
| 188 | List of WiiWare games: matched to a work |
| 78 | List of WiiWare games: not released in North America |
| 314 | List of WiiWare games: rows with a North American release |
| 15 | List of WiiWare games: section of an article -> wp: key |
| 2 | List of WiiWare games: series/pair link resolved to the same-name game |
| 21 | List of WiiWare games: table 'Released applications' skipped (applications or discs) |
| 43 | List of WiiWare games: table 'Released games on disc' skipped (applications or discs) |
| 6 | List of WiiWare games: unmatched (linked item is not a video game or compilation) |
| 119 | List of WiiWare games: unmatched (no single link in the title cell) |
| 1 | List of WiiWare games: unmatched (red link) |
| 46 | listing periods ended by a delisting footnote |
| 12 | products: existing release sold (wiiware, wii-shop) |
| 186 | products: new release (vc, eshop-3ds) |
| 302 | products: new release (vc, eshop-wiiu) |
| 412 | products: new release (vc, wii-shop) |
| 30 | products: new release (wii-on-wiiu, eshop-wiiu) |
| 170 | products: new release (wiiware, wii-shop) |
| 31 | same game twice in one store (kept the first row) |

Unmatched rows: 129 (no work; nothing written). First 40:

- Virtual Console games for Wii | SNES | Super Bonk | linked item is not a video game or compilation
- Virtual Console games for Wii U | TurboGrafx-16 | Image Fight II | no single link in the title cell
- Virtual Console games for Nintendo 3DS | Game Boy Color | Legend of the River King 2 | linked item is not a video game or compilation
- WiiWare games | Released games | "Aha! I Found It!" Hidden Object Game | no single link in the title cell
- WiiWare games | Released games | "Aha! I Got It!" Escape Game | no single link in the title cell
- WiiWare games | Released games | 5 Arcade Gems | no single link in the title cell
- WiiWare games | Released games | 5-in-1 Solitaire | no single link in the title cell
- WiiWare games | Released games | Adventure on Lost Island: Hidden Object Game | no single link in the title cell
- WiiWare games | Released games | ANIMA: Ark of Sinners | no single link in the title cell
- WiiWare games | Released games | Arcade Essentials | no single link in the title cell
- WiiWare games | Released games | Arcade Sports | no single link in the title cell
- WiiWare games | Released games | Around the World | no single link in the title cell
- WiiWare games | Released games | Astro Bugz Revenge | no single link in the title cell
- WiiWare games | Released games | Aya and the Cubes of Light | no single link in the title cell
- WiiWare games | Released games | Big Bass Arcade | no single link in the title cell
- WiiWare games | Released games | Big Town Shoot Out | no single link in the title cell
- WiiWare games | Released games | Bingo Party Deluxe | no single link in the title cell
- WiiWare games | Released games | bittos+ | no single link in the title cell
- WiiWare games | Released games | Blood Beach | no single link in the title cell
- WiiWare games | Released games | Bloons | linked item is not a video game or compilation
- WiiWare games | Released games | Bobby Carrot Forever | linked item is not a video game or compilation
- WiiWare games | Released games | Brain Drain | no single link in the title cell
- WiiWare games | Released games | Burn the Rope | no single link in the title cell
- WiiWare games | Released games | Bust-a-Move Plus! 'NA' | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Big Ben Burglary | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Case of the Crumbling Cathedral | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Great Gateway Grab | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Island of Diamonds | no single link in the title cell
- WiiWare games | Released games | Carmen Sandiego Adventures in Math: The Lady Liberty Larceny | no single link in the title cell
- WiiWare games | Released games | Carnival King | no single link in the title cell
- WiiWare games | Released games | Chess Challenge! | no single link in the title cell
- WiiWare games | Released games | Cocoto Fishing Master | linked item is not a video game or compilation
- WiiWare games | Released games | Copter Crisis | no single link in the title cell
- WiiWare games | Released games | Cruise Party | no single link in the title cell
- WiiWare games | Released games | Dart Rage | no single link in the title cell
- WiiWare games | Released games | Deer Captor | no single link in the title cell
- WiiWare games | Released games | Derby Dogs | no single link in the title cell
- WiiWare games | Released games | Diatomic | no single link in the title cell
- WiiWare games | Released games | Doc Clock: The Toasted Sandwich of Time | no single link in the title cell
- WiiWare games | Released games | Doc Louis's Punch-Out!! (Club Nintendo reward in North America) | no single link in the title cell


## Part 3: Xbox 360 / original Xbox backward compatibility on the Microsoft Store

Backward-compatibility dates come from `data/checklists/ms-store-bc.csv` (xbox.py: the enwiki list 'List of backward-compatible games for Xbox One and Series X/S', revision 1387832471, date added per title); the `bc` RUNS_ON rows in data/sources/xbox/ already start on that date, and titles on sale today already have `from` = that date (msstore_bc). Fixed here:

| count | what |
|---|---|
| 11 | harvest-day delisting: date still unknown (flagged until_is_harvest_day) |
| 1 | harvest-day delisting: dated by delistedgames.com |
| 1 | harvest-day delisting: delisted on or before its BC date (row removed, never sold as BC) |
| 53 | not listed today, list format 'Disc Only': skipped (never sold digitally) |
| 5 | not listed today, list format 'Removed from store': no dated Xbox delisting found |
| 2 | not listed today, list format 'XBLA (Delisted)': delisted on or before its BC date (never sold as backward compatible) |
| 33 | not listed today, list format 'XBLA (Delisted)': no dated Xbox delisting found |
| 6 | not listed today, list format 'XBLA (Delisted)': sold from the BC date to a dated delisting |
| 13 | not listed today, list format 'XBLA': no dated Xbox delisting found |
| 1 | not listed today, list format 'XBLA': sold from the BC date to a dated delisting |
| 29 | not listed today, list format 'blank': no dated Xbox delisting found |

| release | title | how | from | until | evidence |
|---|---|---|---|---|---|
| Q4687629@xbox360 | Aegis Wing | unknown (flagged) | 2016-01-21 | 2026-12-08 |  |
| Q20874475@xbox360 | Blood of the Werewolf | unknown (flagged) | 2015-11-12 | 2026-12-08 |  |
| Q1046574@xbox360 | Golden Axe | removed: delisted before BC | 2015-11-12 | 2012-05-30 | https://delistedgames.com/golden-axe/ |
| local:jeremy-mcgrath-s-offroad@xbox360 | Jeremy McGrath's Offroad | unknown (flagged) | 2016-01-21 | 2026-12-08 |  |
| Q6773079@xbox360 | Mars: War Logs | unknown (flagged) | 2016-06-30 | 2026-12-08 |  |
| Q18880898@xbox360 | Phantom Breaker: Battle Grounds | unknown (flagged) | 2015-11-12 | 2026-12-08 |  |
| Q4047672@xbox360 | Puzzle Quest 2 | unknown (flagged) | 2016-10-04 | 2026-12-08 |  |
| Q4047674@xbox360 | Puzzle Quest: Galactrix | unknown (flagged) | 2016-10-04 | 2026-12-08 |  |
| Q4918670@xbox360 | Runner2 | unknown (flagged) | 2016-05-05 | 2026-12-08 |  |
| Q2468410@xbox360 | Shinobi | unknown (flagged) | 2017-05-23 | 2026-12-08 |  |
| Q2270653@xbox360 | Sonic the Fighters | unknown (flagged) | 2016-04-12 | 2026-12-08 |  |
| Q7800668@xbox360 | Ticket to Ride | unknown (flagged) | 2015-12-17 | 2026-12-08 |  |
| Q2270739@xbox360 | Triggerheart Exelica | delistedgames | 2016-07-28 | 2023-08-31 | https://delistedgames.com/triggerheart-exelica/ |
| Q4927533@xbox360 | BloodRayne: Betrayal | delistedgames (not listed today) | 2015-11-12 | 2021-09-01 | https://delistedgames.com/bloodrayne-betrayal/ |
| Q6730531@xbox360 | Magic: The Gathering - Duels of the Planeswalkers 2013 | delistedgames (not listed today) | 2018-01-18 | 2021-09-01 | https://delistedgames.com/magic-the-gathering-duels-of-the-planeswalkers-2013/ |
| Q16267595@xbox360 | Magic: The Gathering – Duels of the Planeswalkers 2014 | delistedgames (not listed today) | 2018-01-18 | 2021-09-01 | https://delistedgames.com/magic-2014-duels-of-the-planeswalkers/ |
| Q3852007@xbox360 | Matt Hazard: Blood Bath and Beyond | delistedgames (not listed today) | 2017-05-23 | 2025-09-26 | https://delistedgames.com/matt-hazard-blood-bath-and-beyond/ |
| Q1060715@xbox360 | Soulcalibur | delistedgames (not listed today) | 2016-01-21 | 2022-02-14 | https://delistedgames.com/soulcalibur/ |
| Q2366086@xbox360 | Toy Soldiers | delistedgames (not listed today) | 2015-11-12 | 2020-10-01 | https://delistedgames.com/toy-soldiers/ |
| Q3536020@xbox360 | Toy Soldiers: Cold War | delistedgames (not listed today) | 2015-11-12 | 2020-10-01 | https://delistedgames.com/toy-soldiers-cold-war/ |

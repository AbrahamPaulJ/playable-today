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


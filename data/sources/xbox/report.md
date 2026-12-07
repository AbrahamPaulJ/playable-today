# Xbox harvester report (2026-12-07)

## Backward compatibility (enwiki)

- `List of backward-compatible games for Xbox One and Series X/S` revision 1387832471: https://en.wikipedia.org/w/index.php?title=List_of_backward-compatible_games_for_Xbox_One_and_Series_X/S&oldid=1387832471
- `List of Xbox games compatible with Xbox 360` revision 1389720192: https://en.wikipedia.org/w/index.php?title=List_of_Xbox_games_compatible_with_Xbox_360&oldid=1389720192

| table | rows read |
|---|---|
| Xbox 360 titles on Xbox One/Series | 632 |
| Original Xbox titles on Xbox One/Series | 63 |
| Original Xbox titles on Xbox 360 | 467 |

| file | rows written |
|---|---|
| works.csv | 1083 |
| releases.csv | 1089 |
| release_of.csv | 1089 |
| runs_on.csv | 2936 |
| data/checklists/ms-store-bc.csv (store check input) | 684 |

Skipped (no row written):

- 2 × Original Xbox titles on Xbox 360: duplicate of an earlier row for the same work
- 1 × Original Xbox titles on Xbox 360: empty title cell
- 1 × Original Xbox titles on Xbox 360: link resolves to a non-game item (Q21484471)
- 2 × Original Xbox titles on Xbox 360: link resolves to a non-game item (Q63183159)
- 7 × Original Xbox titles on Xbox 360: link resolves to a non-game item (Q7058673)
- 2 × Original Xbox titles on Xbox One/Series: list says 'Not backwards compatible' (disc downloads the 360 version)
- 1 × Xbox 360 titles on Xbox One/Series: duplicate of an earlier row for the same work
- 1 × Xbox 360 titles on Xbox One/Series: link resolves to a non-game item (Q13406463)
- 1 × Xbox 360 titles on Xbox One/Series: link resolves to a non-game item (Q142714)
- 1 × Xbox 360 titles on Xbox One/Series: link resolves to a non-game item (Q21484471)
- 1 × Xbox 360 titles on Xbox One/Series: link resolves to a non-game item (Q5398426)
- 4 × Xbox 360 titles on Xbox One/Series: link resolves to a non-game item (Q7058673)

Kept, with a note:

- 74 × 360: list format 'Disc Only' -> ms-store-bc checklist (store listing checked by msstore_bc.py)
- 62 × 360: list format 'XBLA (Delisted)' -> ms-store-bc checklist (store listing checked by msstore_bc.py)
- 255 × 360: list format 'XBLA' -> ms-store-bc checklist (store listing checked by msstore_bc.py)
- 232 × 360: list format 'blank' -> ms-store-bc checklist (store listing checked by msstore_bc.py)
- 2 × OG Xbox on 360: region-limited (J), kept
- 6 × OG Xbox on 360: region-limited (NA PAL), kept
- 30 × OG Xbox on 360: region-limited (NA), kept
- 2 × OG Xbox on 360: region-limited (PAL), kept
- 25 × OG Xbox: 'Available on PC' (digital copy, Play Anywhere) -> runs_on pc bc
- 8 × OG Xbox: list format 'Removed from store' -> ms-store-bc checklist (store listing checked by msstore_bc.py)
- 53 × OG Xbox: list format 'blank' -> ms-store-bc checklist (store listing checked by msstore_bc.py)
- 2 × Original Xbox titles on Xbox 360: PAL edition not compatible (other editions are), kept
- 48 × display title differs from the linked article (edition/remaster row)
- 35 × section link / no item -> wp: key
- 2 × title cell with several links (first link used)
- 28 × unlinked title -> local: key

## Game Pass (live feed)

Fetched 2026-12-07 from `https://catalog.gamepass.com/sigls/v3` (lists wired in https://www.xbox.com/en-US/xbox-game-pass/games) and `https://displaycatalog.mp.microsoft.com/v7.0/products`.

| service | list id | platform | products |
|---|---|---|---|
| gamepass-ultimate | 97c6c862-d28a-4907-a3d5-c401f2296a53 | console | 622 |
| gamepass-ultimate | 97c6c862-d28a-4907-a3d5-c401f2296a53 | pc | 598 |
| gamepass-premium | 09a72c0d-c466-426a-9580-b78955d8173a | console | 423 |
| gamepass-premium | 09a72c0d-c466-426a-9580-b78955d8173a | pc | 401 |
| gamepass-essential | 34031711-5a70-4196-bab7-45757dc2294e | console | 97 |
| gamepass-essential | 34031711-5a70-4196-bab7-45757dc2294e | pc | 85 |
| pc-gamepass | 609d944c-d395-4c0a-9ea4-e9f39b52c1ad | pc | 558 |

Unique products: 900. Work keys by method: P5885 366, enwiki title + Wikidata checks 261, local: key (no safe match) 269, BC product matched by exact BC-list title 19.

| file | rows written |
|---|---|
| works.csv | 728 |
| releases.csv | 1152 |
| release_of.csv | 1152 |
| runs_on.csv | 1496 |
| offers.csv | 2767 |

Skipped:

- 7 × console product older than the Xbox One with no match in the BC list
- 4 × product id maps to several Wikidata items
- 58 console offers point at an Xbox 360 / Xbox BC release from part 1 (product older than the Xbox One)
- old console products with no BC-list match: Banjo Kazooie: N n B; Plants vs. Zombies; Viva Piñata: TIP

Diff against the previous offers.csv: 0 added, 0 removed.

## Must-pass checks

- Fable (2004, original Xbox) on xboxone/xboxseries: PASS
  - `Q944752@xbox` "Fable": bc on xbox360
  - `Q944752@xbox360` "Fable Anniversary": bc on xboxone from 2017-10-05, xboxseries from 2020-11-10
  - The original Xbox release of Fable is not on the enwiki Xbox One/Series list (original Xbox table), so it has no xboxone/xboxseries row. The work is playable on xboxone/xboxseries through the Xbox 360 release Fable Anniversary (bc), and the original Xbox release runs on an Xbox 360 (bc). PASS here means the work, not the original Xbox disc.
- Red Dead Redemption (Xbox 360) on xboxone/xboxseries: PASS
  - `Q548203@xbox360` "Red Dead Redemption": bc on xboxone from 2016-07-08, xboxseries from 2020-11-10

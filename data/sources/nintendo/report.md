# Nintendo harvester report

Generated 2026-12-06 by `python -m playable.harvest.nintendo`.

## Sources
- enwiki [[Nintendo Classics]] revision 1387538380: https://en.wikipedia.org/w/index.php?title=Nintendo_Classics&oldid=1387538380
- Tiers checked on https://www.nintendo.com/us/online/nintendo-switch-online/classic-games/ (FAQ: base = NES, Super NES, Game Boy; Expansion Pack adds Game Boy Advance, Nintendo 64, Virtual Boy, SEGA Genesis and GameCube, GameCube exclusive to Nintendo Switch 2), https://www.nintendo.com/us/switch/online/ and https://www.nintendo.com/us/online/nintendo-switch-online/.
- Switch 2 backward compatibility: https://www.nintendo.com/us/gaming-systems/switch-2/transfer-guide/compatible-games/

## Must-pass checks
- PASS: F-Zero GX (Q1940315) in nso-gamecube with add date (from 2025-06-05)
- PASS: Super Mario Sunshine (Q639955) in nso-gamecube (Aug 2026) (from 2026-08-13)
- PASS: Super Mario Sunshine in 3D All-Stars, sold 2020-09-18..2021-03-31 (Q98844677: sold 2020-09-18..2021-03-31)

## Rows written
- `works.csv`: 383
- `releases.csv`: 383
- `release_of.csv`: 386
- `derived.csv`: 2
- `runs_on.csv`: 20
- `offers.csv`: 363
- `sells.csv`: 20

## Nintendo Classics tables
Rows read per table:
- List of NES games on Nintendo Classics: 119
- List of SNES games on Nintendo Classics: 93
- List of Game Boy and Game Boy Color games on Nintendo Classics: 53
- List of Nintendo 64 games on Nintendo Classics: 45
- List of Sega Genesis / Mega Drive games on Nintendo Classics: 51
- List of Game Boy Advance games on Nintendo Classics: 36
- List of GameCube games on Nintendo Classics: 13
- List of Virtual Boy games on Nintendo Classics: 17
- total: 427
- kept (written as offers, before merging duplicates): 367
- releases/offers per service: {'nso': 210, 'nso-expansion': 141, 'nso-gamecube': 12}
- offers whose add date is after 2026-12-06: 0

Skipped or noted, by reason (`(written)` = written with a weaker key, not skipped):
- (written) link points into a section: wp: key: 3
- (written) linked item is a series, not a game: local: key: 4
- (written) no wiki link: local: key: 1
- (written) redirect into a section: wp: key: 7
- SP variant (not a separate game): 27
- duplicate (service, work) merged: 4
- no add date (TBA): 1
- not offered in NA/PAL (Japan only): 32

## Switch remasters, remakes, ports and compilations
- listed: 23, written: 20
- skipped by reason: {'original links to a series item': 1, 'compilation without its own article/QID': 1, 'product has no enwiki article': 1}
  - Famicom Detective Club: The Missing Heir: ['Famicom Detective Club: The Missing Heir'] resolve to a series item
  - Pikmin 1+2: compilation without its own article (lands on [[Pikmin]]#Pikmin 1+2); no release key
  - Super Mario Galaxy + Super Mario Galaxy 2: no enwiki article

## Caveats
- Add dates are the table's dates (worldwide launch dates; some N64 rows use the Japanese date, as the page notes). Japan-only rows are skipped because the data model has no region.
- SP variants (special save-state versions) are not separate games and are skipped.
- Virtual Boy titles also need the Virtual Boy accessory (official page).
- The Wikipedia lists say "including the following"; a title missing there is missing here.
- Remasters without their own Wikidata item use `<original QID>@switch` as release key and `release_of` direct to the original work.

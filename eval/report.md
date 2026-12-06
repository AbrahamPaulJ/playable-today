# Evaluation against the VGHF / SPN survey

Survey labels are as of **2023-04-15**; we replay the graph as of that date for an owner of every
then-current console and every subscription tier, and ask: is there any legal way to get this game?
2764 of 4173 labelled games map to a Wikidata item in our graph and are evaluated.

## Headline: whole-game sheets (Historical games + PlayStation 2, n = 1200)

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 61% | 87% | 137 | 20 | 87 | 956 |
| **Graph walk** (checked routes; same-game links only, remakes excluded) | 76% | 87% | 170 | 25 | 54 | 951 |
| Graph walk, without listings delisted at an unknown date | 71% | 91% | 160 | 16 | 64 | 960 |
| Graph walk + console listings not checked | 76% | 86% | 170 | 27 | 54 | 949 |

## All sheets

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 48% | 66% | 157 | 82 | 168 | 2357 |
| **Graph walk** (checked routes; same-game links only, remakes excluded) | 75% | 64% | 244 | 136 | 81 | 2303 |
| Graph walk, without listings delisted at an unknown date | 71% | 66% | 230 | 119 | 95 | 2320 |
| Graph walk + console listings not checked | 75% | 64% | 244 | 138 | 81 | 2301 |

## Survey-available games found only through a hop

- subscription: 56
- compilation: 27
- derived:remaster: 4
- emulated re-release: 1

## By sheet

| Sheet | n | Direct recall | Graph recall | Graph precision |
|---|---|---|---|---|
| Commodore 64 | 227 | 21% | 57% | 35% |
| Game Boy | 399 | 14% | 68% | 23% |
| Game Boy Advance | 623 | 20% | 80% | 62% |
| Game Boy Color | 315 | 30% | 70% | 27% |
| Historical games | 834 | 61% | 76% | 88% |
| PlayStation 2 | 366 | 63% | 76% | 83% |

## Came back since the survey: 26 on the whole-game sheets

(87 more on the platform sheets, where a route may be a different version of the game.)

- Mario Clash (Historical games): subscription
- Rally Cross (Historical games): emulated re-release, subscription
- Dropship: United Peace Force (Historical games): emulated re-release
- Whomp 'Em (Historical games): subscription
- Metal Gear (Historical games): compilation
- Command & Conquer: Renegade (Historical games): direct
- Star Wars: The Empire Strikes Back (Historical games): subscription
- Fire Fighter (Historical games): subscription
- Wargame Construction Set III: Age of Rifles 1846-1905 (Historical games): direct
- Arthur's Birthday (Historical games): direct
- Paper Airplane Chase (Historical games): direct
- Daxter (Historical games): direct
- Zapper: One Wicked Cricket! (Historical games): direct
- SoulCalibur: Broken Destiny (Historical games): emulated re-release, subscription
- Batty Builders (Historical games): subscription
- Army Moves (Historical games): subscription
- Las Vegas Poker & Blackjack (Historical games): subscription
- Sorcerian (Historical games): direct
- Revenge of the 'Gator (Historical games): subscription
- Jak and Daxter: The Lost Frontier (PlayStation 2): direct
- SoulCalibur II (PlayStation 2): subscription
- Dokapon Kingdom (PlayStation 2): direct
- Pac-Man World 2 (PlayStation 2): derived:remaster
- Dynasty Warriors 3 (PlayStation 2): derived:remaster
- Syphon Filter: Logan's Shadow (PlayStation 2): direct
- Ghosthunter (PlayStation 2): emulated re-release, subscription
- Defender of the Crown (Commodore 64): derived:remaster
- Mercs (Commodore 64): subscription
- Medieval Lords: Soldier Kings of Europe (Commodore 64): direct
- Beamrider (Commodore 64): subscription
- River Raid (Commodore 64): subscription
- Weird Dreams (Commodore 64): direct, subscription
- Space Shuttle: A Journey into Space (Commodore 64): subscription
- Butcher Hill (Commodore 64): subscription
- Metal Gear (Commodore 64): compilation
- Alleyway (Game Boy): subscription

## Where the graph disagrees with the survey

- Graph says available, survey says not: 136 (listed in results.json)
- Survey says available, graph finds nothing: 81 (listed in results.json)

## Caveats

- **Platform sheets measure version conflation.** The Game Boy, Game Boy Color, Game Boy Advance and Commodore 64
  sheets ask whether *that platform's version* is available. Wikidata keeps one item for every version of a game
  (Donkey Kong Country on SNES and on GBA are one item), so the SNES original on Nintendo Switch Online counts
  for the GBA port. That is why their precision is low; the headline uses the whole-game sheets.
- Store listings without a known start date are treated as on sale since forever; delistings that no source
  dates are invisible before the day we checked, so the 2023 replay can overstate availability. Steam/GOG
  listings we found delisted, with no date, are shown with and without.
- Games whose MobyGames ID has no Wikidata item, or whose item is not in the graph, are not evaluated.
- The survey records one route per available game; we only check that some route exists.

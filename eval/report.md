# Evaluation against the VGHF / SPN survey

Survey labels are as of **2023-04-15**; we replay the graph as of that date for an owner of every
then-current console and every subscription tier, and ask: is there any legal way to get this game?
2764 of 4173 labelled games map to a Wikidata item in our graph and are evaluated.

## Headline: whole-game sheets (Historical games + PlayStation 2, n = 1200)

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 65% | 88% | 145 | 19 | 79 | 957 |
| **Graph walk** (checked routes; same-game links only, remakes excluded) | 79% | 88% | 176 | 24 | 48 | 952 |
| Graph walk, without listings delisted at an unknown date | 74% | 92% | 166 | 15 | 58 | 961 |
| Graph walk + console listings not checked | 79% | 86% | 177 | 28 | 47 | 948 |

## All sheets

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 55% | 66% | 179 | 93 | 146 | 2346 |
| **Graph walk** (checked routes; same-game links only, remakes excluded) | 78% | 64% | 252 | 140 | 73 | 2299 |
| Graph walk, without listings delisted at an unknown date | 74% | 66% | 239 | 123 | 86 | 2316 |
| Graph walk + console listings not checked | 78% | 63% | 253 | 148 | 72 | 2291 |

## Survey-available games found only through a hop

- subscription: 45
- compilation: 24
- derived:remaster: 4
- derived:remake: 1
- emulated re-release: 1

## By sheet

| Sheet | n | Direct recall | Graph recall | Graph precision |
|---|---|---|---|---|
| Commodore 64 | 227 | 21% | 57% | 32% |
| Game Boy | 399 | 14% | 68% | 22% |
| Game Boy Advance | 623 | 45% | 84% | 62% |
| Game Boy Color | 315 | 30% | 70% | 28% |
| Historical games | 834 | 65% | 79% | 89% |
| PlayStation 2 | 366 | 63% | 78% | 86% |

## Came back since the survey: 27 on the whole-game sheets

(84 more on the platform sheets, where a route may be a different version of the game.)

- Mario Clash (Historical games): subscription
- Rally Cross (Historical games): emulated re-release, subscription
- Lady Bug (Historical games): direct
- Dropship: United Peace Force (Historical games): emulated re-release
- Whomp 'Em (Historical games): subscription
- Metal Gear (Historical games): compilation
- Command & Conquer: Renegade (Historical games): direct
- Star Wars: The Empire Strikes Back (Historical games): subscription
- Fire Fighter (Historical games): subscription
- Wargame Construction Set III: Age of Rifles 1846-1905 (Historical games): direct
- Arthur's Birthday (Historical games): direct
- Ninja Emaki (Historical games): direct
- Roc 'N Rope (Historical games): direct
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
- Dynasty Warriors 3 (PlayStation 2): derived:remaster
- Syphon Filter: Logan's Shadow (PlayStation 2): direct
- Ghosthunter (PlayStation 2): emulated re-release, subscription
- Defender of the Crown (Commodore 64): derived:remaster
- Mercs (Commodore 64): subscription
- Medieval Lords: Soldier Kings of Europe (Commodore 64): direct
- Pole Position (Commodore 64): direct
- Beamrider (Commodore 64): subscription
- River Raid (Commodore 64): subscription
- Weird Dreams (Commodore 64): direct, subscription
- Space Shuttle: A Journey into Space (Commodore 64): subscription
- Butcher Hill (Commodore 64): subscription
- Metal Gear (Commodore 64): compilation

## Where the graph disagrees with the survey

- Graph says available, survey says not: 140 (listed in results.json)
- Survey says available, graph finds nothing: 73 (listed in results.json)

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

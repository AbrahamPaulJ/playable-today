# Evaluation against the VGHF / SPN survey

Survey labels are as of **2023-04-15**; we replay the graph as of that date for an owner of every
then-current console and every subscription tier, and ask: is there any legal way to get this game?
2764 of 4173 labelled games map to a Wikidata item in our graph and are evaluated.

## Headline: whole-game sheets (Historical games + PlayStation 2, n = 1200)

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 61% | 87% | 137 | 20 | 87 | 956 |
| **Graph walk** (checked routes, remakes excluded) | 78% | 86% | 175 | 28 | 49 | 948 |
| Graph walk, without listings delisted at an unknown date | 73% | 90% | 164 | 19 | 60 | 957 |
| Graph walk + console listings not checked | 79% | 86% | 177 | 30 | 47 | 946 |

## All sheets

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 48% | 66% | 157 | 82 | 168 | 2357 |
| **Graph walk** (checked routes, remakes excluded) | 77% | 63% | 250 | 146 | 75 | 2293 |
| Graph walk, without listings delisted at an unknown date | 72% | 65% | 235 | 129 | 90 | 2310 |
| Graph walk + console listings not checked | 78% | 63% | 253 | 150 | 72 | 2289 |

## Survey-available games found only through a hop

- subscription: 57
- compilation: 27
- derived:derivative: 6
- derived:remaster: 4
- emulated re-release: 1

## By sheet

| Sheet | n | Direct recall | Graph recall | Graph precision |
|---|---|---|---|---|
| Commodore 64 | 227 | 21% | 57% | 33% |
| Game Boy | 399 | 14% | 73% | 24% |
| Game Boy Advance | 623 | 20% | 80% | 59% |
| Game Boy Color | 315 | 30% | 70% | 26% |
| Historical games | 834 | 61% | 77% | 87% |
| PlayStation 2 | 366 | 63% | 83% | 83% |

## Came back since the survey (122)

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
- Amplitude (Historical games): derived:remake
- Paper Airplane Chase (Historical games): direct
- Daxter (Historical games): direct
- Zapper: One Wicked Cricket! (Historical games): direct
- SoulCalibur: Broken Destiny (Historical games): emulated re-release, subscription
- Batty Builders (Historical games): subscription
- Army Moves (Historical games): subscription
- Yakuza (Historical games): derived:derivative
- Las Vegas Poker & Blackjack (Historical games): subscription
- Sorcerian (Historical games): direct
- Revenge of the 'Gator (Historical games): subscription
- Wizardry: Proving Grounds of the Mad Overlord (Commodore 64): derived:remake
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
- Balloon Kid (Game Boy): subscription
- Battletoads / Double Dragon (Game Boy): subscription
- Bionic Commando (Game Boy): subscription
- Captain America and the Avengers (Game Boy): compilation
- Castlevania Legends (Game Boy): subscription
- Disney's Toy Story (Game Boy): compilation
- Donkey Kong (Game Boy): subscription
- Donkey Kong Land (Game Boy): subscription

## Where the graph disagrees with the survey

- Graph says available, survey says not: 146 (listed in results.json)
- Survey says available, graph finds nothing: 75 (listed in results.json)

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

# Evaluation against the VGHF / SPN survey

Survey labels are as of **2023-04-15**. 2764 of 4173 labelled games map to a
Wikidata item in our graph and are evaluated. The owner owns every then-current console and every subscription tier.

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 43% | 67% | 140 | 70 | 185 | 2369 |
| Graph walk (checked routes, remakes excluded) | 72% | 65% | 233 | 125 | 92 | 2314 |
| Graph walk + console listings not checked | 79% | 61% | 256 | 166 | 69 | 2273 |

## Survey-available games found only through a hop

- subscription: 62
- compilation: 23
- emulated re-release: 6
- derived:remaster: 5
- derived:derivative: 2

## By sheet

| Sheet | n | Direct recall | Graph recall | Graph precision |
|---|---|---|---|---|
| Commodore 64 | 227 | 21% | 57% | 35% |
| Game Boy | 399 | 14% | 73% | 28% |
| Game Boy Advance | 623 | 18% | 75% | 61% |
| Game Boy Color | 315 | 20% | 60% | 25% |
| Historical games | 834 | 54% | 71% | 89% |
| PlayStation 2 | 366 | 54% | 76% | 81% |

## Came back since the survey (117)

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
- Zapper: One Wicked Cricket! (Historical games): direct
- SoulCalibur: Broken Destiny (Historical games): emulated re-release, subscription
- Batty Builders (Historical games): subscription
- Army Moves (Historical games): subscription
- Las Vegas Poker & Blackjack (Historical games): subscription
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
- Avenging Spirit (Game Boy): subscription
- Balloon Kid (Game Boy): subscription
- Battletoads / Double Dragon (Game Boy): subscription
- Bionic Commando (Game Boy): subscription
- Captain America and the Avengers (Game Boy): compilation
- Castlevania Legends (Game Boy): subscription
- Disney's Toy Story (Game Boy): compilation
- Donkey Kong (Game Boy): subscription
- Donkey Kong Land (Game Boy): subscription
- Donkey Kong Land 2 (Game Boy): subscription
- Donkey Kong Land III (Game Boy): subscription
- Golf (Game Boy): subscription
- Gradius: The Interstellar Assault (Game Boy): subscription

## Where the graph disagrees with the survey

- Graph says available, survey says not: 125 (listed in results.json)
- Survey says available, graph finds nothing: 92 (listed in results.json)

## Caveats

- Store listings without a known start date are treated as on sale since forever; delistings before 2023 that
  no source dates are invisible, so the 2023 replay can overstate availability.
- Games whose MobyGames ID has no Wikidata item, or whose item is not in the graph, are not evaluated.
- The survey records one route per available game; we only check that some route exists.

# Evaluation against the VGHF / SPN survey

Survey labels are as of **2023-04-15**; we replay the graph as of that date for an owner of every
then-current console and every subscription tier, and ask: is there any legal way to get this game?
2765 of 4173 labelled games map to a Wikidata item in our graph and are evaluated.

## Headline: whole-game sheets (Historical games + PlayStation 2, n = 1200)

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 66% | 91% | 147 | 15 | 77 | 961 |
| **Graph walk** (checked routes; same-game links only, remakes excluded) | 83% | 90% | 186 | 21 | 38 | 955 |
| Graph walk, without listings delisted at an unknown date | 83% | 91% | 185 | 18 | 39 | 958 |
| Graph walk + console listings not checked | 85% | 89% | 190 | 24 | 34 | 952 |

## All sheets

| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |
|---|---|---|---|---|---|---|
| Direct lookup (the game sold as itself) | 55% | 66% | 180 | 93 | 145 | 2347 |
| **Graph walk** (checked routes; same-game links only, remakes excluded) | 82% | 63% | 266 | 158 | 59 | 2282 |
| Graph walk, without listings delisted at an unknown date | 82% | 64% | 265 | 151 | 60 | 2289 |
| Graph walk + console listings not checked | 83% | 62% | 270 | 166 | 55 | 2274 |

## Survey-available games found only through a hop

- subscription: 46
- compilation: 38
- derived:remaster: 4
- derived:remake: 1
- derived:port: 1
- emulated re-release: 1

## By sheet

| Sheet | n | Direct recall | Graph recall | Graph precision |
|---|---|---|---|---|
| Commodore 64 | 228 | 14% | 50% | 25% |
| Game Boy | 399 | 9% | 77% | 22% |
| Game Boy Advance | 623 | 49% | 89% | 64% |
| Game Boy Color | 315 | 20% | 70% | 21% |
| Historical games | 834 | 66% | 82% | 90% |
| PlayStation 2 | 366 | 63% | 87% | 91% |

## Came back since the survey: 34 on the whole-game sheets

(91 more on the platform sheets, where a route may be a different version of the game.)

- Mario Clash (Historical games): subscription
- Rally Cross (Historical games): emulated re-release, subscription
- Lady Bug (Historical games): direct
- Dropship: United Peace Force (Historical games): emulated re-release, subscription
- On-Court Tennis (Historical games): direct
- Whomp 'Em (Historical games): subscription
- Command & Conquer: Renegade (Historical games): direct
- Star Wars: The Empire Strikes Back (Historical games): subscription
- Fire Fighter (Historical games): subscription
- Wargame Construction Set III: Age of Rifles 1846-1905 (Historical games): direct
- Arthur's Birthday (Historical games): direct
- Ninja Emaki (Historical games): direct
- Super Mario World: Super Mario Advance 2 (Historical games): subscription
- Roc 'N Rope (Historical games): direct
- Paper Airplane Chase (Historical games): direct
- Daxter (Historical games): direct, subscription
- Zapper: One Wicked Cricket! (Historical games): direct
- PO'ed (Historical games): direct
- SoulCalibur: Broken Destiny (Historical games): direct, emulated re-release
- Undersea Adventure (Historical games): direct
- Batty Builders (Historical games): subscription
- Army Moves (Historical games): subscription
- Aero the Acro-Bat 2 (Historical games): direct
- Yu-Gi-Oh!: World Championship Tournament 2004 (Historical games): compilation
- Las Vegas Poker & Blackjack (Historical games): subscription
- Sorcerian (Historical games): direct
- Revenge of the 'Gator (Historical games): subscription
- Zero the Kamikaze Squirrel (Historical games): direct
- Jak and Daxter: The Lost Frontier (PlayStation 2): direct, subscription
- SoulCalibur II (PlayStation 2): subscription
- Dokapon Kingdom (PlayStation 2): direct
- Dynasty Warriors 3 (PlayStation 2): derived:remaster
- Syphon Filter: Logan's Shadow (PlayStation 2): direct, subscription
- Ghosthunter (PlayStation 2): emulated re-release, subscription
- Defender of the Crown (Commodore 64): derived:remaster
- Mercs (Commodore 64): subscription
- Medieval Lords: Soldier Kings of Europe (Commodore 64): direct
- Pole Position (Commodore 64): direct
- HardBall! (Commodore 64): compilation
- Beamrider (Commodore 64): subscription
- River Raid (Commodore 64): subscription
- Weird Dreams (Commodore 64): direct, subscription
- Space Shuttle: A Journey into Space (Commodore 64): subscription
- Butcher Hill (Commodore 64): subscription

## Where the graph disagrees with the survey

- Graph says available, survey says not: 158 (listed in results.json)
- Survey says available, graph finds nothing: 59 (listed in results.json)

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

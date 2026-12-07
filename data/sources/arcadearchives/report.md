# Arcade Archives (Hamster) harvester report

Run: 2026-12-07. Source: English Wikipedia, "Arcade Archives", revision 1389242703 (https://en.wikipedia.org/w/index.php?title=Arcade_Archives&oldid=1389242703), the four game tables *Arcade Archives* (`ACAlist`), *Arcade Archives 2* (`ACA2list`), *ACA Neo Geo* (`neogeolist`) and *ACA2 Neo Geo* (`aca2neogeolist`). Console Archives (console games) and the embedded compilations are out of scope. Wikipedia-derived rows are CC BY-SA 4.0.

## Method

- One product = one game in one line on one platform with a North American release date in the table's NA column (a single undated-note date covers every platform the row marks available; `<sup>NS / PS4</sup>` notes date the platforms they name). Platforms modelled: Switch, Switch 2, PS4, PS5, Xbox One, Xbox Series. PC, iOS and Android products are counted, not written.
- Work = the original game: the title cell's own wikilink -> `pageprops.wikibase_item`, kept only if the item is a single video game (P31 video game / remaster, or a class labelled "... video game" that is not a series, franchise, etc.) and not a compilation. Rows of the *Arcade Archives 2* / *ACA2 Neo Geo* tables have no links (Wikipedia links each game once per article): they take the link of the row with exactly the same title in the *Arcade Archives* / *ACA Neo Geo* table. No other title matching.
- Release `<QID>@<platform>`, kind `re-release`, title = Hamster's naming "<line prefix> <TITLE IN CAPITALS>" (prefixes `Arcade Archives`, `Arcade Archives 2`, `ACA NEOGEO`, `ACA2NEOGEO`), year and RUNS_ON `from` = the North American date. Two rows of one platform that link to the same game ("Assault" and "Assault Plus") would share a key: the row titled like the game keeps it, the other is dropped.
- Listing (US stores, the existing checkers): Switch / Switch 2 through `eshop.search` + `eshop.decide` (nintendo.com Algolia index); PS4 / PS5 through `psstore.search` + `psstore.decide` (store GraphQL search); Xbox through `msstore.search` / `autosuggest` + `classify` + `confirm` (xbox.com search, displaycatalog purchase check). Store results are restricted to the same Hamster line (an *Arcade Archives* row never matches an *Arcade Archives 2* product). Queries: the product title, its alternative names, then the bare game title. The store's own spelling of the same name (equal after case, punctuation and Roman numerals: "CHOPPER 1" for "Chopper I") is tried too, and for a title with a subtitle the linked article's title ("The King of Fighters '98: The Slugfest" is sold as "... '98").
- **listed** -> `sells.csv` (`from` = the NA release date, `source` = the product page). **not listed** -> `not_listed.csv` (`checked` = run date, `source` = the search URL, or the product page when it exists but cannot be bought): the search answered and no product of that line has a near name. **unsure** -> neither file (the graph shows "buy (listing not checked)"). One store product found for two of our releases goes to the earliest; the others are unsure.
- (store, release) pairs already in `data/sources/eshop|psstore|msstore/sells.csv` are not checked or written again; not-listed pairs already in their `not_listed.csv` are not written again.

## Rows read and matched

| table | rows read |
|---|---|
| Arcade Archives | 436 |
| Arcade Archives 2 | 82 |
| ACA Neo Geo | 110 |
| ACA2 Neo Geo | 1 |

- rows read: 629; matched to a work: 620 (540 by their own link, 80 by the same title's link in the first table); unmatched: 9
  - unmatched, link into a section of an article: 6
  - unmatched, no link: 2
  - unmatched, linked item is not a single video game: 1
- distinct works: 538; of them new to the graph (written to `works.csv`, title/year/platforms from Wikidata): 294
- rows whose link is a redirect (kept; the target is the game): 4

## Products

- products written (one release each): 1373: switch 532, ps4 498, xboxone 107, ps5 82, xboxseries 82, switch2 72
- skipped, available on the platform but no North American release in the table: 22 (Ark Area ps4; Atomic Robo-Kid ps4; Burnin' Rubber ps4; Darius ps4; F/A switch; F/A ps4; Koutetsu Yousai Strahl ps4; Marvel Land switch; Marvel Land ps4; Star Force ps4; Super Spacefortress Macross switch; Super Spacefortress Macross ps4; Terra Force ps4; Wonder Boy ps4; Kizuna Encounter: Super Tag Battle ps4; League Bowling ps4; Neo Geo Cup '98: The Road to the Victory ps4; Ninja Master's: Haō Ninpō Chō ps4; Ragnagard ps4; Super Sidekicks 3: The Next Glory ps4; The Super Spy ps4; Twinkle Star Sprites ps4)
- skipped, row not released in North America at all: 4 (F/A; Marvel Land; Super Spacefortress Macross; Wonder Boy)
- skipped, same game and platform as another row: 4 (Arcade Archives Assault Plus switch; Arcade Archives Assault Plus ps4; Arcade Archives Super Xevious switch; Arcade Archives Super Xevious ps4)
- not modelled: ACA Neo Geo: AND products: 92
- not modelled: ACA Neo Geo: IOS products: 92
- not modelled: ACA Neo Geo: PC products: 108
- not modelled: Arcade Archives 2: PC products: 16

## Files written

| file | rows |
|---|---|
| works.csv | 294 |
| releases.csv | 1373 |
| release_of.csv | 1373 |
| runs_on.csv | 1373 |
| sells.csv | 1231 |
| not_listed.csv | 6 |

## Store checks

| store | products | listed (`sells.csv`) | not listed (no match) | not listed (page, not purchasable) | unsure | already in another harvester's sells.csv | not listed, already in another not_listed.csv |
|---|---|---|---|---|---|---|---|
| eshop-switch | 532 | 437 | 5 | 0 | 9 | 80 | 1 |
| eshop-switch2 | 72 | 72 | 0 | 0 | 0 | 0 | 0 |
| ps-store | 580 | 543 | 1 | 0 | 11 | 25 | 0 |
| ms-store | 189 | 179 | 0 | 0 | 10 | 0 | 0 |

Already covered pairs whose listing URL is not visibly a Hamster product: 4 (xbox.com URLs do not show the title and are not counted)

- ps-store `Q1343613@ps4` ACA NEOGEO GAROU: MARK OF THE WOLVES: psstore -> https://store.playstation.com/en-us/product/UP0576-CUSA06000_00-GAROUMOW00000001
- ps-store `Q1072003@ps4` ACA NEOGEO THE KING OF FIGHTERS 2000: psstore -> https://store.playstation.com/en-us/product/UP0576-CUSA03748_00-SLUS208340000001
- ps-store `Q1334705@ps4` ACA NEOGEO METAL SLUG 3: psstore -> https://store.playstation.com/en-us/product/UP0576-CUSA02048_00-METALSLUG3000000
- ps-store `Q3284343@ps4` ACA NEOGEO SAMURAI SHODOWN V SPECIAL: psstore -> https://store.playstation.com/en-us/product/UP0576-CUSA08768_00-SSVS000000000PS4

## Conflicts: found on sale, but another harvester's not_listed.csv says not listed

- ps-store `Q5002372@ps4` Arcade Archives BUTASAN: on sale at https://store.playstation.com/en-us/product/UP0571-CUSA00991_00-HAMPRDC000000001; psstore/not_listed.csv (checked 2026-12-07, query "Butasan")
- eshop-switch `Q2079413@switch` Arcade Archives TRAVERSE USA: on sale at https://www.nintendo.com/us/store/products/arcade-archives-traverse-usa-switch/; eshop/not_listed.csv (checked 2026-12-07, query "MotoRace USA")
- ps-store `Q2079413@ps4` Arcade Archives TRAVERSE USA: on sale at https://store.playstation.com/en-us/product/UP0571-CUSA10438_00-HAMPRDC000000001; psstore/not_listed.csv (checked 2026-12-07, query "MotoRace USA")
- eshop-switch `Q3338072@switch` ACA NEOGEO BIG TOURNAMENT GOLF: on sale at https://www.nintendo.com/us/store/products/aca-neogeo-big-tournament-golf-switch/; eshop/not_listed.csv (checked 2026-12-07, query "Neo Turf Masters")

## Rows with a footnote that matters

- Q5428341@switch Arcade Archives FACE OFF (eshop-switch): NA note: unavailable in the United States (Canada, Mexico, Brazil only) -> not
- Q5428341@ps4 Arcade Archives FACE OFF (ps-store): NA note: unavailable in the United States (Canada, Mexico, Brazil only) -> unsure
- Q5450168@switch Arcade Archives FINEST HOUR (eshop-switch): NA note: unavailable in the United States (Canada, Mexico, Brazil only) -> not
- Q5450168@ps4 Arcade Archives FINEST HOUR (ps-store): NA note: unavailable in the United States (Canada, Mexico, Brazil only) -> unsure
- Q1601735@switch Arcade Archives JAIL BREAK (eshop-switch): NA note: unavailable in the United States (Canada, Mexico, Brazil only) -> not
- Q1601735@ps4 Arcade Archives JAIL BREAK (ps-store): NA note: unavailable in the United States (Canada, Mexico, Brazil only) -> unsure
- Q11319399@switch Arcade Archives TERRA FORCE (eshop-switch): NA note: briefly listed by mistake before release -> listed
- Q3338065@switch ACA NEOGEO NEO GEO CUP '98: THE ROAD TO THE VICTORY (eshop-switch): note: removed from all digital stores (Aug 2020) -> not
- Q3338065@xboxone ACA NEOGEO NEO GEO CUP '98: THE ROAD TO THE VICTORY (ms-store): note: removed from all digital stores (Aug 2020) -> unsure
- Q15114612@switch ACA NEOGEO SUPER SIDEKICKS 2: THE WORLD CHAMPIONSHIP (eshop-switch): note: removed from all digital stores (Aug 2020) -> unsure
- Q15114612@ps4 ACA NEOGEO SUPER SIDEKICKS 2: THE WORLD CHAMPIONSHIP (ps-store): note: removed from all digital stores (Aug 2020) -> unsure
- Q15114612@xboxone ACA NEOGEO SUPER SIDEKICKS 2: THE WORLD CHAMPIONSHIP (ms-store): note: removed from all digital stores (Aug 2020) -> unsure
- Q3823731@switch ACA NEOGEO SUPER SIDEKICKS 3: THE NEXT GLORY (eshop-switch): note: removed from all digital stores (Aug 2020) -> unsure
- Q3823731@xboxone ACA NEOGEO SUPER SIDEKICKS 3: THE NEXT GLORY (ms-store): note: removed from all digital stores (Aug 2020) -> unsure
- Q16802084@switch ACA NEOGEO THE ULTIMATE 11: SNK FOOTBALL CHAMPIONSHIP (eshop-switch): note: removed from all digital stores (Aug 2020) -> not
- Q16802084@ps4 ACA NEOGEO THE ULTIMATE 11: SNK FOOTBALL CHAMPIONSHIP (ps-store): note: removed from all digital stores (Aug 2020) -> not
- Q16802084@xboxone ACA NEOGEO THE ULTIMATE 11: SNK FOOTBALL CHAMPIONSHIP (ms-store): note: removed from all digital stores (Aug 2020) -> unsure

## Sanity checks (must pass)

- [PASS] Naughty Boy: `Q97171201@ps4` (Arcade Archives NAUGHTY BOY, PS4) has a US PS Store sells row and is a direct release of the work Q97171201
- [PASS] Space Invaders Part II: `Q25377021@switch` runs on Switch from 2026-01-01
- [PASS] Chopper I: `Q2964474@switch` runs on Switch from 2025-08-21

## Unmatched rows (no release written)

| table | title | link | reason |
|---|---|---|---|
| Arcade Archives | Sky Kid Deluxe | Sky Kid#Sequel | link into a section of an article |
| Arcade Archives | Tetris: The Absolute – The Grand Master 2 Plus | Tetris: The Grand Master#Tetris: The Absolute – The Grand Master 2 | link into a section of an article |
| Arcade Archives | Tetris: The Grand Master | Tetris: The Grand Master | linked item is not a single video game (Q1066664: Tetris: The Grand Master; P31 video game series) |
| Arcade Archives | Thunder Ceptor II | Thunder Ceptor#3-D Thunder Ceptor II | link into a section of an article |
| Arcade Archives | TX-1 V.8 |  | no link |
| Arcade Archives | VS. Gradius | Gradius (video game)#Famicom/NES | link into a section of an article |
| Arcade Archives | VS. Super Mario Bros. | Super Mario Bros.#VS. Super Mario Bros. | link into a section of an article |
| Arcade Archives 2 | TX-1 V8 |  | no link |
| ACA Neo Geo | Metal Slug X | Metal Slug 2#Metal Slug X | link into a section of an article |

## Unsure listings (neither file)

| store | release | title | note |
|---|---|---|---|
| ps-store | Q5175651@ps4 | Arcade Archives COTTON: FANTASTIC NIGHT DREAMS | similar names: Arcade Archives FANTASTIC NIGHT DREAMS COTTOn |
| ps-store | Q5428341@ps4 | Arcade Archives FACE OFF | concept only: Arcade Archives Face Off |
| ps-store | Q5450168@ps4 | Arcade Archives FINEST HOUR | concept only: Arcade Archives FINEST HOUR |
| ps-store | Q1601735@ps4 | Arcade Archives JAIL BREAK | concept only: Arcade Archives JAIL BREAK |
| eshop-switch | Q3285270@switch | Arcade Archives STRIKE GUNNER S.T.G | no exact title, but the line has a near title: Arcade Archives STRIKE GUNNER |
| ps-store | Q3285270@ps4 | Arcade Archives STRIKE GUNNER S.T.G | near matches: Arcade Archives STRIKE GUNNER |
| eshop-switch | Q2338283@switch | Arcade Archives VS. SOCCER | no exact title, but the line has a near title: Arcade Archives SOCCER |
| eshop-switch | Q3108305@switch | Arcade Archives YŌKAI DOCHUKI | no exact title, but the line has a near title: Arcade Archives YOUKAI DOUCHUKI |
| ps-store | Q3108305@ps4 | Arcade Archives YŌKAI DOCHUKI | no exact title, but the line has a near title: Arcade Archives YOUKAI DOUCHUKI (second search with other stores' spellings: Arcade Archives YOUKAI DOUCHUKI) |
| ms-store | Q2864706@xboxone | ACA NEOGEO ART OF FIGHTING 3: THE PATH OF THE WARRIOR | near matches only |
| eshop-switch | Q1074008@switch | ACA NEOGEO FATAL FURY: KING OF FIGHTERS | no exact title, but the line has a near title: ACA NEOGEO FATAL FURY |
| ps-store | Q1074008@ps4 | ACA NEOGEO FATAL FURY: KING OF FIGHTERS | near matches: ACA NEOGEO FATAL FURY; ACA NEOGEO FATAL FURY SPECIAL |
| ms-store | Q1074008@xboxone | ACA NEOGEO FATAL FURY: KING OF FIGHTERS | near matches only |
| eshop-switch | Q1074309@switch | ACA NEOGEO FATAL FURY 3: ROAD TO THE FINAL VICTORY | no exact title, but the line has a near title: ACA NEOGEO FATAL FURY 3 |
| ps-store | Q1074309@ps4 | ACA NEOGEO FATAL FURY 3: ROAD TO THE FINAL VICTORY | near matches: ACA NEOGEO FATAL FURY 3 |
| ms-store | Q1074309@xboxone | ACA NEOGEO FATAL FURY 3: ROAD TO THE FINAL VICTORY | near matches only |
| eshop-switch | Q850740@switch | ACA NEOGEO KIZUNA ENCOUNTER: SUPER TAG BATTLE | no exact title, but the line has a near title: ACA NEOGEO KIZUNA ENCOUNTER |
| ms-store | Q850740@xboxone | ACA NEOGEO KIZUNA ENCOUNTER: SUPER TAG BATTLE | near matches only |
| ms-store | Q3338065@xboxone | ACA NEOGEO NEO GEO CUP '98: THE ROAD TO THE VICTORY | no exact title, but the line has a near title: ACA NEOGEO NEO GEO CUP '98: THE ROAD TO THE VICTORY |
| eshop-switch | Q1053098@switch | ACA NEOGEO REAL BOUT FATAL FURY 2: THE NEWCOMERS | no exact title, but the line has a near title: ACA NEOGEO REAL BOUT FATAL FURY 2 |
| ps-store | Q1053098@ps4 | ACA NEOGEO REAL BOUT FATAL FURY 2: THE NEWCOMERS | near matches: ACA NEOGEO REAL BOUT FATAL FURY 2 |
| ms-store | Q1053098@xboxone | ACA NEOGEO REAL BOUT FATAL FURY 2: THE NEWCOMERS | near matches only |
| ps-store | Q2081774@ps4 | ACA NEOGEO SUPER BASEBALL 2020 | similar names: ACA NEOGEO 2020 SUPER BASEBALL |
| ms-store | Q2081774@xboxone | ACA NEOGEO SUPER BASEBALL 2020 | near matches only |
| eshop-switch | Q15114612@switch | ACA NEOGEO SUPER SIDEKICKS 2: THE WORLD CHAMPIONSHIP | no exact title, but the line has a near title: ACA NEOGEO SUPER SIDEKICKS |
| ps-store | Q15114612@ps4 | ACA NEOGEO SUPER SIDEKICKS 2: THE WORLD CHAMPIONSHIP | no exact title, but the line has a near title: ACA NEOGEO SUPER SIDEKICKS |
| ms-store | Q15114612@xboxone | ACA NEOGEO SUPER SIDEKICKS 2: THE WORLD CHAMPIONSHIP | near matches only |
| eshop-switch | Q3823731@switch | ACA NEOGEO SUPER SIDEKICKS 3: THE NEXT GLORY | no exact title, but the line has a near title: ACA NEOGEO SUPER SIDEKICKS |
| ms-store | Q3823731@xboxone | ACA NEOGEO SUPER SIDEKICKS 3: THE NEXT GLORY | same-title product not sold, but a near-title product is; same-title product not sold, but a near-title product is |
| ms-store | Q16802084@xboxone | ACA NEOGEO THE ULTIMATE 11: SNK FOOTBALL CHAMPIONSHIP | no exact title, but the line has a near title: ACA NEOGEO THE ULTIMATE 11: SNK FOOTBALL CHAMPIONSHIP |

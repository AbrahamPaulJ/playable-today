# Compilations harvester report

Run: 2026-12-07. Sources: Wikidata (CC0) for items, platforms and P527/P361; enwiki articles (CC BY-SA 4.0, revision in each row's `source`) for missing contents.

## Rows written

- `releases.csv`: 553
- `release_of.csv`: 1871
- `runs_on.csv`: 1150
- `wikidata_gaps.csv`: 553

- compilations with at least one known part: 352
- includes edges from Wikidata: 1195; from Wikipedia only: 676
- **graph self-audit**: 40 compilations have parts on Wikipedia but **no** has-part edge on Wikidata (see `wikidata_gaps.csv`; Wikidata was not edited)

## Rows read and skipped

- article part skipped: shared article, Wikidata puts it in a sibling volume: 14
- article part skipped: shared article, series article, not in this compilation's Wikidata parts: 35
- article skipped: sitelink/label redirects to a broader page: 110
- article: exact label (no sitelink): 10
- article: none: 314
- article: own sitelink: 112
- article: redirect, read in volume mode: 2
- candidate skipped: not a compilation: 2
- candidates linked from seed works: 320
- candidates via P400 pc: 321
- candidates via P400 ps4: 134
- candidates via P400 ps5: 48
- candidates via P400 switch: 150
- candidates via P400 switch2: 17
- candidates via P400 xboxone: 136
- candidates via P400 xboxseries: 77
- parse method: no enwiki article: 429
- parse method: none found: 30
- parse method: prose: 47
- parse method: structured: 47

Wikidata parts skipped: not a video game 93, nested compilation 14, released after the compilation 20

Wikipedia links skipped (last link of a row/bullet, or a prose link): no QID / item 14, not a video game 122, prose sentence with fewer than 2 games 14, released after the compilation 8, nested compilation 9

## Must-pass checks

- [PASS] Turtles in Time reachable only via Cowabunga Collection: includes edges [('Q2297364', 'Q111186763'), ('Q108219422', 'Q111186763')]; other compilations containing it []; direct current-platform releases []
- [PASS] MGS3 -> Master Collection Vol. 1 includes edge from Wikipedia, gap recorded: source https://en.wikipedia.org/w/index.php?title=Metal_Gear_Solid%3A_Master_Collection&oldid=1381812845; gap row {'compilation': 'Q118650385', 'title': 'Metal Gear Solid: Master Collection Vol. 1', 'n_parts_in_wikidata': 0, 'n_parts_from_wikipedia': 6}
- [PASS] Mega Man 2 -> Legacy Collection includes edge: source Q24866529
- [PASS] Mega Man X Legacy Collection has X4 and not X5 (X5 is in Collection 2): X4 Q66834302; X5 none
- [PASS] at least 100 compilations: 553

## Article parts left out: the article is shared with other volumes

An enwiki article shared with other compilation items (their sitelinks redirect to it, or their title is this one plus a volume number) lists every volume's games. An article game that Wikidata places in a sibling volume, whose Wikidata games do not overlap this one's, is left out; an unnumbered compilation whose article is the series' keeps only its own Wikidata parts.

| compilation | game left out | Wikidata puts it in |
|---|---|---|
| Mega Man X Legacy Collection (Q66834302) | Mega Man X5 (Q2467868) | Mega Man X: Legacy Collection 2 |
| Mega Man X Legacy Collection (Q66834302) | Mega Man X6 (Q2733462) | Mega Man X: Legacy Collection 2 |
| Mega Man X Legacy Collection (Q66834302) | Mega Man X7 (Q2743083) | Mega Man X: Legacy Collection 2 |
| Mega Man X Legacy Collection (Q66834302) | Mega Man X8 (Q2467881) | Mega Man X: Legacy Collection 2 |
| Namco Museum (Q127419823) | Cutie Q (Q5196850) | Namco Museum Vol. 2 |
| Namco Museum (Q127419823) | Pac-Land (Q2752616) | Namco Museum Vol. 4 |
| Namco Museum (Q127419823) | Metro-Cross (Q2238794) | Namco Museum Vol. 5 |
| Namco Museum (Q127419823) | King & Balloon (Q2438302) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Pole Position (Q1337036) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Pac-Attack (Q3282001) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Pac-Mania (Q785278) | Namco Museum Vol. 5 |
| Namco Museum (Q127419823) | Pole Position II (Q3394083) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Xevious (Q1327963) | Namco Museum Vol. 2 |
| Namco Museum (Q127419823) | Dragon Spirit (Q3263016) | Namco Museum Vol. 5 |
| Namco Museum (Q127419823) | Namco Museum Essentials (Q76287813) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Bosconian (Q2294890) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Dig Dug II (Q1224575) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Gaplus (Q2247942) | Namco Museum Vol. 2 |
| Namco Museum (Q127419823) | Grobda (Q5609898) | Namco Museum Vol. 2 |
| Namco Museum (Q127419823) | Mappy (Q1188338) | Namco Museum Vol. 2 |
| Namco Museum (Q127419823) | Motos (Q3325303) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Pac & Pal (Q2247957) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Super Pac-Man (Q2366720) | Namco Museum Vol. 2 |
| Namco Museum (Q127419823) | Pac 'n Roll (Q3141889) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Gator Panic (Q5527479) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | The Tower of Druaga (Q5231241) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Sky Kid (Q7537365) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Rolling Thunder (Q2746198) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Galaga '88 (Q1491657) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Splatterhouse (Q588526) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Rolling Thunder 2 (Q2747178) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Tank Force (Q761891) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Pac-Man Vs. (Q3282474) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Battle City (Q810990) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Pac-Man 2: The New Adventures (Q1052174) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Phelios (Q2743846) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Rolling Thunder 3 (Q3440505) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Splatterhouse 2 (Q2333479) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Battle Cars (Q3636839) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Libble Rabble (Q6540403) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Mappy Kids (Q3845209) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Metal Marines (Q11342889) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Four Trax (Q3412560) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Star Luster (Q3496966) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Burning Force (Q2928561) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Dragon Spirit: The New Legend (Q5305286) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Splatterhouse 3 (Q2353508) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | Warp & Warp (Q7969862) | (series article; not a Wikidata part of this one) |
| Namco Museum (Q127419823) | WeaponLord (Q3566952) | (series article; not a Wikidata part of this one) |

## Method

- Structured parse: `{{Timeline of release years}}` entries, wikitable rows and bullet lines outside reception/development/sales/reference sections; per row the first link that resolves to a single video game released no later than the compilation is taken.
- Prose fallback (only when the structured parse finds nothing): italic links in sentences with an inclusion verb (includes, compiles, collects, packages, features, ...), skipping sentences that name a sibling volume ("Collection 2", "Vol. 2").
- `n_parts_from_wikipedia` is empty when the compilation has no enwiki article.

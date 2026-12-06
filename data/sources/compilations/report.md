# Compilations harvester report

Run: 2026-12-07. Sources: Wikidata (CC0) for items, platforms and P527/P361; enwiki articles (CC BY-SA 4.0, revision in each row's `source`) for missing contents.

## Rows written

- `releases.csv`: 530
- `release_of.csv`: 1836
- `runs_on.csv`: 1137
- `wikidata_gaps.csv`: 530

- compilations with at least one known part: 329
- includes edges from Wikidata: 1111; from Wikipedia only: 725
- **graph self-audit**: 40 compilations have parts on Wikipedia but **no** has-part edge on Wikidata (see `wikidata_gaps.csv`; Wikidata was not edited)

## Rows read and skipped

- article skipped: sitelink/label redirects to a broader page: 106
- article: exact label (no sitelink): 9
- article: none: 298
- article: own sitelink: 111
- article: redirect, read in volume mode: 2
- candidate skipped: not a compilation: 2
- candidates linked from seed works: 184
- candidates via P400 pc: 321
- candidates via P400 ps4: 134
- candidates via P400 ps5: 48
- candidates via P400 switch: 150
- candidates via P400 switch2: 17
- candidates via P400 xboxone: 136
- candidates via P400 xboxseries: 77
- parse method: no enwiki article: 408
- parse method: none found: 29
- parse method: prose: 46
- parse method: structured: 47

Wikidata parts skipped: not a video game 89, nested compilation 14, released after the compilation 20

Wikipedia links skipped (last link of a row/bullet, or a prose link): no QID / item 14, not a video game 121, prose sentence with fewer than 2 games 14, released after the compilation 8, nested compilation 9

## Must-pass checks

- [PASS] Turtles in Time reachable only via Cowabunga Collection: includes edges [('Q2297364', 'Q111186763'), ('Q108219422', 'Q111186763')]; other compilations containing it []; direct current-platform releases []
- [PASS] MGS3 -> Master Collection Vol. 1 includes edge from Wikipedia, gap recorded: source https://en.wikipedia.org/w/index.php?title=Metal_Gear_Solid%3A_Master_Collection&oldid=1381812845; gap row {'compilation': 'Q118650385', 'title': 'Metal Gear Solid: Master Collection Vol. 1', 'n_parts_in_wikidata': 0, 'n_parts_from_wikipedia': 6}
- [PASS] Mega Man 2 -> Legacy Collection includes edge: source Q24866529
- [PASS] at least 100 compilations: 530

## Method

- Structured parse: `{{Timeline of release years}}` entries, wikitable rows and bullet lines outside reception/development/sales/reference sections; per row the first link that resolves to a single video game released no later than the compilation is taken.
- Prose fallback (only when the structured parse finds nothing): italic links in sentences with an inclusion verb (includes, compiles, collects, packages, features, ...), skipping sentences that name a sibling volume ("Collection 2", "Vol. 2").
- `n_parts_from_wikipedia` is empty when the compilation has no enwiki article.

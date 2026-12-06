# Wikidata core harvester report

Run: 2026-12-07. Source: Wikidata (CC0): entity JSON via wbgetentities; backward links (P144|P5059|P4969|P527) via WDQS SPARQL, paced one query a minute (CirrusSearch `haswbstatement` as fallback); seed top-up from enwiki best-seller lists.

## Rows written

- `works.csv`: 6380
- `derived.csv`: 617
- `releases.csv`: 13724
- `release_of.csv`: 13724
- `runs_on.csv`: 14115

Derived kinds: {'derivative': 410, 'remake': 94, 'remaster': 98, 'port': 15}

Release kinds: {'port': 3412, 'original': 10122, 'remake': 93, 'remaster': 97}

## Rows read and skipped

- seeds: 5097
- derived skipped: compilation (handled by compilations.py): 34
- derived skipped: missing item: 74
- derived skipped: not both video games: 717
- extra works from other harvesters' release_of.csv (forward claims only): 841
- seeds from other harvesters: 4959
- test set titles: 46
- test set titles without QID: 0
- top-up seeds: 300
- topup list missing: 1
- topup lists read: 16
- topup titles read: 1133
- topup titles without QID: 4
- works skipped: no en/mul label: 5
- works skipped: not a single video game: 55
- works without a mapped P400 platform: 639

## Must-pass checks

- [FAIL] Quake II -> 2023 remaster derived edge: no derived rows from Quake II: Wikidata has no separate item for the 2023 Nightdive release; it is folded into Q737103 (P400 lists Switch; Steam app 2320 now sells it), so the graph reaches it as a port/store sale of the original, not as a remaster
- [PASS] test set resolved to QIDs: 46/46; missing: []

## Notes

- `orig_platforms` is a heuristic: platforms whose platform-qualified P577 is in the first release year, or (with an unqualified first-year date) platforms without a qualified date that had launched by then. Wikidata folds ports into the original item, so this can still over-include a platform.
- Other P400 platforms become `<work>@<platform>` releases of kind `port`; remasters and remakes with their own item are releases keyed by their QID.
- Derived `kind` comes from the derivative item's P31 classes, then its English description, then its title ("Remastered"/"HD" = remaster; same title as the original, 3+ years later = remake); otherwise `derivative` (spin-offs, enhanced versions, sequels stated as P144).
- Derived `source` is the item that states the edge (P144/P5059 on the derivative, P4969 on the original).

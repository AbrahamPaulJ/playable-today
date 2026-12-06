# PC stores harvester report

Run: 2026-12-07. Steam appdetails (US store) and the GOG US catalog; Steam/GOG data are unofficial endpoints, so only facts (IDs, dates, availability) are stored.

## Rows written

- `sells.csv`: 1984
  - gog delisted: 25
  - gog sold now: 513
  - steam delisted: 193
  - steam sold now: 1253

## Rows read and skipped

- GOG catalog products (US, games and packs): 8548
- gog: matched by title query: 2
- gog: not sold now (delisted row): 25
- gog: sold now: 513
- items with a Steam or GOG ID: 1715
- skipped: store ID but no QID or <QID>@pc release: 35
- steam app IDs: 1622
- steam appdetails calls this run: 0
- steam apps checked in total (cached results): 1500
- steam apps not checked (call cap): 122
- steam: app is not a game (advertising/dlc/mod), ignored: 62
- steam: coming soon (no row): 3
- steam: not checked (call cap): 122
- steam: not sold now (delisted row): 193
- steam: sold now: 1253

## Notes

- `from` is the store's own release date (Steam `release_date`, GOG `storeReleaseDate`) when given. Steam reuses an app ID when a game is re-released (Quake II, app 2320, now sells the 2023 version).
- A delisted row has `until` = the check date and the reason in `source`; when the item lists several Steam apps, it is sold now if any one of them is.

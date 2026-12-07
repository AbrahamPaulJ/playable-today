# Data contract

Every harvester writes **UTF-8 CSV with a header** into `data/sources/<harvester>/`. The graph builder
(`src/playable/build.py`) reads only these files and `data/curated/*.yaml`, so the build needs no network.
`make fetch` (or `python -m playable.harvest.<name>`) refreshes a source.

Every row carries `source` (a URL, with `oldid=` for a Wikipedia revision, a Wikidata QID, a feed ID or a VGHF row).
Dates are ISO `YYYY-MM-DD`; an empty `until` means "still true".

## Keys
- **Work** = a game as a creative work. Key: Wikidata QID (`Q12345`) when one exists. Otherwise `wp:<enwiki title>`,
  or `local:<slug>` as a last resort. Resolve enwiki titles to QIDs through `pageprops.wikibase_item`.
- **Release** = a sellable or playable product on some platform: the original, a port, a remaster, a compilation or an
  emulated classic. Key: a QID if the product has its own item (remasters and compilations usually do). Otherwise
  `<work key>@<platform id>` for a port or original, or `emu:<service id>:<work key>` for an emulated classic.
- **Platform, Service and Store IDs** are fixed in `data/curated/platforms.yaml` and `data/curated/services.yaml`.
  Use only those IDs; if one is missing, add it there with a source.

## Files (one or more harvesters may write each kind; the builder concatenates them)
| File | Columns | Meaning |
|---|---|---|
| `works.csv` | `work,title,year,orig_platforms,mobygames_id,source` | `orig_platforms` is `;`-separated platform IDs |
| `releases.csv` | `release,title,kind,year,source` | `kind`: original, port, remaster, remake, compilation, emulated, re-release (a publisher's emulated reissue sold as its own product, e.g. Arcade Archives), edition (a later edition with its own Wikidata item, e.g. Skullgirls 2nd Encore) |
| `release_of.csv` | `release,work,via,source` | `via`: direct (the release *is* that work), includes (a compilation contains it) |
| `derived.csv` | `work,from_work,kind,source` | remaster/remake/port/edition relation between works when the derivative is its own work item (remaster, port, edition and compilation are followed as the same game; `data/curated/same_game.yaml` overrides a wrong kind, with a source) |
| `runs_on.csv` | `release,platform,mode,from,until,source` | `mode`: native, bc (title-specific backward compatibility, e.g. Xbox BC list) |
| `offers.csv` | `service,release,from,until,source` | subscription catalogue membership (dated) |
| `sells.csv` | `store,release,from,until,source` | currently or formerly sold in a store (dated; `until` set when delisted). Only from a store check, never inferred from a list: an Xbox 360 / original Xbox title on the backward-compatibility list is sold only if `msstore_bc` finds it in the Microsoft Store. A delisting with no known date has `until` = the check day and `(delisted:` in `source` |
| `not_listed.csv` | `store,release,checked,query,source` | we searched that store for this release on `checked` (ISO date) and found no listing; blocks the 'listing not checked' route |

Platform-wide rules (Switch 2 plays Switch games, PS5 plays most PS4 games, Series plays One) and tier inclusion are
**not** CSV. They live in `data/curated/*.yaml`, hand-written, each with a source URL.

## Honesty rules
- Never invent a row. If a list is ambiguous, skip the row and count it in the harvester's `report.md` (rows read,
  rows written, rows skipped by reason).
- Keep the raw download cache in `data/raw/` (git-ignored). Record the Wikipedia revision ID used.
- Licences: Wikidata is CC0; Wikipedia-derived rows are CC BY-SA 4.0 (the store inherits it); VGHF is CC BY 4.0.
  Unofficial feeds: store only facts (IDs, dates).

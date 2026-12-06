# Playable Today

Every legal way to play an old game on the consoles and subscriptions you own, as of any date, each answer a path
through a Relate graph with a source on every hop.

**Try it in the browser (no install):** <PAGES_URL> · **Video (2 min):** <VIDEO_URL>

```
$ playable "Super Mario Sunshine" --own switch2,nso-expansion
1. subscription: Nintendo Switch Online + Expansion Pack > Nintendo Classics: GameCube  on Nintendo Switch 2
     Super Mario Sunshine -> released as Super Mario Sunshine (Nintendo Classics)
```
The same game on a Switch 1 in December 2020 was a purchase (inside *Super Mario 3D All-Stars*), in 2022 it was
nothing at all (the collection was delisted on March 31, 2021), and today it is a subscription that only a Switch 2
can use. Three dates, three different answers, all from one query.

## Use case

"Can I still play this?" is a question about relationships, not a lookup. A game you remember usually is not sold as
itself any more. It survives as a remaster, a port, a track inside a compilation, an emulated release inside one tier
of a subscription, or a disc your new console still reads. Each of those is a hop, and each hop has its own dates:
collections get delisted, catalogue games leave, consoles launch.

Who it is for: anyone deciding whether a game is worth chasing, which subscription tier to keep, or what one purchase
unlocks most of their wish list, and the preservation people who measure how much of game history is still
available. The Video Game History Foundation's 2023 study found 87% of classic games out of release; we rebuild its
answer from the graph and show which hop found each game (see [Evaluation](#evaluation)).

The relationships that matter:

```
(Work)<-[:DERIVED_FROM {kind: remaster|port|remake|compilation}]-{0,3}(Work)   a game and what it lives on in
(Release)-[:RELEASE_OF]->(Work)                                              a concrete SKU of a work
(Release)-[:RUNS_ON {mode: native|bc|stream, from, until}]->(Platform)       where it runs, and since when
(Store)-[:SELLS {from, until}]->(Release)                                    dated store listings (delistings kept)
(Service)-[:OFFERS {from, until}]->(Release)                                 dated subscription catalogue entries
(Service)-[:INCLUDES_TIER]->(Service)                                        Ultimate includes Premium includes ...
(Platform)-[:PLAYS]->(Platform)                                              Switch 2 plays Switch, PS5 plays PS4
(Store)-[:NOT_LISTED {checked}]->(Release)                                   we searched the store; it is not there
```

## How it uses Relate

- **Mode: single file** (`data/playable.rl`, about 17 MB).
- **Why this mode:** the graph is a dataset you download, open and query, not a service. One file is what a judge
  clones, what CI rebuilds on three operating systems, what the nightly job regenerates, and what the MCP server
  opens read-only. A directory store would work too; a single file is easier to ship and checksum.
- **What the graph models:** about 8k games and compilations (Wikidata items), 17k releases, 36 platforms, 11 subscription
  tiers and 6 stores, joined by about 48k dated relationships; console store listings checked by hand-audited
  harvesters for 2,300 releases (counts in [Where the data lives](#where-the-data-lives)).
- **Where Relate does the work:**
  - **One Cypher statement answers the question** ([`queries/routes.cypher`](queries/routes.cypher)): a quantified
    path `(w)<-[:DERIVED_FROM]-{0,3}(v)` from the game to everything it lives on in, then a `CALL (r, asof) { … UNION … }`
    with one branch per way to get it (buy, subscription tier, your own disc through backward compatibility), each
    filtered by the dates on its edges and by `(p)<-[:PLAYS]-{0,2}(hw)` for what your hardware runs.
  - **Time travel is a parameter:** every edge carries `from`/`until`, so `$asof` replays any date. The evaluation
    replays April 15, 2023.
  - **Full-text search** (`CREATE FULLTEXT INDEX … ON EACH [n.title]`, `SEARCH … FOR $q`) finds the game from a
    misspelt title.
  - **"What would unlock it"** re-runs the same statement with each candidate purchase added to `$owned`.
  - **The same statement, byte for byte, runs in three places:** Python (`relate-db`), the browser (Relate WASM in a
    Web Worker), and an MCP server for agents. CI checks the browser gives exactly the Python answers.
- **Found while building, reported upstream:**
  [relatedb/relate#1339](https://github.com/relatedb/relate/issues/1339) (a quantified pattern bound at its right end
  is expanded from the left: 250–1000× slower, linear in graph size) and
  [relatedb/relate#1343](https://github.com/relatedb/relate/issues/1343) (MCP `read_cypher` refuses read-only
  `CALL { }` subqueries). Minimal repros are in [`docs/upstream/`](docs/upstream/).

## Setup and run

Prerequisites: Python 3.9+ (tested on 3.11). Nothing else for the CLI; the store is in the repo.

```bash
git clone <REPO_URL> && cd playable-today
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .                                      # relate-db==1.5.0 and pyyaml

playable "Super Mario Sunshine" --own switch2,nso-expansion
playable "Super Mario Sunshine" --own switch,nso-expansion --asof 2020-12-01
playable "Turtles in Time" --own ps5
playable "F-Zero GX" --own switch,nso-expansion      # nothing yet: says which purchase would open a route
playable ids                                          # every platform and subscription id
```

**Agents (MCP).** Add to Claude Code / Claude Desktop (`.mcp.json` or `claude_desktop_config.json`):

```json
{"mcpServers": {"playable-today": {"command": "/path/to/.venv/bin/playable-mcp"}}}
```

Tools: `find_game`, `ways_to_play`, `what_to_buy`, `list_ids` (read-only). Relate's own
`relate serve --database data/playable.rl --mcp stdio --read-only` also works for ad-hoc Cypher (`get_schema`,
`read_cypher`), except for statements with `CALL { }` until #1343 is resolved.

**Browser.** <PAGES_URL>, or locally:

```bash
python -m playable.export && python tools/web_assets.py   # writes web/public/graph.json
cd web && npm ci && npx serve .                            # or any static file server
```

**Rebuild everything from the sources** (about 2 minutes): `python -m playable.build`. Tests: `pip install -e ".[dev]"`
then `pytest`. Evaluation (about 10 minutes): `python -m playable.eval`.

## Where the data lives

- **The store:** [`data/playable.rl`](data/playable.rl) (Relate 1.5.0, single file).
- **Its sources:** [`data/sources/<harvester>/*.csv`](data/sources/), one folder per source, each with a `report.md`
  saying what was read, how it was matched, and what was skipped. The CSV contract is
  [`docs/DATA.md`](docs/DATA.md). Hand-curated facts (platforms, subscription tiers, which console plays which) are
  in [`data/curated/`](data/curated/), each with an official URL.
- **Ground truth:** [`data/vghf/`](data/vghf/) (the VGHF / Software Preservation Network survey workbook, CC BY 4.0).
- **Live updates:** a nightly GitHub Action re-reads the Game Pass catalogue; joins get an `OFFERS` edge dated that
  day, leaves get their edge closed, so the history stays in the graph.

## Evaluation

The Video Game History Foundation and Software Preservation Network labelled 4,173 games as in or out of release on
April 15, 2023 ([data](data/vghf/), CC BY 4.0). We replay the graph as of that date, for someone who owns every
then-current console and every subscription tier, and ask the same question. Full report: [`eval/report.md`](eval/report.md)
(`python -m playable.eval` rebuilds it).

On the whole-game sheets (Historical games + PlayStation 2, 1,200 games that map to a Wikidata item):

| Answer | Finds (recall) | Precision |
|---|---|---|
| Direct lookup: the game sold as itself | 61% | 87% |
| **Graph walk: remasters, ports, compilations, subscription tiers** | **78%** | **86%** |

- The walk finds 38 more available games at the same precision. Of the available games only a hop finds,
  57 come through a subscription tier, 27 through a compilation and 10 through a remaster or derived version.
- **122 games the survey marked unavailable have come back since** (Metal Gear through the Master Collection,
  Mario Clash through Nintendo Classics, ...): the same query run as of today.
- Disagreements are listed in `eval/results.json`, not hidden. On the Game Boy, Game Boy Color, Game Boy Advance and
  Commodore 64 sheets precision is low (24–59%): those sheets ask about one platform's version, and Wikidata keeps
  one item for every version of a game, so the SNES original on Nintendo Switch Online counts for the GBA port.

## Limits (honest list)

- US stores and catalogues only.
- Wikidata is the backbone, so a game missing there is missing here, and Wikidata keeps one item for every version of
  a game (the SNES and GBA *Donkey Kong Country* are one item).
- Some console store listings could not be checked; those routes say "listing not checked" instead of pretending.
- A store listing whose start date no source gives is treated as on sale since the release; a delisting no source dates
  is only known from the day we checked.

## Credits and licences

Code: MIT. Data: Wikidata (CC0), Wikipedia (CC BY-SA; every Wikipedia-derived edge cites the exact revision), VGHF /
SPN survey (CC BY 4.0), store and catalogue pages cited per edge. Built with Relate 1.5.0 (Apache 2.0). Not affiliated
with Nintendo, Sony, Microsoft, Valve, GOG or Neo4j. Built with help from Claude Code (Anthropic).

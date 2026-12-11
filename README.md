# Playable Today

You have a Switch 2 and Game Pass. Is the game you loved still playable on them, and if not, which one purchase
would make it so? Playable Today answers with every legal way to play it, as of any date, each answer a path through
a Relate graph with a source on every hop.

**Try it in the browser (no install):** https://abrahampaulj.github.io/playable-today/ · **Video (2 min):** https://youtu.be/rdplxSNPtj0 (also in the repo: [demo/video/playable-today.mp4](demo/video/playable-today.mp4)) · **Devpost:** https://devpost.com/software/playable-today

```
$ playable "Super Mario Sunshine" --own switch2,nso-expansion
1. subscription: Nintendo Switch Online + Expansion Pack > Nintendo Classics: GameCube (Expansion Pack, Switch 2 only)  on Nintendo Switch 2
     Super Mario Sunshine -> released as Super Mario Sunshine
```
The same game on a Switch 1 in December 2020 was a purchase (inside *Super Mario 3D All-Stars*), in 2022 it was
nothing at all (the collection was delisted on March 31, 2021), and today it is a subscription that only a Switch 2
can use. Three dates, three different answers, all from one query.

## For judges

| Criterion | Where to look |
|---|---|
| **Relate (30)** | One statement per answer ([`routes.cypher`](queries/routes.cypher)): a quantified path through remasters, ports and compilations, a `CALL { ... UNION ... }` branch per way to get the game, dated edges replayed with `$asof`. The same file runs in Python, Relate's CLI, its MCP server and WebAssembly in the browser. We reported four Relate bugs while building it; all four are fixed in Relate 1.6.0, which this repo now runs on ([table](#how-it-uses-relate)). |
| **Functionality (25)** | `pip install -e .`, then the commands in [Setup and run](#setup-and-run) (their outputs are in [`docs/expected/`](docs/expected/)). 104 tests (pytest's count: 64 test functions, some run once per case); CI on Linux, Windows and macOS checks the browser against Python; a nightly job writes the Game Pass changes into the store in one transaction. |
| **Usefulness (20)** | The survey replay, the AI comparison and what changed since the 2023 survey, just below. |
| **Docs (15)** | Every number in this section is rebuilt from its result file by [`tools/check_claims.py`](tools/check_claims.py), and CI fails if one drifts. |
| **Creativity (10)** | Legal availability as a graph you can replay on any date. |

**Measured, including where it is weak.**
- **Survey replay against outside ground truth**: the Video Game History Foundation's researchers labelled each
  game in release or not on April 15, 2023; we replay the graph on that date. On the n = 1200 games of its whole-game
  sheets, recall goes from 66% to 83% (finding the game sold as itself, then walking the graph: same games, same
  date) at 91% / 90% precision ([Evaluation](#evaluation)). Rerun on Relate 1.6.0: the same numbers.
- **Against AI assistants**, two pre-registered runs on questions nobody had seen. On 55 single questions (run 5) it
  is a tie: the graph got 50/53, the best web-search arm 51/53. On lists ("here are my games and my console: which
  can I play, and which one purchase opens most of the rest") the graph was ahead in run 5, and the lead held on 12
  new lists asked for that alone (run 6): 9/12 lists fully right against 8/12 and 6/12 for Claude and GPT with web
  search, and 0 wrong routes out of 20 against their 2/21 and 3/18. Claude using our MCP server got 10/12 with no
  wrong route. (Run 5's 10 lists: 7/10 against 6/10 and 5/10.) The graph answers in about 0.1 s with no model
  ([run 6](eval/agents6/report.md), [run 5](#against-ai-assistants-on-questions-nobody-had-seen)).
- **Weak spot:** on the survey's Game Boy, Game Boy Color, Game Boy Advance and C64 sheets precision is 21% to 64%:
  one Wikidata item covers every version of a game, so a route can be another version. The CLI and MCP answers now say
  so, with the measured rate, whenever a game had versions on several platforms.

**What changed since the survey, and how far to trust it.** One statement
([`changed-since.cypher`](queries/changed-since.cypher), generated from the route query) replays every game in the
store on the survey date (April 15, 2023) and today. It finds **163 games** that lost every legal way to play through
the big stores and subscriptions (70 left a subscription and 93 were delisted), and 189 more on Antstream, whose end
dates we infer from archived copies of its games list. Read that list as leads, not verdicts. A random spot check of
its first version (20 of the 201 it held then) found 11 of 20 confirmed gone, 6 still sold somewhere the graph did
not list and 3 unsure, and 4 of 6 Antstream games confirmed gone
([`eval/lost-check/check.md`](eval/lost-check/check.md): checked by Claude Code, one evidence link per game). Most
misses were games that left PS Plus but stayed on the PlayStation Store, so we then checked every one of the 1350 PS4
and PS5 games in our PS Plus history against the store: 999 of them are still sold, those misses are routes now, and
the list fell to its current size. Two misses remain gaps: Crysis 2 Maximum Edition (Steam) and Guild Wars Nightfall
(inside Guild Wars Reforged). The other
way, 34 games the survey found out of print can be played today; an earlier check of 26 of them confirmed 20
([`eval/came-back-check.md`](eval/came-back-check.md)). All lists: [`eval/changed-since.md`](eval/changed-since.md).

## What Relate does here

Each Relate feature below carries part of the answer; the [details](#how-it-uses-relate) say how.

| Relate feature | What it does in Playable Today | See it |
|---|---|---|
| Quantified path patterns (`-{0,3}`) | Walks from a game through its remasters, ports and compilations to everything it lives on in | [`queries/routes.cypher`](queries/routes.cypher) |
| `CALL (…) { … UNION … }` subqueries | One branch per way to get it (buy, subscription tier, your own copy, backward compatibility), so the whole answer is one statement | the same file |
| Properties on relationships | Dated `from`/`until` on listings, offers and ports make `$asof` replay any day; `same: true` keeps a remake from counting as the original | the date slider; `--asof 2020-12-01` |
| Graph type (schema) | The engine refuses a write with a missing key, a wrong type or the wrong labels at an edge's ends | `SHOW CURRENT GRAPH TYPE` ([`schema.cypher`](queries/schema.cypher)) |
| Full-text index and `SEARCH` | Finds the game from a misspelt title ("super mario sunshin") | the search box; `playable "<title>"` |
| Transactions | The nightly Game Pass update lands as one transaction; "what would one delisting erase" writes, measures and rolls back | [`live.py`](src/playable/live.py); `playable what-if` |
| Single-file store, read-only connections | One <!--s:mb-->7.8 MB<!--/s--> `.rl` file in git; the CLI, the MCP server and the tests read it at the same time | [`data/playable.rl`](data/playable.rl) |
| WebAssembly and OPFS | The whole graph runs in a browser tab: no server, no account | https://abrahampaulj.github.io/playable-today/ |
| Relate CLI | Runs the same `.cypher` files with no Python installed | `relate query` on [`routes.cypher`](queries/routes.cypher) ([command](#setup-and-run)) |
| MCP (`relate serve --mcp`) | Agents query the graph directly; our MCP server adds task tools on top | [`relate-mcp-transcript.md`](docs/relate-mcp-transcript.md) |

CI checks that the browser returns exactly the Python answers and that Relate's own MCP server agrees with them.

## Use case

"Can I still play this?" is a question about relationships, not a lookup. A game you remember usually is not sold as
itself any more. It survives as a remaster, a port, a track inside a compilation, an emulated release inside one tier
of a subscription, or a disc your new console still reads. Each of those is a hop, and each hop has its own dates:
collections get delisted, catalogue games leave, consoles launch.

Who it is for: a player deciding whether a game is worth chasing, which subscription tier to keep, or which one
console or tier unlocks most of their wish list (instead of buying the wrong $70 collection or a year of the wrong
tier), and the preservation people who measure how much of game history is still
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

This schema is enforced by the engine: the build sets it as a Relate graph type
([`queries/schema.cypher`](queries/schema.cypher), `ALTER CURRENT GRAPH TYPE SET { (:Work => {key :: STRING IS KEY, …}), … }`)
before loading anything, so a write with a missing key, a wrongly typed date or the wrong labels at an edge's ends is
refused (`SHOW CURRENT GRAPH TYPE` prints it; saved query
[`graph-type.cypher`](queries/saved/graph-type.cypher)).

## How it uses Relate

- **Mode: single file** (`data/playable.rl`, <!--s:mb-->7.8 MB<!--/s-->, compacted with `relate clone`).
- **Why this mode:** the graph is a dataset you download, open and query, not a service. One file is what a judge
  clones, what CI rebuilds on three operating systems, and what the CLI, Relate's own CLI and the MCP server open
  read-only (several readers at once). For the browser the same graph is built as a **directory** store and packed
  into Relate's OPFS layout, so the page opens a ready-made store read-only instead of replaying inserts (see
  [`tools/opfs_pack.py`](tools/opfs_pack.py)): one graph, three storage forms, each where it fits.
- **What the graph models:** <!--s:works-->29.7k<!--/s--> games and compilations (Wikidata items),
  <!--s:releases-->66.8k<!--/s--> releases (Hamster's Arcade Archives line among them),
  <!--s:platforms-->36<!--/s--> platforms, <!--s:services-->11<!--/s--> subscription tiers and
  <!--s:stores-->11<!--/s--> stores, joined by <!--s:rels-->187.8k<!--/s--> relationships
  (<!--s:dated-->57.7k<!--/s--> of them carry the real date a listing, offer or port started or ended); store listings
  checked by harvesters, with hand-audited title matches, for <!--s:checked-->26.7k<!--/s--> releases, Xbox 360
  backward-compatible titles included (counts are read from the store by
  [`tools/readme_stats.py`](tools/readme_stats.py); sources in
  [Where the data lives](#where-the-data-lives)).
- **Where Relate does the work:**
  - **One Cypher statement answers the question** ([`queries/routes.cypher`](queries/routes.cypher)): a quantified
    path `(w)<-[:DERIVED_FROM {same: true}]-{0,3}(v)` from the game to everything it lives on in, then a
    `CALL (r, v, asof) { … UNION … }` with one branch per way to get it (buy, subscription tier, your own copy on
    its console or through backward compatibility), each filtered by the dates on its edges and by
    `(p)<-[:PLAYS]-{0,1}(hw)` for what your hardware runs.
  - **Time travel is a parameter:** listing, offer, port and backward-compatibility edges carry `from`/`until` where a
    source dates them, and consoles their launch date, so `$asof` replays any date. The evaluation
    replays April 15, 2023.
  - **Full-text search** (`CREATE FULLTEXT INDEX … ON EACH [n.title]`, `SEARCH … FOR $q`) finds the game from a
    misspelt title.
  - **"Which one purchase opens most of my list"** is one statement for the whole list
    ([`queries/purchases.cypher`](queries/purchases.cypher), generated from `routes.cypher` so the two cannot drift):
    `UNWIND $works`, the same walk with every console and tier counted as owned, then grouped in Cypher by what each
    route needs beyond what you own (`device_id`, `via_id`). Seven games take about 0.3 s.
  - **Same game vs related game is an edge property:** remasters, ports, compilations and edition re-releases are
    `DERIVED_FROM {same: true}` and the walk follows them; remakes and games merely based on it are listed beside
    the answer as related ([`queries/related.cypher`](queries/related.cypher)), never as a way to play the original.
  - **Saved queries and your own Cypher:** [`queries/saved/`](queries/saved/) holds questions about the catalogue
    itself (games sold today only inside a compilation; games per subscription tier; what joined or left a
    subscription since a date; store delistings; the nightly feed runs; the graph type). The page lists them in **Query the graph
    yourself**, with an editable Cypher box on the read-only store (Relate refuses writes), and Relate's CLI runs the
    same files: `relate query --toon --database data/playable.rl --read-only --param asof='"2026-12-07"' <
    queries/saved/tiers-by-catalogue.cypher`. Dates from our first harvest day (when we first saw or missed a game,
    not when it happened) are flagged on the edge and left out of the joined/left/delisted queries.
  - **What one delisting would erase** is a write that is never kept
    ([`src/playable/whatif.py`](src/playable/whatif.py)): in one transaction, close one `SELLS` or `OFFERS` edge as of
    a date, re-run the route query for every game that release carries, report which games lose every legal route,
    then roll back. It runs on the committed store itself, opened writable: since Relate 1.6.0 a close with nothing
    committed leaves a single-file store untouched (our #1390), and a read-only handle refuses the write outright (our
    #1389). The output says whether the file's size and mtime are unchanged; tests also check its bytes.
    Delisting *Super Mario 3D All-Stars* on December 1, 2020 erases Super Mario 64, Sunshine and Galaxy, which is what
    happened on March 31, 2021.
  - **See the graph:** the page draws the current game's neighbourhood in 3D (three.js, loaded only when the view
    opens) from one more statement, [`queries/graph.cypher`](queries/graph.cypher) (the works the route query walks,
    their releases, platforms, stores and tiers, with every dated edge). Each route on the cards lights up as a path
    over those edges; moving the date fades out the edges it excludes. Click a node or edge for its source.
  - **The same statement, byte for byte, runs in four places:** Python (`relate-db`), Relate's own CLI, the browser
    (Relate WASM in a Web Worker, opening the store from OPFS), and an MCP server for agents. CI checks the browser
    gives exactly the Python answers.
- **We helped improve Relate itself: four issues found while building, all four confirmed by the maintainers and fixed
  in merged pull requests, all four shipped in [Relate 1.6.0](https://github.com/relatedb/relate/releases/tag/v1.6.0)**
  (Dec 8). This repo now runs on 1.6.0 and has dropped its workarounds. Rerun on 1.6.0, the survey replay gives the
  same numbers, and the AI evaluation's graph arm gives the same 65 of 65 answers on its frozen store
  ([`graph_answers_relate160.json`](eval/agents5/graph_answers_relate160.json)); the model arms were not rerun. Each
  report came with a minimal repro script, kept in [`docs/upstream/`](docs/upstream/):

  | Issue | What we found | Fixed by |
  |---|---|---|
  | [#1339](https://github.com/relatedb/relate/issues/1339) | A variable-length or quantified pattern bound at its right end was walked from the unbound left end: 250–1000× slower, linear in graph size | [#1427](https://github.com/relatedb/relate/pull/1427): the planner now reverses right-bound patterns (also closed duplicate #1370) |
  | [#1343](https://github.com/relatedb/relate/issues/1343) | MCP `read_cypher` refused read-only `CALL { }` subqueries, so a `--read-only` server could not run them | [#1434](https://github.com/relatedb/relate/pull/1434): a `CALL` subquery is now classified by its body (ADR-0820) |
  | [#1389](https://github.com/relatedb/relate/issues/1389) | A read-only connection accepted writes inside an explicit transaction and refused only at `COMMIT` | [#1437](https://github.com/relatedb/relate/pull/1437): the write is refused at the statement |
  | [#1390](https://github.com/relatedb/relate/issues/1390) | Python `close()` rewrote a single-file `.rl` store even with nothing committed, so a committed store showed as modified | [#1411](https://github.com/relatedb/relate/pull/1411): `close()` skips the checkpoint when nothing is pending |

## Setup and run

Prerequisites: Python 3.10+ (tested on 3.11; on a Mac use a python.org or Homebrew Python, not the system 3.9).
Nothing else for the CLI; the store is in the repo.

```bash
git clone https://github.com/AbrahamPaulJ/playable-today && cd playable-today
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -U pip && pip install -e .     # relate-db==1.6.0 and pyyaml

playable "Super Mario Sunshine" --own switch2,nso-expansion
playable "Super Mario Sunshine" --own switch,nso-expansion --asof 2020-12-01
playable "Turtles in Time" --own ps5
playable "F-Zero GX" --own switch,nso-expansion      # nothing yet: says which purchase would open a route
playable "Super Mario 64" --own n64                  # your own copy on its own console counts too
playable "Super Mario Sunshine" "F-Zero GX" "Halo: Combat Evolved" --own switch,nso-expansion   # which one purchase opens most
playable ids                                          # every platform, subscription and store id
playable what-if --delist eshop-switch "Super Mario 3D All-Stars" --asof 2020-12-01   # what one delisting would erase
```

The output of each command in this README is in [`docs/expected/`](docs/expected/) (as of December 7, 2026; a test
runs every command and compares, so these docs cannot drift from the code).

**No Python at all:** Relate's own CLI runs the same statement on the same file
([install](https://relatedb.ai/docs/get-started/install/); the repo is pinned to 1.6.0, the same version as the
Python package: the [v1.6.0 binaries](https://github.com/relatedb/relate/releases/tag/v1.6.0), or
`bash tools/install_relate_cli.sh` on Linux and macOS):

```bash
relate query --toon --database data/playable.rl --read-only --param work='"Q639955"'   --param 'owned=["switch2","nso-expansion"]' --param asof='"2026-12-07"' < queries/routes.cypher
```

**Agents (MCP).** Add to Claude Code / Claude Desktop (`.mcp.json` or `claude_desktop_config.json`):

```json
{"mcpServers": {"playable-today": {"command": "/path/to/.venv/bin/playable-mcp"}}}
```

Tools: `find_game`, `ways_to_play`, `what_to_buy`, `what_opens_my_list`, `what_if_delisted`, `list_ids` (read-only). Relate's own
`relate serve --database data/playable.rl --mcp stdio --read-only` also works for ad-hoc Cypher (`get_schema`,
`read_cypher`), including the route query with its `CALL { }` subquery, which 1.5.0 refused (our report #1343, fixed
by #1434 in 1.6.0): a scripted session (schema, three saved queries, the route query) is in
[`docs/relate-mcp-transcript.md`](docs/relate-mcp-transcript.md), and a test checks its answers equal the Python
library's.

**Browser.** https://abrahampaulj.github.io/playable-today/, or locally:

```bash
python -m playable.export && python tools/web_assets.py   # packs the store into web/public/data/
cd web && python -m http.server 8000                       # then open http://localhost:8000
```

**Rebuild everything from the sources** (under a minute): `python -m playable.build`. Tests: `pip install -e ".[dev,harvest]"`
then `pytest`. Evaluation (about 10 minutes): `python -m playable.eval`.

## Where the data lives

- **The store:** [`data/playable.rl`](data/playable.rl) (Relate 1.6.0, single file).
- **Its sources:** [`data/sources/<harvester>/*.csv`](data/sources/), one folder per source, each with a `report.md`
  saying what was read, how it was matched, and what was skipped. The CSV contract is
  [`docs/DATA.md`](docs/DATA.md). Hand-curated facts (platforms, subscription tiers, which console plays which) are
  in [`data/curated/`](data/curated/), each with an official URL.
- **Ground truth:** [`data/vghf/`](data/vghf/) (the VGHF / Software Preservation Network survey workbook, CC BY 4.0).
- **Live updates:** a nightly GitHub Action re-reads the Game Pass catalogue and writes the changes into
  `data/playable.rl` in **one Relate transaction** ([`src/playable/live.py`](src/playable/live.py)): joins get an
  `OFFERS` edge dated that day, leaves get their edge closed (`until`), a `(:FeedRun)` node records the run, and a
  feed that would change more than 25% of the catalogue at once is refused. History stays in the graph, so `$asof`
  replays any day.

## Evaluation

The Video Game History Foundation and Software Preservation Network labelled 4,173 games as in or out of release on
April 15, 2023 ([data](data/vghf/), CC BY 4.0). We replay the graph as of that date, for someone who owns every
then-current console and every subscription tier, and ask the same question. Full report: [`eval/report.md`](eval/report.md)
(`python -m playable.eval` rebuilds it).

On the whole-game sheets (Historical games + PlayStation 2, 1,200 games that map to a Wikidata item):

| Answer | Finds (recall) | Precision |
|---|---|---|
| Direct lookup: the game sold as itself | 66% | 91% |
| **Graph walk: remasters, ports, compilations, subscription tiers** | **83%** | **90%** |

- The walk finds 39 more of the available games at about the same precision (186 against 147). Across all six
  sheets, of the available games only a hop finds, 46 come through a subscription tier, 38 through a compilation
  and 6 through a remaster, port or emulated re-release.
- **Games come back:** the same query run as of today finds 34 games the survey marked unavailable on these sheets.
  We checked the first 26 by hand ([`eval/came-back-check.md`](eval/came-back-check.md)): **20 confirmed** (Metal
  Gear through the Master Collection, Mario Clash through Nintendo Classics, ...), 2 were in fact already available
  in 2023, 3 have no arrival date we can prove, and 1 was our matching error (now fixed). The other 8 came from the
  Dec 8 data additions and are not yet checked by hand.
- Remakes never count: the walk follows only same-game links, on both dates.
- Disagreements are listed in `eval/results.json`, not hidden. On the Game Boy, Game Boy Color, Game Boy Advance and
  Commodore 64 sheets precision is low (23–62%): those sheets ask about one platform's version, and Wikidata keeps
  one item for every version of a game, so the SNES original on Nintendo Switch Online counts for the GBA port.

### Against AI assistants, on questions nobody had seen

Five pre-registered runs ([`eval/agents*/`](eval/)) asked realistic questions ("I own a Switch 2 and the Expansion
Pack: how can I legally play X today?", "...on March 3, 2021?", "of these 7 games, which can I play, and which one
purchase opens the most?") to Claude and GPT, with and without web search, to Claude with our MCP server, and to the
graph itself. Each run's questions and plan were committed before any answer existed, and every disagreement was
graded by hand against store pages, official posts or archived captures; when our graph was wrong it counted against
us, and when the question-writer was wrong the correction is listed in that run's report.

Runs 1-3 showed where the graph fell short (missing store listings, compilations, dated catalogue history). We fixed
each gap as a class at its source (new harvesters, each with its own report), then measured again on fresh questions:

| Fresh run | Graph right (yes/no) | GPT + web search | Claude + web search | Claude + our MCP |
|---|---|---|---|---|
| 2 | 40/51 | 50/51 | 51/51 | 43/51 |
| 3 | 49/55 | 55/55 | 51/55 | 49/55 |
| 4 | 51/54 | 54/54 | 52/54 | 51/54 |
| **5** | **50/53** | **51/53** | **51/53** | **52/53** |

In run 5 ([report](eval/agents5/report.md)), Claude with Playable Today's MCP server was the most accurate of the four
and named no wrong route; GPT with web search found the most routes (98% against 95%) but named two that do not exist.
Across runs 4 and 5 the graph named **no wrong route** (0 of 38 claimed) and picked the right "one purchase that opens
the most of my list" in 19 of 20 lists, against 14 (Claude + web search) and 15 (GPT + web search). The arms are within two questions of
each other in run 5, so the honest summary is: **level with an AI using web search, with a source on every hop, for any
past date, offline, and about 40% of Claude + web search's cost** (run 4's measured token cost). The data was tuned on
runs 1-4's questions, which is why only fresh runs are quoted here.

**Run 6, lists only** ([report](eval/agents6/report.md)). Run 5's one lead was on lists, a secondary measure with
10 lists, so run 6 asked only that, on 12 new lists (82 games no earlier run asked), pre-registered with the truth
committed before any answer existed. The truth was established by Claude Code agents against store pages and
catalogues, one evidence link per route; the routes the arms claimed beyond it were checked one by one
([adjudication](eval/agents6/adjudication.md)). The lead held: the numbers are in [For judges](#for-judges). The
graph's two misses are data gaps: a game now sold only inside a later bundle (Doom II in "DOOM + DOOM II") and a
collection it has no listing for (Soccer Kid Collection on Switch).

## Limits (honest list)

- US stores and catalogues only, digital purchases and subscriptions. Buying a used disc is out of scope; a copy you
  already own counts (on its own console, or through backward compatibility).
- Wikidata is the backbone, so a game missing there is missing here, and Wikidata keeps one item for every version of
  a game (the SNES and GBA *Donkey Kong Country* are one item).
- Some console store listings could not be checked; those routes say "listing not checked" instead of pretending.
  Being on Microsoft's backward-compatibility list is not taken as being on sale: each Xbox 360 / original Xbox title
  is looked up in the Microsoft Store, and delistings are dated from delistedgames.com where it has the date.
- A store listing whose start date no source gives is treated as on sale since the release; a delisting no source dates
  is only known from the day we checked. Epic listings are dated from the first archived capture of their page and
  Steam/GOG periods from archived captures, so a start can be late and an end early, never the reverse. About 800
  Steam/GOG products could not be checked in the archive yet ([`data/sources/pchistory/report.md`](data/sources/pchistory/report.md)).

## Tools used

- **Relate capabilities:** the Python library (`relate-db` 1.6.0), WebAssembly (`@relate/relate-wasm` 1.6.0, store in
  OPFS), the `relate` CLI, Relate's MCP server, and in Cypher: quantified paths, `CALL` subqueries with `UNION`, a
  graph type, a full-text index, explicit transactions (see [What Relate does here](#what-relate-does-here)).
- **Third-party:** three.js (the graph view, from jsDelivr), PyYAML; for harvesting requests, mwparserfromhell and
  openpyxl; for tests pytest and Playwright; for the video ffmpeg and the caption tool of
  [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill).
- **AI tools:** the code, data harvesters and docs were written with Claude Code (Anthropic). The evaluation asks
  Claude (Anthropic, through Claude Code) and GPT (OpenAI, through Codex CLI) the questions; the app itself calls no
  AI model and needs no API key. The video's voice is synthetic: Kokoro, run locally.

## Credits and licences

Code: Apache-2.0 ([LICENSE](LICENSE)). Data: Wikidata (CC0), Wikipedia (CC BY-SA; every Wikipedia-derived edge cites the exact revision), VGHF /
SPN survey (CC BY 4.0), store and catalogue pages cited per edge. Built with Relate 1.6.0 (Apache 2.0). Not affiliated
with Nintendo, Sony, Microsoft, Valve, GOG or Neo4j. Built with help from Claude Code (Anthropic).

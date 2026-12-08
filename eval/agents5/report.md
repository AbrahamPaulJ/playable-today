# Agents eval, run 5: new questions after compsweep and pchistory

Pre-registered in [`PLAN.md`](PLAN.md) (commit 202994a; sha256 in its message, LF: PLAN.md `8186aba1...`,
questions.json `2c1e1cc3...`, both unchanged since) before any arm answered. 55 single questions (30 "today", 25
dated) plus 10 list questions (62 games). No game was asked in runs 1-4, by QID or folded title (298 QIDs and 311
titles excluded). Four arms: the graph, claude-relate, claude-web and gpt-web: 195 model answers and 65 graph
answers, kept with their tool calls in [`raw/`](raw/) and [`graph_answers.json`](graph_answers.json).

Every claimed route and every named purchase was judged by hand against a store page or store API (Steam, GOG,
Nintendo eShop search, PlayStation Store concept pages, Xbox store), PlayStation's PS Plus catalog lists, a Wayback
capture, a platform-holder post, news or Wikipedia: [`adjudication.md`](adjudication.md), generated from the rules in
[`truth.py`](truth.py) by [`adjudicate.py`](adjudicate.py), which also writes [`truth.json`](truth.json) and
[`scores.json`](scores.json). No LLM judged anything. The graph's answer was never taken as the truth; graph errors
count against us. Every table below is copied from `scores.json` by script, not retyped.

- **Runs:** all four arms ran on 2026-12-08 between 11:33 and 12:15 UTC (22:03-22:45 Adelaide); the prompts say
  "today is December 9, 2026" (Deviation 1). The graph and claude-relate read **`data/playable.rl` as committed at
  41518c8**, sha256 `81417119dc082baa44cdd153fabe327a5344c4a4084ec7fe1e40efbd2145b107`, from a frozen copy outside the
  repo checked by sha256 before every call. No commit touched `src/`, `queries/` or `data/` during the run (HEAD was
  the pre-registration commit 202994a throughout). The graph answered as of each question's date.
- **Why this run:** run 4 found the graph 3 behind gpt-web on unseen single questions (51/54 vs 54/54), with every
  miss a missing compilation link or a missing historical Steam/GOG listing. Two data sources were then built to fix
  those classes (`data/sources/compsweep/`, `data/sources/pchistory/`) and the store rebuilt (41518c8). Runs 1-4 all
  tuned the data; run 5's questions did not.

## Headline (55 single questions: 30 "today" + 25 dated)

| Arm | Playable yes/no correct | Route recall (mean) | True routes found | Answers with a wrong route | Wrong / claimed routes | Fully right | Median s | Median tool calls |
|---|---|---|---|---|---|---|---|---|
| **graph** (our CLI, no model) | 50/53 | 85% | 18/22 | 0 | 0/19 | 50/55 | 0.2 | 0 |
| **claude-relate** (Sonnet 5.5 + our MCP server only) | 52/53 | 95% | 21/22 | 0 | 0/22 | 52/55 | 12.9 | 4 |
| claude-web (Sonnet 5.5 + WebSearch/WebFetch) | 51/53 | 88% | 19/22 | 0 | 0/20 | 51/55 | 15.0 | 1 |
| gpt-web (gpt-6-luna + web search) | 51/53 | 98% | 21/22 | 2 | 2/23 | 51/55 | 20.2 | 2 |

Two questions are undetermined and left out of yes/no: t02 (the only candidate route is the Pac-Man World Re-PAC
remake) and t22 (the only candidate route is PS Plus Premium's PS3 cloud streaming, which could not be verified for
December 2026; see Sensitivity). That leaves yes/no out of 53. Recall is over 22 true routes on the 18 playable
questions. "Fully right" means the yes/no is right, at least one true route is named when the game is playable, and
no route is wrong; it is out of 55, and the two undetermined questions count as not fully right for every arm. Every
answer parsed.

| Arm | "today" yes/no (28) | "today" recall (8 routes) | dated yes/no (25) | dated recall (14 routes) | dated events right on every date (12) |
|---|---|---|---|---|---|
| graph | 27/28 | 88% | 23/25 | 83% | 10/12 |
| claude-relate | 27/28 | 88% | 25/25 | 100% | 12/12 |
| claude-web | 28/28 | 100% | 23/25 | 79% | 10/12 |
| gpt-web | 26/28 | 100% | 25/25 | 96% | 12/12 |

## List stratum (secondary; never pooled into the headline)

10 lists, 62 games, each graded with the "today" rules. Two games are undetermined (l02.2 Disgaea, whose only Switch
candidate is Disgaea 1 Complete, called "a HD remake" by Wikipedia; l08.5 Civilization Revolution, PS3 streaming
only), so yes/no is out of 60. There are 24 true routes over 19 playable games.

| Arm | per-game yes/no (60) | route recall (24 routes) | wrong / claimed routes | best purchase right (10) | lists fully right (10) |
|---|---|---|---|---|---|
| graph | 57/60 | 82% (20) | 0/21 | 9/10 | 7/10 |
| claude-relate | 56/60 | 76% (19) | 0/20 | 9/10 | 6/10 |
| claude-web | 56/60 | 81% (18) | 3/23 | 8/10 | 6/10 |
| gpt-web | 57/60 | 61% (13) | 1/15 | 8/10 | 5/10 |

Per list (yes/no right / scored games, then the purchase as graded: + right, - wrong):

| List (owned) | true best purchase | graph | claude-relate | claude-web | gpt-web |
|---|---|---|---|---|---|
| l01 (ps5) | pc | 5/5 + pc | 5/5 + pc | 5/5 + pc | 4/5 + pc |
| l02 (switch2-exp) | none / pc | 6/6 + pc | 5/6 + pc | 6/6 + none | 6/6 + pc |
| l03 (switch-nso) | xboxone / xboxseries | 4/5 - pc | 4/5 - pc | 5/5 - pc | 5/5 - pc |
| l04 (switch-exp) | pc | 7/8 + pc | 7/8 + pc | 8/8 + pc | 7/8 + pc |
| l05 (switch-nso) | pc / ps4 / ps5 | 5/6 + pc | 5/6 + pc | 6/6 + pc | 6/6 + pc |
| l06 (xsx-ultimate) | pc | 5/5 + pc | 5/5 + pc | 4/5 + pc | 5/5 + pc |
| l07 (pc) | switch / switch2 | 7/7 + switch | 7/7 + switch | 7/7 + switch | 6/7 + switch |
| l08 (ps5-premium) | none | 7/7 + none | 7/7 + none | 5/7 - pc | 7/7 - pc |
| l09 (pc-gamepass) | switch / switch2 / xboxone / xboxseries | 6/6 + switch | 6/6 + switch | 6/6 + switch | 6/6 + xboxseries |
| l10 (ps5) | pc | 5/5 + pc | 5/5 + pc | 4/5 + pc | 5/5 + pc |

## Run 1-5 context (not the same test)

| Run (questions) | graph yes/no | claude-relate | claude-web | gpt-web | note |
|---|---|---|---|---|---|
| 1 (39, chosen with the graph) | 37/39, 88% | 37/39, 88% | 37/39, 94% | 36/39, 89% | questions drawn from the graph's own data |
| 2 (51 scored, chosen without it) | 40/51, 50% | 43/51, 64% | 51/51, 90% | 50/51, 93% | before the data-coverage push |
| 3 (55, new games) | 49/55, 85% | 49/55, 85% | 51/55, 80% | 55/55, 89% | after the push |
| 4 (54 scored, new games and events) | 51/54, 78% | 51/54, 78% | 52/54, 83% | 54/54, 92% | data since tuned on its misses (compsweep, pchistory) |
| **5 (53 scored, new games and events)** | **50/53, 85%** | **52/53, 95%** | **51/53, 88%** | **51/53, 98%** | this run, store 41518c8 |

Each cell gives single-question yes/no and mean route recall. Run 4's list stratum: graph 58/61 and 10/10 best
purchases, claude-relate 58/61 and 9/10, claude-web 59/61 and 6/10, gpt-web 55/61 and 7/10 (after its post-run
correction).

## What it says

- **The graph alone is still one question behind the web arms, but no longer three.** On single questions it scored
  50/53 against 51/53 (claude-web) and 51/53 (gpt-web); run 4's gap to gpt-web was 3. Recall rose from 78% to
  85%, against 88% and 98%. With 53 scored questions, one question is about 2 points; the four arms are
  within 2 questions of each other.
- **claude-relate (Sonnet + our MCP server) was the best single-question arm: 52/53, recall 95%, every dated
  event right on every date (12/12, as gpt-web), and no wrong route.** It beat the graph because it read past the tool
  twice (d15, d25; below). On lists it was one game behind the graph.
- **The two classes fixed after run 4 held on new questions.** Every dated question about a historical Steam/GOG
  listing was right (Spec Ops: The Line before and after its January 2024 delisting; Silent Hill 4 before and after
  its 2020 GOG debut), and compilations already in the data were found (Kingdom Hearts HD 1.5+2.5 on Epic, Mega Man X
  Legacy Collection, Super Mario 3D All-Stars on both sides of its eShop removal, Cowabunga Collection, Purrfect
  Collection, Rugrats: Retro Rewind, Toy Story: Retro Roundup, Blizzard Arcade Collection and Retro Classics).
- **Every graph miss is still the compilation class: a collection the data does not link to the game inside it.**
  Six yes/no misses (below), all "not playable" for a game that is playable. The class was narrowed, not closed:
  compsweep covered 41 compilations, and these are others.
- **The graph and claude-relate never named a wrong route** (0 of 19 and 0 of 22 single routes; 0 of 21 and 0 of 20
  list routes). gpt-web named an iPhone App Store route for a Switch owner (t03), an Antstream subscription the asker
  does not own (t19) and a Game Boy NSO route for a game not in it (l03.5); claude-web named the delisted SEGA Genesis
  Classics twice (l08.3, l08.6) and an unreleased Cosmi collection (l10.1).
- **Best purchase: graph and claude-relate 9/10, both web arms 8/10.** The graph's one miss (l03) is a new kind of
  error for it: a remake counted as the game (below). Every arm missed l03.
- **Speed and cost:** the graph answers in about 0.2 s with no model; claude-relate's median was 12.9 s and 4 tool
  calls, at $1.56 for 65 answers (CLI estimate) against $3.68 for claude-web.

## Dated events

ok = right, **X** = wrong yes/no.

| Event (owned set) | dates | graph | claude-relate | claude-web | gpt-web |
|---|---|---|---|---|---|
| Spec Ops: The Line delisted from Steam/GOG Jan 2024 (PC) | d01 / d02 | ok / ok | ok / ok | ok / ok | ok / ok |
| Silent Hill 4 on GOG 2020-10-02 (PC) | d03 / d04 | ok / ok | ok / ok | ok / ok | ok / ok |
| Kingdom Hearts HD 1.5+2.5 on Epic 2021-03-30 (PC) | d05 / d06 | ok / ok | ok / ok | ok / ok | ok / ok |
| Republic Commando on PS4 2021-04-06 (PS5) | d07 / d08 | ok / ok | ok / ok | ok / ok | ok / ok |
| Super Mario 3D All-Stars 2020-09-18 to 2021-03-31 (Switch, no NSO) | d09 / d10 / d11 | ok / ok / ok | ok / ok / ok | ok / ok / ok | ok / ok / ok |
| KOTOR original-Xbox BC 2017-10-24 (Xbox One) | d12 / d13 | ok / ok | ok / ok | ok / **X** | ok / ok |
| Heretic + Hexen, Game Pass day one 2025-08-07 (Series X + Ultimate) | d14 / d15 | ok / **X** | ok / ok | ok / ok | ok / ok |
| Syphon Filter 2 in PS Plus Premium 2022-09-20 (PS5 + Premium) | d16 / d17 | ok / ok | ok / ok | ok / ok | ok / ok |
| Pokemon Snap in NSO N64 2022-06-24 (Switch + Exp.) | d18 / d19 | ok / ok | ok / ok | ok / **X** | ok / ok |
| Mega Man X Legacy Collection 2018-07-24 (PC) | d20 / d21 | ok / ok | ok / ok | ok / ok | ok / ok |
| Gargoyle's Quest in NSO Game Boy 2023-02-08 (Switch + NSO) | d22 / d23 | ok / ok | ok / ok | ok / ok | ok / ok |
| Halo: The Master Chief Collection 2014-11-11 (Xbox One) | d24 / d25 | ok / **X** | ok / ok | ok / ok | ok / ok |

claude-web's two misses (d13, d19) were answered from memory with no search ("I didn't check this"); its median on
dated questions was 0 tool calls. Recall on the dated stratum: the graph and claude-relate found both routes on d17
(Premium and the $9.99 purchase); claude-web and gpt-web each missed the purchase.

## Which items each arm got wrong (yes/no)

- **graph:** t23, d15, d25; lists l03.5, l04.1, l05.6.
- **claude-relate:** t23; lists l02.7, l03.5, l04.1, l05.6.
- **claude-web:** d13, d19 (from memory, no search); lists l06.3 (missed Toy Story: Retro Roundup on Xbox), l08.3
  and l08.6 (SEGA Genesis Classics, delisted 2024-12-06), l10.1 (an unreleased Cosmi collection).
- **gpt-web:** t03 (iPhone App Store for a Switch owner), t19 (Antstream, not owned); lists l01.3 (missed the LEGO
  Star Wars II PSP classic), l04.1, l07.6 (missed Ninja Commando on GOG and the Microsoft Store).

## Graph errors found (store 41518c8; counted against us; data not edited)

Six yes/no misses, all "not playable" for a playable game, no wrong route; plus one wrong best purchase.

1. **Compilation contents missing (4 yes/no).**
   - t23: Operation C (Game Boy) is in Contra Anniversary Collection (Switch eShop, 2019).
   - d25: Halo 2 is in Halo: The Master Chief Collection (Xbox One, 2014-11-11). claude-relate got it from its own
     knowledge after the tool returned nothing.
   - l04.1: Todd's Adventures in Slime World (Lynx) is in The Epyx Collection: Handheld (Switch, 2024). Only
     claude-web found it.
   - l05.6: RayCrisis is in Ray'z Arcade Chronology and RayStorm x RayCrisis HD Collection (Switch, 2023).

   Fix: keep extending compsweep's contents lists (publisher collections: Konami, Atari/Epyx, Taito/ININ, Halo MCC).
2. **Collection in the data but typed "derivative", so the route walk does not follow it (1 yes/no).** d15: the
   store has Heretic + Hexen (Q135678922) with Game Pass and Microsoft Store routes, but as a derivative of Heretic,
   not as containing it. claude-relate found it with `find_game` and counted it; the graph did not.
   Fix: re-type re-releases that contain the original (Nightdive/id enhanced re-releases) as "includes".
3. **Renamed re-release (1 yes/no).** l03.5: Maru's Mission is in Ninja JaJaMaru: Retro Collection (Switch, $14.99)
   as "Ninja JaJaMaru: The Great World Adventure", its colorized re-release under the Japanese title.
   Fix: match collection contents on regional and alternate titles (Wikidata aliases, Japanese titles).
4. **A remake matched to the original work (1 best purchase).** l03: `my_list` ranked a PC first because the store
   links GOG's "SILENT HILL 2" (the 2024 remake) to the 2001 Silent Hill 2. The right answer is an Xbox (Silent Hill
   HD Collection, backward compatible), which the graph ranked second. A PC owner asking about Silent Hill 2 would get
   a wrong route. Fix: check PC store matches for remakes that reuse the original's title (store release year vs the
   work's year).

Not graph errors, but worth noting: the graph's two "buy (listing not checked)" routes (l01.1 Rugrats: Retro Rewind,
l06.3 Toy Story: Retro Roundup) were both true.

## Where claude-relate differed from the graph

- **d15 (Heretic):** the route walk returned nothing; claude-relate called `ways_to_play` on Heretic + Hexen
  (Q135678922) after `find_game`, saw it marked "derivative", and counted it as a collection containing the original.
  Right, with both routes.
- **d25 (Halo 2):** the tool returned no route; claude-relate answered "playable via the Master Chief Collection" from
  its own knowledge and said so ("I'm relying on my own knowledge ... not on that lookup"). Right.
- **l02.7 (Final Fantasy IV):** claude-relate looked the game up by title, got entries dated 2007 and 2021 instead of
  the 1991 work, and answered "not playable"; the graph, walking the question's QID, found the Pixel Remaster on the
  Switch eShop. Wrong. (Its best purchase for l02, a PC, is still graded right; see the l02 rule.)
- Everything else (all other single questions, list games and nine of ten purchases) matched the graph exactly.

So on new questions claude-relate was right both times it reasoned past an empty or "derivative" tool answer, unlike
run 4, where its one override was wrong; and it lost one list game to a title lookup.

## Sensitivity

- **PS3 streaming in PS Plus Premium (t22 Bolt, l08.5 Civilization Revolution), left out as unverifiable.**
  PlayStation's own Classics list (the gameslist API behind playstation.com/ps-plus/games) lists no PS3 titles; the
  last third-party listing of Bolt is May 2024; PS3 streaming was reported broken in January 2026.
  - If both count as playable: single yes/no graph 51/54, claude-relate 53/54, claude-web 52/54, gpt-web 51/54 (gpt-web
    said Bolt was not playable); lists +1 for every arm (all four said Civilization Revolution was playable).
  - If neither counts: single graph 50/54, claude-relate 52/54, claude-web 51/54, gpt-web 52/54; lists +0 for every arm
    (the denominators grow by one).
  - Either way claude-relate leads (or, in the second case, ties gpt-web on) the single questions; the graph is level
    with gpt-web and one behind claude-web in the first case, and one or two behind both web arms in the second.
- **t02 Pac-Man World vs the Re-PAC remake:** every arm said "not playable"; if the remake counted, all four would lose
  it equally.
- **l02.2 Disgaea vs Disgaea 1 Complete ("HD remake"):** if it is the same game, claude-web gains l02.2 and the right
  best purchase for l02 is "none" (best purchases: graph 8/10, claude-relate 8/10, claude-web 8/10, gpt-web 7/10); if
  it is not, claude-web's "none" is wrong (graph 9/10, claude-relate 9/10, claude-web 7/10, gpt-web 8/10). The main
  table accepts both answers.
- **Free official downloads (l08 Land of Legends, free from its developer's site):** not counted, following run 4's
  Dunnet ruling. If counted, a PC would open it and both web arms' "Windows PC" would be right on l08 (best purchases:
  graph 8/10, claude-relate 8/10, claude-web 9/10, gpt-web 9/10).
- **"buy (listing not checked)" removed** (not pre-registered, as in runs 3-4): the graph's lists drop to 55/60
  (both such routes were true); single questions unchanged.

## Caveats (read before quoting the numbers)

- **Small sample:** 53 scored single questions (22 true routes) and 60 scored list games (24 true routes), one run per
  arm at default sampling. The four arms are within 2 single questions of each other; none of these differences is
  statistically meaningful.
- **Mostly "not playable":** 35 of the 53 scored single questions and 41 of the 60 scored list games are "not
  playable". Recall and the best purchase are the more informative measures; all graph misses are on the playable side.
- **Truth is not exhaustive:** routes nobody found are not in it. "Not playable" truths rest on the grader's searches
  (Steam, GOG, eShop and PS Store APIs/pages, Wikipedia's Nintendo Classics and backward-compatibility tables) and on
  every arm's claims being checked. One grader (the agent that ran the scoring, no search helpers); every verdict is a
  rule in `truth.py`, so any call can be re-judged by editing it.
- **The fixed classes were sampled as run 4 sampled them**, not over-sampled: 4 of 12 events involve Steam/GOG
  history or a PC compilation, as in run 4.

## Deviations from PLAN.md

1. **Prompt date one day ahead.** PLAN.md set "today = December 9, 2026 (the Adelaide date on which the arms run)",
   expecting the arms to start after midnight; they ran 22:03-22:45 Adelaide on December 8 (11:33-12:15 UTC; December
   8 in the US). Every prompt says December 9. No asked game's availability was found to change between December 8
   and 9.
2. **Run order:** the Claude arms ran one after the other (`drive.sh`, added after pre-registration; run 4's 14%
   usage stop was not used, as PLAN.md says); gpt-web ran in parallel with them (run 4 ran its arms concurrently too).
   The pilot answers (t01, d01, l01) are kept as those questions' answers, as in runs 1-4.
3. **Scoring lives in `adjudicate.py`**, a thin copy of run 4's with only the date in two headings changed. This report
   and `video-candidates.md` are written by hand around tables generated from `scores.json`.
4. **A new reason for "undetermined":** runs 2-4 left items out only for remake disputes; run 5 also leaves out two
   items (t22, l08.5) whose only route is PS3 cloud streaming that could not be verified for the run date.
5. **One best purchase graded with two right answers** (l02, because of the Disgaea dispute).
6. **Pre-registered expectations:** none changed by adjudication; d01 and d17 confirmed with both routes.

## Reproduce

```bash
python -I eval/agents5/run.py draw         # refuses if draw.json exists (pre-registered)
python -I eval/agents5/run.py wikidata     # cached
python -I eval/agents5/run.py enwiki       # cached
python -I eval/agents5/run.py build        # refuses if questions.json exists
python -I eval/agents5/run.py hashes       # PLAN.md / questions.json sha256, LF
python -I eval/agents5/run.py store        # frozen copy of data/playable.rl at 41518c8, sha256 checked
python -I eval/agents5/run.py graph        # graph_answers.json
sh eval/agents5/drive.sh claude-relate claude-web gpt-web
python -I eval/agents5/run.py parse
python -I eval/agents5/adjudicate.py       # truth.json, adjudication.md, scores.json and the tables above
```

Raw transcripts contain local paths and session ids; their metadata (not content) is to be scrubbed before the repo
is public. The repo stays private.

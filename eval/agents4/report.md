# Agents eval, run 4: new questions after the data was tuned on runs 1-3

Pre-registered in [`PLAN.md`](PLAN.md) (commit 413d038; sha256 in its message, LF: PLAN.md `88cb4f9d...`,
questions.json `e31255d8...`, both unchanged since) before any arm answered. 55 single questions (30 "today", 25
dated) plus 10 list questions (63 games). No game was asked in runs 1-3, by QID or folded title. Four arms: the graph,
claude-relate, claude-web and gpt-web. That makes 195 model answers and 65 graph answers, kept with their tool calls
in [`raw/`](raw/) and [`graph_answers.json`](graph_answers.json).

Every claimed route and every named purchase was judged by hand against a store page or store API, a Wayback
capture, a platform-holder post, news or Wikipedia: [`adjudication.md`](adjudication.md), generated from the rules in
[`truth.py`](truth.py) by [`adjudicate.py`](adjudicate.py), which also writes [`truth.json`](truth.json) and
[`scores.json`](scores.json). No LLM judged anything. The graph's answer was never taken as the truth; graph errors
count against us.

- **Runs:** all four arms ran on 2026-12-08 between 05:42 and 06:15 UTC (16:12-16:45 Adelaide). The graph and
  claude-relate read **`data/playable.rl` as committed at 00b9cd3**, sha256
  `fd2bc60bc62eb45b42cb9b09f75c15483265c5a4bf0843d656b66e177db47c49`, from a frozen copy outside the repo checked
  by sha256 before every call. No commit touched `src/`, `queries/` or `data/` during the run (HEAD 413d038 is the
  pre-registration commit). Every prompt says "today is December 8, 2026". The graph answered as of each question's
  date.
- **Why this run:** since runs 1-3, the data was improved repeatedly using their questions. On those seen questions
  the graph now scores 212/215 against 207 for gpt-web and 208 for claude-web (`eval/iterate.py`). Those numbers are
  tuned. This run asks whether the lead holds on questions nobody has seen.

## Headline (55 single questions: 30 "today" + 25 dated)

| Arm | Playable yes/no correct | Route recall (mean) | True routes found | Answers with a wrong route | Wrong / claimed routes | Fully right | Median s | Median tool calls |
|---|---|---|---|---|---|---|---|---|
| **gpt-web** (gpt-6-luna + web search) | **54/54** | **92%** | 21/24 | 0 | 0/22 | **54/55** | 19.3 | 2 |
| claude-web (Sonnet 5.5 + WebSearch/WebFetch) | 52/54 | 83% | 19/24 | 1 | 1/21 | 52/55 | 17.0 | 1 |
| **graph** (our CLI, no model) | 51/54 | 78% | 19/24 | **0** | **0/19** | 51/55 | 0.1 | n/a |
| **claude-relate** (Sonnet 5.5 + our MCP server only) | 51/54 | 78% | 19/24 | **0** | **0/19** | 51/55 | 14.4 | 4 |

One question is undetermined and left out of yes/no: t30, where the only candidate route is a remake (see
Sensitivity). That leaves yes/no out of 54. Recall is over 24 true routes on the 20 playable questions. "Fully right"
means the yes/no is right, at least one true route is named when the game is playable, and no route is wrong. It is
out of 55, and t30 counts as not fully right for every arm. Every answer parsed.

| Arm | "today" yes/no (29) | "today" recall (6 routes) | dated yes/no (25) | dated recall (18 routes) | dated events right on every date (12) |
|---|---|---|---|---|---|
| graph | 28/29 | 62% | 23/25 | 82% | 10/12 |
| claude-relate | 28/29 | 62% | 23/25 | 82% | 10/12 |
| claude-web | 28/29 | 88% | 24/25 | 82% | 11/12 |
| gpt-web | **29/29** | 88% | **25/25** | **93%** | **12/12** |

## List stratum (secondary; never pooled into the headline)

10 lists, 63 games, each graded with the "today" rules. Two games are undetermined (l01.6 Seal Online, l02.6 Dunnet),
so yes/no is out of 61. There are 16 true routes over 15 playable games (after the post-run correction of l07.4; see
Deviations 6).

| Arm | per-game yes/no (61) | route recall (17 routes) | wrong / claimed routes | best purchase right (10) | lists fully right (10) |
|---|---|---|---|---|---|
| claude-web | **59/61** | **94%** (15) | 2/18 | 6/10 | 6/10 |
| graph | 58/61 | 81% (13) | **0/13** | **10/10** | **8/10** |
| claude-relate | 58/61 | 81% (13) | 0/13 | 9/10 | 7/10 |
| gpt-web | 55/61 | 69% (11) | 2/15 | 7/10 | 5/10 |

Per list (yes/no right / scored games, then the purchase as graded: + right, - wrong):

| List (owned) | true best purchase | graph | claude-relate | claude-web | gpt-web |
|---|---|---|---|---|---|
| l01 (PC + PC Game Pass) | Antstream (1) | 4/5 + Antstream | 4/5 + Antstream | 4/5 - none | 4/5 + Antstream |
| l02 (PC) | Switch / Switch 2 (1) | 6/6 + | 6/6 + | 6/6 + | 6/6 + |
| l03 (PS5) | PC (2) | 8/8 + | 8/8 + | 8/8 + | 8/8 + |
| l04 (Switch 2 + Exp.) | PC (2) | 8/8 + | 8/8 + | 8/8 + | 8/8 + |
| l05 (PC + PC Game Pass) | Switch / Switch 2 (1) | 3/5 + | 3/5 + | 5/5 + | 4/5 + |
| l06 (Switch + Exp.) | PS5 / PS4 (1) | 5/5 + PS4 | 5/5 + PS4/PS5 | 5/5 - PC | 4/5 - Game Pass |
| l07 (Series X + Ultimate) | none | 4/5 + none | 4/5 + none | 5/5 - Switch | 5/5 - Switch |
| l08 (Switch 2 + Exp.) | PC / PS5 / PS4 (1) | 7/7 + | 7/7 + | 7/7 + | 7/7 + |
| l09 (Switch + NSO) | PC (2) | 6/6 + | 6/6 + | 6/6 + | 6/6 + |
| l10 (PS5 + Premium) | none | 6/6 + none | 6/6 - Switch | 6/6 - Switch | 4/6 - Switch |

## Run 1-3 context (not the same test)

| Run (questions) | graph yes/no | claude-relate | claude-web | gpt-web | note |
|---|---|---|---|---|---|
| 1 (39, chosen with the graph) | 37/39, 88% | 37/39, 88% | 37/39, 94% | 36/39, 89% | questions drawn from the graph's own data |
| 2 (51 scored, chosen without it) | 40/51, 50% | 43/51, 64% | 51/51, 90% | 50/51, 93% | before the data-coverage push |
| 3 (55, new games) | 49/55, 85% | 49/55, 85% | 51/55, 80% | 55/55, 89% | after the push |
| runs 1-3 re-scored (`eval/iterate.py`) | 212/215 | - | 208/215 | 207/215 | **tuned**: the data was fixed on these questions |
| **4 (54 scored, new games and events)** | **51/54, 78%** | **51/54, 78%** | **52/54, 83%** | **54/54, 92%** | this run |

Each cell gives yes/no and mean route recall.

## What it says

- **The tuned lead does not carry over to new questions.** On runs 1-3's questions the graph now beats both web arms
  (212 vs 207 and 208 of 215). On run 4's unseen questions, gpt-web is ahead: 54/54 against the graph's 51/54, with
  recall of 92% against 78%. claude-web is one question ahead of the graph (52 vs 51) and 5 points ahead on recall. The
  gap is smaller than in run 2 (11 behind gpt-web) and about the same as in run 3 (6 behind), so the graph is close
  to level with the web arms but not level.
- **The graph and claude-relate never named a wrong route** (0 of 19 single routes and 0 of 13 list routes). claude-web
  named two not-owned Antstream subscriptions as routes (t29, l01.5), and gpt-web named one (l01.5). Run 3's graph
  had 6 wrong routes, and none of those classes came back.
- **Every graph miss is a "not playable" for a route that exists.** That is missing data, not wrong data. All three
  single misses are on the PC: a DLC compilation (t06) and two historical PC store listings (d01, d04).
- **The graph is best at the single purchase on lists.** It got 10/10, against 7/10 for each web arm. Both web arms
  told the owners of l07 and l10 to buy a Switch, which opens nothing without a Nintendo Switch Online membership.
  `my_list` counts only what one purchase opens. claude-web also recommended a PC on l06 for a GOG pack that is no
  longer sold.
- **The dated stratum is nearly level:** the graph had 23/25 and 10 of 12 events right on every date, against 24/25
  and 11/12 for claude-web and 25/25 and 12/12 for gpt-web. The graph got the one event where the pre-registered
  expectation was wrong (d18, Star Wars: Bounty Hunter's 2015 PS2 classic, still sold in June 2024). Both web arms got
  it too.
- **claude-relate is the graph.** Its yes/no matches the graph's on all 55 single questions and all 61 scored list
  games, with the same routes. It differs only where it reasoned past the tool, and there it was worse (see below).

## Dated events

ok = right, **X** = wrong yes/no.

| Event (owned set) | dates | graph | claude-relate | claude-web | gpt-web |
|---|---|---|---|---|---|
| Alpha Protocol delisted from Steam June 2019 (PC) | d01 / d02 | **X** / ok | **X** / ok | ok / ok | ok / ok |
| System Shock 2 on GOG 2013-02-14 (PC) | d03 / d04 | ok / **X** | ok / **X** | ok / ok | ok / ok |
| Ghostbusters off Steam 2017-02-06, Remastered on Epic 2019-10-04 (PC) | d05 / d06 / d07 | ok / ok / ok | ok / ok / ok | ok / ok / ok | ok / ok / ok |
| MGS Master Collection Vol. 1 2023-10-24 (Switch, no NSO) | d08 / d09 | ok / ok | ok / ok | ok / ok | ok / ok |
| Minish Cap in NSO GBA 2023-02-08 (Switch + Exp.) | d10 / d11 | ok / ok | ok / ok | ok / ok | ok / ok |
| Castlevania Dominus Collection 2024-08-27 (PC) | d12 / d13 | ok / ok | ok / ok | ok / ok | ok / ok |
| Rare Replay 2015-08-04: Blast Corps (Xbox One) | d14 / d15 | ok / ok | ok / ok | ok / ok | ok / ok |
| Legend of Dragoon PS1 classic 2023-02-21 (PS5 + Premium) | d16 / d17 | ok / ok | ok / ok | ok / ok | ok / ok |
| Star Wars: Bounty Hunter, Aspyr 2024-08-01 (PS5) | d18 / d19 | ok / ok | ok / ok | ok / ok | ok / ok |
| Quake II 2023-08-10, Game Pass day one (Series X + Ultimate) | d20 / d21 | ok / ok | ok / ok | ok / ok | ok / ok |
| Panzer Dragoon Orta backward compatible 2018-04-17 (Xbox One) | d22 / d23 | ok / ok | ok / ok | ok / **X** | ok / ok |
| Super Mario Strikers in NSO GameCube 2025-07-03 (Switch 2 + Exp.) | d24 / d25 | ok / ok | ok / ok | ok / ok | ok / ok |

Recall on the dated stratum: the graph found both routes on d17 (Premium and the $9.99 purchase), d19 (Aspyr and the
2015 classic) and d21 (Game Pass and purchase). gpt-web missed one route on d17 and d19, and claude-web missed one on
d19 and d21. The graph missed the standalone "Metal Gear Solid - Master Collection Version" on d09, which gpt-web
found.

## Which items each arm got wrong (yes/no)

- **graph:** t06, d01, d04; lists l01.3, l05.1, l05.3, l07.4.
- **claude-relate:** the same seven.
- **claude-web:** t29 (an Antstream subscription it does not own), d23 (said Panzer Dragoon Orta was not sold
  digitally; it was, $9.99); list l01.5 (Antstream again).
- **gpt-web:** none on single questions. Lists: l01.5 (Antstream), l05.3 (missed Top Racer Collection), l06.2
  (missed Killer Instinct in NSO's SNES library), l10.1 (missed Castlevania Anniversary Collection), l10.4 (missed
  Rugrats: Retro Rewind Collection).

## Graph errors found (store 00b9cd3; counted against us; data not edited)

Each error is listed with the fix it needs. There are 7 yes/no misses and 2 recall-only misses, and no wrong route.

1. **Missing compilation links (3 yes/no, 1 recall): the largest class.** (Originally 4: l07.4 was a wrong truth, see
   Deviations 6.)
   - t06: Atari Video Cube is in Atari 50's "The Wider World of Atari" DLC (2024-09-26). The graph links Atari 50's
     base game (it got The Humans right on t20) but not its DLC timelines.
   - l01.3: Ghosts 'n Goblins in Capcom Arcade Stadium (Steam, sold as an add-on to the free base app).
   - l05.1: Mega Man Battle Network in Mega Man Battle Network Legacy Collection (Steam). **This same collection link
     was missing in run 3 (l01.4, Battle Network 2) and is still missing.**
   - ~~l07.4: Kid Dracula in Castlevania Anniversary Collection on Xbox.~~ Not a graph error: the item is the 1993
     Game Boy Kid Dracula, and the collection holds the 1990 Famicom Kid Dracula (Deviations 6). The graph was right.
   - t20 (recall only): The Humans in QUByte Classics - The Humans by PIKO (PS4, 2022).

   Fix: link DLC contents to their base game, and import full contents lists for the publisher collections
   (Capcom Arcade Stadium, Battle Network Legacy, Castlevania Anniversary Collection, QUByte Classics).
2. **Missing store listings, including renamed releases (1 yes/no, 1 recall).**
   - l05.3: Top Racer Collection (Steam, 2024) contains the SNES Top Gear under its Japanese title, Top Racer.
   - d09 (recall only): Metal Gear Solid sold on its own on the eShop as "Master Collection Version".

   Fix: match collections by alternate and regional titles, and import the per-game listings of the Master
   Collection.
3. **Historical PC listings absent (2 yes/no): the dating class.**
   - d01: the graph has Alpha Protocol only on GOG (since 2024-03-20) and no Steam listing at all, so it cannot say the
     game was sold on Steam until June 2019.
   - d04: no System Shock 2 listing on GOG (2013-02-14) or Steam (2013-05). Today the graph has no PC route for System
     Shock 2 at all; the store now sells the 2025 25th Anniversary Remaster.

   Fix: import delisted and replaced store products with their first and last sale dates (SteamDB,
   delistedgames.com, GOG's `gogReleaseDate`).
4. **No wrong-match, wrong-date or "listing not checked" errors this run.** The one "buy (listing not checked)" route
   (l10.4, Rugrats: Retro Rewind Collection on the PS Store) was true.

Where the graph helped:
- **d18:** the 2015 PS2 classic of Star Wars: Bounty Hunter was still sold before Aspyr's 2024 re-release. The
  pre-registered expectation ("not playable") was wrong, and the graph was right. Both web arms found it too.
- **List purchases, 10/10:** on l07 and l10 the graph said "none", and both web arms said to buy a Switch. On l06 it
  named a PS4, while claude-web named a PC for a GOG pack that is no longer sold and gpt-web named a Game Pass tier for
  a Switch owner.
- **l06.2, l10.1, l10.4:** Killer Instinct in NSO's SNES library, Castlevania Anniversary Collection on PS5 and
  Rugrats: Retro Rewind Collection (May 2026). gpt-web missed all three.

## Where claude-relate differed from the graph

- **Yes/no and routes:** identical on all 55 single questions and all 61 scored list games, including the 7 misses.
  On d01 it added that it "didn't verify the cause" and recalled the game leaving stores "around 2019". It still
  answered "not playable" because the tool returned no route.
- **Best purchase:** one difference. On l10 (PS5 + PS Plus Premium) it overrode `what_opens_my_list`'s "nothing"
  with "Nintendo Switch (or Switch 2) + Nintendo Switch Online", which is two purchases. Graded as the console, that is
  wrong: 9/10 against the graph's 10/10. On l03 it named "Windows PC (Switch or Switch 2 tie)", which is graded as PC
  and is right.
- **Cost:** median 14.4 s and 4 tool calls per single question, and 14 calls per list. In total $1.59 at API prices
  for 65 answers, against $3.95 for claude-web.

## Sensitivity

- **t30 (Battle for Bikini Bottom vs Rehydrated):** left out as disputed, following run 2's Sonic CD precedent.
  - If Rehydrated counts as the same game, t30 is "playable": graph 51/55, claude-relate 51/55, claude-web 53/55,
    gpt-web 55/55.
  - If it does not count, t30 is "not playable": graph 52/55, claude-relate 52/55, claude-web 52/55, gpt-web 54/55.
  - The ranking is unchanged either way. In the second case the graph ties claude-web on yes/no.
- **l02.6 Dunnet (free in GNU Emacs) and l01.6 Seal Online (free Korean client):** also left out. If free official
  downloads counted, the graph, claude-relate and claude-web would each lose l02.6, gpt-web would gain it, and only
  gpt-web would claim l01.6.
- **Antstream:** a subscription the asker does not own is graded "not owned" for routes, as in run 3, and counted as a
  purchase for the best purchase (l01). If it were not a purchase, l01's right answer would be "none": graph and gpt-web
  would lose it and claude-web would gain it.
- **"buy (listing not checked)" removed** (not pre-registered, as in run 3): the graph's lists drop to 56/61 (l10.4's
  true route goes), and nothing else changes.

## Caveats (read before quoting the numbers)

- **Small sample:** 54 scored single questions (24 true routes) and 61 list games (17 true routes), one run per arm at
  default sampling. One question is about 2 points of yes/no; the graph and gpt-web are 3 questions apart.
- **Mostly "not playable":** 24 of the 29 scored "today" questions and 45 of the 61 list games are "not playable".
  Recall and the best purchase are the more informative measures there. The graph's misses are all on the playable
  side.
- **Truth is not exhaustive:** routes nobody found are not in it. "Not playable" truths rest on the grader's searches
  (Steam and GOG store APIs, Wikipedia's Nintendo Classics and Atari 50 tables, PS Store pages, Wayback) and on every
  arm's claims being checked. This grader ran fewer helper searches than run 3's, to stay within the budget.
- **One grader:** the agent that ran the scoring, with no search helpers this time. Every verdict is written in
  `truth.py`, so any call can be re-judged by editing a rule.

## Deviations from PLAN.md

1. **Pre-registered expectations changed by adjudication:**
   - d18 is "playable" (2015 PS2 classic, Wayback 2024-06-28), not "not playable".
   - d17 has two routes (the $9.99 standalone purchase as well as Premium).
2. **Scoring lives in `adjudicate.py`**, a thin copy of run 3's with only the arm list and the date in the headings
   changed (run 3's has hard-coded paths and imports its own `truth.py`). This report and `video-candidates.md` are
   written by hand, not by a `report.py`.
3. **Helper scripts added after pre-registration:**
   - `usage.sh` reads the weekly usage.
   - `drive.sh` runs a Claude arm in chunks of 15 and stops at 14%.
   - Readings are in `raw/usage.log`.
4. **One fix to the reused tooling before the draw:** monkeypatching run 3's `excluded()` recursed into itself. Run 4's
   `run.py` now keeps a reference to the original. Nothing in `eval/agents3/` was edited.
5. **Not run:** claude-alone and gpt-alone (pre-registered, budget); gemini-alone / gemini-search (reserved).
6. **Post-run correction of one truth (2026-12-08, after the results commit b40f6be).** l07.4 asks about Kid Dracula
   (1993, Game Boy; Q2636763, VGHF Game Boy row 198, 2023 label Y). It was graded "playable" via Castlevania
   Anniversary Collection, but that collection contains *Kid Dracula* (1990, Famicom), a different game
   ([Wikipedia, oldid 1389542811](https://en.wikipedia.org/w/index.php?title=Castlevania_Anniversary_Collection&oldid=1389542811),
   game list: "Kid Dracula (1990, Famicom)"). Found by the compilation-contents data agent while fixing the graph's
   misses. `truth.py` now grades l07.4 "not playable", and the two web arms' Anniversary Collection claims for it as
   wrong routes ("not the same game"); `adjudicate.py` was re-run. Changes: list yes/no graph 57 -> 58,
   claude-relate 57 -> 58, claude-web 60 -> 59, gpt-web 56 -> 55; wrong list routes claude-web 1 -> 2, gpt-web 1 -> 2.
   The single-question headline is unchanged. The same re-run showed that the list table above had misprinted two
   claude-web cells before the correction (best purchase 6/10, not 7/10; lists fully right 6/10, not 7/10): the table
   now copies `scores.json`.

## Usage

- **Weekly Claude usage:** 11% at the start, 12% before the Claude arms, 12-13% during them (`raw/usage.log`), 13%
  at the end of grading. The 14% stop was never reached, so the results are complete.
- **Claude arms:** 130 answers, Sonnet 5.5. The CLI's cost estimates were $1.59 (claude-relate) and $3.95
  (claude-web).
- **Codex:** 65 answers (gpt-6-luna). **Graph:** 65 answers, under 10 s in total.
- **Raw transcripts** contain local paths and session ids. Their metadata (not content) is to be scrubbed before the
  repo is public. The repo stays private.

## Reproduce

```bash
python -I eval/agents4/run.py draw         # refuses if draw.json exists (pre-registered)
python -I eval/agents4/run.py build        # refuses if questions.json exists
python -I eval/agents4/run.py hashes       # PLAN.md / questions.json sha256, LF
python -I eval/agents4/run.py store        # frozen copy of data/playable.rl at 00b9cd3, sha256 checked
python -I eval/agents4/run.py graph        # graph_answers.json
sh eval/agents4/drive.sh claude-relate     # Claude arms in chunks, stopping at 14% weekly usage
python -I eval/agents4/run.py ask --arm gpt-web
python -I eval/agents4/run.py parse
python -I eval/agents4/adjudicate.py       # truth.json, adjudication.md, scores.json and the tables above
```

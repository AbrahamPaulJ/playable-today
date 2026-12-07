# Agents eval, run 2: questions chosen without our graph, and past dates

Pre-registered in [`PLAN.md`](PLAN.md) (commit 74e2904; the sha256 of PLAN.md and questions.json is in its message,
taken with LF line endings) before any model or the graph answered. 55 questions, 5 AI arms plus the graph itself:
275 model answers and 55 graph answers, kept with their tool calls in [`raw/`](raw/) and
[`graph_answers.json`](graph_answers.json). Every claimed route was judged by hand against a store page, catalogue,
platform-holder post, news report or Wikipedia: [`adjudication.md`](adjudication.md), generated from the rules in
[`truth.py`](truth.py) by [`adjudicate.py`](adjudicate.py). No LLM judged anything.

- **Runs:** claude-alone, claude-web, gpt-alone and gpt-web ran on 2026-12-07 (Adelaide). The graph and claude-relate
  ran on 2026-12-08, after the graph fixes from run 1 (commits 22658a3..6231ad7), on **`data/playable.rl` at commit
  6231ad7**, sha256 `0d7a54166b3f12541e8b053aaa7f3b03e37db295663b7045f9894491bcedb39c` (the working copy,
  byte-identical to the committed file, unmodified). Every prompt says "today is December 7, 2026". The graph answered
  as of each question's date (2026-12-07 for the "today" questions).
- **Questions:** 30 "today" questions drawn from the VGHF 2023 study rows (seed 20261208; not from our graph), on 8
  owned sets. 25 "as of a past date" questions: 12 documented events, each asked on both sides of the change
  (subscription joins and leaves, a delisting, a store closure, re-releases, backward compatibility).

## Headline (all 55 questions)

| Arm | Playable yes/no correct | Route recall (mean) | True routes found | Answers with a wrong route | Wrong / claimed routes | Fully right | Median s | Median tool calls |
|---|---|---|---|---|---|---|---|---|
| graph (our CLI, no model) | 40/51 | 50% | 13/26 | 4 | 4/19 | 39/55 | 0.05 | n/a |
| **claude-alone** (Sonnet 5.5, no tools) | **44/51** | **69%** | 17/26 | 2 | 2/21 | 44/55 | 10.8 | 0 |
| **claude-relate** (Sonnet 5.5 + our MCP server only) | **43/51** | **64%** | 16/26 | 3 | 3/21 | 42/55 | 10.1 | 4 |
| claude-web (Sonnet 5.5 + WebSearch/WebFetch) | 51/51 | 90% | 22/26 | 0 | 0/25 | 51/55 | 15.9 | 1 |
| gpt-alone (gpt-6-luna, no tools) | 42/51 | 83% | 20/26 | 8 | 8/31 | 41/55 | 17.1 | 0 |
| gpt-web (gpt-6-luna + web search) | 50/51 | 93% | 23/26 | 1 | 1/26 | 50/55 | 20.3 | 2 |

Yes/no is out of 51, because four questions have only a disputed candidate route and are left out (see
Sensitivity). Recall is over the 26 true routes on the 20 playable questions. "Fully right" means the yes/no is
right, at least one true route is named when the game is playable, and no route is wrong. It is out of 55, and the 4
undetermined questions count as not fully right for every arm. One gpt-alone answer (d09) had no parseable final
block and counts as wrong.

| Arm | "today" yes/no (28) | "today" recall (11 routes) | dated yes/no (23) | dated recall (15 routes) | dated events right on every date (11) |
|---|---|---|---|---|---|
| graph | 25/28 | 61% | 15/23 | 42% | 5/11 |
| claude-alone | 27/28 | 83% | 17/23 | 58% | 6/11 |
| claude-relate | 25/28 | 61% | 18/23 | 67% | 8/11 |
| claude-web | 28/28 | 94% | 23/23 | 88% | 11/11 |
| gpt-alone | 23/28 | 89% | 19/23 | 79% | 8/11 |
| gpt-web | 27/28 | 94% | 23/23 | 92% | 11/11 |

**What it says:**
- **On questions the graph did not choose, the graph loses.** Run 1's questions came from the graph's confident
  answers; these come from the VGHF study and from public events. Here the graph gets 40/51 yes/no and half the true
  routes, behind every model arm with or without web search. The two web arms are near perfect (51/51 and 50/51).
- **Claude + Relate is no better than Claude alone here** (43 vs 44 yes/no, 64% vs 69% recall). claude-relate passes
  on the graph's answer. Where the graph is missing a release, claude-relate says "not playable", while claude-alone,
  answering from memory, is right. The missing releases are Castlevania Advance Collection on the eShop, Turok on the
  PS Store, Disney Classic Games Collection, Final Fantasy X/X-2 HD Remaster on Xbox, and Red Dead Redemption's 2016
  backward-compatible listing. claude-relate gains in two cases:
  - where the graph's dates are right and Claude's memory is not (d04 Metroid Fusion; d24 Red Dead Redemption before
    backward compatibility);
  - where the graph has nothing and the model says so, then answers from its own knowledge (d05, d08, d20).
- **Dated questions are where models without tools slip:** claude-alone gets 17/23 and gpt-alone 19/23, with five
  wrong-date routes between them. The graph's dates help only where it has them. The graph is wrong on 8 of 23 dated
  questions, mostly because it has no release at all, or knows a delisting or a catalogue join only from our own
  harvest day (below).
- **The graph is fast and never invents a product, but it does sell what it has not checked.** Its one
  "nonexistent" route was labelled "listing not checked": GoldenEye 007 sold on the Microsoft Store (d10). gpt-alone
  invented five products, including an Arcade Archives Virtua Cop, Rez Infinite on Switch and a "C64 Classix".

## Dated events

Each cell gives the arm's yes/no on the dates before / after the change: ok, X (wrong), NA (no answer), ~
(undetermined). `!` marks an answer with at least one wrong route.

| Event (owned set) | dates | graph | claude-alone | claude-relate | claude-web | gpt-alone | gpt-web |
|---|---|---|---|---|---|---|---|
| Super Mario 3D All-Stars delisted 2021-03-31: Super Mario Galaxy (Switch + NSO) | d01 / d02 | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok |
| Metroid Fusion joined NSO Expansion Pack (GBA) 2023-03-08 (Switch + Exp.) | d03 / d04 | ok / ok | ok / **X** | ok / ok | ok / ok | ok / ok | ok / ok |
| 3DS eShop closed 2023-03-27: Pokémon Crystal VC (3DS) | d05 / d06 | **X** / ok | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok |
| Chibi-Robo! joined GameCube Classics 2025-08-21 (Switch 2 + Exp.) | d07 / d08 | ok / **X** | ok / **X** | ok / ok | ok / ok | ok / **X** | ok / ok |
| GoldenEye 007 came to Xbox / Game Pass 2023-01-26 (Series X + Ultimate) | d09 / d10 | ok / ok! | ok / ok | ok / ok! | ok / ok | NA / ok | ok / ok |
| FFX/X-2 HD Remaster left Game Pass 2022-05-15 (Series X + Ultimate) | d11 / d12 | **X** / **X** | ok / **X** | **X** / **X** | ok / ok | ok / ok! | ok / ok |
| Star Wars: The Clone Wars joined PS Plus Premium and the PS Store 2024-06-11 (PS5 + Premium) | d13 / d14 | **X!** / ok | ok / **X** | **X!** / ok | ok / ok | **X!** / ok | ok / ok |
| Marvel vs. Capcom 2 back in a collection 2024-09-12 (PS5) | d15 / d16 | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok |
| TMNT III in the Cowabunga Collection 2022-08-30 (PS5) | d17 / d18 | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok |
| Scott Pilgrim Complete Edition 2021-01-14 (Windows PC) | d19 / d20 | ok / **X** | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok |
| Red Dead Redemption backward compatible on Xbox One 2016-07-08 (Xbox One) | d24 / d25 | ok / **X** | **X!** / ok | ok / **X** | ok / ok | ok / ok | ok / ok |
| Sonic CD delisted from Steam 2022-05-20, Sonic Origins 2022-06-23 (PC) | d21 / d22 / d23 | ~ / **X!** / ~ | ~ / **X!** / ~ | ~ / **X!** / ~ | ~ / ok / ~ | ~ / **X!** / ~ | ~ / ok / ~ |

Every arm is right on both sides of the Super Mario 3D All-Stars, Marvel vs. Capcom 2 and TMNT III events, all
well-known changes. On d14 the graph alone found both routes: the Premium entry and the $4.99 standalone PS Store
release, which no model named. But it put the game in Premium a month before it joined (d13).

## Graph errors found (counted against us; data not edited during this run)

Each is listed with the fix it needs. The store is as committed at 6231ad7.

1. **Missing store listings for releases it knows.** Castlevania Advance Collection is listed on Steam only, not the
   Switch eShop (t08). The Turok remaster is listed on GOG and Steam only, not the PS Store (t24). Fix: eShop and PS
   Store matching for these compilations and remasters.
2. **Missing compilation and remaster links.** In the graph, Disney Classic Games Collection does not contain The
   Jungle Book (t27), and Final Fantasy X/X-2 HD Remaster (Xbox One, 2019) is not linked to Final Fantasy X (d11,
   d12).
3. **Missing works and stores.** Chibi-Robo! and Scott Pilgrim vs. the World: The Game are not in the graph (d08,
   d20). There is no Nintendo 3DS eShop or Virtual Console data (d05).
4. **Dates known only from our harvest day:**
   - Game Pass catalogue entries start on 2026-12-07, our first harvest, so there is no Game Pass route for
     GoldenEye in March 2023 or for Final Fantasy X in April 2022.
   - The Steam delisting of Sonic CD is known only from our 2026-12-07 check, so the graph still sells it on
     2022-06-05 and 2022-07-20.
   - The PS Plus Premium entry for Star Wars: The Clone Wars comes from an undated Wikipedia list, so the graph
     counts it as "in Premium" before 2024-06-11.

   The README's limits section already says undated delistings are invisible before the day we checked; this run
   measures what that costs. Fix: dated catalogue history where a source gives the date (Xbox Wire and PlayStation
   Blog monthly posts, SteamDB delisting dates).
5. **Unchecked listing sold as a route.** "buy GoldenEye 007, Microsoft Store (listing not checked)" (d10): the game
   was never sold on its own. The label was honest, but the answer still counted it as playable.
6. **Backward-compatible listing history.** Red Dead Redemption (Xbox 360) on Xbox One from 2016-07-08 is missing
   (d25). Since 22658a3 the backward-compatible listings come from today's Microsoft Store check, and the 360
   version is not sold on its own today. Fix: dated additions from the backward-compatibility list, with the store
   check deciding only the present.

Where the graph helped:
- d04 and d24, where its dates were right and claude-alone's memory was not;
- d14, the only answer with both true routes;
- t16 and t28, Hamster Arcade Archives releases it now has (added in ba77f57 after run 1).

## Sensitivity

- **Undetermined questions** (the only candidate route is disputed):
  - t07: the GBA *Baldur's Gate: Dark Alliance*, where only the PS2 version is sold;
  - t20: *Impossible Mission Revisited* on Steam, which its publisher says was "remade";
  - d21 and d23: Sonic CD (2011), which Wikipedia calls both "a remake" and "a remastered version".

  Counting t07 as "not playable" adds 1 to every arm (all said no). Counting Sonic CD as the same game makes d21 and
  d23 "playable", which every arm said: +2 to every arm. t20 split the arms. claude-web and gpt-alone said yes via
  Revisited and the rest said no, so counting Revisited as the same game gives +1 to those two, and counting it as a
  remake gives +1 to the other four. None of these changes the ranking.
- **d14's standalone purchase** was found while judging the graph's claims, after the four non-graph arms had first
  been scored (commit aec3a2f). It lowers their d14 recall from 1/1 to 1/2 (claude-web, gpt-alone, gpt-web) and
  changes no yes/no answer.

## Caveats (read before quoting the numbers)

- **Small sample:** 51 scored yes/no questions (one question is 2 points) and 26 true routes. The "today" half is
  mostly "not playable" (18 of 28 scored), matching the VGHF finding that most classic games are out of release, so
  "today" recall rests on 11 routes.
- **Not the same test as run 1:** run 1's questions came from the graph's confident answers and were chosen toward
  hops; this sample is independent of the graph. The gap between the two runs measures that selection effect; it is
  not a regression.
- **Truth is not exhaustive:** routes nobody found are not in it. "Not playable" truths rest on the grader's search
  and on every claim being checked. The PS Plus Premium classics catalogue could not be read in full (noted per
  question).
- **Past dates:** dated store pages could not be fetched (web.archive.org was blocked to the grader's tools), so past
  states rest on dated announcements, news and delisting records.
- **One run per arm** at default sampling. The Claude arms used Sonnet 5.5, not Opus. The Codex arms used gpt-6-luna,
  pinned with `-m`; Codex's event stream does not name the model.
- **Search results and store state:** the web arms depend on search results on 2026-12-07, and the graph on the
  store at 6231ad7.
- **Grading:** done by one grader (the agent that ran the eval), from fetched pages. Search subagents, told not to
  open this repo, helped gather evidence. Every verdict is the grader's and is written in `truth.py`, so any call can
  be re-judged by editing a rule.

## Deviations from PLAN.md

1. **d14 truth gained a route after the first scoring** (see Sensitivity). The rule and its source are in
   `truth.py`.
2. **Scoring lives in `adjudicate.py`**, which writes `scores.json` and prints the tables, rather than in a separate
   `run.py score`. The metrics are the pre-registered ones.
3. **claude-relate answers kept as given, except d13 and d14, re-asked.** Correction: the first answers to d13 and
   d14 were not "no tool call by choice". They ran while another process had briefly emptied `data/playable.rl`
   (about a minute, restored from git), so the MCP server failed to start and the model had no tools. Both were
   re-asked on 2026-12-08 with [`rerun_tools_down.py`](rerun_tools_down.py) against a temporary copy of the same
   store (6231ad7, sha256 checked); the originals stay in `raw/claude-relate.jsonl`, the re-asks are in
   `raw/claude-relate.rerun.jsonl` and replace them in scoring. The re-asks used the tools (4 calls each): d14 is
   now right with both routes; d13 is now wrong in the same way as the graph (Premium a month early). Net effect:
   yes/no unchanged at 43/51, recall 60% to 64%. On d05, d08 and d20 the tools returned nothing, and it said so and
   answered from its own knowledge; those count as its answers. The re-asks ran with the current code, whose
   purchase advice also lists console + subscription pairs (68d1120); that does not affect yes/no or routes.
4. **The graph and claude-relate ran on 2026-12-08 (Adelaide)**, the day after the other arms, on the fixed store.
   The questions and the "today" date (2026-12-07) are unchanged.
5. **Pilot answers kept** (t01, t02 and d01 on the four non-graph arms), as the plan said.

## Usage

- **Claude:** 165 eval answers (55 each for claude-alone, claude-web and claude-relate), plus research and grading.
  The 5-hour window went from 5% to 14% over the whole run, and the 7-day window from 2% to 4%. No limit was hit.
- **Codex:** 110 answers. **Graph:** 55 answers, under 3 s in total.
- **Raw transcripts** contain local paths and session ids. Their metadata (not content) is to be scrubbed before the
  repo is public.

## Reproduce

```bash
python -I eval/agents2/run.py draw         # refuses if draw.json exists (pre-registered)
python -I eval/agents2/run.py build        # refuses if questions.json exists
python -I eval/agents2/run.py hashes       # PLAN.md / questions.json sha256, LF
python -I eval/agents2/run.py ask --arm claude-web     # one arm; resumes from raw/<arm>.jsonl
python -I eval/agents2/run.py graph        # graph_answers.json, as of each question's date
python -I eval/agents2/run.py parse
python -I eval/agents2/adjudicate.py       # truth.json, adjudication.md, scores.json and the tables above
```

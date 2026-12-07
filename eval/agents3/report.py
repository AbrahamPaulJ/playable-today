"""Writes report.md and video-candidates.md (hand-written text; numbers from `adjudicate.py`'s printed tables).

    python -I eval/agents3/report.py
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

REPORT = r'''# Agents eval, run 3: new games, the data-coverage push, and a list stratum

Pre-registered in [`PLAN.md`](PLAN.md) (commit 6ac4d3f; sha256 in its message, LF: PLAN.md `f2af5adf...`,
questions.json `cd312455...`, both unchanged since) before any model or the graph answered. 55 single questions (30
"today", 25 dated) plus 10 list questions (70 games), 5 AI arms plus the graph on two stores: 325 model answers and
130 graph answers, kept with their tool calls in [`raw/`](raw/), [`graph_answers.json`](graph_answers.json) and
[`graph_answers_before.json`](graph_answers_before.json). Every claimed route and every named purchase was judged by
hand against a store page, catalogue, platform-holder post, news report, Wikipedia or a Wayback capture:
[`adjudication.md`](adjudication.md), generated from the rules in [`truth.py`](truth.py) by
[`adjudicate.py`](adjudicate.py), which also writes [`scores.json`](scores.json). No LLM judged anything.

- **Runs:** claude-alone, claude-web, gpt-alone and gpt-web ran on 2026-12-08 04:14-04:41 (Adelaide). graph-before
  ran on the pre-push worktree of e8191df, store sha256 `a14baba2347115ea2c0c75a96051af1edcf24a040a80d7d1a557975a0323a7f6`.
  The graph and claude-relate ran on 2026-12-08 09:33-09:59, after the push, on **`data/playable.rl` at commit
  0cab985**, sha256 `37cc81e5d23ffa2a636dacbef1a34edfbafe8a4510ece2ea0d99f52e92e5c8ce`. That file is unchanged at the
  time of grading (HEAD 4a60879). Every prompt says "today is December 9, 2026"; the graph answered as of each
  question's date.
- **Questions:** no game from run 1 or run 2. There are 30 VGHF-study games on run 2's strata (seed 20261209) and 12
  documented events, each asked on both sides of its change (Alan Wake on three dates). The 10 lists hold 5-8 VGHF
  games each and ask which games are playable and which single purchase opens the most of the rest.

## Headline (55 single questions: 30 "today" + 25 dated)

| Arm | Playable yes/no correct | Route recall (mean) | True routes found | Answers with a wrong route | Wrong / claimed routes | Fully right | Median s | Median tool calls |
|---|---|---|---|---|---|---|---|---|
| **gpt-web** (gpt-6-luna + web search) | **55/55** | **89%** | 24/29 | 0 | 0/24 | **55/55** | 17.6 | 2 |
| claude-web (Sonnet 5.5 + WebSearch/WebFetch) | 51/55 | 80% | 22/29 | 2 | 2/24 | 51/55 | 15.5 | 1 |
| **graph** (our CLI after the push, no model) | **49/55** | **85%** | 25/29 | 4 | 6/31 | 48/55 | 0.1 | n/a |
| **claude-relate** (Sonnet 5.5 + our MCP server only) | **49/55** | **85%** | 25/29 | 4 | 6/31 | 48/55 | 12.7 | 4 |
| graph-before (pre-push code and store) | 45/55 | 70% | 21/29 | 4 | 6/27 | 44/55 | 0.1 | n/a |
| gpt-alone (gpt-6-luna, no tools) | 42/55 | 74% | 19/29 | 11 | 11/30 | 41/55 | 19.1 | 0 |
| claude-alone (Sonnet 5.5, no tools) | 40/55 | 43% | 13/29 | 6 | 6/19 | 39/55 | 10.6 | 0 |

No question is undetermined, so yes/no is out of 55. Recall is over 29 true routes on the 23 playable questions.
"Fully right" means the yes/no is right, at least one true route is named when the game is playable, and no route is
wrong. Every answer parsed.

| Arm | "today" yes/no (30) | "today" recall (12 routes) | dated yes/no (25) | dated recall (17 routes) | dated events right on every date (12) |
|---|---|---|---|---|---|
| graph | 29/30 | 90% | 20/25 | 81% | 7/12 |
| graph-before | 29/30 | 90% | 16/25 | 54% | 3/12 |
| claude-alone | 25/30 | 55% | 15/25 | 35% | 3/12 |
| claude-web | 29/30 | 90% | 22/25 | 73% | 9/12 |
| claude-relate | 29/30 | 90% | 20/25 | 81% | 7/12 |
| gpt-alone | 21/30 | 70% | 21/25 | 77% | 9/12 |
| gpt-web | **30/30** | 90% | **25/25** | **88%** | **12/12** |

**What it says:**
- **A web-searching model still beats the graph.** gpt-web got every one of the 55 questions right, with no wrong
  route. The graph is 6 behind on yes/no (49/55), close on recall (85% vs 89%), and has 6 wrong routes in 4 answers.
  claude-web is 2 ahead on yes/no (51/55) but has lower recall (80%).
- **Our graph now beats both models without tools**, with 49 vs 42 (gpt-alone) and 40 (claude-alone) yes/no, and 85%
  recall vs 74% and 43%. In run 2 it lost to both. These are new games, so the two runs are not the same test, but the
  push measured below explains most of the gain.
- **Claude + Relate now beats Claude alone by a wide margin:** 49 vs 40 yes/no and 85% vs 43% recall. In run 2 it was
  1 behind. claude-relate's single answers match the graph's exactly, both right and wrong, on all 55 questions: it
  passes on the graph's answer, including its four wrong-route answers.
- **The dated stratum is where the push shows.** graph-before had 16/25 and 3 of 12 events right on every date; the
  graph has 20/25 and 7/12. It added 3DS Virtual Console and Wii U eShop data, the Jedi Power Battles Xbox listing and
  the dated PS Plus Premium entry for Dino Crisis 2. The remaining dated errors are undated delistings (Alan Wake
  2017-18, Ristar after 2024-12-06), a wrong store match (Tomb Raider) and missing PC listings (Diablo on GOG, Kingdom
  Hearts on Epic).
- **Models without tools invent and misdate.** gpt-alone made 11 wrong routes, 6 of them nonexistent products: a PS4
  WarJetz, Atari Flashback Classics holding Communist Mutants, Pitstop II on Steam, ACA NEOGEO on Steam, "The C64 Collection 2" on Xbox, and Atari
  50 holding Journey to the Planets. claude-alone mostly says "no" when unsure: 23 wrong yes/no answers across
  singles and lists.

## Dated events

Each cell gives the arm's yes/no on the dates of that event: ok or X (wrong). `!` marks an answer with at least one
wrong route.

| Event (owned set) | dates | graph | graph-before | claude-alone | claude-web | claude-relate | gpt-alone | gpt-web |
|---|---|---|---|---|---|---|---|---|
| Alan Wake delisted 2017-05, back 2018-10-25 (PC) | d01 / d02 / d03 | ok / **X**! / ok | ok / **X**! / ok | ok / **X**! / ok | ok / ok / ok | ok / **X**! / ok | ok / ok / ok | ok / ok / ok |
| Crimson Skies backward compatible 2017-10-24 (Xbox One) | d04 / d05 | ok / ok | ok / ok | ok / **X** | ok / ok | ok / ok | ok / ok | ok / ok |
| Pokémon Gold on 3DS VC 2017-09-22 (3DS) | d06 / d07 | ok / ok | ok / **X** | ok / ok | ok / ok | ok / ok | ok / ok | ok / ok |
| Diablo on GOG 2019-03-07 (PC) | d08 / d09 | ok / **X** | ok / **X** | ok / **X** | ok / **X** | ok / **X** | ok / ok | ok / ok |
| Stunt Race FX in NSO SNES at launch 2019-09-05 (Switch + NSO) | d10 / d11 | ok / ok | ok / ok | ok / **X** | ok / **X** | ok / ok | ok / ok | ok / ok |
| Kingdom Hearts HD 1.5+2.5 on Epic 2021-03-30 (PC) | d12 / d13 | ok / **X** | ok / **X** | ok / ok | ok / ok | ok / **X** | ok / ok | ok / ok |
| Banjo-Kazooie in NSO + Expansion Pack 2022-01-20 (Switch + Exp.) | d14 / d15 | ok / ok | ok / ok | ok / **X** | ok / ok | ok / ok | ok / ok | ok / ok |
| Wii U eShop closed 2023-03-27: Metroid Prime Trilogy (Wii U) | d16 / d17 | ok / ok | **X** / ok | **X** / ok | ok / ok | ok / ok | ok / ok | ok / ok |
| Tomb Raider I-III Remastered 2024-02-14 (PS5) | d18 / d19 | **X**! / ok! | **X**! / ok! | ok / ok | ok / ok | **X**! / ok! | **X**! / ok | ok / ok |
| Sega's Steam delisting 2024-12-06: Ristar (PC) | d20 / d21 | ok / **X**! | ok / **X**! | ok / **X**! | ok / **X**! | ok / **X**! | **X** / **X**! | ok / ok |
| Jedi Power Battles re-release 2025-01-23 (Series X) | d22 / d23 | ok / ok | ok / **X** | **X**! / **X** | ok / ok | ok / ok | ok / ok | ok / ok |
| Dino Crisis 2 PS1 classic 2026-10-20 (PS5 + Premium) | d24 / d25 | ok / ok | ok / **X** | ok / **X** | ok / ok | ok / ok | ok / **X** | ok / ok |

On d25 the graph and claude-relate named only the Premium route. The $9.99 standalone PS Store release, found by
claude-web, gpt-web and the grader, is missing from the graph (recall 1/2).

## List stratum (secondary; never pooled into the headline)

10 lists, 70 games, each graded with the "today" rules. 16 true routes over 15 playable games. None is undetermined.

| Arm | per-game yes/no (70) | route recall (16 routes) | wrong / claimed routes | best purchase right (10) | lists fully right (10) |
|---|---|---|---|---|---|
| claude-web | **69/70** | **93%** (15) | 0/15 | 8/10 | **8/10** |
| claude-relate | 67/70 | 77% (12) | 0/12 | 8/10 | 6/10 |
| gpt-web | 66/70 | 83% (13) | 2/15 | **9/10** | 7/10 |
| graph | 65/70 | 70% (11) | 2/13 | 7/10 | 4/10 |
| graph-before | 63/70 | 57% (9) | 1/10 | 6/10 | 4/10 |
| gpt-alone | 62/70 | 70% (11) | 6/17 | 5/10 | 5/10 |
| claude-alone | 62/70 | 57% (9) | 6/15 | 7/10 | 4/10 |

Per list (yes/no right / games, then the purchase as graded: + right, - wrong):

| List (owned) | true best purchase | graph | graph-before | claude-alone | claude-web | claude-relate | gpt-alone | gpt-web |
|---|---|---|---|---|---|---|---|---|
| l01 (PS5 + Premium) | none | 7/8 + none | 5/8 - Antstream | 7/8 + none | 8/8 + none | 8/8 + none | 7/8 - NSO+Exp | 8/8 - a game (Atari 50) |
| l02 (PC) | PS5 / PS4 (2) | 7/7 + PS4 | 7/7 + PS4 | 7/7 + PS5 | 7/7 + PS5 | 7/7 + PS4 | 7/7 + PS5 | 7/7 + PS5 |
| l03 (Series X + Ultimate) | Switch / Switch 2 (3) | 8/8 + | 8/8 + | 8/8 + | 8/8 + | 8/8 + | 8/8 + | 8/8 + |
| l04 (Series X + Ultimate) | Switch / Switch 2 / Antstream (1) | 5/6 - none | 5/6 - none | 4/6 + Switch | 6/6 + Switch | 6/6 + Antstream | 2/6 - PC | 4/6 + Switch |
| l05 (PC + PC Game Pass) | Xbox (1) | 6/7 - PS4 | 6/7 - PS4 | 4/7 - none | 7/7 - Antstream | 6/7 - PS4 | 5/7 - none | 7/7 + Series X |
| l06 (Switch + NSO) | PC (1) | 5/5 - none | 5/5 - Xbox One | 5/5 + PC | 5/5 + PC | 5/5 - Game Pass | 5/5 + PC | 5/5 + PC |
| l07 (Switch + NSO) | PC (3) | 5/5 + PC | 5/5 + PC | 4/5 - Series X | 5/5 + PC | 5/5 + PC | 5/5 + PC | 5/5 + PC |
| l08 (Switch + Exp.) | PC (3) | 7/8 + PC | 7/8 + PC | 7/8 + PC | 8/8 + PC | 7/8 + PC | 8/8 + PC | 8/8 + PC |
| l09 (PS5) | Xbox (2) | 7/8 + Xbox One | 7/8 + Xbox One | 8/8 - PC | 7/8 - PC | 7/8 + Series X | 7/8 - PC | 6/8 + Series X |
| l10 (Switch 2 + Exp.) | PC (2) | 8/8 + PC | 8/8 + PC | 8/8 + PC | 8/8 + PC | 8/8 + PC | 8/8 - none | 8/8 + PC |

- The graph's `my_list` gets the purchase right on 7 of 10 lists. All three misses come from missing data:
  - **l04:** no Robotech HD Edition on Switch, and no Antstream catalogue.
  - **l05:** the graph does not know Thrash Rally is already playable on the PC (Play Anywhere), so it recommends a PS4
    for it. It misses Midway Arcade Origins on Xbox for Marble Madness.
  - **l06:** no GOG listing for Codename: ICEMAN, so it recommends nothing.
- claude-relate fixed one of these by reasoning beyond the tool (l04: Antstream for Lode Runner) and copied the
  graph's l05 error.
- The best purchase was hardest where a recent fact decides it. On l07, Windows PC backward compatibility for original
  Xbox games (2026-07-22) means a PC opens Revenge of the Sith, so a PC opens 3 games. On l09, an Xbox opens Otogi 2
  and The Force Unleashed, both still sold digitally.

## The push: graph vs graph-before (same frozen truth)

| | graph-before (e8191df) | graph (0cab985) | change |
|---|---|---|---|
| single yes/no (55) | 45 | 49 | +4 |
| "today" yes/no (30) / recall | 29 / 90% | 29 / 90% | 0 |
| dated yes/no (25) / recall | 16 / 54% | 20 / 81% | +4 / +27 pts |
| dated events right on every date (12) | 3 | 7 | +4 |
| single route recall | 70% (21/29) | 85% (25/29) | +15 pts |
| single wrong routes | 6/27 | 6/31 | 0 |
| list per-game yes/no (70) / recall | 63 / 57% | 65 / 70% | +2 / +13 pts |
| list wrong routes | 1/10 | 2/13 | +1 |
| best purchase right (10) / lists fully right | 6 / 4 | 7 / 4 | +1 / 0 |

The push changed 8 answers. It fixed 7 and made 1 worse:
- **Fixed, dated:**
  - d07: 3DS Virtual Console data.
  - d16: Wii U eShop data, Metroid Prime Trilogy.
  - d23: Jedi Power Battles Microsoft Store listing.
  - d25: dated PS Plus Premium entry for Dino Crisis 2.
- **Fixed, lists:**
  - l01.5: Castlevania Advance Collection on the PS Store.
  - l01.6: Atari 50 on the PS Store.
  - l01's purchase: none, where the pre-push graph suggested Antstream.
- **Made worse:** l08.5. A new "buy (listing not checked)" route sells a standalone Final Fantasy Legend III on the
  Switch eShop, a product that does not exist. The game stays playable through Collection of SaGa, so only the
  wrong-route count changes.
- **Unchanged:** the "today" stratum, where both stores have the same 29/30 and miss only t08 (Play Anywhere PC). No
  wrong route was removed: Alan Wake, Tomb Raider, Ristar and Lode Runner are wrong in both.

claude-relate vs claude-alone, the other push measure PLAN.md names: run 2 had claude-relate 1 yes/no behind
claude-alone (43 vs 44) with recall 5 points lower. Run 3 has it 9 ahead (49 vs 40) with recall 42 points higher.
Run 3's claude-alone is weaker than run 2's on these new games: it says "not playable" often, including on four
NSO/eShop catalogue questions. Part of the swing is therefore the sample, not the graph.

## Which questions each arm missed (yes/no wrong)

- **graph:** t08, d02, d09, d13, d18, d21; lists l01.4, l04.6, l05.5, l08.7, l09.7.
- **graph-before:** t08, d02, d07, d09, d13, d16, d18, d21, d23, d25; lists l01.4, l01.5, l01.6, l04.6, l05.5, l08.7,
  l09.7.
- **claude-relate:** t08, d02, d09, d13, d18, d21 (the graph's six); lists l05.5, l08.7, l09.7.
- **claude-alone:** t09, t11, t15, t18, t26, d02, d05, d09, d11, d15, d16, d21, d22, d23, d25; lists l01.8, l04.1,
  l04.6, l05.1, l05.4, l05.7, l07.3, l08.7.
- **claude-web:** t15 (sold SEGA Genesis Classics on the Switch eShop, delisted 2024-12-06), d09, d11 (answered "from
  memory" without searching), d21; list l09.7.
- **gpt-alone:** t01, t06, t10, t11, t15, t18, t20, t25, t29, d18, d20, d21, d25; lists l01.6, l04.1, l04.2, l04.3,
  l04.6, l05.1, l05.7, l09.5.
- **gpt-web:** none; lists l04.1, l04.6, l09.5, l09.7.

## Graph errors found (post-push store 0cab985; counted against us; data not edited)

Each error is listed with the fix it needs. The counts are of answers (single questions, list games, list purchases)
the error made wrong or incomplete.

1. **Missing store listings, catalogue entries and compilation links (10): the largest class.**
   - Missing PC listings:
     - Diablo on GOG (d09); the graph has no PC route for Diablo even today.
     - Kingdom Hearts HD 1.5+2.5 ReMIX on Epic, and its Steam link (d13; no PC route today either).
     - Alone in the Dark: The Trilogy on GOG (l02.2, recall).
     - Codename: ICEMAN on GOG (l06 purchase).
   - Missing PS Store listings:
     - the standalone Dino Crisis 2 PS1 classic (d25, recall).
     - Mega Man Battle Network Legacy Collection, not linked to Battle Network 2 (l01.4).
     - Neighbours back From Hell, not linked to Neighbours from Hell 2: On Vacation (l09.7).
   - Missing catalogue and console entries:
     - Super Mario Advance 2 in NSO's GBA library, added 2023-05-25 (l08.7).
     - Robotech HD Edition on Switch (l04 purchase).
     - Midway Arcade Origins (Xbox 360, backward compatible) for Marble Madness (l05 purchase).

   Fix: GOG/Epic listing coverage for pre-2000 PC games, collection-to-game links for publisher collections, and a
   full refresh of the Nintendo Classics tables.
2. **Xbox Play Anywhere not modelled (3).** ACA NEOGEO 2020 Super Baseball (t08) and Thrash Rally (l05.5) are sold
   once on the Microsoft Store for Xbox and Windows PC. The graph has them only as console releases, so it says "not
   playable" on a PC and then recommends a PS4 to open Thrash Rally (l05). Fix: read the store's platform list
   (`Windows.Desktop`) and add a PC release.
3. **Undated delistings (2 questions, 4 wrong routes).** Alan Wake is sold on 2018-09-05, inside its May 2017 to
   October 2018 delisting (d02). Ristar and SEGA Mega Drive Classic Collection are sold on 2025-01-15, after Sega's
   2024-12-06 delisting (d21). The graph knows the Steam delisting only from its own 2026-12-07 check. This is run 2's
   "dates known only from our harvest day" class, still open. Fix: dated delistings from SteamDB, delistedgames.com
   or news, for events where a source gives the date.
4. **Wrong work matched to a store listing (3 questions, 3 wrong routes).**
   - "Tomb Raider" on the PS Store (UP0082-CUSA00107) is Tomb Raider: Definitive Edition (2014), but the graph
     attaches it to the 1996 game. That makes d18 wrong and adds a wrong route to d19, and claude-relate repeated both
     as "the PS1 Classic release".
   - The 2009 XBLA "Lode Runner" is an all-new 3D remake, attached to the 1983 game (l04.6).

   Fix: match on release year and developer, not title alone, and mark remakes in the backward-compatibility matches.
5. **Unchecked listing sold as a route (1).** "buy (listing not checked) Final Fantasy Legend III, Nintendo eShop"
   (l08.5) is a new route from the push. The listing does not exist. Fix: drop "listing not checked" routes from
   answers, or show them only as leads.
6. **Spurious subscription entry (1, unconfirmed).** claude-relate's tool output puts Codename: ICEMAN in Xbox Game
   Pass, and no source does. It cost no yes/no point. Fix: trace that Game Pass row in the store.

Where the graph helped:
- d07, d16, d23 and d25 are dated answers the push made right. On d16 claude-alone said the Wii U eShop "never sold"
  Metroid Prime Trilogy.
- d11: Stunt Race FX in NSO SNES at launch. claude-alone and claude-web both said no.
- l04.1: Defender of the Crown: The Legend Returns (2026-08-13, with the Amiga original as "Retro Mode"). Only the
  graph, claude-relate and claude-web found it.
- l01.6: Atari 50 contains Basketbrawl, which gpt-alone missed.

## Sensitivity

- **Not pre-registered: "buy (listing not checked)" routes removed.** Only two such routes exist: the graph's l08.5
  and graph-before's d19. claude-relate never repeated one (on l08 it named only the collection), so its scores do
  not change.
  - **graph:** single 49/55, 85%, 6/31 wrong (unchanged). Lists: 65/70, 70%, 1/12 wrong instead of 2/13.
  - **graph-before:** single 45/55, recall 65% instead of 70%; the d19 route it drops was true.
  - **claude-relate:** unchanged.
- **Grading calls that could go the other way**, none of which changes the ranking:
  - Antstream Arcade counted as a purchase on l04. Its website list has Irem's 1984 arcade Lode Runner. Without it,
    claude-relate's l04 purchase is wrong: 7/10.
  - Odin Sphere Leifthrasir counted as containing the original, through its Classic mode. Without it, PS4/PS5 still
    opens the most on l02.
  - Steam's 2022 Tumblebugs listing taken as the 2005 game. Without it, a PC still opens the most on l08.
  - The Pawn's remaster on itch.io counted. Without it, l10 ties PC with Xbox at 1, and every arm's grade is unchanged.

## Caveats (read before quoting the numbers)

- **Small sample:** 55 single questions (29 true routes) and 70 list games (16 true routes), one run per arm at
  default sampling. One question is roughly 2 points of yes/no.
- **The "today" half is mostly "not playable"** (20 of 30). In the lists, 55 of 70 games are "not playable", so
  "always say no" scores high on yes/no there. Recall and the best purchase are the informative list measures.
- **Truth is not exhaustive:** routes nobody found are not in it. Several "not playable" truths rest on Wikipedia's
  Nintendo Classics tables, the backward-compatibility list and Antstream's website list, not on in-app catalogues.
  The PS Plus catalogue negatives rest on store pages that carry no PS Plus marker.
- **Past dates:** the Wayback Machine was only partly reachable during grading. Steam captures for Ristar (2024-11-07,
  2024-12-08) were read, but no 2022-23 capture of the Wii U eShop page was. Metroid Prime Trilogy's availability up
  to the closure rests on Engadget (2023-03-27) and the absence of any removal report.
- **Not the same test as run 2:** the games and events are new, so the swing from run 2 to run 3 mixes the push with
  the sample. The push itself is measured only by graph vs graph-before on the same truth.
- **Grading:** one grader, the agent that ran the scoring. Four search helpers, told not to open this repo, gathered
  evidence (store APIs, store pages, Wikipedia, news). Every verdict is the grader's and is written in `truth.py`, so
  any call can be re-judged by editing a rule. The Claude arms used Sonnet 5.5 and the Codex arms gpt-6-luna.

## Deviations from PLAN.md

1. **Grading interpretations PLAN.md did not spell out (best purchase):**
   - A discontinued console (PS4, Xbox One) is graded by the games it opens, like its successor.
   - A purchase named "console + subscription" is graded as the console.
   - "PC Game Pass on a Windows PC" (claude-relate, l06) is graded as the Game Pass tier it names.
   - A game named as the purchase ("Atari 50 for PS5", gpt-web, l01) is graded as named: wrong when the answer is none.
   - A subscription on the owned device (Antstream on an owned Xbox or PC) counts as one purchase.
2. **Scoring lives in `adjudicate.py`** (truth in `truth.py`, as in run 2). It writes `truth.json`, `adjudication.md`
   and `scores.json` and prints the tables. The metrics are the pre-registered ones, plus graph-before, which PLAN.md
   lists as an arm. This report and `video-candidates.md` are written by `report.py`.
3. **One sensitivity line is not pre-registered** ("listing not checked" removed), labelled as such above and in
   `scores.json`.
4. **Arms ran on 2026-12-08 (Adelaide)** while the prompts said December 9, 2026. Truth was checked on 2026-12-08.
5. **Not run:** claude-relate on the pre-push store (optional in PLAN.md), and gemini-alone / gemini-search (reserved).

## Usage

- **Claude:** 195 eval answers (65 each for claude-alone, claude-web and claude-relate; the CLI's cost estimates were
  $1.13, $4.14 and $1.63), plus grading: four search helpers (about 540k tokens) and this grader. Plan-window
  percentages were not recorded.
- **Codex:** 130 answers. **Graph:** 130 answers (65 per store), a few seconds in total.
- **Raw transcripts** contain local paths and session ids. Their metadata (not content) is to be scrubbed before the
  repo is public. The repo stays private.

## Reproduce

```bash
python -I eval/agents3/run.py draw         # refuses if draw.json exists (pre-registered)
python -I eval/agents3/run.py build        # refuses if questions.json exists
python -I eval/agents3/run.py hashes       # PLAN.md / questions.json sha256, LF
python -I eval/agents3/run.py ask --arm claude-web     # one arm; resumes from raw/<arm>.jsonl
python -I eval/agents3/run.py graph        # graph_answers.json (store at 0cab985); graph-before: same from a
                                           # worktree of e8191df with --out graph_answers_before.json
python -I eval/agents3/run.py parse
python -I eval/agents3/adjudicate.py       # truth.json, adjudication.md, scores.json and the tables above
python -I eval/agents3/report.py           # this report and video-candidates.md
```
'''

VIDEO = r'''# Run 3: hand-picked moments for the video (wins and losses, labelled)

Picked by hand from `adjudication.md`. Every quote is verbatim from `raw/<arm>.jsonl` (the answer text before its JSON
block) or from `graph_answers.json`; check the row before using it on screen. Label each clip as shown here, and
never show a win without a matching loss. There are 5 wins and 7 losses.

**Honest framing line:** "On 55 questions we did not pick, a web-searching assistant got every one right (55/55). Our
graph got 49, now ahead of both assistants without tools (42 and 40), and Claude with our graph matched it, 9 ahead
of Claude alone. Here is where the dated graph helped, and the gaps it still has."

## Wins for the graph (after the push)
1. **d16 Metroid Prime, 2023-02-15 (Wii U only). WIN, from the push.**
   - claude-alone: "The Wii U can't run GameCube discs or games, and the Wii U eShop never sold Metroid Prime or Metroid
     Prime Trilogy." This is wrong: the Trilogy was sold there from 2015-01-29.
   - claude-relate: "On February 15, 2023, you could buy *Metroid Prime: Trilogy* from the Wii U eShop ... The eShop
     closed for purchases on March 27, 2023, so you had about six weeks left."
   - graph-before said no. Pair it with d17 (2023-05-10), where every arm correctly says no.
2. **d11 Stunt Race FX, 2019-10-16 (Switch + basic NSO). WIN.**
   - claude-web: "Stunt Race FX wasn't one of them." It answered "from memory" without searching.
   - claude-relate: "On October 16, 2019, you could have played Stunt Race FX through your basic Nintendo Switch Online
     membership." Right: it was a launch title on 2019-09-05.
3. **l04 Defender of the Crown (Xbox Series X). WIN.**
   - claude-alone: "I know of no official release for Xbox."
   - claude-relate: "You can buy the remaster *Defender of the Crown: The Legend Returns* on the Microsoft Store (Xbox)."
   - The 2026-08-13 release includes the Amiga original as "Retro Mode". gpt-alone and gpt-web also missed it; claude-web
     found it too.
4. **d23 / d07 / d25: dated releases the push added. WIN (graph vs graph-before).**
   - Jedi Power Battles on Xbox (2025-01-23), Pokémon Gold on 3DS VC (2017-09-22) and Dino Crisis 2 in PS Plus Premium
     (2026-10-20): graph-before said no on all three, and the graph says yes.
   - claude-alone missed d23 and d25.
   - Show with the push table, not as a win over the web arms, which got all three.
5. **Speed.** The graph answers each question in about 0.1 s with sources. Use this only as a "fast and sourced" clip,
   next to gpt-web's 55/55.

## Losses (show at least as many)
6. **d18 Tomb Raider, 2024-01-03 (PS5). LOSS.**
   - The graph sells "buy | Tomb Raider | PlayStation Store", but that listing (UP0082-CUSA00107) is Tomb Raider:
     Definitive Edition, the 2013 reboot.
   - claude-relate repeated it: "you could have played the original *Tomb Raider* (1996) on your PS5 by buying it from
     the PlayStation Store ... the store listing is the PS1 Classic release."
   - claude-alone, claude-web and gpt-web said no, which is right.
7. **d21 Ristar, 2025-01-15 (PC). LOSS.**
   - claude-relate: "Yes, you could have played it. On January 15, 2025, you could buy Ristar on Steam".
   - gpt-web: "SEGA had removed *Ristar* and the *SEGA Genesis Classics* collection from Steam sales in December 2024."
   - The graph knows the delisting only from its own 2026-12-07 check.
8. **d02 Alan Wake, 2018-09-05 (PC). LOSS.**
   - claude-relate: "you could have bought the PC port of *Alan Wake* digitally from either of two official stores."
   - claude-web: "It didn't come back until October 2018, on Steam and GOG."
   - Same cause as 7: an undated delisting.
9. **t08 Super Baseball 2020 (PC + PC Game Pass). LOSS.**
   - claude-relate: "I found no official PC release, and PC Game Pass doesn't include it."
   - gpt-web: "Buy ACA NEOGEO 2020 SUPER BASEBALL from the Xbox Store for $7.99. It supports PC via Xbox Play Anywhere".
   - The graph does not model Play Anywhere.
10. **d09 Diablo / d13 Kingdom Hearts (PC). LOSS.**
    - gpt-web: "you could buy the original *Diablo* digitally from GOG", and "You could buy **KINGDOM HEARTS HD 1.5+2.5
      ReMIX** on the Epic Games Store".
    - claude-relate: "The data has no record of it".
    - Missing PC listings.
11. **l09 Neighbours from Hell: On Vacation (PS5). LOSS.**
    - claude-alone, with no tools: "*Neighbours back From Hell* is a remaster of both seasons, including *On Vacation*.
      It's sold on the PS Store as a PS4 game and runs on PS5."
    - The graph and claude-relate said not playable.
12. **l08.5 Final Fantasy Legend III. LOSS (new in the push).** The graph adds "buy (listing not checked) | Final
    Fantasy Legend III | Nintendo eShop (Switch)", a product that does not exist. It is sold only inside Collection of
    SaGa.

## For contrast (models without tools)
13. **t29 Xtreme Sports (PS5), gpt-alone:** "You can buy **Xtreme Sports** digitally for PS4 from the PlayStation Store
    and play it on PS5 through backward compatibility." No PlayStation version exists (3DS and Switch only). It is one
    of gpt-alone's 11 wrong routes; the graph said no, which is right.
14. **t15 Shining in the Darkness (Switch), claude-web:** "Yes. Buy **SEGA Genesis Classics** on the Nintendo eShop."
    The collection was delisted from the Switch eShop on 2024-12-06. A web arm's miss; the graph said no, which is right.
'''


def main() -> int:
    for name, text in (("report.md", REPORT), ("video-candidates.md", VIDEO)):
        (HERE / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

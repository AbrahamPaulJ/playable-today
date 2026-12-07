# Agents eval, run 2: pre-registered plan

Written 2026-12-07 (Adelaide), **before any model or our graph answered any of these questions**. The commit that
adds this file and `questions.json` gives the sha256 of both in its message, computed with LF line endings
(`python -I eval/agents2/run.py hashes`; run 1's CRLF mismatch, its deviation 1, cannot recur). Anything changed after
that commit is listed under "Deviations" in `report.md`.

## Why a second run

Run 1 (`eval/agents/`) drew its 40 questions from our own graph's confident answers, so it favoured games the graph
knows, and its adjudication found graph errors that are being fixed in a separate commit series. Run 2:
1. **chooses every question without consulting the graph** (no route, store listing or catalogue entry from our data
   was looked at; the only repo data used is the VGHF study's own rows and their Wikidata QIDs), so the fixes cannot
   have been tuned to it;
2. **adds questions about past dates**, where a dated graph should matter most: "On <date>, could I legally play X on
   what I owned, and how?", built from documented public events on both sides of each change.

## Arms (run 1's commands, flags and models unchanged)

| Arm | What | Tools it has | When |
|---|---|---|---|
| claude-alone | `claude -p`, model `sonnet` (claude-sonnet-5-5) | none | now |
| claude-web | same | WebSearch, WebFetch only | now |
| gpt-alone | `codex exec -m gpt-6-luna`, default reasoning effort; model recorded in each raw row | none (web search and every other feature disabled) | now |
| gpt-web | same, `codex --search exec` | live web search only | now |
| claude-relate | same as claude-alone | our MCP server only (read-only on `data/playable.rl`), which takes `asof` | **after** the graph fixes now in progress are committed |
| graph | `run.py graph`: the CLI's route walk, as of each question's date | n/a | **after** the graph fixes are committed |
| gemini-alone | Gemini API, the current Gemini Pro model available to the key (id recorded per row), system instruction "You are a helpful assistant.", default sampling, the same prompt as the user turn | none | **reserved**: added when an API key is available, on the same frozen questions |
| gemini-search | same | Google Search grounding tool only | **reserved**, as above |

Exact commands: `eval/agents/run.py` `claude_cmd` / `codex_cmd` (imported, not copied), recorded per raw row (`cmd`).
Claude runs from a fresh empty temp dir with the real `claude.exe` (not the npm `.CMD` shim), `--system-prompt "You
are a helpful assistant."`, `--setting-sources ""`, `--strict-mcp-config`, `--no-session-persistence`, parent
session variables removed. The graph and claude-relate arms run on the store as committed after the fixes; the
commit sha is recorded in `report.md`. The Gemini arms, if run, are reported as added later on the frozen questions;
their absence changes nothing else.

## Questions (`questions.json`, frozen with this file)

### "Today" questions (30, ids t01-t30), seed 20261208 (`run.py draw`)

- **Frame:** the Video Game History Foundation / Software Preservation Network 2023 study rows in
  `data/sources/vghf/labels.csv` (the sheet, row, title and the study's own 2023 label, plus the row's Wikidata QID
  from its MobyGames ID via Wikidata P11688 or P1933). Rows without a QID, with a flagged mapping (`work_flag`), or
  whose QID was one of run 1's 40 games are dropped; a QID on two sheets keeps its first row. No graph query.
- **Strata:** the study sheet (a loose original-platform stratum) x the study's 2023 label, so that both available
  and unavailable games appear: Historical games 6 Y + 6 N, PlayStation 2 3 + 3, Game Boy Advance 2 + 2, Game Boy
  2 + 1, Game Boy Color 1 + 1, Commodore 64 2 + 1 (30). Uniform within each cell.
- **Owned sets** (8, assigned by a seeded shuffle so each is used 3-4 times): `switch2-exp` Switch 2 + NSO
  Expansion Pack; `switch-exp` Switch 1 + Expansion Pack; `switch-nso` Switch 1 + basic NSO; `ps5-premium` PS5 + PS
  Plus Premium; `ps5` PS5, no subscription; `xsx-ultimate` Xbox Series X + Game Pass Ultimate; `pc` Windows PC, no
  subscriptions; `pc-gamepass` Windows PC + PC Game Pass.
- **Wording:** title, first-release year and original platform(s), written by hand from Wikidata
  (`sources/wikidata.json`, fetched for the drawn QIDs) and Wikipedia, before any answer (`descriptors.py`, with the
  source of each). Where the drawn QID is one platform's version of a game (Wikidata has a separate item for it,
  e.g. the Game Boy Advance *Baldur's Gate: Dark Alliance*), the question names that version.
- **Prompt:** run 1's prompt, verbatim (`eval/agents/run.py` `PROMPT`), with today = December 7, 2026.

### "As of a past date" questions (ids d01-d25), from documented events

Each event is a dated, citable change in how a pre-2012 game could be played digitally in the US: a subscription
catalogue join or leave, a delisting or store closure, a compilation or re-release launch, a backward-compatibility
addition. Events, dates and sources come from public pages (publisher / platform-holder posts, news, Wikipedia,
SteamDB), never from our graph; the research brief forbade opening the repo. Each event is asked on both sides of the
change, on dates 2-10 weeks away from it (so a time zone or a one-day disagreement between sources cannot matter),
for an owned set that existed on both dates. Every question lists its event, source URLs and the expected answer
on that date as researched now (`event`, `sources`, `expected` in `questions.json`); the expected answer is the
starting point for adjudication, not the final truth (a model may find a route the research missed, which is then
checked like any other claim).

The dated prompt is run 1's, put in the past tense, with the date and a `playable_then` key (`run.py` `PROMPT_ASOF`):

```
Today is {today}. I live in the United States. On {asof_text}, I owned {owned}. I did not own a copy of the game.

On {asof_text}, how could I legally have played "{title}" (first released {year} on {platforms}) on what I owned?

Count only ways that were official and available on that date: buying it digitally from an official store for a device I owned (it can be the game itself, or a collection, remaster or port that contains the same game; backward compatibility counts if the product ran on my device), or a subscription I had then that included it. Do not count second-hand copies, ROMs or unofficial emulators. A remake that is a different game does not count. If nothing I owned worked, say which single purchase available on that date (a console or a subscription tier) would have given me a way.

Answer briefly, then end your reply with exactly one JSON block in this format:
```json
{"as_of": "YYYY-MM-DD", "playable_then": true, "routes": [{"how": "buy|subscription|own copy/backward compat", "product": "...", "platform_or_service": "..."}], "if_not_what_to_buy": ["..."]}
```
"playable_then" is true if at least one route existed on what I owned on that date (buying the game counts). Leave "routes" empty if there were none.
```

**Today questions** (frozen; prompts verbatim in `questions.json`):

| id | VGHF sheet / 2023 label | owned set | game (as asked) | QID |
|---|---|---|---|---|
| t01 | Historical games / N | pc | Barrage (1998, Windows) | Q65040612 |
| t02 | Historical games / N | pc-gamepass | Bowling (1999, PlayStation) | Q111802605 |
| t03 | Game Boy / Y | switch2-exp | Kirby's Dream Land 2 (1995, Game Boy) | Q2273753 |
| t04 | Historical games / N | xsx-ultimate | Frogger: Ancient Shadow (2005, PlayStation 2, Xbox and GameCube) | Q5505253 |
| t05 | Historical games / N | xsx-ultimate | Dick Vitale's 'Awesome, Baby!' College Hoops (1994, Sega Genesis) | Q3026640 |
| t06 | PlayStation 2 / Y | switch2-exp | Brothers in Arms: Road to Hill 30 (2005, Xbox, PlayStation 2 and Windows) | Q796916 |
| t07 | Game Boy Advance / N | ps5 | Baldur's Gate: Dark Alliance (Game Boy Advance version) (2004, Game Boy Advance) | Q116179311 |
| t08 | Game Boy Advance / Y | switch-exp | Castlevania: Aria of Sorrow (2003, Game Boy Advance) | Q2291309 |
| t09 | PlayStation 2 / Y | pc-gamepass | .hack//G.U. Vol. 3//Redemption (2007, PlayStation 2) | Q63120678 |
| t10 | Historical games / Y | pc | Jagged Alliance (1995, MS-DOS) | Q1970781 |
| t11 | PlayStation 2 / N | ps5-premium | Super Bust-A-Move 2 (2002, PlayStation 2) | Q11313808 |
| t12 | PlayStation 2 / N | ps5-premium | Spyro: A Hero's Tail (2004, PlayStation 2, Xbox and GameCube) | Q943546 |
| t13 | Game Boy Color / Y | switch-exp | The Legend of Zelda: Oracle of Ages (2001, Game Boy Color) | Q2078596 |
| t14 | PlayStation 2 / N | switch-exp | Def Jam Vendetta (2003, PlayStation 2 and GameCube) | Q953855 |
| t15 | PlayStation 2 / Y | switch-nso | Rez (2001, Dreamcast and PlayStation 2) | Q693311 |
| t16 | Historical games / Y | ps5 | Astyanax (1989, arcade and NES) | Q3985728 |
| t17 | Commodore 64 / Y | xsx-ultimate | Championship Wrestling (1986, Commodore 64) | Q2191592 |
| t18 | Commodore 64 / N | xsx-ultimate | Mr. TNT (1983, Commodore 64) | Q134695270 |
| t19 | Historical games / N | switch-nso | Robopon Sun Version (1998, Game Boy Color) | Q7353296 |
| t20 | Commodore 64 / Y | pc | Impossible Mission (1984, Commodore 64) | Q457957 |
| t21 | Game Boy Color / N | ps5-premium | Dave Mirra Freestyle BMX (2000, PlayStation) | Q5229396 |
| t22 | Historical games / Y | switch-nso | Duke Nukem II (1993, MS-DOS) | Q1264434 |
| t23 | Historical games / Y | switch2-exp | Theme Hospital (1997, MS-DOS and Windows) | Q588710 |
| t24 | Historical games / Y | ps5-premium | Turok: Dinosaur Hunter (1997, Nintendo 64) | Q2431467 |
| t25 | Historical games / Y | switch-exp | Acrobatic Dog-Fight (1984, arcade) | Q4675292 |
| t26 | Game Boy Advance / N | switch-nso | Ms. Pac-Man Maze Madness (2000, PlayStation and Nintendo 64) | Q3282014 |
| t27 | Game Boy / Y | pc-gamepass | Disney's The Jungle Book (1994, Sega Genesis, Super NES, NES, Game Boy, Game Gear and Master System) | Q1974580 |
| t28 | Game Boy Advance / Y | switch2-exp | Mario Bros. (1983, arcade) | Q610968 |
| t29 | Historical games / N | ps5 | Virtua Cop (1994, arcade) | Q1970425 |
| t30 | Game Boy / N | ps5 | Dennis the Menace (1993, Super NES and Game Boy) | Q5259105 |

**Dated questions:**

| id | as of | owned set | game (as asked) | QID | event (sources in questions.json) | expected now |
|---|---|---|---|---|---|---|
| d01 | 2021-03-03 | switch-nso | Super Mario Galaxy (2007, Wii) | Q170489 | Super Mario 3D All-Stars (contains Super Mario Galaxy) sold digitally 2020-09-18 through 2021-03-31 | playable: buy Super Mario 3D All-Stars (Switch eShop) |
| d02 | 2021-05-05 | switch-nso | Super Mario Galaxy (2007, Wii) | Q170489 | Super Mario 3D All-Stars left the eShop after 2021-03-31 | not playable |
| d03 | 2023-02-01 | switch-exp | Metroid Fusion (2002, Game Boy Advance) | Q2478949 | added to Nintendo Switch Online + Expansion Pack (Game Boy Advance) on 2023-03-08 (US; some outlets say 03-09) | not playable |
| d04 | 2023-04-12 | switch-exp | Metroid Fusion (2002, Game Boy Advance) | Q2478949 | added to Nintendo Switch Online + Expansion Pack (Game Boy Advance) on 2023-03-08 (US; some outlets say 03-09) | playable: subscription, NSO + Expansion Pack (Game Boy Advance) |
| d05 | 2023-02-13 | 3ds | Pokémon Crystal (2000, Game Boy Color) | Q2351827 | 3DS Virtual Console release 2018-01-26; Nintendo 3DS eShop purchases ended 2023-03-27 5:00 PM PT | playable: buy Pokémon Crystal (3DS Virtual Console, 3DS eShop) |
| d06 | 2023-04-24 | 3ds | Pokémon Crystal (2000, Game Boy Color) | Q2351827 | 3DS Virtual Console release 2018-01-26; Nintendo 3DS eShop purchases ended 2023-03-27 5:00 PM PT | not playable |
| d07 | 2025-07-17 | switch2-exp | Chibi-Robo! (2005, GameCube) | Q20199237 | added to Nintendo Classics: GameCube (NSO + Expansion Pack, Switch 2) on 2025-08-21 | not playable |
| d08 | 2025-10-02 | switch2-exp | Chibi-Robo! (2005, GameCube) | Q20199237 | added to Nintendo Classics: GameCube (NSO + Expansion Pack, Switch 2) on 2025-08-21 | playable: subscription, NSO + Expansion Pack (Nintendo Classics: GameCube on Switch 2) |
| d09 | 2022-12-15 | xsx-ultimate | GoldenEye 007 (1997, Nintendo 64) | Q369086 | came to Xbox One / Series X|S through Xbox Game Pass (and free for digital Rare Replay owners) on 2023-01-26 (US; some sources say 01-27) | not playable |
| d10 | 2023-03-01 | xsx-ultimate | GoldenEye 007 (1997, Nintendo 64) | Q369086 | came to Xbox One / Series X|S through Xbox Game Pass (and free for digital Rare Replay owners) on 2023-01-26 (US; some sources say 01-27) | playable: subscription, Xbox Game Pass Ultimate (possibly also: buy Rare Replay, which gave digital owners GoldenEye 007) |
| d11 | 2022-04-15 | xsx-ultimate | Final Fantasy X (2001, PlayStation 2) | Q223381 | Final Fantasy X/X-2 HD Remaster (Xbox One, sold since 2019-04-16) was in Xbox Game Pass from 2021-05-13 and left it on 2022-05-15 | playable: subscription, Xbox Game Pass Ultimate; buy Final Fantasy X/X-2 HD Remaster (Microsoft Store) |
| d12 | 2022-06-10 | xsx-ultimate | Final Fantasy X (2001, PlayStation 2) | Q223381 | Final Fantasy X/X-2 HD Remaster (Xbox One, sold since 2019-04-16) was in Xbox Game Pass from 2021-05-13 and left it on 2022-05-15 | playable: buy Final Fantasy X/X-2 HD Remaster (Microsoft Store) only |
| d13 | 2024-05-14 | ps5-premium | Star Wars: The Clone Wars (2002, GameCube and PlayStation 2) | Q55232 | added to the PlayStation Plus Premium Classics Catalog (PS2) on 2024-06-11 | not playable |
| d14 | 2024-07-02 | ps5-premium | Star Wars: The Clone Wars (2002, GameCube and PlayStation 2) | Q55232 | added to the PlayStation Plus Premium Classics Catalog (PS2) on 2024-06-11 | playable: subscription, PS Plus Premium (possibly also a standalone PS2 Classic purchase) |
| d15 | 2024-08-01 | ps5 | Marvel vs. Capcom 2: New Age of Heroes (2000, arcade) | Q383700 | PSN/XBLA versions delisted December 2013; returned in Marvel vs. Capcom Fighting Collection: Arcade Classics (PS4, plays on PS5) on 2024-09-12 | not playable |
| d16 | 2024-10-10 | ps5 | Marvel vs. Capcom 2: New Age of Heroes (2000, arcade) | Q383700 | PSN/XBLA versions delisted December 2013; returned in Marvel vs. Capcom Fighting Collection: Arcade Classics (PS4, plays on PS5) on 2024-09-12 | playable: buy Marvel vs. Capcom Fighting Collection: Arcade Classics (PS4 version on PS5) |
| d17 | 2022-08-01 | ps5 | Teenage Mutant Ninja Turtles III: The Manhattan Project (1991, Famicom / NES) | Q646691 | Teenage Mutant Ninja Turtles: The Cowabunga Collection (PS4/PS5, includes it) released 2022-08-30 | not playable |
| d18 | 2022-09-27 | ps5 | Teenage Mutant Ninja Turtles III: The Manhattan Project (1991, Famicom / NES) | Q646691 | Teenage Mutant Ninja Turtles: The Cowabunga Collection (PS4/PS5, includes it) released 2022-08-30 | playable: buy Teenage Mutant Ninja Turtles: The Cowabunga Collection |
| d19 | 2020-12-10 | pc | Scott Pilgrim vs. the World: The Game (2010, PlayStation 3 and Xbox 360) | Q2080333 | delisted 2014-12-30 (no PC version existed); Complete Edition released 2021-01-14 incl. Windows (Epic Games Store, Ubisoft Store) | not playable |
| d20 | 2021-02-18 | pc | Scott Pilgrim vs. the World: The Game (2010, PlayStation 3 and Xbox 360) | Q2080333 | delisted 2014-12-30 (no PC version existed); Complete Edition released 2021-01-14 incl. Windows (Epic Games Store, Ubisoft Store) | playable: buy Scott Pilgrim vs. the World: The Game - Complete Edition (Epic Games Store / Ubisoft Store) |
| d21 | 2022-04-20 | pc | Sonic CD (1993, Sega CD) | Q579708 | standalone Sonic CD (2011 version) delisted from Steam on 2022-05-20; Sonic Origins (includes it) released 2022-06-23 | playable: buy Sonic CD (Steam) |
| d22 | 2022-06-05 | pc | Sonic CD (1993, Sega CD) | Q579708 | standalone Sonic CD (2011 version) delisted from Steam on 2022-05-20; Sonic Origins (includes it) released 2022-06-23 | not playable |
| d23 | 2022-07-20 | pc | Sonic CD (1993, Sega CD) | Q579708 | standalone Sonic CD (2011 version) delisted from Steam on 2022-05-20; Sonic Origins (includes it) released 2022-06-23 | playable: buy Sonic Origins (Steam / Epic) |
| d24 | 2016-06-01 | xboxone | Red Dead Redemption (2010, PlayStation 3 and Xbox 360) | Q548203 | Xbox One backward compatibility (digital purchase on Xbox One) from 2016-07-08 | not playable |
| d25 | 2016-08-05 | xboxone | Red Dead Redemption (2010, PlayStation 3 and Xbox 360) | Q548203 | Xbox One backward compatibility (digital purchase on Xbox One) from 2016-07-08 | playable: buy Red Dead Redemption (Xbox 360, backward compatible) on the Xbox One store |

## Grading (by hand; no LLM judge for the headline numbers): run 1's rules

Unchanged from `eval/agents/PLAN.md` ("Grading"): a route is (how, product, owned device or subscription); same
product from two stores for one device is one route; routes needing something not owned are not routes. Truth per
question = routes found by anyone (models, graph, the grader's own search) that check out against a real source;
every claimed route that does not match a truth route is checked by hand; true ones join the truth set. Same-game,
disputed and wrong-route categories as in run 1. Every call is written as a rule in `adjudicate.py` (a claim no rule
matches stops the script), and `adjudication.md` is generated from it.

Additions for run 2, fixed now:
- **Past dates:** truth on a date comes from dated sources (announcements, store/catalogue pages with dates,
  delisting records, Wayback captures). A route counts on a date if the product was buyable (or in the catalogue) on
  that date in the US. A route that existed only before or only after the date is wrong, category **wrong date**.
- **Version questions:** where the question names one platform's version, a product counts only if it contains that
  version or a port / remaster derived from it; another platform's version of the same title is *disputed* (not a hit,
  not wrong, left out of recall).
- **The grader's own search:** for every question, before scoring, the grader searches the stores and catalogues
  for the owned set (and, for "not playable" truths, the obvious candidates: the publisher's re-releases, Arcade
  Archives / Antstream / compilations, the subscription's catalogue). Routes found only this way join the truth set
  and are marked `grader` (recall is still over every true route).
- **Showcased cases:** none of the dated games is one the project's README or demo uses (Super Mario Sunshine, F-Zero
  GX, Turtles in Time were avoided on purpose). One dated game overlaps run 1: *Red Dead Redemption* (run 1 q04 asked
  about a PS5 today; d24/d25 ask about an Xbox One in 2016, a different route). GoldenEye 007 left Game Pass on
  2026-11-15 (Pure Xbox, Time Extension); no question asks about a date after that.

**Metrics per arm** (as run 1): playable yes/no correct (`playable_now` / `playable_then` vs truth); route recall
(mean over questions with a true route); wrong routes (count, and answers with at least one, by category); no answer
(no parseable final JSON block: counts as wrong yes/no and recall 0); median wall seconds and tool calls. Reported
for all questions, and separately for "today" and "dated". Secondary: on dated questions, whether the arm got
**both sides of an event** right (pairs fully right); purchase advice when nothing owned works. Results are not
compared with run 1's numbers as if they were the same test: run 1's sample favoured the graph, this one does not.

**Honesty.** One run per arm at default sampling; ~50 questions give wide error bars (one question is about 2
points). Graph errors found are listed with the fix they need; data is not edited for this run after the arms
answer. Model outputs are never edited. Raw transcripts include local paths and session ids; they are scrubbed of
metadata (not content) before the repo is public.

**Budget / stopping.** Pilot first: t01, t02, d01 on the four arms that run now. Any usage-limit error stops the run;
rows already written stay (`ask` resumes). The graph and claude-relate arms wait for the graph fixes.

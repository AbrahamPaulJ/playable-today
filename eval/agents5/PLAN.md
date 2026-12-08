# Agents eval, run 5: pre-registered plan

Written 2026-12-08/09 (Adelaide), **before any model or our graph answered any of these questions**. The commit that
adds this file and `questions.json` gives the sha256 of both in its message, computed with LF line endings
(`python -I eval/agents5/run.py hashes`). Anything changed after that commit is listed under "Deviations" in
`report.md`.

## Why a fifth run

Run 4 (`eval/agents4/`, new questions after the data was tuned on runs 1-3) found on unseen questions: single yes/no
gpt-web 54/54, claude-web 52/54, graph 51/54, claude-relate 51/54; the graph never named a wrong route; on lists the
graph's best purchase was right 10/10 against 7/10 (gpt-web) and 6/10 (claude-web) (after run 4's post-run correction
of l07.4, Deviation 6 of its report). The graph's misses were missing data: compilation contents (Atari 50 DLC,
Capcom Arcade Stadium, Battle Network Legacy, Top Racer Collection) and historical Steam/GOG listings (Alpha
Protocol, System Shock 2).

**Since run 4, the data was changed using run 4's findings, and runs 1-4 all tuned the data:**
- `data/sources/compsweep/` (commit 00881d5): compilation contents as a class (Steam add-on packs as releases,
  contents of 41 compilations, compilation Steam listings);
- `data/sources/pchistory/` (commit d9b90be): dated Steam and GOG listing periods for every work with a Steam/GOG ID
  (6,556 rows, including past Steam periods from Wayback captures and delistedgames relistings);
- the store was rebuilt with both: **HEAD 41518c8**, `data/playable.rl` sha256
  `81417119dc082baa44cdd153fabe327a5344c4a4084ec7fe1e40efbd2145b107`.

Both data sources were built **after** run 4 and partly because of run 4's misses, so run 4's own numbers are now
tuned too. Run 5 measures whether the graph, and Claude + our MCP server, are now level with GPT + web search and
Claude + web search on **new questions nobody has seen**. Whatever comes out is reported, including a loss.

The protocol is run 4's (`eval/agents4/PLAN.md`) with only these changes:
1. a new seed, **20261211**, and **no game asked in runs 1, 2, 3 or 4** (by Wikidata QID or folded title, including
   runs 3 and 4's list games and every VGHF-row title): 298 QIDs and 311 folded titles excluded;
2. the same strata: 30 "today" questions (VGHF study rows, run 2's strata rules), 25 dated questions from documented
   public events on both sides of a change, 10 list questions;
3. the same four arms, on the rebuilt store;
4. no usage cap on the Claude arms (the weekly cap that limited run 4 was lifted), so run 4's 14% stop rule and its
   `drive.sh` are not used; arms run one at a time (the PC is low on memory).

Every question was chosen **without consulting our graph**: `data/playable.rl` was not opened, the CLI and MCP server
were not run, and nothing under `data/sources/` was read except `data/sources/vghf/labels.csv` (the VGHF study's rows:
sheet, row, title, the study's 2023 label, the row's QID and mapping flags), as in runs 3 and 4. Wording came from
Wikidata (`sources/wikidata.json`) and English Wikipedia leads (`sources/enwiki.json`, with revision ids;
`run.py enwiki`); dated events from news, platform-holder posts, store pages and Wikipedia (`dated.py`,
`sources/dated_wikipedia.json`). The dated events were drawn the way run 4's were (one or two per store, service or
mechanism), neither over-sampling nor avoiding the classes the new data targets (compilations, Steam/GOG history).

**Game identity (run 4's Kid Dracula lesson).** When a question names a game, a route counts only if its product
contains *that* game (the same work, the platform original or a port, remaster or compilation of it), not a
same-named different game or a remake. The grader checks a collection's contents list for the exact version asked
(e.g. Pac-Man World vs the Re-PAC remake, the Game Boy Operation C in a Contra collection, Final Fantasy IV under its
North American title Final Fantasy II).

## Arms (run 4's)

| Arm | What | Tools it has |
|---|---|---|
| graph | `run.py graph`: the CLI's route walk per game, as of each question's date; for list questions also the CLI's `my_list` (the code behind `what_opens_my_list`) for the best purchase | n/a |
| claude-relate | `claude -p`, model `sonnet`, run 1's flags | our MCP server only, read-only on the frozen store below, with `asof` and `what_opens_my_list` |
| claude-web | same | WebSearch, WebFetch only |
| gpt-web | `codex --search exec -m gpt-6-luna`, default reasoning effort | live web search only |
| claude-alone, gpt-alone | not run (as run 4) | |
| gemini-alone, gemini-search | **reserved** (run 3's definition) | |

Commands are run 1's `claude_cmd` / `codex_cmd` (`eval/agents/run.py`), reached through runs 4, 3 and 2's `run.py`
(imported, not copied; `eval/agents5/run.py` only re-points them at this folder, the new seed and date, and the
frozen store, and adds the `enwiki` fetch). **Store:** the graph and claude-relate arms read `data/playable.rl` **as
committed at 41518c8** (sha256 `81417119dc082baa44cdd153fabe327a5344c4a4084ec7fe1e40efbd2145b107`), copied out of git
to a file outside the repo by `run.py store` and checked by sha256 before every graph or claude-relate call, so a
later data commit cannot leak into this run. The code under `src/` is HEAD 41518c8's; the report records whether it
changed while the arms ran. Data is not edited for this run.

**Pilot:** t01, d01, l01 on each arm before the full run, as in runs 1-4.

## Questions (`questions.json`, frozen with this file)

`run.py draw` wrote `draw.json` (seed 20261211) before any wording, research or answer, with run 3's code: run 2's
"today" strata (Historical games 6 Y + 6 N, PlayStation 2 3 + 3, Game Boy Advance 2 + 2, Game Boy 2 + 1, Game Boy
Color 1 + 1, Commodore 64 2 + 1), run 2's eight owned sets cycled by a seeded shuffle, then 10 lists of 5-8 games
(ceil(n/2) study-Y rows, the rest study-N, all sheets pooled; owned sets each at least once). Pool sizes are in
`draw.json` (Commodore 64 / Y had exactly the 2 rows the stratum needs).

The prompts are run 1's (today), run 2's (dated) and run 3's (lists), verbatim, with **today = December 9, 2026**
(the Adelaide date on which the arms run). Owned sets for dated questions are run 4's (run 2's nine plus `switch`).

Dated events (12; Super Mario Sunshine asked on three dates) spread across stores and services: Steam (a delisting;
a compilation), GOG (a first digital release), Epic (an exclusive compilation), PlayStation Store (an Aspyr port),
Nintendo eShop (a limited-time compilation, then its delisting), Microsoft Store (original-Xbox backward
compatibility; a compilation), Xbox Game Pass (a day-one re-release), PS Plus Premium Classics, and Nintendo Switch
Online (N64 with the Expansion Pack; Game Boy in basic NSO). Each question carries its `event`, `sources` and the
`expected` answer as researched now; the expected answer is the starting point for adjudication, not the final truth.

## Grading (by hand; no LLM judge): run 3's and run 4's rules, unchanged

A route is (how, product, owned device or subscription); the same product from two stores for one device is one
route; routes needing something not owned are not routes. Truth per question = routes found by anyone (any arm or
the grader's own search) that check out against a real source (store page, official post, news, Wikipedia, Wayback
capture). **Our graph's answer is never the truth by default; graph errors count against us.** Every call is a rule
in `truth.py`, applied by `adjudicate.py` (a thin copy of run 4's; a claim no rule matches stops the script);
`adjudication.md` is generated. List questions are graded per game with the "today" rules, plus the best single
purchase (run 3's definition and tie rules). An item whose only candidate route is disputed (e.g. a remake) is left
out of yes/no, as in runs 2-4.

**Metrics per arm** (run 4's): on the 55 single questions, playable yes/no correct, route recall (mean over questions
with a true route), wrong routes by category, fully right, no answer, median seconds and tool calls, for all /
"today" / dated, and dated events right on every date; **list metrics separately** (per-game yes/no, route recall,
wrong routes, best purchase right out of 10, lists fully right). The report gives runs 1-4's numbers as context only:
they are not the same test, and their questions tuned the data. Report tables copy numbers from `scores.json`.

**Honesty.** One run per arm at default sampling; 55 + 10 questions give wide error bars (one question is about 2
points of yes/no). Graph errors are listed with their class and the fix they need; the store is not edited. Model
outputs are never edited. Raw transcripts include local paths and session ids and are scrubbed of metadata before the
repo is public. The repo stays private.

**Today questions** (prompts verbatim in `questions.json`):

| id | VGHF sheet / 2023 label | owned set | game (as asked) | QID |
|---|---|---|---|---|
| t01 | Commodore 64 / Y | switch-exp | Doc the Destroyer (1987, Commodore 64 and ZX Spectrum) | Q28126641 |
| t02 | Game Boy Advance / N | xsx-ultimate | Pac-Man World (1999, PlayStation) | Q2569791 |
| t03 | Historical games / Y | switch2-exp | Runaway: A Road Adventure (2001, Windows) | Q1067092 |
| t04 | PlayStation 2 / N | switch-exp | Torino 2006 (2006, Windows, PlayStation 2 and Xbox) | Q3080105 |
| t05 | Historical games / Y | switch2-exp | Nightshade (1992, NES) | Q7034038 |
| t06 | PlayStation 2 / Y | ps5-premium | Klonoa 2: Lunatea's Veil (2001, PlayStation 2) | Q1316321 |
| t07 | Historical games / Y | ps5 | Wizard of Wor (1981, arcade) | Q488692 |
| t08 | Historical games / N | switch-nso | Bable Terror (1982, TRS-80) | Q97275215 |
| t09 | Historical games / Y | pc-gamepass | Maui Mallard in Cold Shadow (1995, Sega Mega Drive (Genesis) and Super NES) | Q2642154 |
| t10 | Historical games / N | switch-nso | Kirby Air Ride (2003, GameCube) | Q2181182 |
| t11 | PlayStation 2 / Y | ps5-premium | Red Faction (2001, PlayStation 2 and Windows) | Q2135987 |
| t12 | Game Boy Advance / N | ps5 | Dark Arena (2002, Game Boy Advance) | Q5223138 |
| t13 | Game Boy Advance / Y | ps5 | Kirby & the Amazing Mirror (2004, Game Boy Advance) | Q2306443 |
| t14 | Commodore 64 / N | xsx-ultimate | Aztec (1982, Apple II) | Q4832931 |
| t15 | PlayStation 2 / Y | xsx-ultimate | Disney's Chicken Little: Ace in Action (2006, PlayStation 2, Nintendo DS, Wii and Windows) | Q20675858 |
| t16 | PlayStation 2 / N | ps5 | WWE SmackDown! vs. Raw 2006 (2005, PlayStation 2 and PlayStation Portable) | Q577532 |
| t17 | PlayStation 2 / N | xsx-ultimate | 2002 FIFA World Cup (2002, PlayStation 2, Windows, PlayStation, GameCube and Xbox) | Q2322709 |
| t18 | Game Boy Color / N | pc | F-18 Thunder Strike (2000, Game Boy Color) | Q115804311 |
| t19 | Commodore 64 / Y | ps5-premium | Frightmare (1988, MS-DOS, ZX Spectrum and Commodore 64) | Q28451737 |
| t20 | Game Boy Advance / Y | switch2-exp | Fire Emblem (The Blazing Blade) (2003, Game Boy Advance) | Q150180 |
| t21 | Historical games / N | pc | Lost: Via Domus (2008, Windows, Xbox 360 and PlayStation 3) | Q1193623 |
| t22 | Historical games / Y | ps5-premium | Bolt (2008, PlayStation 3, Xbox 360, Wii, PlayStation 2, Windows and Nintendo DS) | Q979080 |
| t23 | Game Boy / Y | switch-exp | Operation C (1991, Game Boy) | Q2639874 |
| t24 | Historical games / Y | switch-nso | Armored Fist 3 (1999, Windows) | Q4793708 |
| t25 | Game Boy / Y | switch2-exp | Teenage Mutant Ninja Turtles II: Back from the Sewers (1991, Game Boy) | Q936786 |
| t26 | Historical games / N | switch-nso | Reader Rabbit Playtime for Baby (1999, Mac OS and Windows) | Q74112069 |
| t27 | Game Boy Color / Y | pc-gamepass | The Legend of Zelda: Link's Awakening DX (1998, Game Boy Color) | Q116969227 |
| t28 | Game Boy / N | pc-gamepass | Bubsy II (1994, Sega Genesis, Super NES and Game Boy) | Q2927402 |
| t29 | Historical games / N | switch-exp | Trek73 (1973, HP 2000 minicomputer) | Q7837934 |
| t30 | Historical games / N | pc | Gumshoe (1986, NES and arcade (VS. System)) | Q2634600 |

**Dated questions** (sources in `questions.json` / `dated.py`):

| id | as of | owned set | game (as asked) | QID | event | expected now |
|---|---|---|---|---|---|---|
| d01 | 2023-12-13 | pc | Spec Ops: The Line (2012, Windows, PlayStation 3 and Xbox 360) | Q962443 | delisted from Steam around 2024-01-29 and from GOG on 2024-01-31 (2K: 'several partnership licenses' expiring); Humble removed its offer 2024-02-01; not relisted since | playable: buy Spec Ops: The Line (Steam; also GOG) |
| d02 | 2024-03-13 | pc | Spec Ops: The Line (2012, Windows, PlayStation 3 and Xbox 360) | Q962443 | delisted from Steam around 2024-01-29 and from GOG on 2024-01-31 (2K: 'several partnership licenses' expiring); Humble removed its offer 2024-02-01; not relisted since | not playable |
| d03 | 2020-08-12 | pc | Silent Hill 4: The Room (2004, PlayStation 2, Xbox and Windows) | Q613124 | first digital release, on GOG.com ($9.99, Konami), 2020-10-02 | not playable |
| d04 | 2020-11-18 | pc | Silent Hill 4: The Room (2004, PlayStation 2, Xbox and Windows) | Q613124 | first digital release, on GOG.com ($9.99, Konami), 2020-10-02 | playable: buy Silent Hill 4: The Room (GOG) |
| d05 | 2021-02-10 | pc | Kingdom Hearts II (2005, PlayStation 2) | Q626802 | first PC release: Kingdom Hearts HD 1.5+2.5 ReMIX (contains Kingdom Hearts II Final Mix), an Epic Games Store exclusive from 2021-03-30 ($49.99); Steam followed on 2024-06-13 | not playable |
| d06 | 2021-05-12 | pc | Kingdom Hearts II (2005, PlayStation 2) | Q626802 | first PC release: Kingdom Hearts HD 1.5+2.5 ReMIX (contains Kingdom Hearts II Final Mix), an Epic Games Store exclusive from 2021-03-30 ($49.99); Steam followed on 2024-06-13 | playable: buy Kingdom Hearts HD 1.5+2.5 ReMIX (Epic Games Store) |
| d07 | 2021-02-17 | ps5 | Star Wars: Republic Commando (2005, Xbox and Windows) | Q862542 | Aspyr port to PlayStation 4 and Switch, digital, $14.99, 2021-04-06 (the PS4 version plays on PS5); the game's first PlayStation release | not playable |
| d08 | 2021-05-19 | ps5 | Star Wars: Republic Commando (2005, Xbox and Windows) | Q862542 | Aspyr port to PlayStation 4 and Switch, digital, $14.99, 2021-04-06 (the PS4 version plays on PS5); the game's first PlayStation release | playable: buy Star Wars: Republic Commando (PS4 version, PlayStation Store) |
| d09 | 2020-08-12 | switch | Super Mario Sunshine (2002, GameCube) | Q639955 | in Super Mario 3D All-Stars (Switch, with Super Mario 64 and Super Mario Galaxy), released 2020-09-18 and sold for a limited time: removed from the Nintendo eShop on 2021-03-31 | not playable |
| d10 | 2020-11-11 | switch | Super Mario Sunshine (2002, GameCube) | Q639955 | in Super Mario 3D All-Stars (Switch, with Super Mario 64 and Super Mario Galaxy), released 2020-09-18 and sold for a limited time: removed from the Nintendo eShop on 2021-03-31 | playable: buy Super Mario 3D All-Stars (Nintendo eShop) |
| d11 | 2021-06-09 | switch | Super Mario Sunshine (2002, GameCube) | Q639955 | in Super Mario 3D All-Stars (Switch, with Super Mario 64 and Super Mario Galaxy), released 2020-09-18 and sold for a limited time: removed from the Nintendo eShop on 2021-03-31 | not playable |
| d12 | 2017-09-13 | xboxone | Star Wars: Knights of the Old Republic (2003, Xbox and Windows) | Q725902 | original Xbox version made backward compatible on Xbox One on 2017-10-24 (the first batch of 13 original Xbox games), sold digitally on the Microsoft Store ($9.99) | not playable |
| d13 | 2017-12-06 | xboxone | Star Wars: Knights of the Old Republic (2003, Xbox and Windows) | Q725902 | original Xbox version made backward compatible on Xbox One on 2017-10-24 (the first batch of 13 original Xbox games), sold digitally on the Microsoft Store ($9.99) | playable: buy Star Wars: Knights of the Old Republic (original Xbox, backward compatible) on the Microsoft Store |
| d14 | 2025-06-18 | xsx-ultimate | Heretic (1994, MS-DOS) | Q936016 | Heretic + Hexen (Nightdive/id enhanced re-release, includes the original Heretic: Shadow of the Serpent Riders) shadow-dropped at QuakeCon on 2025-08-07 on Xbox One / Series X/S (in Xbox Game Pass Ultimate day one, also sold for $14.99), PS5/PS4, Switch and PC | not playable |
| d15 | 2025-09-17 | xsx-ultimate | Heretic (1994, MS-DOS) | Q936016 | Heretic + Hexen (Nightdive/id enhanced re-release, includes the original Heretic: Shadow of the Serpent Riders) shadow-dropped at QuakeCon on 2025-08-07 on Xbox One / Series X/S (in Xbox Game Pass Ultimate day one, also sold for $14.99), PS5/PS4, Switch and PC | playable: subscription, Xbox Game Pass Ultimate (Heretic + Hexen); also buy Heretic + Hexen (Microsoft Store) |
| d16 | 2022-08-10 | ps5-premium | Syphon Filter 2 (2000, PlayStation) | Q739782 | PS1 classic added to the PlayStation Plus Premium Classics catalog on 2022-09-20 (September 2022 lineup, with trophies) | not playable |
| d17 | 2022-10-26 | ps5-premium | Syphon Filter 2 (2000, PlayStation) | Q739782 | PS1 classic added to the PlayStation Plus Premium Classics catalog on 2022-09-20 (September 2022 lineup, with trophies) | playable: subscription, PS Plus Premium (Classics); possibly also buy Syphon Filter 2 (PS1 classic, PlayStation Store) |
| d18 | 2022-05-11 | switch-exp | Pokémon Snap (1999, Nintendo 64) | Q1705294 | added to Nintendo 64 - Nintendo Switch Online (NSO + Expansion Pack) on 2022-06-24 | not playable |
| d19 | 2022-08-10 | switch-exp | Pokémon Snap (1999, Nintendo 64) | Q1705294 | added to Nintendo 64 - Nintendo Switch Online (NSO + Expansion Pack) on 2022-06-24 | playable: subscription, NSO + Expansion Pack (Nintendo 64) |
| d20 | 2018-06-13 | pc | Mega Man X (1993, Super NES) | Q1196400 | Mega Man X Legacy Collection (Mega Man X to X4; Steam, PS4, Xbox One, Switch) released 2018-07-24 (some listings 2018-07-23); the game's first digital release on PC | not playable |
| d21 | 2018-09-12 | pc | Mega Man X (1993, Super NES) | Q1196400 | Mega Man X Legacy Collection (Mega Man X to X4; Steam, PS4, Xbox One, Switch) released 2018-07-24 (some listings 2018-07-23); the game's first digital release on PC | playable: buy Mega Man X Legacy Collection (Steam) |
| d22 | 2022-12-14 | switch-nso | Gargoyle's Quest (1990, Game Boy) | Q971188 | in the launch set of Game Boy - Nintendo Switch Online (basic NSO) on 2023-02-08 | not playable |
| d23 | 2023-03-22 | switch-nso | Gargoyle's Quest (1990, Game Boy) | Q971188 | in the launch set of Game Boy - Nintendo Switch Online (basic NSO) on 2023-02-08 | playable: subscription, basic NSO (Game Boy - Nintendo Switch Online) |
| d24 | 2014-09-10 | xboxone | Halo 2 (2004, Xbox) | Q252804 | Halo: The Master Chief Collection (Halo: CE Anniversary, Halo 2 Anniversary with the original Halo 2, Halo 3, Halo 4) released 2014-11-11 on Xbox One; the original Xbox Halo 2 is not backward compatible on Xbox One | not playable |
| d25 | 2014-12-10 | xboxone | Halo 2 (2004, Xbox) | Q252804 | Halo: The Master Chief Collection (Halo: CE Anniversary, Halo 2 Anniversary with the original Halo 2, Halo 3, Halo 4) released 2014-11-11 on Xbox One; the original Xbox Halo 2 is not backward compatible on Xbox One | playable: buy Halo: The Master Chief Collection (Microsoft Store, Xbox One) |

**List questions** (games in the order asked; VGHF sheet / 2023 label in brackets):

| id | owned set | n | games (as asked) |
|---|---|---|---|
| l01 | ps5 | 5 | 1. Rugrats: Castle Capers (2001, Game Boy Advance) Q7378612 [Game Boy Advance / N]; 2. Star Trek: The Next Generation - The Transinium Challenge (1989, MS-DOS and Mac) Q96358507 [Historical games / N]; 3. Lego Star Wars II: The Original Trilogy (2006, Windows, PlayStation 2, Xbox, Xbox 360, GameCube, PSP, Nintendo DS and Game Boy Advance) Q55239 [Historical games / Y]; 4. Star Wars: TIE Fighter (1994, MS-DOS and Mac) Q55312 [Historical games / Y]; 5. Crime Time (1990, Amiga, Atari ST, Commodore 64 and MS-DOS) Q64030627 [Historical games / Y] |
| l02 | switch2-exp | 7 | 1. Ikari III: The Rescue (1989, arcade) Q1925552 [Historical games / Y]; 2. Disgaea: Hour of Darkness (2003, PlayStation 2) Q1639864 [PlayStation 2 / Y]; 3. World Soccer: Winning Eleven 9 (Pro Evolution Soccer 5) (2005, PlayStation 2, Xbox, Windows and PlayStation Portable) Q1991104 [Historical games / N]; 4. WWF WrestleMania Challenge (1990, NES) Q2015406 [Historical games / N]; 5. Donkey Kong 3 (1983, arcade) Q390291 [Game Boy Advance / Y]; 6. Dragon Dance (1998, Game Boy Color) Q115137359 [Game Boy Color / N]; 7. Final Fantasy IV (released in North America as Final Fantasy II) (1991, Super NES) Q911226 [Historical games / Y] |
| l03 | switch-nso | 5 | 1. Wreckless: The Yakuza Missions (2002, Xbox) Q8037704 [Historical games / N]; 2. Zool 2 (1993, Amiga) Q3576040 [Historical games / Y]; 3. Entrepreneur (1997, Windows) Q30598698 [Historical games / N]; 4. Silent Hill 2 (2001, PlayStation 2) Q752835 [PlayStation 2 / Y]; 5. Maru's Mission (1990, Game Boy) Q2947434 [Game Boy / Y] |
| l04 | switch-exp | 8 | 1. Todd's Adventures in Slime World (1990, Atari Lynx) Q3530239 [Historical games / Y]; 2. Blender Bros. (2002, Game Boy Advance) Q4274305 [Game Boy Advance / Y]; 3. Spiritual Warfare (1992, NES) Q2405612 [Game Boy / N]; 4. Master of the Lamps (1985, Amstrad CPC, Apple II, Atari 8-bit computers, Commodore 64 and MSX) Q6785307 [Historical games / N]; 5. Battle Realms (2001, Windows) Q811001 [Historical games / Y]; 6. Rally Fusion: Race of Champions (2002, PlayStation 2 and Xbox) Q7287066 [PlayStation 2 / N]; 7. Choplifter II (1991, Game Boy) Q5104838 [Game Boy / N]; 8. Mega Man Battle Network 5: Team ProtoMan (2004, Game Boy Advance) Q2877093 [Game Boy Advance / Y] |
| l05 | switch-nso | 6 | 1. Advance Guardian Heroes (2004, Game Boy Advance) Q4686065 [Game Boy Advance / N]; 2. ZooCube (2002, GameCube and Game Boy Advance) Q8074030 [Game Boy Advance / N]; 3. Arcade Classic No. 4: Defender / Joust (1995, Game Boy) Q4785071 [Game Boy / N]; 4. Gold Rush! (1988, MS-DOS, Atari ST, Apple IIGS and Mac) Q3245478 [Historical games / Y]; 5. Jak and Daxter: The Precursor Legacy (2001, PlayStation 2) Q1784103 [PlayStation 2 / Y]; 6. RayCrisis (1998, arcade) Q7297111 [Historical games / Y] |
| l06 | xsx-ultimate | 5 | 1. Tom Clancy's Ghost Recon (2001, Windows) Q15116822 [PlayStation 2 / Y]; 2. NFL GameDay 2002 (2001, PlayStation and PlayStation 2) Q96333348 [PlayStation 2 / N]; 3. Buzz Lightyear of Star Command (2000, PlayStation, Dreamcast, Windows and Game Boy Color) Q5003536 [Game Boy Color / N]; 4. The Lost Vikings (1993, Super NES) Q1052386 [Game Boy Advance / Y]; 5. Command & Conquer: Red Alert (1996, MS-DOS and Windows) Q388225 [Historical games / Y] |
| l07 | pc | 7 | 1. Alias (2004, PlayStation 2, Xbox and Windows) Q729162 [PlayStation 2 / N]; 2. James Pond 2: Codename: RoboCod (1991, Amiga, Atari ST and Sega Mega Drive) Q44346 [Historical games / Y]; 3. Soul Nomad & the World Eaters (2007, PlayStation 2) Q868948 [PlayStation 2 / Y]; 4. Battle Unit Zeoth (1990, Game Boy) Q2913436 [Historical games / N]; 5. Heroes of Might and Magic III: The Restoration of Erathia (1999, Windows) Q220965 [Historical games / Y]; 6. Ninja Commando (1992, arcade and Neo Geo) Q3342010 [Historical games / Y]; 7. Bratz: Girlz Really Rock (2008, Wii, Nintendo DS and PlayStation 2) Q4958201 [Historical games / N] |
| l08 | ps5-premium | 8 | 1. Yogi Bear: Great Balloon Blast (2000, Game Boy Color) Q20380235 [Game Boy Color / N]; 2. F355 Challenge (1999, arcade) Q616830 [Historical games / N]; 3. Streets of Rage 3 (1994, Sega Genesis) Q2785213 [Historical games / Y]; 4. Antz Racing (2001, Game Boy Color) Q4777508 [Game Boy Color / N]; 5. Sid Meier's Civilization Revolution (2008, PlayStation 3, Xbox 360 and Nintendo DS) Q1200940 [Historical games / Y]; 6. Bonanza Bros. (1990, arcade) Q55607 [Historical games / Y]; 7. Land of Legends (2005, Windows) Q141181067 [Historical games / N]; 8. Mega Man Zero 2 (2003, Game Boy Advance) Q2712856 [Game Boy Advance / Y] |
| l09 | pc-gamepass | 6 | 1. MotoGP: Ultimate Racing Technology (2002, Xbox, Windows and Game Boy Advance) Q20726215 [Historical games / N]; 2. Donkey Kong Jr. (1982, arcade) Q2264301 [Game Boy Advance / Y]; 3. Rampage Puzzle Attack (2001, Game Boy Advance) Q16259109 [Game Boy Advance / N]; 4. Fur Fighters (2000, Dreamcast and Windows) Q3090989 [PlayStation 2 / N]; 5. Otogi: Myth of Demons (2002, Xbox) Q3357676 [Historical games / Y]; 6. Infiltrator (1986, Commodore 64, MS-DOS, Apple II and Atari 8-bit computers) Q2138242 [Historical games / Y] |
| l10 | ps5 | 5 | 1. Aztec Challenge (1983, Commodore 64) Q794150 [Commodore 64 / N]; 2. Total Annihilation (1997, Windows and Mac OS) Q951384 [Historical games / Y]; 3. Destroy All Humans! (2005, PlayStation 2 and Xbox) Q1200987 [PlayStation 2 / Y]; 4. Gradius Galaxies (2001, Game Boy Advance) Q5591947 [Historical games / N]; 5. Might and Magic Book One: The Secret of the Inner Sanctum (1986, Apple II) Q636411 [Historical games / Y] |

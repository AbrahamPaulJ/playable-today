# Agents eval, run 4: pre-registered plan

Written 2026-12-08 (Adelaide), **before any model or our graph answered any of these questions**. The commit that adds
this file and `questions.json` gives the sha256 of both in its message, computed with LF line endings
(`python -I eval/agents4/run.py hashes`). Anything changed after that commit is listed under "Deviations" in
`report.md`.

## Why a fourth run

Runs 1-3 (`eval/agents/`, `eval/agents2/`, `eval/agents3/`) compared AI arms against our graph. **Since then the data
was improved repeatedly using run 1-3 questions** (`eval/iterate.py` re-runs the graph on every run 1-3 question and
scores it against the hand truths). On those seen questions the graph now scores 212/215 vs gpt-web 207 and
claude-web 208, but those numbers are tuned: the data was fixed where those questions found errors. Run 4 measures
whether the graph, and Claude + our MCP server, are level with GPT + web search and Claude + web search on **new
questions nobody has seen**. Whatever comes out is reported, including a loss.

The protocol is run 3's (`eval/agents3/PLAN.md`) with only these changes:
1. a new seed, **20261210**, and **no game asked in run 1, 2 or 3** (by Wikidata QID or folded title, including run
   3's list-question games and every VGHF-row title);
2. the same strata: 30 "today" questions (VGHF study rows, run 2's strata rules), 25 dated questions from documented
   public events on both sides of a change, 10 list questions;
3. four arms only (budget; see below).

Every question was chosen **without consulting our graph**: `data/playable.rl` was not opened, the CLI and MCP server
were not run, and nothing under `data/sources/` was read except `data/sources/vghf/labels.csv` (the VGHF study's rows:
sheet, row, title, the study's 2023 label, the row's QID and mapping flags), as in run 3. Wording came from Wikidata
(`sources/wikidata.json`) and English Wikipedia leads (`sources/enwiki.json`, with revision ids); dated events from
news, platform-holder posts, store pages and Wikipedia (`dated.py`, `sources/dated_wikipedia.json`).

## Arms (a budget-limited subset of run 3's; deviation from run 3)

| Arm | What | Tools it has |
|---|---|---|
| graph | `run.py graph`: the CLI's route walk per game, as of each question's date; for list questions also the CLI's `my_list` (the code behind `what_opens_my_list`) for the best purchase | n/a |
| claude-relate | `claude -p`, model `sonnet` (Sonnet 5.5), run 1's flags | our MCP server only, read-only on the frozen store below, with `asof` and `what_opens_my_list` |
| claude-web | same | WebSearch, WebFetch only |
| gpt-web | `codex --search exec -m gpt-6-luna`, default reasoning effort | live web search only |
| gemini-alone, gemini-search | **reserved** (run 3's definition), added later on the frozen questions if an API key is available | |

**Not run: claude-alone and gpt-alone.** They were measured three times already (runs 1-3) and this account's weekly
Claude usage is capped; run 4 spends its budget on the comparison that matters (graph and claude-relate vs the two web
arms). Budget rule: the weekly Claude usage is read (`claude -p "/usage"`) before each Claude arm and every ~15
questions during one; at 14% of the week the Claude arms stop, grading finishes on what exists, and the report marks
the result as partial. GPT arms use the Codex CLI (separate quota).

Commands are run 1's `claude_cmd` / `codex_cmd` (`eval/agents/run.py`), reached through run 3's and run 2's `run.py`
(imported, not copied; `eval/agents4/run.py` only re-points them at this folder, the new seed and date, and the
frozen store). **Store:** the graph and claude-relate arms read `data/playable.rl` **as committed at HEAD now,
00b9cd3** (sha256 `fd2bc60bc62eb45b42cb9b09f75c15483265c5a4bf0843d656b66e177db47c49`), copied out of git to a file
outside the repo by `run.py store` and checked by sha256 before every graph or claude-relate call, so a later data
commit cannot leak into this run. The code under `src/` is HEAD 00b9cd3's; the report records whether it changed
while the arms ran. Data is not edited for this run.

**Pilot:** t01, d01, l01 on each arm before the full run, as in runs 1-3.

## Questions (`questions.json`, frozen with this file)

`run.py draw` wrote `draw.json` (seed 20261210) before any wording, research or answer, with run 3's code: run 2's
"today" strata (Historical games 6 Y + 6 N, PlayStation 2 3 + 3, Game Boy Advance 2 + 2, Game Boy 2 + 1, Game Boy
Color 1 + 1, Commodore 64 2 + 1), run 2's eight owned sets cycled by a seeded shuffle, then 10 lists of 5-8 games
(ceil(n/2) study-Y rows, the rest study-N, all sheets pooled; owned sets each at least once). Exclusions: 193 QIDs and
201 folded titles from runs 1-3. Pool sizes are in `draw.json`.

The prompts are run 1's (today), run 2's (dated) and run 3's (lists), verbatim, with **today = December 8, 2026**
(the day the arms run). One owned set is added for dated questions: `switch` ("an original Nintendo Switch (not a
Switch 2) and no Nintendo Switch Online membership").

Dated events (12; Ghostbusters asked on three dates) spread across stores and services: Steam (a delisting, a
compilation), GOG (a first digital release), Epic (an exclusive remaster), PlayStation Store (a PS1 classic, an Aspyr
re-release), Nintendo eShop (a compilation), Microsoft Store (Rare Replay, original-Xbox backward compatibility), Xbox
Game Pass (a day-one re-release), PS Plus Premium Classics, Nintendo Switch Online (GBA on Switch, GameCube on Switch
2), and two delistings. Each question carries its `event`, `sources` and the `expected` answer as researched now; the
expected answer is the starting point for adjudication, not the final truth.

## Grading (by hand; no LLM judge): run 3's rules, unchanged

As `eval/agents3/PLAN.md` ("Grading"): a route is (how, product, owned device or subscription); the same product from
two stores for one device is one route; routes needing something not owned are not routes. Truth per question =
routes found by anyone (any arm or the grader's own search) that check out against a real source (store page,
official post, news, Wikipedia, Wayback capture). **Our graph's answer is never the truth by default; graph errors
count against us.** Every call is a rule in `truth.py`, applied by `adjudicate.py` (a claim no rule matches stops the
script); `adjudication.md` is generated. List questions are graded per game with the "today" rules, plus the best
single purchase (run 3's definition and tie rules).

**Metrics per arm** (run 3's): on the 55 single questions, playable yes/no correct, route recall (mean over questions
with a true route), wrong routes by category, fully right, no answer, median seconds and tool calls, for all /
"today" / dated, and dated events right on every date; **list metrics separately** (per-game yes/no, route recall,
best purchase right out of 10, lists fully right). The report gives runs 1-3's numbers as context only: they are not
the same test, and runs 1-3's questions tuned the data.

**Honesty.** One run per arm at default sampling; 55 + 10 questions give wide error bars (one question is about 2
points of yes/no). Graph errors are listed with their class and the fix they need; the store is not edited. Model
outputs are never edited. Raw transcripts include local paths and session ids and are scrubbed of metadata before the
repo is public. The repo stays private.

**Today questions** (prompts verbatim in `questions.json`):

| id | VGHF sheet / 2023 label | owned set | game (as asked) | QID |
|---|---|---|---|---|
| t01 | Game Boy Advance / Y | ps5-premium | Zelda II: The Adventure of Link (1987, Famicom Disk System) | Q187339 |
| t02 | PlayStation 2 / Y | switch-exp | Phantasy Star Universe (2006, Windows and PlayStation 2) | Q2084884 |
| t03 | Game Boy Advance / N | switch2-exp | Naruto: Ninja Council (2003, Game Boy Advance) | Q74811674 |
| t04 | Historical games / Y | switch-nso | Mega-Lo-Mania (1991, Amiga) | Q939597 |
| t05 | Commodore 64 / Y | switch-nso | Space Doubt (1985, Commodore 64) | Q58181072 |
| t06 | Historical games / Y | pc-gamepass | Atari Video Cube (1982, Atari 2600) | Q4812844 |
| t07 | Game Boy Advance / N | switch-exp | Banjo-Kazooie: Grunty's Revenge (2003, Game Boy Advance) | Q806590 |
| t08 | Historical games / Y | switch2-exp | Hearts of Iron II (2005, Windows and Mac OS X) | Q1061361 |
| t09 | Historical games / N | switch-exp | Seven Samurai 20XX (2004, PlayStation 2) | Q3480792 |
| t10 | PlayStation 2 / N | ps5-premium | James Cameron's Dark Angel (2002, PlayStation 2 and Xbox) | Q3702705 |
| t11 | Commodore 64 / N | pc-gamepass | Deadline (1982, Apple II, Atari 8-bit computers, Commodore 64, IBM PC and TRS-80) | Q1180916 |
| t12 | Historical games / Y | xsx-ultimate | Ice Climber (1985, NES and arcade) | Q1066657 |
| t13 | Historical games / N | pc | Shaun Palmer's Pro Snowboarder (2001, PlayStation 2 and Game Boy Advance) | Q7490935 |
| t14 | Historical games / N | ps5 | dnd (The Game of Dungeons) (1975, PLATO) | Q287985 |
| t15 | PlayStation 2 / N | switch-exp | Zatch Bell! Mamodo Fury (2004, PlayStation 2) | Q429658 |
| t16 | Historical games / N | switch-nso | Motocross Maniacs (1989, Game Boy) | Q6917992 |
| t17 | Historical games / Y | ps5-premium | Act of War: Direct Action (2005, Windows) | Q343120 |
| t18 | Game Boy / N | switch2-exp | Boomer's Adventure in ASMIK World (1989, Game Boy) | Q4943468 |
| t19 | Game Boy Color / Y | ps5-premium | Kirby Tilt 'n' Tumble (2000, Game Boy Color) | Q2356104 |
| t20 | Game Boy / Y | ps5 | The Humans (1992, Amiga) | Q93655 |
| t21 | Game Boy / Y | ps5 | Teenage Mutant Ninja Turtles III: Radical Rescue (1993, Game Boy) | Q2704951 |
| t22 | Historical games / N | xsx-ultimate | On-Court Tennis (1984, Commodore 64) | Q2014560 |
| t23 | PlayStation 2 / Y | xsx-ultimate | Grand Theft Auto: Liberty City Stories (2005, PlayStation Portable) | Q94778 |
| t24 | Historical games / N | pc | Shin Megami Tensei: Digital Devil Saga (2004, PlayStation 2) | Q2633566 |
| t25 | Game Boy Color / N | pc | Woody Woodpecker: Escape from Buzz Buzzard Park (2001, PlayStation 2, Windows and Game Boy Color) | Q8033716 |
| t26 | Game Boy Advance / Y | switch-nso | Urban Champion (1984, Famicom (NES) and arcade) | Q668757 |
| t27 | PlayStation 2 / Y | xsx-ultimate | Okage: Shadow King (2001, PlayStation 2) | Q2711226 |
| t28 | Historical games / Y | pc-gamepass | Christmas NiGHTS into Dreams... (1996, Sega Saturn) | Q2966017 |
| t29 | Commodore 64 / Y | ps5 | Flip and Flop (1983, Atari 8-bit computers) | Q1428892 |
| t30 | PlayStation 2 / N | switch2-exp | SpongeBob SquarePants: Battle for Bikini Bottom (2003, GameCube, PlayStation 2, Xbox, Game Boy Advance and Windows) | Q3288573 |

**Dated questions** (sources in `questions.json` / `dated.py`):

| id | as of | owned set | game (as asked) | QID | event | expected now |
|---|---|---|---|---|---|---|
| d01 | 2019-05-08 | pc | Alpha Protocol (2010, Windows, PlayStation 3 and Xbox 360) | Q266079 | delisted from Steam (and other digital stores) around 2019-06-20/22 when Sega's music rights expired; not relisted since | playable: buy Alpha Protocol (Steam) |
| d02 | 2019-08-07 | pc | Alpha Protocol (2010, Windows, PlayStation 3 and Xbox 360) | Q266079 | delisted from Steam (and other digital stores) around 2019-06-20/22 when Sega's music rights expired; not relisted since | not playable |
| d03 | 2013-01-09 | pc | System Shock 2 (1999, Windows) | Q1371495 | first digital release, on GOG.com ($9.99, Night Dive Studios), 2013-02-14; Steam followed in May 2013 | not playable |
| d04 | 2013-03-20 | pc | System Shock 2 (1999, Windows) | Q1371495 | first digital release, on GOG.com ($9.99, Night Dive Studios), 2013-02-14; Steam followed in May 2013 | playable: buy System Shock 2 (GOG) |
| d05 | 2016-12-07 | pc | Ghostbusters: The Video Game (2009, Windows, PlayStation 3, Xbox 360, Wii, PlayStation 2 and Nintendo DS) | Q1514853 | the 2009 PC version was delisted from Steam on 2017-02-06 (licence); Ghostbusters: The Video Game Remastered came to PC on 2019-10-04 as an Epic Games Store exclusive (Steam later) | playable: buy Ghostbusters: The Video Game (Steam) |
| d06 | 2019-08-07 | pc | Ghostbusters: The Video Game (2009, Windows, PlayStation 3, Xbox 360, Wii, PlayStation 2 and Nintendo DS) | Q1514853 | the 2009 PC version was delisted from Steam on 2017-02-06 (licence); Ghostbusters: The Video Game Remastered came to PC on 2019-10-04 as an Epic Games Store exclusive (Steam later) | not playable |
| d07 | 2019-11-27 | pc | Ghostbusters: The Video Game (2009, Windows, PlayStation 3, Xbox 360, Wii, PlayStation 2 and Nintendo DS) | Q1514853 | the 2009 PC version was delisted from Steam on 2017-02-06 (licence); Ghostbusters: The Video Game Remastered came to PC on 2019-10-04 as an Epic Games Store exclusive (Steam later) | playable: buy Ghostbusters: The Video Game Remastered (Epic Games Store) |
| d08 | 2023-09-06 | switch | Metal Gear Solid (1998, PlayStation) | Q6582527 | Metal Gear Solid: Master Collection Vol. 1 (contains Metal Gear Solid, PS1 version; each game also sold on its own) released 2023-10-24 on Switch, PS5/PS4, Xbox Series and PC; the game's first Switch release | not playable |
| d09 | 2023-12-06 | switch | Metal Gear Solid (1998, PlayStation) | Q6582527 | Metal Gear Solid: Master Collection Vol. 1 (contains Metal Gear Solid, PS1 version; each game also sold on its own) released 2023-10-24 on Switch, PS5/PS4, Xbox Series and PC; the game's first Switch release | playable: buy Metal Gear Solid: Master Collection Vol. 1, or Metal Gear Solid (Master Collection Version) on its own (Nintendo eShop) |
| d10 | 2022-12-14 | switch-exp | The Legend of Zelda: The Minish Cap (2004, Game Boy Advance) | Q474798 | in the launch set of Game Boy Advance - Nintendo Switch Online (NSO + Expansion Pack) on 2023-02-08 | not playable |
| d11 | 2023-03-22 | switch-exp | The Legend of Zelda: The Minish Cap (2004, Game Boy Advance) | Q474798 | in the launch set of Game Boy Advance - Nintendo Switch Online (NSO + Expansion Pack) on 2023-02-08 | playable: subscription, NSO + Expansion Pack (Game Boy Advance) |
| d12 | 2024-07-10 | pc | Castlevania: Dawn of Sorrow (2005, Nintendo DS) | Q2287853 | Castlevania Dominus Collection (contains Dawn of Sorrow) shadow-dropped 2024-08-27 (US 2024-08-26 in some listings) on Steam, Switch, PS5/PS4 and Xbox; the game's first PC release | not playable |
| d13 | 2024-10-09 | pc | Castlevania: Dawn of Sorrow (2005, Nintendo DS) | Q2287853 | Castlevania Dominus Collection (contains Dawn of Sorrow) shadow-dropped 2024-08-27 (US 2024-08-26 in some listings) on Steam, Switch, PS5/PS4 and Xbox; the game's first PC release | playable: buy Castlevania Dominus Collection (Steam) |
| d14 | 2015-06-10 | xboxone | Blast Corps (1997, Nintendo 64) | Q339222 | included in Rare Replay (30 Rare games, Xbox One, $29.99), released 2015-08-04 | not playable |
| d15 | 2015-09-16 | xboxone | Blast Corps (1997, Nintendo 64) | Q339222 | included in Rare Replay (30 Rare games, Xbox One, $29.99), released 2015-08-04 | playable: buy Rare Replay (Microsoft Store, Xbox One) |
| d16 | 2023-01-11 | ps5-premium | The Legend of Dragoon (1999, PlayStation) | Q2562250 | PS1 classic on PS4/PS5 from 2023-02-21: in the PlayStation Plus Premium Classics catalog (February 2023 lineup) and, per its store page, also sold on its own | not playable |
| d17 | 2023-04-05 | ps5-premium | The Legend of Dragoon (1999, PlayStation) | Q2562250 | PS1 classic on PS4/PS5 from 2023-02-21: in the PlayStation Plus Premium Classics catalog (February 2023 lineup) and, per its store page, also sold on its own | playable: subscription, PS Plus Premium (Classics); possibly also buy The Legend of Dragoon (PS1 classic, PlayStation Store) |
| d18 | 2024-06-12 | ps5 | Star Wars: Bounty Hunter (2002, PlayStation 2 and GameCube) | Q55219 | Aspyr re-release ($19.99) on PS5/PS4, Xbox Series/One, Switch and PC (Steam) on 2024-08-01 | not playable |
| d19 | 2024-09-11 | ps5 | Star Wars: Bounty Hunter (2002, PlayStation 2 and GameCube) | Q55219 | Aspyr re-release ($19.99) on PS5/PS4, Xbox Series/One, Switch and PC (Steam) on 2024-08-01 | playable: buy Star Wars: Bounty Hunter (PlayStation Store) |
| d20 | 2023-06-14 | xsx-ultimate | Quake II (1997, Windows) | Q737103 | Quake II (enhanced re-release by Nightdive/id, includes the original campaign) shadow-dropped at QuakeCon on 2023-08-10 on Xbox Series X|S / One (in Xbox Game Pass day one, also sold for $9.99), PS5/PS4, Switch and PC | not playable |
| d21 | 2023-10-04 | xsx-ultimate | Quake II (1997, Windows) | Q737103 | Quake II (enhanced re-release by Nightdive/id, includes the original campaign) shadow-dropped at QuakeCon on 2023-08-10 on Xbox Series X|S / One (in Xbox Game Pass day one, also sold for $9.99), PS5/PS4, Switch and PC | playable: subscription, Xbox Game Pass Ultimate (Quake II); also buy Quake II (Microsoft Store, $9.99) |
| d22 | 2018-02-21 | xboxone | Panzer Dragoon Orta (2002, Xbox) | Q335056 | original Xbox game made backward compatible on Xbox One on 2018-04-17 (April 2018 batch), sold digitally on the Microsoft Store | not playable |
| d23 | 2018-06-06 | xboxone | Panzer Dragoon Orta (2002, Xbox) | Q335056 | original Xbox game made backward compatible on Xbox One on 2018-04-17 (April 2018 batch), sold digitally on the Microsoft Store | playable: buy Panzer Dragoon Orta (original Xbox, backward compatible) on the Microsoft Store |
| d24 | 2025-06-11 | switch2-exp | Super Mario Strikers (2005, GameCube) | Q1476209 | added to Nintendo GameCube - Nintendo Classics (Switch 2, NSO + Expansion Pack) on 2025-07-03, the first GameCube addition after the Switch 2 launch (2025-06-05) | not playable |
| d25 | 2025-08-13 | switch2-exp | Super Mario Strikers (2005, GameCube) | Q1476209 | added to Nintendo GameCube - Nintendo Classics (Switch 2, NSO + Expansion Pack) on 2025-07-03, the first GameCube addition after the Switch 2 launch (2025-06-05) | playable: subscription, NSO + Expansion Pack (GameCube - Nintendo Classics, Switch 2) |

**List questions** (games in the order asked; VGHF sheet / 2023 label in brackets):

| id | owned set | n | games (as asked) |
|---|---|---|---|
| l01 | pc-gamepass | 6 | 1. Major League Baseball 2K8 (2008, PlayStation 2, PlayStation 3, Xbox 360, Wii and PSP) Q6738130 [PlayStation 2 / N]; 2. The Chronicles of Narnia: The Lion, the Witch and the Wardrobe (2005, PlayStation 2, Xbox, GameCube, Windows, Game Boy Advance and Nintendo DS) Q1980812 [Game Boy Advance / N]; 3. Ghosts 'n Goblins (1985, arcade) Q956303 [Game Boy Color / Y]; 4. Who Wants to Be a Millionaire: 2nd Edition (2001, Game Boy Color) Q109383409 [Game Boy Color / N]; 5. Artura (1988, ZX Spectrum and Commodore 64) Q3624491 [Commodore 64 / Y]; 6. Seal Online (2003, Windows) Q4189309 [Historical games / Y] |
| l02 | pc | 7 | 1. Wizard's Crown (1986, Atari 8-bit computers, Apple II, Commodore 64, Atari ST and IBM PC) Q14942715 [Historical games / Y]; 2. Skate or Die: Tour de Thrash (1991, Game Boy) Q7534117 [Game Boy / N]; 3. Kid Klown in Crazy Chase (1994, Super NES) Q2751109 [Game Boy Advance / N]; 4. Tom Clancy's Rainbow Six (1998, Windows) Q1068778 [Game Boy Color / N]; 5. Grand Theft Auto IV (2008, PlayStation 3 and Xbox 360) Q94797 [Historical games / Y]; 6. Dunnet (1983, DECSYSTEM-20 (Maclisp)) Q5315586 [Historical games / Y]; 7. Final Fantasy Adventure (1991, Game Boy) Q2333557 [Game Boy / Y] |
| l03 | ps5 | 8 | 1. High Seas Trader (1995, MS-DOS and Amiga) Q5756667 [Historical games / N]; 2. NFL Street (2004, PlayStation 2, Xbox and GameCube) Q6953753 [PlayStation 2 / N]; 3. Warcraft II: Tides of Darkness (1995, MS-DOS and Windows) Q741716 [Historical games / Y]; 4. Laser Arena (2000, Windows) Q16259733 [Historical games / N]; 5. Where the Wild Things Are (2009, PlayStation 3, Xbox 360, Wii and Nintendo DS) Q7993492 [Historical games / Y]; 6. The Final Fantasy Legend (1989, Game Boy) Q643018 [Game Boy / Y]; 7. Castlevania III: Dracula's Curse (1989, NES (Famicom)) Q2321818 [Historical games / Y]; 8. Return of the Ninja (2001, Game Boy Color) Q22019737 [Game Boy Color / N] |
| l04 | switch2-exp | 8 | 1. NCAA Football 2002 (2001, PlayStation 2) Q96354566 [Historical games / N]; 2. Tetris (1989, Game Boy) Q3519191 [Game Boy / Y]; 3. Disney's Aladdin (1993, Sega Genesis) Q17494453 [Game Boy / Y]; 4. Hidden Expedition: Everest (2007, Windows) Q16259652 [Historical games / Y]; 5. WWII Aces (2008, Wii) Q7957299 [Historical games / N]; 6. Republic: The Revolution (2003, Windows) Q936008 [Historical games / N]; 7. Pacific Storm: Allies (2008, Windows) Q134964463 [Historical games / Y]; 8. The Simpsons: Itchy & Scratchy in Miniature Golf Madness (1994, Game Boy) Q2626638 [Game Boy / N] |
| l05 | pc-gamepass | 5 | 1. Mega Man Battle Network (2001, Game Boy Advance) Q2609107 [Game Boy Advance / Y]; 2. Super Mario Bros. (1985, NES) Q11168 [Game Boy Advance / Y]; 3. Top Gear (1992, Super NES) Q2721899 [Historical games / Y]; 4. NFL Blitz 2000 (1999, Game Boy Color) Q113307242 [Game Boy Color / N]; 5. Dark Sun Online: Crimson Sands (1996, Windows) Q7885736 [Historical games / N] |
| l06 | switch-exp | 5 | 1. Arc the Lad: Twilight of the Spirits (2003, PlayStation 2) Q2471974 [PlayStation 2 / Y]; 2. Killer Instinct (1994, arcade) Q973459 [Historical games / Y]; 3. Resident Evil Outbreak (2003, PlayStation 2) Q2088616 [PlayStation 2 / N]; 4. The Texas Chainsaw Massacre (1983, Atari 2600) Q2069424 [Historical games / N]; 5. The Incredible Machine 2 (1994, MS-DOS) Q11287335 [Historical games / Y] |
| l07 | xsx-ultimate | 5 | 1. Mickey's Speedway USA (2000, Nintendo 64) Q3048043 [Game Boy Color / N]; 2. The Legend of Zelda: Link's Awakening (1993, Game Boy) Q1060323 [Game Boy / Y]; 3. Fantastic 4: Flame On (2005, Game Boy Advance) Q16654749 [Game Boy Advance / N]; 4. Kid Dracula (1993, Game Boy) Q2636763 [Game Boy / Y]; 5. MX vs. ATV Untamed (2007, PlayStation 2, PlayStation 3, Xbox 360, Wii, PSP and Nintendo DS) Q6720312 [Historical games / Y] |
| l08 | switch2-exp | 7 | 1. Narc (2005, PlayStation 2 and Xbox) Q16665950 [PlayStation 2 / N]; 2. Tenchu: Dark Secret (2006, Nintendo DS) Q7699555 [Historical games / N]; 3. Panzer General II (1997, Windows) Q1280928 [Historical games / Y]; 4. Jak II (2003, PlayStation 2) Q526700 [Historical games / Y]; 5. Age of Pirates: Caribbean Tales (2006, Windows) Q2011244 [Historical games / Y]; 6. Hysteria (1987, ZX Spectrum and Commodore 64) Q3788019 [Historical games / Y]; 7. Mario Party-e (2003, Game Boy Advance (e-Reader)) Q3848915 [Game Boy Advance / N] |
| l09 | switch-nso | 6 | 1. Oddworld: Abe's Oddysee (1997, PlayStation, MS-DOS and Windows) Q1064350 [Historical games / Y]; 2. ESPN NHL 2K5 (2004, PlayStation 2 and Xbox) Q5324259 [PlayStation 2 / N]; 3. The Blue Marlin (1991, NES) Q7718794 [Historical games / N]; 4. Loopz (1990, Atari ST, NES and Game Boy) Q512624 [Historical games / Y]; 5. Namco Museum 50th Anniversary (2005, PlayStation 2, Xbox, GameCube, Windows and Game Boy Advance) Q56702756 [Game Boy Advance / N]; 6. Iridion II (2003, Game Boy Advance) Q3154354 [Game Boy Advance / Y] |
| l10 | ps5-premium | 6 | 1. Castlevania II: Belmont's Revenge (1991, Game Boy) Q2562585 [Game Boy / Y]; 2. Aero Fighters 2 (1994, arcade and Neo Geo) Q2825607 [Historical games / Y]; 3. Balloon Kid (1990, Game Boy) Q2881381 [Game Boy / N]; 4. The Rugrats Movie (1998, Game Boy) Q3235095 [Game Boy / N]; 5. Blood Omen 2 (2002, PlayStation 2, Xbox, Windows and GameCube) Q539018 [PlayStation 2 / Y]; 6. Baron: The Real Estate Simulation (1983, Apple II, Atari 8-bit computers and Commodore 64) Q102399512 [Commodore 64 / N] |

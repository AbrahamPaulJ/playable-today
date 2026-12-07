# Agents eval, run 3: pre-registered plan

Written 2026-12-08 (Adelaide), **before any model or our graph answered any of these questions, and before the
data-coverage push now in progress lands in the store**. The commit that adds this file and `questions.json` gives
the sha256 of both in its message, computed with LF line endings (`python -I eval/agents3/run.py hashes`). Anything
changed after that commit is listed under "Deviations" in `report.md`.

## Why a third run

Run 2 (`eval/agents2/`) chose its questions without the graph and found that the graph lost to every model arm,
mostly through missing data: missing store listings, compilation links, works, legacy stores and dated catalogue
history (`eval/agents2/report.md`, "Graph errors found"). A data-coverage push is now being done by four other agents.
Run 3 measures that push on **new questions it cannot have been tuned to**:
1. run 2's protocol, unchanged (arms, commands, prompts, grading rules), on a **new seeded draw** (seed 20261209) with
   **no game that appears in run 1 or run 2**, by Wikidata QID or by title;
2. the same strata sizes as run 2 (30 "today" questions from VGHF study rows, 25 dated questions from documented
   public events on both sides of a change);
3. a new secondary stratum of **10 list questions** ("I own X. Of these 5-8 games, which can I legally play today,
   and which single purchase would open the most of the rest?"), the question the MCP server's
   `what_opens_my_list` tool answers.

Every question was chosen **without consulting our graph**: no route, store listing, catalogue entry or CLI / MCP
output was looked at, and `data/playable.rl` was not opened. The only repo data read is the VGHF study's own rows
and QIDs (`data/sources/vghf/labels.csv`: sheet, row, title, the study's 2023 label, the row's QID and its mapping
flags), plus run 1's and run 2's `questions.json` for the exclusions.

## Arms (run 2's, unchanged)

| Arm | What | Tools it has | When |
|---|---|---|---|
| claude-alone | `claude -p`, model `sonnet` (claude-sonnet-5-5) | none | any time after this commit |
| claude-web | same | WebSearch, WebFetch only | any time after this commit |
| gpt-alone | `codex exec -m gpt-6-luna`, default reasoning effort; model recorded in each raw row | none (web search and every other feature disabled) | any time after this commit |
| gpt-web | same, `codex --search exec` | live web search only | any time after this commit |
| claude-relate | same as claude-alone | our MCP server only (read-only on `data/playable.rl`), which takes `asof` and has `what_opens_my_list` | **after** the data-coverage push is committed |
| graph | `run.py graph`: the CLI's route walk per game (as run 2), as of each question's date; for list questions also the CLI's `my_list` (the code behind `what_opens_my_list`) for the best purchase | n/a | **after** the push is committed |
| graph-before | the same `run.py graph --out graph_answers_before.json`, on the **pre-push code and store**: from a temporary `git worktree` of e8191df (the last commit before the push; its first commit is 5e3539c, curated store rows only; the store file was last changed in b1374b7), with this folder copied in, so its own `src/`, `queries/` and `data/playable.rl` are used | n/a | any time; reported beside `graph` to measure the push |
| gemini-alone | Gemini API, the current Gemini Pro model available to the key (id recorded per row), system instruction "You are a helpful assistant.", default sampling, the same prompt as the user turn | none | **reserved**: added when an API key is available, on the same frozen questions |
| gemini-search | same | Google Search grounding tool only | **reserved**, as above |

Exact commands: `eval/agents/run.py` `claude_cmd` / `codex_cmd`, reached through `eval/agents2/run.py` (both imported,
not copied), recorded per raw row (`cmd`). Claude runs from a fresh empty temp dir with the real `claude.exe`,
`--system-prompt "You are a helpful assistant."`, `--setting-sources ""`, `--strict-mcp-config`,
`--no-session-persistence`, parent session variables removed. The graph and claude-relate arms run on the store as
committed after the push; that commit sha and the store's sha256 are recorded in `report.md` (and for graph-before,
the sha256 of the e8191df store file). claude-relate on the pre-push store is not planned (cost); if it is run,
it is reported as an addition. The Gemini arms, if run, are reported as added later on the frozen questions; their
absence changes nothing else.

## Questions (`questions.json`, frozen with this file)

`run.py draw` wrote `draw.json` (seed 20261209) before any wording, research or answer. Exclusions: every work QID
and every title (case and punctuation folded) asked in run 1 or run 2, as "today", dated or VGHF-row title (82
folded titles, 81 QIDs); a QID or a folded title that appears on two VGHF rows keeps only its first row. Run 3 asks every
game once (checked by `run.py build`).

### "Today" questions (30, ids t01-t30)

- **Frame and strata: run 2's, unchanged.** VGHF/SPN 2023 study rows with a QID from their MobyGames ID (Wikidata
  P11688 or P1933) and no `work_flag`; strata = study sheet x the study's 2023 label: Historical games 6 Y + 6 N,
  PlayStation 2 3 + 3, Game Boy Advance 2 + 2, Game Boy 2 + 1, Game Boy Color 1 + 1, Commodore 64 2 + 1 (30),
  uniform within each cell. Pool after exclusions: see `draw.json` (`pool`).
- **Owned sets:** run 2's eight (`switch2-exp`, `switch-exp`, `switch-nso`, `ps5-premium`, `ps5`, `xsx-ultimate`,
  `pc`, `pc-gamepass`), assigned by a seeded shuffle so each is used 3-4 times.
- **Wording:** title, first-release year and original platform(s), written by hand in `descriptors.py` from Wikidata
  (`sources/wikidata.json`, fetched for the drawn QIDs) and the English Wikipedia lead and infobox
  (`sources/enwiki.json`, with each page's revision id), with the source of each. Run 2's rules: platforms of the
  first release year; a QID that is one item for every version names the game (e.g. Balloon Fight, arcade 1984);
  a QID that is one platform's version names that version (Super Mario Advance 2: Super Mario World).
- **Prompt:** run 1's prompt verbatim (`eval/agents/run.py` `PROMPT`), with today = **December 9, 2026** (whatever day
  the arms actually run).

### "As of a past date" questions (25, ids d01-d25), from documented events

Run 2's rules: each event is a dated, citable change in how a pre-2012 game could be played digitally in the US,
asked on both sides of the change, on dates 2-10 weeks from it, for an owned set that existed on both dates. Events
and sources come from public pages (news, platform-holder and publisher posts, Wikipedia, store pages), never from
our graph. 12 events (one asked on three dates: Alan Wake before its delisting, 7 weeks before its return and 6 weeks
after it), chosen to spread across:
- **kinds:** subscription joins (NSO SNES, NSO + Expansion Pack N64, PS Plus Premium), store delistings (Alan Wake on
  Steam/GOG and its return; Sega's December 2024 Steam delisting), a store closure (Wii U eShop), re-releases (3DS
  Virtual Console, GOG, Epic, a remaster, an Aspyr re-release, a PS1 classic) and backward compatibility (original
  Xbox on Xbox One);
- **platforms:** Nintendo (Switch, Wii U, 3DS), PlayStation, Xbox, PC;
- **years:** 2017 to 2026, including legacy stores (3DS eShop in 2017, Wii U eShop before and after 2023-03-27).

Wikipedia sources are permalinks (`oldid`) to the revision read on 2026-12-08 (`sources/dated_wikipedia.json`; the
revision ids were read from the Wikipedia API through a web-fetch tool, because direct API calls from this machine
were rate-limited). Each question gives its `event`, `sources` and the `expected` answer on that date as researched now
(`dated.py`); the expected answer is the starting point for adjudication, not the final truth. Two owned sets are
added to run 2's dated ones: `wiiu` ("a Wii U and nothing else") and `xsx` ("an Xbox Series X and no Xbox
subscription"). The dated prompt is run 2's `PROMPT_ASOF`, verbatim.

### List questions (10, ids l01-l10): new, secondary

- **Draw (same seed, after the "today" draw):** each list's length is uniform in 5..8; ceil(n/2) games are drawn from
  study rows labelled Y and the rest from rows labelled N, uniformly over all six sheets pooled, from the same frame
  and exclusions, without any game drawn for "today" or an earlier list; order within the list shuffled. Owned sets:
  the eight above, each at least once (two drawn twice), shuffled. 70 games in all.
- **Wording:** each game as in the "today" questions (`descriptors.py`).
- **Prompt** (`run.py` `PROMPT_LIST`): run 1's rules of what counts, the numbered list, then "which single purchase (a
  console or PC, or a subscription tier) would let me play the most of them, and which of them it would open", ending
  in one JSON block `{"games": [{"n", "playable_now", "routes"}], "best_purchase": {"buy", "opens"}}`
  (`best_purchase` null if every game is already playable).

**Today questions** (frozen; prompts verbatim in `questions.json`):

| id | VGHF sheet / 2023 label | owned set | game (as asked) | QID |
|---|---|---|---|---|
| t01 | Historical games / N | switch2-exp | Journey to the Planets (1982, Atari 8-bit computers) | Q6296501 |
| t02 | Game Boy Advance / N | switch-nso | Fortress (2001, Game Boy Advance) | Q5472711 |
| t03 | Historical games / N | xsx-ultimate | Jurassic Park III: Danger Zone! (2001, Windows) | Q3811378 |
| t04 | Historical games / N | ps5-premium | Combat: Task Force 121 (2005, Windows and Xbox) | Q9195542 |
| t05 | PlayStation 2 / N | ps5 | Star Trek: Shattered Universe (2004, PlayStation 2 and Xbox) | Q7600994 |
| t06 | Commodore 64 / N | xsx-ultimate | Repton (1983, Apple II, Atari 8-bit and Commodore 64) | Q7314360 |
| t07 | Game Boy Color / N | pc-gamepass | Mortal Kombat 4 (1997, arcade) | Q925269 |
| t08 | Historical games / Y | pc-gamepass | Super Baseball 2020 (1991, arcade and Neo Geo) | Q2081774 |
| t09 | Game Boy Advance / Y | switch2-exp | WarioWare, Inc.: Mega Microgames! (2003, Game Boy Advance) | Q1195267 |
| t10 | PlayStation 2 / N | ps5-premium | WarJetz (2001, PlayStation and PlayStation 2) | Q3213206 |
| t11 | Historical games / N | switch-exp | Communist Mutants from Space (1982, Atari 2600) | Q5154312 |
| t12 | Commodore 64 / Y | switch2-exp | Zig Zag (1987, Commodore 64) | Q100320013 |
| t13 | Historical games / Y | switch-nso | Mega Man 4 (1991, NES) | Q1837699 |
| t14 | PlayStation 2 / N | pc | Jurassic Park: Operation Genesis (2003, Windows, PlayStation 2 and Xbox) | Q1422943 |
| t15 | Historical games / Y | switch-exp | Shining in the Darkness (1991, Sega Genesis) | Q2628345 |
| t16 | Historical games / Y | switch-exp | Rage of Mages (1998, Windows) | Q3417475 |
| t17 | Historical games / N | switch-exp | Fantastic Four (2005, GameCube, PlayStation 2, Xbox, Windows and Game Boy Advance) | Q2360769 |
| t18 | PlayStation 2 / Y | ps5 | Star Wars: Jedi Starfighter (2002, PlayStation 2 and Xbox) | Q55229 |
| t19 | Historical games / N | switch-nso | Warship (1986, Apple II, Atari 8-bit, Atari ST and Commodore 64) | Q29919381 |
| t20 | Commodore 64 / Y | pc | Pitstop II (1984, Commodore 64, Atari 8-bit and IBM PC) | Q3905849 |
| t21 | Historical games / Y | ps5-premium | PT Boats: Knights of the Sea (2009, Windows) | Q7121059 |
| t22 | Game Boy / Y | ps5 | Teenage Mutant Ninja Turtles: Fall of the Foot Clan (1990, Game Boy) | Q1343411 |
| t23 | Game Boy / Y | switch2-exp | Super Mario Land 2: 6 Golden Coins (1992, Game Boy) | Q596392 |
| t24 | Game Boy Advance / Y | pc-gamepass | Mega Man Zero 3 (2004, Game Boy Advance) | Q3042524 |
| t25 | Game Boy / N | switch-nso | Radar Mission (1990, Game Boy) | Q7279973 |
| t26 | PlayStation 2 / Y | xsx-ultimate | Grandia II (2000, Dreamcast) | Q1457450 |
| t27 | Historical games / Y | xsx-ultimate | Star Trek: Starfleet Command (1999, Windows) | Q936657 |
| t28 | Game Boy Advance / N | ps5 | Arthur and the Invisibles (2006, PlayStation 2, Nintendo DS and Game Boy Advance) | Q2526009 |
| t29 | Game Boy Color / Y | ps5-premium | Xtreme Sports (2000, Game Boy Color) | Q67988590 |
| t30 | PlayStation 2 / Y | pc | Hitman: Blood Money (2006, Windows, PlayStation 2, Xbox and Xbox 360) | Q239889 |

**Dated questions** (sources in `questions.json` / `dated.py`):

| id | as of | owned set | game (as asked) | QID | event | expected now |
|---|---|---|---|---|---|---|
| d01 | 2017-04-12 | pc | Alan Wake (2010, Xbox 360) | Q575505 | PC version delisted from Steam and GOG on 2017-05-16 (music licences expired); relisted on Steam and GOG on 2018-10-25 after Microsoft renegotiated the licences | playable: buy Alan Wake (Steam / GOG) |
| d02 | 2018-09-05 | pc | Alan Wake (2010, Xbox 360) | Q575505 | PC version delisted from Steam and GOG on 2017-05-16 (music licences expired); relisted on Steam and GOG on 2018-10-25 after Microsoft renegotiated the licences | not playable |
| d03 | 2018-12-05 | pc | Alan Wake (2010, Xbox 360) | Q575505 | PC version delisted from Steam and GOG on 2017-05-16 (music licences expired); relisted on Steam and GOG on 2018-10-25 after Microsoft renegotiated the licences | playable: buy Alan Wake (Steam / GOG) |
| d04 | 2017-09-13 | xboxone | Crimson Skies: High Road to Revenge (2003, Xbox) | Q629055 | one of the first 13 original Xbox games made backward compatible on Xbox One, 2017-10-24, with digital purchase on the Microsoft Store ($9.99) | not playable |
| d05 | 2017-12-06 | xboxone | Crimson Skies: High Road to Revenge (2003, Xbox) | Q629055 | one of the first 13 original Xbox games made backward compatible on Xbox One, 2017-10-24, with digital purchase on the Microsoft Store ($9.99) | playable: buy Crimson Skies: High Road to Revenge (original Xbox, backward compatible) on the Microsoft Store |
| d06 | 2017-08-09 | 3ds | Pokémon Gold (1999, Game Boy Color) | Q25991446 | released on the Nintendo 3DS Virtual Console (3DS eShop, $9.99) on 2017-09-22 | not playable |
| d07 | 2017-11-08 | 3ds | Pokémon Gold (1999, Game Boy Color) | Q25991446 | released on the Nintendo 3DS Virtual Console (3DS eShop, $9.99) on 2017-09-22 | playable: buy Pokémon Gold (3DS Virtual Console, 3DS eShop) |
| d08 | 2019-01-23 | pc | Diablo (1996, Windows) | Q220960 | first digital re-release, on GOG.com (Windows, $9.99), 2019-03-07 (US 2019-03-06 evening in some reports) | not playable |
| d09 | 2019-04-17 | pc | Diablo (1996, Windows) | Q220960 | first digital re-release, on GOG.com (Windows, $9.99), 2019-03-07 (US 2019-03-06 evening in some reports) | playable: buy Diablo (GOG) |
| d10 | 2019-08-07 | switch-nso | Stunt Race FX (1994, Super NES) | Q284064 | in the launch lineup of Super Nintendo Entertainment System - Nintendo Switch Online (basic NSO) on 2019-09-05; its first re-release on any system | not playable |
| d11 | 2019-10-16 | switch-nso | Stunt Race FX (1994, Super NES) | Q284064 | in the launch lineup of Super Nintendo Entertainment System - Nintendo Switch Online (basic NSO) on 2019-09-05; its first re-release on any system | playable: subscription, Nintendo Switch Online (SNES) |
| d12 | 2021-02-10 | pc | Kingdom Hearts (2002, PlayStation 2) | Q225912 | Kingdom Hearts HD 1.5+2.5 ReMIX (contains Kingdom Hearts Final Mix, HD) and the rest of the series came to PC on 2021-03-30, Epic Games Store exclusive (Steam followed 2024-06-13) | not playable |
| d13 | 2021-05-12 | pc | Kingdom Hearts (2002, PlayStation 2) | Q225912 | Kingdom Hearts HD 1.5+2.5 ReMIX (contains Kingdom Hearts Final Mix, HD) and the rest of the series came to PC on 2021-03-30, Epic Games Store exclusive (Steam followed 2024-06-13) | playable: buy Kingdom Hearts HD 1.5+2.5 ReMIX (Epic Games Store) |
| d14 | 2021-12-08 | switch-exp | Banjo-Kazooie (1998, Nintendo 64) | Q129000 | added to Nintendo 64 - Nintendo Switch Online (+ Expansion Pack) on 2022-01-20 | not playable |
| d15 | 2022-03-02 | switch-exp | Banjo-Kazooie (1998, Nintendo 64) | Q129000 | added to Nintendo 64 - Nintendo Switch Online (+ Expansion Pack) on 2022-01-20 | playable: subscription, NSO + Expansion Pack (Nintendo 64) |
| d16 | 2023-02-15 | wiiu | Metroid Prime (2002, GameCube) | Q1765733 | Metroid Prime Trilogy (contains Metroid Prime, Wii version) sold on the Wii U eShop from 2015-01-29; Wii U eShop purchases ended 2023-03-27 5:00 PM PT (store credit only after 2022 card/code changes, as for run 2's 3DS question) | playable: buy Metroid Prime Trilogy (Wii U eShop) |
| d17 | 2023-05-10 | wiiu | Metroid Prime (2002, GameCube) | Q1765733 | Metroid Prime Trilogy (contains Metroid Prime, Wii version) sold on the Wii U eShop from 2015-01-29; Wii U eShop purchases ended 2023-03-27 5:00 PM PT (store credit only after 2022 card/code changes, as for run 2's 3DS question) | not playable |
| d18 | 2024-01-03 | ps5 | Tomb Raider (1996, Sega Saturn, PlayStation and MS-DOS) | Q317620 | Tomb Raider I-III Remastered (remaster with an original-graphics toggle; PS5/PS4, Switch, Xbox, PC) released 2024-02-14 | not playable |
| d19 | 2024-03-27 | ps5 | Tomb Raider (1996, Sega Saturn, PlayStation and MS-DOS) | Q317620 | Tomb Raider I-III Remastered (remaster with an original-graphics toggle; PS5/PS4, Switch, Xbox, PC) released 2024-02-14 | playable: buy Tomb Raider I-III Remastered (PlayStation Store) |
| d20 | 2024-11-06 | pc | Ristar (1995, Sega Genesis) | Q2154888 | Ristar (sold on its own and in SEGA Mega Drive and Genesis Classics on Steam) delisted from Steam with 61 other Sega titles on 2024-12-06 | playable: buy Ristar (Steam), or SEGA Mega Drive and Genesis Classics (Steam) |
| d21 | 2025-01-15 | pc | Ristar (1995, Sega Genesis) | Q2154888 | Ristar (sold on its own and in SEGA Mega Drive and Genesis Classics on Steam) delisted from Steam with 61 other Sega titles on 2024-12-06 | not playable |
| d22 | 2024-12-11 | xsx | Star Wars Episode I: Jedi Power Battles (2000, PlayStation) | Q54839 | Aspyr re-release (PS5/PS4, Xbox Series X/S / Xbox One, Switch, PC) on 2025-01-23 (Steam 2025-01-25 in some reports); not in Game Pass | not playable |
| d23 | 2025-03-05 | xsx | Star Wars Episode I: Jedi Power Battles (2000, PlayStation) | Q54839 | Aspyr re-release (PS5/PS4, Xbox Series X/S / Xbox One, Switch, PC) on 2025-01-23 (Steam 2025-01-25 in some reports); not in Game Pass | playable: buy Star Wars: Episode I: Jedi Power Battles (Microsoft Store, Xbox Series X|S) |
| d24 | 2026-09-09 | ps5-premium | Dino Crisis 2 (2000, PlayStation) | Q1467263 | PS1 classic on PS5/PS4 from 2026-10-20: in the PlayStation Plus Premium Classics Catalog and (per the report) also sold on its own on the PlayStation Store | not playable |
| d25 | 2026-11-25 | ps5-premium | Dino Crisis 2 (2000, PlayStation) | Q1467263 | PS1 classic on PS5/PS4 from 2026-10-20: in the PlayStation Plus Premium Classics Catalog and (per the report) also sold on its own on the PlayStation Store | playable: subscription, PS Plus Premium (Classics Catalog); possibly also buy Dino Crisis 2 (PS1 classic, PlayStation Store) |

**List questions** (games in the order asked; VGHF sheet / 2023 label in brackets):

| id | owned set | n | games (as asked) |
|---|---|---|---|
| l01 | ps5-premium | 8 | 1. Looney Tunes (1992, Game Boy) Q11167437 [Game Boy / N]; 2. Snood 2: On Vacation (2005, Game Boy Advance and Nintendo DS) Q108813099 [Game Boy Advance / N]; 3. Littlest Pet Shop: Garden (2008, Nintendo DS) Q141733672 [Historical games / N]; 4. Mega Man Battle Network 2 (2001, Game Boy Advance) Q3091529 [Game Boy Advance / Y]; 5. Castlevania: Circle of the Moon (2001, Game Boy Advance) Q2562228 [Game Boy Advance / Y]; 6. Basketbrawl (1990, Atari 7800) Q4867758 [Historical games / Y]; 7. Onimusha: Warlords (2001, PlayStation 2) Q1144140 [Historical games / Y]; 8. Snoopy vs. the Red Baron (2006, PlayStation 2, PlayStation Portable and Windows) Q2653167 [Historical games / N] |
| l02 | pc | 7 | 1. Odin Sphere (2007, PlayStation 2) Q2014577 [PlayStation 2 / Y]; 2. Alone in the Dark (1992, MS-DOS) Q5075219 [Historical games / Y]; 3. xXx (2002, Game Boy Advance) Q25396610 [Game Boy Advance / N]; 4. NBA Jam (1993, arcade) Q1959943 [Historical games / N]; 5. The Warriors (2005, PlayStation 2 and Xbox) Q1974230 [PlayStation 2 / Y]; 6. Alfred Chicken (1993, Game Boy, NES, Amiga and Amiga CD32) Q2472816 [Game Boy / N]; 7. Bully (2006, PlayStation 2) Q822849 [Historical games / Y] |
| l03 | xsx-ultimate | 8 | 1. Balloon Fight (1984, arcade) Q1201014 [Game Boy Advance / Y]; 2. .hack//G.U. Vol. 2//Reminisce (2006, PlayStation 2) Q63120677 [PlayStation 2 / Y]; 3. The Flash (1991, Game Boy) Q19702948 [Game Boy / N]; 4. Tesserae (1990, Macintosh) Q7705666 [Game Boy / N]; 5. The Pinball of the Dead (2002, Game Boy Advance) Q7757155 [Game Boy Advance / N]; 6. The King of Fighters '95 (1995, arcade and Neo Geo) Q1071721 [Game Boy / N]; 7. Excitebike 64 (2000, Nintendo 64) Q3046150 [Historical games / Y]; 8. Super Volleyball (1989, arcade) Q3504318 [Historical games / Y] |
| l04 | xsx-ultimate | 6 | 1. Defender of the Crown (1986, Amiga) Q1182594 [Commodore 64 / N]; 2. Robotech: The Macross Saga (2002, Game Boy Advance) Q7353400 [Game Boy Advance / Y]; 3. Super Ghouls 'n Ghosts (1991, Super NES) Q275122 [Historical games / Y]; 4. Naruto: Clash of Ninja Revolution (2007, Wii) Q3336143 [Historical games / N]; 5. Cyraid (1990, Game Boy) Q141761052 [Game Boy / N]; 6. Lode Runner (1983, Apple II, Atari 8-bit, Commodore 64 and VIC-20) Q1197566 [Commodore 64 / Y] |
| l05 | pc-gamepass | 7 | 1. Silent Hunter II (2001, Windows) Q2547041 [Historical games / Y]; 2. Petz Sports (2008, Wii, Windows and Mac) Q7179453 [Historical games / N]; 3. Valhalla (1983, ZX Spectrum) Q7911563 [Commodore 64 / N]; 4. Lula: The Sexy Empire (1998, Windows and Amiga) Q3840579 [Historical games / Y]; 5. Thrash Rally (1991, arcade and Neo Geo) Q16267227 [Historical games / Y]; 6. Fire Pro Wrestling 2 (2002, Game Boy Advance) Q5451412 [Game Boy Advance / N]; 7. Marble Madness (1984, arcade) Q582642 [Historical games / Y] |
| l06 | switch-nso | 5 | 1. Codename: ICEMAN (1989, MS-DOS) Q2168378 [Historical games / Y]; 2. Yourself!Fitness (2004, Xbox and Windows) Q8059011 [PlayStation 2 / N]; 3. Jimmy Connors Tennis (1993, NES, Game Boy and Atari Lynx) Q6199858 [Historical games / Y]; 4. Ant Nation (2009, Wii (WiiWare) and Nintendo DS) Q4770861 [Historical games / N]; 5. Lock On: Modern Air Combat (2003, Windows) Q1477686 [Historical games / Y] |
| l07 | switch-nso | 5 | 1. Star Wars: Episode III – Revenge of the Sith (2005, PlayStation 2, Xbox, Game Boy Advance and Nintendo DS) Q54846 [Historical games / Y]; 2. Gun (2005, PlayStation 2, Xbox, GameCube, Windows and Xbox 360) Q1487484 [Historical games / Y]; 3. Top Gun: Guts and Glory (1993, Game Boy) Q16267513 [Game Boy / N]; 4. Sherlock Holmes Versus Jack the Ripper (2009, Windows and Xbox 360) Q765359 [Historical games / Y]; 5. L'Empereur (1990, MSX, PC-88 and PC-98) Q6455660 [Historical games / N] |
| l08 | switch-exp | 8 | 1. Deus Ex (2000, Windows and Mac) Q644793 [Historical games / Y]; 2. Cruis'n Exotica (1999, arcade) Q3005559 [Game Boy Color / N]; 3. The Bugs Bunny Crazy Castle 2 (1991, Game Boy) Q3986142 [Game Boy / N]; 4. Tumblebugs (2005, Windows) Q7852557 [Historical games / Y]; 5. Final Fantasy Legend III (1991, Game Boy) Q1409043 [Game Boy / Y]; 6. Ys VI: The Ark of Napishtim (2003, Windows) Q843015 [PlayStation 2 / Y]; 7. Super Mario Advance 2: Super Mario World (2001, Game Boy Advance) Q2515386 [Historical games / N]; 8. Warriors Orochi 2 (2008, PlayStation 2) Q2530638 [PlayStation 2 / N] |
| l09 | ps5 | 8 | 1. Frogger's Journey: The Forgotten Relic (2003, Game Boy Advance) Q18215885 [Game Boy Advance / N]; 2. SingStar Rocks! (2006, PlayStation 2) Q55739280 [Historical games / N]; 3. Galaga: Destination Earth (2000, Game Boy Color, PlayStation and Windows) Q2272080 [Game Boy Color / N]; 4. Otogi 2: Immortal Warriors (2003, Xbox) Q3029522 [Historical games / Y]; 5. Star Wars: The Force Unleashed (2008, PlayStation 2, PlayStation 3, Wii, Xbox 360, Nintendo DS and PlayStation Portable) Q840167 [Historical games / Y]; 6. Castlevania Legends (1997, Game Boy) Q2454468 [Game Boy / N]; 7. Neighbors from Hell: On Vacation (2004, Windows) Q684690 [Historical games / Y]; 8. Castlevania: The Adventure (1989, Game Boy) Q2563041 [Game Boy / Y] |
| l10 | switch2-exp | 8 | 1. Jet-Boot Jack (1983, Atari 8-bit computers) Q2254026 [Historical games / N]; 2. Webmaster (1999, Windows and Mac) Q105592203 [Historical games / N]; 3. Hind: The Russian Combat Helicopter Simulation (1996, MS-DOS and Windows) Q1619246 [Historical games / Y]; 4. The Pawn (1985, Sinclair QL) Q1721167 [Historical games / Y]; 5. Medal of Honor: Vanguard (2007, PlayStation 2 and Wii) Q1117741 [PlayStation 2 / N]; 6. Crush, Crumble and Chomp! (1981, TRS-80, Apple II and Atari 8-bit) Q5190179 [Commodore 64 / Y]; 7. Crystal Defenders (2008, mobile phones) Q2558242 [Historical games / Y]; 8. Bugs Bunny in Crazy Castle 4 (2000, Game Boy Color) Q109413037 [Game Boy Color / N] |

## Grading (by hand; no LLM judge for the headline numbers): run 1's and run 2's rules

Unchanged from `eval/agents/PLAN.md` and `eval/agents2/PLAN.md` ("Grading"): a route is (how, product, owned device
or subscription); the same product from two stores for one device is one route; routes needing something not owned
are not routes. Truth per question = routes found by anyone (models, graph, graph-before, the grader's own search)
that check out against a real source. Same-game, disputed, version, wrong-date and wrong-route categories as in run
2; the grader's own search before scoring, as in run 2. Every call is a rule in `truth.py` / `adjudicate.py` (a claim
no rule matches stops the script), and `adjudication.md` is generated from it.

**List questions** are graded per game with exactly the "today" rules (each game's truth is built the same way;
routes a model names for a list game are checked like any other claim). Then:
- **Per-game yes/no:** the game's `playable_now` vs truth. A missing entry, a non-boolean, or an answer with no
  parseable final block counts as wrong for each game affected. Games whose only candidate route is disputed are
  left out, as in run 2.
- **Best purchase (truth adjudicated by hand):** for each single purchase available in the US today (a console or a
  Windows PC, or one subscription tier; not a game), count the list's truly locked games it would open, given what
  the asker already owns (a subscription opens only games playable on a device they own or the purchase itself; a
  console works with the asker's existing memberships only where that membership covers it). The named purchase is
  **right** if its count equals the maximum over all single purchases and the maximum is at least 1 (ties: any
  maximal purchase is right). If no single purchase opens a locked game, or every game is already playable, the
  right answer is "none" / null. A tier-less name ("Nintendo Switch Online") is graded as the base tier; a name
  covering two products ("a Switch or Switch 2") is graded as the weaker one. The `opens` list is recorded but not
  scored. The graph's best purchase is `my_list`'s first-ranked purchase.
- **Secondary for lists:** wrong routes (run 2's categories) and route recall per game; lists fully right (every
  game's yes/no right and the purchase right).

**Metrics per arm** (run 2's, on "today" + dated, 55 questions): playable yes/no correct; route recall (mean over
questions with a true route); wrong routes (count, answers with at least one, by category); no answer; median wall
seconds and tool calls; reported for all, "today" and dated; dated events right on every date. **List metrics are
reported separately** and never pooled into the 55-question headline: per-game yes/no (out of the scored list
games), best purchase right (out of 10), lists fully right. **The push** is measured as graph vs graph-before on the
same frozen truth (yes/no, recall, wrong routes, list metrics), plus claude-relate vs run 2's gap to claude-alone.
Results are not compared with run 1's or run 2's numbers as if they were the same test.

**Honesty.** One run per arm at default sampling; 55 + 10 questions give wide error bars. Graph errors found are
listed with the fix they need; data is not edited for this run after the graph arms answer, and the store the graph
arms run on is the one committed when the push is declared done (its commit is recorded; later data commits are
not used). Model outputs are never edited. Raw transcripts include local paths and session ids; they are scrubbed of
metadata (not content) before the repo is public. This repo stays private for now.

**Budget / stopping.** Pilot first: t01, d01, l01 on the four arms that can run now. Any usage-limit error stops the
run; rows already written stay (`ask` resumes). claude-relate and graph wait for the push; graph-before can run any
time.

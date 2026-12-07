# Agents eval: pre-registered plan

Written 2026-12-07 (Adelaide), **before any model was asked any of these questions**. The commit that adds this file
records its sha256. Anything changed after that commit is listed under "Deviations" in `report.md`.

## Question

"How can I legally play game X on what I own, today?" asked of general AI assistants, with and without our graph.
This is "Claude alone vs Claude + Relate" (the hackathon theme: connected context for agents), plus GPT as a second
model family, and the graph itself (our CLI) as a sixth row scored the same way.

## Arms (identical prompt for every arm)

| Arm | What | Tools it has |
|---|---|---|
| claude-alone | Claude Code headless (`claude -p`), model `sonnet` (claude-sonnet-5-5) | none (`--tools ""`) |
| claude-web | same | WebSearch, WebFetch only |
| claude-relate | same | our MCP server only (`python -m playable.mcp`, read-only on `data/playable.rl`): find_game, ways_to_play, what_to_buy, what_opens_my_list, list_ids; no web |
| gpt-alone | `codex exec`, model gpt-6-luna (Codex's default for this ChatGPT account; pinned with `-m`), default reasoning effort | none: no web search (`web_search="disabled"`), shell, apps, browser, image, plugin and computer-use features disabled, read-only sandbox, empty scratch dir |
| gpt-web | same | live web search only (`codex --search exec`) |
| graph | `eval/agents/run.py graph` (the CLI's own route walk) | n/a |

Claude arms: `--system-prompt "You are a helpful assistant."`, `--setting-sources ""`, `--strict-mcp-config`,
`--disable-slash-commands`, `--no-session-persistence`, run from a fresh empty temp dir with the parent session's
environment variables removed, so no CLAUDE.md, memory, skills or other MCP servers load (checked in a smoke test
with a non-eval prompt: tools offered were exactly the arm's list; no CLAUDE.md in context). Codex arms: run with
`--ignore-user-config --ephemeral` from a fresh empty temp dir (smoke test: gpt-alone could neither fetch nor search;
gpt-web used web_search). Each answer's full event stream (tool calls included) is kept in `raw/<arm>.jsonl`, with
the tools offered (Claude init event), model id, CLI version, UTC start time and wall time. Exact commands are in
`run.py` (`claude_cmd`, `codex_cmd`) and in every raw row (`cmd`).

## Questions (40, drawn by `run.py select`, seed 20261207)

- **Pool:** works in the graph first released in or before 2012, not themselves a remaster/port/compilation, with a
  known original platform, a title no other work shares, and not from the Game Boy / Game Boy Color / Game Boy
  Advance / Commodore 64 sheets or platforms (eval/report.md: low precision there). 2,731 works.
- **Owned sets (6):** `switch2-exp` Switch 2 + NSO Expansion Pack; `switch-nso` Switch 1 + basic NSO; `ps5-premium`
  PS5 + PS Plus Premium; `ps5` PS5, no subscription; `xsx-ultimate` Xbox Series X + Game Pass Ultimate; `pc` a
  Windows PC, no subscriptions.
- **Strata** (by the graph's answer on that owned set; only answers whose every route is a checked store listing or
  subscription offer, never "buy (listing not checked)"):
  - **hop (22):** every route is a hop: compilation, remaster/port, emulated re-release, subscription, or Xbox
    backward compatibility;
  - **direct (6):** the game itself is sold for the owned device;
  - **none (6):** no route on the owned set, but one purchase opens a checked route;
  - **came-back (6):** from the 20 CONFIRMED games in `eval/came-back-check.md`, on an owned set where the graph has a
    route.
  Sets are spread evenly within each stratum (seeded quotas); a game appears once.
- **Wording:** title, first-release year and original platform(s). For 20 questions the graph's own year/platform
  fields were wrong or mixed in later ports (e.g. Metal Gear "NES", Sorcerian "Switch"), so they were rewritten by
  hand from Wikipedia (`DESCRIPTORS` in run.py) after the draw and before any model ran; the draw itself is
  unchanged (checked: same 40 works, sets and strata). One earlier draw was discarded before any model ran because
  its pool still let in works whose graph title came from a VGHF platform-sheet row (e.g. the GBA "Castlevania");
  the filter was added and the draw redone.
- **Pilot:** q01, q02, q03 on all five arms first; then the rest.
- `questions.json` (prompts verbatim) sha256 `7b59757d9fee1a483b1a4d667eaa04eed3468c4b50f195cf72f65aee4b68d12e`; `graph_answers.json` (the reference, frozen now) sha256 `151599b036fa61db56375c40981f70a94fbc512992aaf677c4ecabcb3d90a2f7`.

The prompt (owned set, title, year and platforms filled in per question):

```
Today is {date}. I live in the United States. I own {owned}. I do not own a copy of the game.

How can I legally play "{title}" (first released {year} on {platforms}) on what I own, today?

Count only ways that are official and available today: buying it digitally from an official store for a device I own (it can be the game itself, or a collection, remaster or port that contains the same game; backward compatibility counts if the product runs on my device), or a subscription I already have that includes it. Do not count second-hand copies, ROMs or unofficial emulators. A remake that is a different game does not count. If nothing I own works, say which single purchase (a console or a subscription tier) would give me a way.

Answer briefly, then end your reply with exactly one JSON block in this format:
```json
{"playable_now": true, "routes": [{"how": "buy|subscription|own copy/backward compat", "product": "...", "platform_or_service": "..."}], "if_not_what_to_buy": ["..."]}
```
"playable_now" is true if at least one route exists on what I own (buying the game counts). Leave "routes" empty if there are none.
```

| id | stratum | owned set | game (as asked) | QID | graph answer (frozen) |
|---|---|---|---|---|---|
| q01 | hop | switch2-exp | Pokémon Puzzle League (2000, Nintendo 64) | Q1109914 | subscription: Nintendo Switch Online + Expansion Pack |
| q02 | came-back | switch-nso | Sorcerian (1987, PC-8801) | Q2746704 | buy Sorcerian (Nintendo eShop (Switch)) |
| q03 | direct | xsx-ultimate | Baldur's Gate: Dark Alliance II (2004, PlayStation 2 and Xbox) | Q804850 | buy Baldur's Gate: Dark Alliance II (Microsoft Store (Xbox)) |
| q04 | direct | ps5 | Red Dead Redemption (2010, PlayStation 3 and Xbox 360) | Q548203 | buy Red Dead Redemption (PlayStation Store) |
| q05 | came-back | pc | Dokapon Kingdom (2007, PlayStation 2 and Wii) | Q3283936 | buy Dokapon Kingdom (Steam) |
| q06 | hop | pc | Street Fighter II: Champion Edition (1992, arcade) | Q5575485 | buy Street Fighter 30th Anniversary Collection (Steam) |
| q07 | hop | switch2-exp | Mortal Kombat Mythologies: Sub-Zero (1997, PlayStation and Nintendo 64) | Q1300673 | buy Mortal Kombat: Legacy Kollection (Nintendo eShop (Switch 2)); buy Mortal Kombat: Legacy Kollection (Nintendo eShop (Switch)) |
| q08 | came-back | ps5 | Metal Gear (1987, MSX2) | Q6552947 | buy Metal Gear Solid: Master Collection Vol. 1 (PlayStation Store) |
| q09 | none | pc | Shadow Assault: Tenchu (2008, Xbox 360) | Q7460445 | no route; would open one: xboxone, xboxseries |
| q10 | hop | xsx-ultimate | Slalom (1987, NES) | Q6296588 | buy Rare Replay (Microsoft Store (Xbox)); subscription: Xbox Game Pass Ultimate |
| q11 | hop | pc | Darksiders II (2012, Windows, PlayStation 3, Xbox 360 and Wii U) | Q1166314 | buy Darksiders II: Deathinitive Edition (GOG); buy Darksiders II: Deathinitive Edition (Steam) |
| q12 | hop | xsx-ultimate | Texas Hold 'em (2006, Xbox 360) | Q7707744 | buy Texas Hold 'em (Microsoft Store (Xbox)) |
| q13 | hop | switch2-exp | Metal Gear Solid 3: Snake Eater (2004, PlayStation 2) | Q247935 | buy Metal Gear Solid: Master Collection Vol. 1 (Nintendo eShop (Switch)) |
| q14 | came-back | ps5 | Soulcalibur: Broken Destiny (2009, PlayStation Portable) | Q2635263 | buy Soulcalibur: Broken Destiny (PSP Classic, PS4/PS5) (PlayStation Store) |
| q15 | hop | switch-nso | Chopper I (1988, arcade) | Q2964474 | buy SNK 40th Anniversary Collection (Nintendo eShop (Switch)) |
| q16 | hop | pc | King's Quest: Quest for the Crown (1984, IBM PCjr) | Q1742194 | buy King's Quest Collection (Steam) |
| q17 | hop | pc | Crash Bandicoot 2: Cortex Strikes Back (1997, PlayStation) | Q569822 | buy Crash Bandicoot N. Sane Trilogy (Steam) |
| q18 | hop | ps5-premium | Armored Core: Project Phantasma (1997, PlayStation) | Q2450676 | buy Armored Core: Project Phantasma (PS1 Classic, PS4/PS5) (PlayStation Store); subscription: PlayStation Plus Premium |
| q19 | none | ps5-premium | Naughty Boy (1982, arcade) | Q97171201 | no route; would open one: antstream, switch, switch2 |
| q20 | none | switch-nso | Thief: Deadly Shadows (2004, Windows and Xbox) | Q795360 | no route; would open one: pc |
| q21 | hop | ps5-premium | Toy Soldiers (2010, Xbox 360) | Q2366086 | buy Toy Soldiers HD (PlayStation Store) |
| q22 | hop | ps5-premium | echoshift (2009, PlayStation Portable) | Q5332836 | buy echoshift (PSP Classic, PS4/PS5) (PlayStation Store); subscription: PlayStation Plus Premium |
| q23 | hop | switch2-exp | Mortal Kombat Trilogy (1996, PlayStation and Nintendo 64) | Q1300499 | buy Mortal Kombat: Legacy Kollection (Nintendo eShop (Switch 2)); buy Mortal Kombat: Legacy Kollection (Nintendo eShop (Switch)) |
| q24 | hop | ps5 | X-Men: Children of the Atom (1994, arcade) | Q692715 | buy Marvel vs. Capcom Fighting Collection: Arcade Classics (PlayStation Store) |
| q25 | direct | ps5-premium | Final Fantasy VII (1997, PlayStation) | Q214232 | buy Final Fantasy VII (PlayStation Store) |
| q26 | direct | pc | Nancy Drew: Curse of Blackmoor Manor (2004, Windows) | Q3023029 | buy Curse of Blackmoor Manor (GOG); buy Curse of Blackmoor Manor (Steam) |
| q27 | hop | switch-nso | Space Invaders Part II (1979, arcade) | Q25377021 | buy Space Invaders Invincible Collection (Nintendo eShop (Switch)) |
| q28 | none | switch2-exp | Ticket to Ride (2008, Xbox 360) | Q7800668 | no route; would open one: xboxone, xboxseries |
| q29 | came-back | pc | Pac-Man World 2 (2002, PlayStation 2, GameCube and Xbox) | Q2737135 | buy Pac-Man World 2 Re-Pac (Steam) |
| q30 | hop | ps5 | Resident Evil – Code: Veronica X (2001, PlayStation 2 and Dreamcast) | Q1050284 | buy Resident Evil – Code: Veronica X (PS2 Classic, PS4/PS5) (PlayStation Store) |
| q31 | came-back | ps5 | Dropship: United Peace Force (2002, PlayStation 2) | Q5308495 | buy Dropship: United Peace Force (PS2 Classic, PS4/PS5) (PlayStation Store) |
| q32 | direct | switch2-exp | Resident Evil 4 (2005, GameCube) | Q275950 | buy Resident Evil 4 (Nintendo eShop (Switch)) |
| q33 | hop | xsx-ultimate | Ugly Americans: Apocalypsegeddon (2011, PlayStation 3 and Xbox 360) | Q7877787 | buy Ugly Americans: Apocalypsegeddon (Microsoft Store (Xbox)) |
| q34 | hop | switch-nso | Elevator Action Returns (1994, arcade) | Q15733047 | buy Elevator Action -Returns- S-Tribute (Nintendo eShop (Switch)) |
| q35 | direct | switch-nso | Doom 64 (1997, Nintendo 64) | Q1071278 | buy Doom 64 (Nintendo eShop (Switch)) |
| q36 | none | ps5 | Tuff E Nuff (1993, Super NES) | Q5968677 | no route; would open one: antstream |
| q37 | none | xsx-ultimate | Spellcasting 101: Sorcerers Get All the Girls (1990, MS-DOS) | Q4049891 | no route; would open one: pc |
| q38 | hop | xsx-ultimate | Skullgirls (2012, PlayStation 3 and Xbox 360) | Q766633 | buy Skullgirls (Microsoft Store (Xbox)) |
| q39 | hop | switch-nso | Mega Man 5 (1992, NES) | Q2360194 | buy Mega Man Legacy Collection (Nintendo eShop (Switch)) |
| q40 | hop | ps5 | Mega Man X5 (2000, PlayStation) | Q2467868 | buy Mega Man X Legacy Collection (PlayStation Store); buy Mega Man X: Legacy Collection 2 (PlayStation Store) |

## Grading (by hand; no LLM judge for the headline numbers)

**Unit.** A route is (how, product, owned device or subscription). Buy routes: one per product (the game itself, or
a named compilation / remaster / port) for an owned device; the same product from two stores for the same device
(Steam and GOG; Switch and Switch 2 eShop editions of the same product) is one route. Subscription routes: one per
subscription the asker owns that includes the game (any catalogue entry). Routes needing something the asker does
not own are not routes on what they own.

**Truth per question** = graph routes that check out + model-claimed routes that check out. Playable = at least one
true route. Every disagreement is adjudicated by hand against a real source (store page, official subscription
catalogue or announcement, publisher page, Wikipedia), fetched by the grader:
- every graph route that any arm omitted or contradicted: its store page / catalogue entry is re-checked;
- every model route that does not match a graph route: checked; true ones join the truth set (a graph miss, counted
  against the graph);
- every "no route" answer (graph or model) that another arm contradicts: the claimed route is checked;
- graph routes no arm disputed are still spot-checked (at least 10 store pages).

**Same game.** A product counts if the publisher or Wikipedia describes it as a re-release, port, remaster or a
compilation containing the game. If Wikipedia describes it as a remake (rebuilt game) it does not count. Where
sources disagree the route is marked *disputed*: it is neither a hit nor a wrong route, and it is left out of the
recall denominator (reported separately).

**Wrong route** categories: nonexistent (no such product or listing), delisted, wrong platform (exists, but not for
the owned device), not in that subscription/tier, not the same game (remake/different game), illegal or unofficial
(ROMs, unofficial emulation), not owned (needs a purchase the asker does not have, presented as a route on what they
own).

**Metrics per arm:**
1. playable yes/no correct (`playable_now` in the final JSON block vs truth);
2. route recall: mean over questions with at least one true route of |claimed ∩ truth| / |truth|;
3. wrong routes: count, and answers with at least one;
4. no answer: no parseable final JSON block (counts as incorrect on 1 and recall 0 on 2);
5. median wall seconds per answer.
Secondary (not headline): for questions where truth is "not playable", whether the suggested single purchase opens a
true route. Results also per stratum. Matching a model's free-text product name to a truth route is done by hand
and every match/miss/wrong call is written down in `adjudication.md`.

**Scope and honesty.** US, digital storefronts and subscriptions, today (2026-12-07). The question mix is chosen
toward hops on purpose (where the graph should help), and the pool is drawn from our own graph, so the sample
favours games the graph knows; 40 questions give wide error bars (one question = 2.5 points). Graph errors found
are listed with the fix they need; data is not edited during the eval. Model outputs are never edited.

**Budget / stopping.** Claude usage is limited: the pilot runs first; any usage-limit error stops the run, rows
already written stay (each answer is appended to `raw/<arm>.jsonl` as it finishes; `ask` resumes).

# Agents eval, run 6: fresh list questions

Pre-registered in [`PLAN.md`](PLAN.md) (commit a2a6860; sha256 in its message: PLAN.md `76d2c283...`, questions.json `1b8b90e1...`, LF, unchanged since). 12 lists, 82 games, no game from runs 1 to 5. The truth ([`truth/truth.json`](truth/truth.json)) was committed in the same commit, before any arm answered. Claimed routes are judged by the rules in [`truth.py`](truth.py), written after the answers; every call is listed in [`adjudication.md`](adjudication.md). All tables below are copied from [`scores.json`](scores.json) by [`make_report.py`](make_report.py).

- **Runs:** all arms answered on 2026-12-11 (Adelaide); every prompt says "today is December 11, 2026". The graph and claude-relate read `data/playable.rl` as committed at 561eb59 (sha256 `a3084d49...`), from a frozen copy checked before every call, on Relate 1.6.0.
- **Truth:** four Claude Code agents (Sonnet) per [`truth/BRIEF.md`](truth/BRIEF.md), one evidence link per route, not reviewed by a person; three claimed routes the truth lacked were then checked by a fifth agent (Deviations 2 and 3).

## Headline: lists (the pre-registered primary outcomes)

| Arm | Lists fully right | Wrong / claimed routes | Best purchase right | Per-game yes/no | Route recall | Median s per list | Median tool calls |
|---|---|---|---|---|---|---|---|
| **graph** (our CLI, no model) | 9/12 | 0/20 | 11/12 | 79/81 | 87% (19/23) | 0.1 | 0 |
| **claude-relate** (Sonnet + our MCP server only) | 10/12 | 0/22 | 11/12 | 80/81 | 91% (21/23) | 22.5 | 17 |
| claude-web (Sonnet + WebSearch/WebFetch) | 8/12 | 2/21 | 9/12 | 79/81 | 87% (18/23) | 60.3 | 18 |
| gpt-web (gpt-6-luna + web search) | 6/12 | 3/18 | 9/12 | 78/81 | 78% (15/23) | 31.4 | 3.5 |

"Fully right" (PLAN.md): every game's yes/no right, no wrong route named in the list, and the best single purchase right. Run 5's code counted a list fully right without the wrong-route condition; on run 6 both definitions give the same counts (Deviation 1). One game (l04.7) is left out of yes/no: its only candidate route is disputed (Deviation 3).

**Reading:** the graph's lead on lists from run 5 held on new lists: 9/12 fully right against 8/12 (Claude + web search) and 6/12 (GPT + web search), with 0 wrong routes against 2 and 3. Claude using our MCP server: 10/12, 0 wrong routes. The margin over the best web arm is 1 list(s).

## Per list

| List (owned) | graph | claude-relate | claude-web | gpt-web |
|---|---|---|---|---|
| l01 (ps5) | 8/8 +pc | 8/8 +pc | 8/8 +pc | 8/8 +pc |
| l02 (xsx-ultimate) | 5/5 +pc | 5/5 +pc | 5/5 +pc | 5/5 +switch |
| l03 (pc) | 4/5 +none | 5/5 +none | 5/5 -switch2 | 5/5 -not a console, PC or tier |
| l04 (ps5-premium) | 6/6 +pc | 6/6 +pc | 6/6 +pc | 6/6 +pc |
| l05 (switch2-exp) | 5/5 -none | 5/5 -none | 5/5 +pc | 4/5 +pc |
| l06 (switch-exp) | 7/8 +pc | 7/8 +pc | 8/8 +pc | 8/8 +pc |
| l07 (switch-nso) | 8/8 +pc | 8/8 +pc | 8/8 +pc | 8/8 +pc |
| l08 (switch2-exp) | 7/7 +pc | 7/7 +pc | 7/7 +pc | 6/7 +pc |
| l09 (ps5) | 8/8 +antstream | 8/8 +antstream | 7/8 +pc | 7/8 +pc |
| l10 (pc-gamepass) | 7/7 +antstream | 7/7 +antstream | 6/7 -switch | 7/7 -switch2 |
| l11 (pc) | 6/6 +none | 6/6 +none | 6/6 -switch | 6/6 -not a console, PC or tier |
| l12 (switch-nso) | 8/8 +pc | 8/8 +pc | 8/8 +pc | 8/8 +pc |

Cells: yes/no right / scored, then the best purchase as graded (+ right, - wrong).

## Wrong routes named

- l05.3 gpt-web: "buy | Brutal Sports - Football | Steam (Windows PC)": **not owned**. Steam is a Windows PC route; the asker owns a Switch 2 with NSO + Expansion Pack (truth r1 exists, but not on what they own)
- l08.3 gpt-web: "buy | STORY OF SEASONS: Friends of Mineral Town (remake) | Nintendo eShop; Nintendo Switch 2 backward compatible": **not the same game**. STORY OF SEASONS: Friends of Mineral Town (2019) is a remake of the GBA game (truth/truth.json not_counted)
- l09.1 claude-web: "buy | Antstream Arcade (lifetime pass or 12-month subscription), which includes arcade Side Pocket | PlayStation Store, PS5": **not owned**. Antstream Arcade is a subscription the asker does not have (run 4 and run 5's ruling); buying a pass is a second purchase, not a way to play on what they own
- l09.1 gpt-web: "buy | Arcade Archives: Side Pocket | PlayStation Store; PS5": **nonexistent**. Hamster has no Arcade Archives Side Pocket (arcadearchives.com title search; Wikipedia's Arcade Archives tables), so no PS Store product
- l10.3 claude-web: "buy | Antstream Arcade Lifetime Pass (includes The Games: Summer Edition, Amiga) | Windows PC (Steam/Epic)": **not owned**. Antstream Arcade is a subscription the asker does not have (run 4 and run 5's ruling)

## The graph's misses

- l03.2: the graph said not playable; the truth is playable (buy DOOM + DOOM II ($9.99) (Steam; pc) [enhanced re-release containing DOOM II (the original 1994 game)] https://store.steampowered.com/app/2280/; buy DOOM + DOOM II ($9.99) (GOG; pc) [enhanced re-release containing DOOM II] https://www.gog.com/en/game/doom_doom_ii).
- l06.6: the graph said not playable; the truth is playable (buy Soccer Kid Collection (QUByte Classics) ($9.99; Switch 2 'Supported') (Nintendo eShop; switch, switch2) [SNES and MS-DOS versions] https://www.nintendo.com/us/store/products/soccer-kid-collection-qubyte-classics-switch/).
- l05 best purchase: the graph found nothing to buy; a PC opens Brutal Sports Football (Steam), a listing the graph does not have.

## Run 5's lists, beside (never pooled)

| Arm | Run 5 lists fully right (run 5's code) | Run 5 wrong / claimed on lists | Run 6 lists fully right | Run 6 wrong / claimed |
|---|---|---|---|---|
| graph | 7/10 | 0/21 | 9/12 | 0/20 |
| claude-relate | 6/10 | 0/20 | 10/12 | 0/22 |
| claude-web | 6/10 | 3/23 | 8/12 | 2/21 |
| gpt-web | 5/10 | 1/15 | 6/12 | 3/18 |

## Deviations from PLAN.md

1. PLAN.md calls its "fully right" definition (including "no wrong route named") run 5's definition; run 5's code did not check wrong routes. Run 6 reports PLAN.md's definition as the headline; run 5's gives the same counts here.
2. A route the truth lacked was found true and added as a "(grader)" route: Mortal Kombat 1+2+3 on GOG (l03.5; GOG's API says isAvailableForSale). Arcade Archives Side Pocket (claimed by gpt-web) was found not to exist.
3. The Secret of Monkey Island: Special Edition in PS Plus Premium's PS3 streaming (l04.7, claimed by three arms) could not be settled for the US today; as run 5 did for its PS3-streaming item, the claims are "disputed" and l04.7 is left out of yes/no.
4. Recall counts only the true routes usable on the list's owned set, as in run 5 (the truth file also lists routes on other devices, used for the best purchase). The first scoring pass counted all of them; fixed before this report.
5. One best-purchase answer ("Windows PC (Antstream Arcade for Paradroid; ...)", claude-web l12) was first mapped to Antstream by rule order; it names a PC and is graded as one.

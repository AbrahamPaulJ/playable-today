# Agents eval, run 6: list questions only, pre-registered plan

Written 2026-12-11 (Adelaide), **before any model or our graph answered any of these questions**. The commit that
adds this file and `questions.json` gives the sha256 of both in its message (LF line endings,
`python -I eval/agents6/run.py hashes`). Anything changed after that commit is listed under "Deviations" in
`report.md`.

## Why a sixth run

Run 5 (`eval/agents5/report.md`) was a tie on single questions (graph 50/53, best web arm 51/53). Its one stratum
where the graph was ahead was the **list** questions ("here are my games and my console: which can I play, and which
one purchase opens most of the rest"): lists fully right graph 7/10, claude-web 6/10, gpt-web 5/10; wrong routes
graph 0/21, claude-web 3/23, gpt-web 1/15. That stratum was secondary in run 5 and had only 10 lists. Run 6 asks
whether that lead holds on **new lists nobody has seen**, as its primary question. Whatever comes out is reported,
including a loss or a tie.

## Protocol: run 5's, with only these changes

1. **Lists only:** 12 lists of 5 to 8 games (run 3's list draw: ceil(n/2) games the VGHF study labelled in release
   on 2023-04-15, the rest labelled not in release, all sheets pooled; run 3's owned sets, each at least once).
   No "today" or dated questions.
2. A new seed, **20261212**, and **no game asked in runs 1 to 5** (by Wikidata QID or folded title, list games
   included).
3. The same four arms (graph, claude-relate, claude-web, gpt-web), commands, prompts, parser and owned sets as run 5
   (imported, not copied: `eval/agents6/run.py` re-points run 5's code). The prompts say "today is December 11,
   2026" or the day the arms run.
4. **Store:** the graph and claude-relate arms read `data/playable.rl` as committed at STORE_COMMIT (sha256 in
   `run.py`, filled in before any arm answers), copied out of git and checked before every call, as in run 5. It runs on
   Relate 1.6.0. Data changed since run 5 by: the nightly Game Pass feed; a PlayStation Store check of 1,350 PS4/PS5
   releases from the PS Plus catalogue history (Dec 11, after a spot check of lost games, `eval/lost-check/`);
   nothing else. The check's input (every PS4/PS5 release in the PS Plus history) was fixed before the draw, not chosen with run 6 in view. Data is not
   edited for this run.
5. **Truth** is established per game, before reading the arms' answers, against store pages, subscription
   catalogues, publisher posts and Wikipedia, by Claude Code agents with one evidence link per route (not reviewed
   by a person). Run 5's rules apply unchanged: game
   identity (a route counts only if its product contains that game: the original, a port, a remaster or a
   compilation of it, not a remake or a same-named game), US stores, current consoles, buying counts. A route an
   arm claims that the truth does not list is then checked on its own; if it holds, it is added to the truth for
   every arm (marked "(grader)"). The graph's answer is never taken as the truth; graph errors count against us.
6. **Pilot:** l01 on each arm before the full run.

## Outcomes (fixed now)

Primary, per arm:
- **Lists fully right** (out of 12): every game's yes/no right, no wrong route named, and the best single purchase
  right (run 5's definition).
- **Wrong routes / claimed routes** over all list games.

Secondary: per-game yes/no, route recall, best purchase right; time and tool calls per answer.

Run 5's 10 lists are reported beside run 6's, never pooled into run 6's headline.

## What would count against the graph

If any web arm matches or beats the graph on lists fully right **and** names no more wrong routes, the README says the
list lead did not hold. If the graph names a wrong route, it is listed with its cause.

# Agents eval: "how can I legally play X on what I own, today?"

Run 2026-12-07 (12:00-12:22 UTC), pre-registered in [`PLAN.md`](PLAN.md) (commit c61942d, sha256 in the commit
message) before any model saw a question. 40 questions, 5 AI arms plus the graph itself, 200 model answers, all
kept with their tool calls in [`raw/`](raw/). Every disagreement was settled by hand against a store page,
catalogue, publisher release or Wikipedia: [`adjudication.md`](adjudication.md), with the rules in
[`adjudicate.py`](adjudicate.py). No LLM judged anything.

## Headline

| Arm | Playable yes/no correct | Route recall (mean) | True routes found | Answers with a wrong route | Wrong / claimed routes | Median seconds | Median tool calls |
|---|---|---|---|---|---|---|---|
| graph (our CLI, no model) | 37/39 | 88% | 34/40 | 3 | 3/38 | 0.01 | n/a |
| **claude-alone** (Sonnet 5.5, no tools) | **26/39** | **58%** | 22/40 | 3 | 3/26 | 9.6 | 0 |
| **claude-relate** (Sonnet 5.5 + our MCP server only) | **37/39** | **88%** | 34/40 | 3 | 3/38 | 8.5 | 3 |
| claude-web (Sonnet 5.5 + WebSearch/WebFetch) | 37/39 | 94% | 37/40 | 1 | 2/40 | 15.1 | 1 |
| gpt-alone (gpt-6-luna, no tools) | 31/39 | 74% | 28/40 | 2 | 2/31 | 13.9 | 0 |
| gpt-web (gpt-6-luna + web search) | 36/39 | 89% | 34/40 | 2 | 2/37 | 17.8 | 2 |

Every answer had a parseable final JSON block (0 "no answer" in 200). Yes/no is out of 39: q05 is left out because
its only route is disputed (Dokapon Kingdom: Connect is a remake according to Wikipedia and a return of the same
game according to its publisher; every arm said playable). Recall is per question, over the true routes anyone found
and checked (40 routes on 34 questions). "Wrong" means the route does not exist, is delisted, is a different game,
or needs something the asker does not own.

**What it says:**
- **Claude alone vs Claude + Relate:** with the graph as its only tool, the same model went from 26 to 37 correct
  yes/no answers and from 58% to 88% route recall, with no slower answers (8.5 s vs 9.6 s median) and no web access.
- **Where it helps is the hops:** on the 22 hop questions (compilation, PS1/PS2/PSP classic, remaster, subscription
  tier, Xbox 360 backward compatibility), claude-alone got 16/22 and gpt-alone 17/22. claude-relate got 22/22.
- **claude-relate is the graph, relayed faithfully:** its numbers equal the graph's on every question, including the
  graph's 3 wrong routes (it hedged one of them in the text, q40, but kept it in its answer). The MCP tools carried
  the graph's errors through as well as its answers.
- **Web search is as good or better on this sample:** claude-web matched the graph on yes/no (37/39) and found 3
  more routes (94% vs 88% recall), because the web knows releases the graph lacks (Hamster's Arcade Archives line,
  single-game SKUs). It took longer (15 s, 1-4 searches per answer) and gave one wrong yes/no that the graph got
  right (q31). The graph's answer is deterministic, sourced hop by hop, works offline and takes 0.01 s.

### By stratum

| Arm | hop (22) yes/no | direct (6) | none (6) | came back (5 scored) | hop recall | came-back recall |
|---|---|---|---|---|---|---|
| graph | 22/22 | 6/6 | 5/6 | 4/5 | 86% | 100% |
| claude-alone | 16/22 | 5/6 | 3/6 | 2/5 | 59% | 25% |
| claude-web | 22/22 | 6/6 | 5/6 | 4/5 | 95% | 75% |
| claude-relate | 22/22 | 6/6 | 5/6 | 4/5 | 86% | 100% |
| gpt-alone | 17/22 | 6/6 | 4/6 | 4/5 | 66% | 75% |
| gpt-web | 21/22 | 6/6 | 4/6 | 5/5 | 84% | 100% |

"Fully right" answers (yes/no right, at least one true route named when playable, and no wrong route): graph 35/39,
claude-alone 25, claude-web 37, claude-relate 35, gpt-alone 31, gpt-web 36.

### Which questions each arm missed

| Arm | wrong yes/no | true routes missed |
|---|---|---|
| graph / claude-relate | q19 Naughty Boy (said no; Arcade Archives on PS Store), q29 Pac-Man World 2 (said yes via Re-Pac, a remake) | q13, q15, q16, q27 (one of two routes each), q19, q38 |
| claude-alone | q02, q03, q07, q12, q14, q18, q19, q20, q22, q28, q30, q31, q33 | 16 questions short |
| claude-web | q28 (counted the 2024 Switch Ticket to Ride), q31 Dropship (said no; it is $9.99 on PS Store) | q13, q16 (one of two), q31 |
| gpt-alone | q12, q17, q21, q22, q28, q31, q33, q36 | 11 questions short |
| gpt-web | q28, q36 (counted an Antstream subscription not owned), q38 Skullgirls (said no: found the 360 delisting, missed 2nd Encore) | q10, q13, q15, q16, q22 (one of two), q38 |

## Graph errors found (counted against us)

Seven are listed in [`adjudication.md`](adjudication.md), each with the fix it needs. Data was not edited during
the eval.
1. **q40:** a wrong compilation link: *Mega Man X Legacy Collection* (X1-X4) listed as containing X5.
2. **q38:** a delisted product sold as current. Xbox 360 backward-compatibility titles are assumed to be on the
   Microsoft Store from the BC list, without a store check. Skullgirls was delisted in 2023, and the graph also
   misses *Skullgirls 2nd Encore*.
3. **q29:** a remake followed as the same game: *Pac-Man World 2 Re-Pac*.
4. **q19:** a missing release: *Arcade Archives NAUGHTY BOY* on PS4.
5. **Missing second routes:** q13, q15, q16 and q27. Three of these are Hamster Arcade Archives releases, which the
   graph has no source for.
6. **q36:** missing NSO SNES entry (Tuff E Nuff), so the purchase advice omits the cheapest option.
7. **q05:** a "port" label that Wikipedia calls a remake (disputed, not scored).

The graph's precision on routes here (35 of 38 claimed routes right) is consistent with the whole-game-sheet
precision in `eval/report.md` (87%). The three errors are systematic (unchecked BC listings, a compilation contents
list, a remake label), so each fix covers more than one game.

## Secondary: purchase advice when nothing owned works

Not a headline metric (6 questions; q28 and q29 have no verified purchase to compare with). Graph-relayed advice
was right where checkable: q09 an Xbox opens Shadow Assault/Tenchu ($9.99 BC listing); q20 and q37 a PC opens Thief
and Spellcasting. On q36 it named only Antstream, while claude-web named a Switch with basic NSO (true, and missing
from the graph). claude-alone gave no purchase on q09 and q37, and on q20 it listed Steam on a PC the asker does not
own as a route.

## Sensitivity to the two judgement calls

- **q28 Ticket to Ride:** if any official Ticket to Ride video game counted as "the same game" (here, the 2024
  Switch adaptation), q28 flips. Yes/no would become: graph 36, claude-alone 27, claude-web 38, claude-relate 36,
  gpt-alone 32, gpt-web 37 (of 39). The ranking does not change.
- **q05 Dokapon Kingdom: Connect:** every arm, the graph included, said playable via Connect. Counting Connect as the
  same game adds 1 to every arm; counting it as a remake subtracts it from every arm. Neither changes the comparison.

## Caveats (read before quoting the numbers)

- **Small sample:** 40 questions. One question is 2.6 points of yes/no. The claude-alone vs claude-relate gap (11
  questions) is well outside that; the claude-web vs graph differences (0 on yes/no, 3 routes) are not.
- **Chosen toward hops, from our own graph:** the pool and the strata come from the graph's own answers, and only
  answers whose routes were all checked listings were eligible. That favours questions the graph is confident
  about, so the graph's accuracy here is an upper bound for "any old game". The "none" stratum is where the graph
  said no route. One of those 6 was a graph miss (q19).
- **Truth is not exhaustive:** routes nobody named are not in the truth set (other PC stores, other bundles), so
  recall is "of the routes found by anyone and checked".
- **Scope:** United States, digital storefronts and subscriptions, on 2026-12-07. Second-hand discs, physical-only
  releases and other regions are out of scope.
- **One run per arm**, at default sampling: model answers vary between runs. Claude arms used Sonnet 5.5 (to save
  usage), not Opus. The Codex arms used gpt-6-luna, the default for this ChatGPT account (the configured
  gpt-5.6-sol is not available to it), at default reasoning effort. Codex's environment context gives the PC's
  timezone (Australia/Adelaide); the prompt says the asker is in the US.
- **The web arms depend on today's search results**, and the graph on a harvest from the same day. A later run of
  either could differ.
- **Grading:** done by one person (the agent that ran the eval), from fetched pages. Every call is written down in
  `adjudication.md` and can be re-judged by changing a rule in `adjudicate.py`.

## Deviations from PLAN.md

1. **sha256 line endings:** the sha256 values in PLAN.md for `questions.json` and `graph_answers.json` were taken on
   the Windows working copies (CRLF). Git stores them with LF (`.gitattributes`), so the committed blobs hash
   differently. The content is unchanged.
2. **`score` rewritten after the run:** it now reads the truth format `adjudicate.py` writes, and handles
   disputed routes and the undetermined q05 as PLAN.md says. It also adds the "fully right" count and the per-stratum
   table. Metric definitions are as pre-registered.
3. **Pilot answers kept:** the pilot (q01-q03, all arms) was not re-asked; those answers are part of the 200.
4. **Harness fixes during the smoke test, before pre-registration:** the npm `.CMD` shims were replaced by the real
   executables (cmd.exe dropped empty arguments, which had silently switched the model to Opus and loaded
   CLAUDE.md). `--search` moved before `exec`. No question had been asked at that point.

## Usage

- **Claude** (120 eval answers incl. pilot, plus about 10 smoke-test calls): list-price equivalent $2.63 (alone
  $0.55, web $1.41, relate $0.67). The 5-hour window went from 1% to 3% and the 7-day window from 0% to 1%. No
  limit was hit.
- **Codex** (80 answers): gpt-alone 0.80M input tokens (0.50M cached) and 22k output; gpt-web 2.10M input
  (1.13M cached) and 17k output.
- **Wall time:** the five arms ran in parallel, about 12 minutes for the full set. Raw transcripts are 2.9 MB.

## Reproduce

```bash
python -I eval/agents/run.py select        # refuses if questions.json exists (pre-registered)
python -I eval/agents/run.py graph
python -I eval/agents/run.py ask --arm claude-relate      # one arm; resumes from raw/<arm>.jsonl
python -I eval/agents/run.py parse
python -I eval/agents/adjudicate.py        # truth.json + adjudication.md from the hand-written rules
python -I eval/agents/run.py score         # scores.json and the tables above
```
Each raw row records the exact command (`cmd`), model id, tools offered (Claude init event), every tool call with its
input, UTC start time and wall seconds.

# Run 4: hand-picked moments for the video (wins and losses, labelled)

All from questions nobody had seen before 2026-12-08. Numbers and sources are in `report.md` and `adjudication.md`.

## Wins for the graph (and claude-relate)

1. **l10, "which one purchase?" (PS5 + PS Plus Premium):** the graph says "nothing you can buy opens the rest".
   claude-web, gpt-web and even claude-relate say "buy a Switch", which opens Balloon Kid only with a Nintendo Switch
   Online membership on top. The graph got the best purchase right on 10 of 10 lists; each web arm got 7.
2. **l07, same pattern (Series X + Game Pass Ultimate):** the graph says "none". Both web arms say "a Switch".
3. **d18, Star Wars: Bounty Hunter on 2024-06-12 (PS5):** our own pre-registered expectation said "not playable"
   before Aspyr's August 2024 re-release. The graph knew the 2015 PS2 classic was still on sale for $9.99, which the
   Wayback capture of 2024-06-28 confirms. A dated question where the tool beat the question-writer.
4. **Zero wrong routes:** across 32 claimed routes, the graph never named something you cannot actually buy or play.
   claude-web twice offered an Antstream subscription the asker does not own.
5. **d17 / d19 / d21, both routes:** the graph lists the purchase and the subscription for The Legend of Dragoon and
   Quake II, and both PS Store products for Bounty Hunter. Each web arm missed at least one of these.

## Losses (show honestly)

1. **Headline:** gpt-web 54/54 vs graph 51/54 on unseen single questions; recall 92% vs 78%. On the tuned run 1-3
   questions the graph leads (212 vs 207/208 of 215); on new ones it does not.
2. **d01, Alpha Protocol before its June 2019 Steam delisting:** the graph has only today's GOG listing, so it says "not
   playable" on a date when Steam sold it. The web arms found it.
3. **d04, System Shock 2 a month after its 2013 GOG debut:** no historical PC listing in the graph.
4. **t06, Atari Video Cube:** in Atari 50's "Wider World of Atari" DLC; the graph links the base game only.
5. **l05.1, Mega Man Battle Network:** the Legacy Collection link was missing in run 3 too, and it still is.

## Neutral / explanatory

- **claude-relate mirrors the graph exactly** on yes/no and routes; on d01 it says it recalls a 2019 delisting but
  answers from the tool. The one time it overrode the tool (l10's best purchase), it was wrong.

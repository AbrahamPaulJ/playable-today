# Run 5: hand-picked moments for the video (wins and losses, labelled)

All from questions nobody had seen before 2026-12-08. Numbers and sources are in `report.md` and `adjudication.md`.

## Wins for the graph (and claude-relate)

1. **d01 / d02, Spec Ops: The Line around its January 2024 delisting (PC):** "buy it on Steam" in December 2023,
   "nothing" in March 2024. This is the class that failed in run 4 (Alpha Protocol), now right after pchistory.
2. **d09 / d10 / d11, Super Mario Sunshine on an original Switch:** not playable before September 2020, playable via
   Super Mario 3D All-Stars in November 2020, gone again by June 2021. One answer per date, from one query.
3. **claude-relate's dated stratum: 25/25 and 12/12 events.** It used the tool, and on d15 (Heretic) and d25 (Halo 2)
   it read past an empty answer correctly and said so.
4. **Zero wrong routes, again:** the graph and claude-relate named 40 and 42 routes across single and list questions
   and none was wrong. Meanwhile gpt-web told a Switch owner to buy Runaway on the iPhone App Store (t03), and
   claude-web recommended SEGA Genesis Classics, delisted since December 2024 (l08.3, l08.6), and a Cosmi collection
   that has not been released (l10.1).
5. **d17, Syphon Filter 2 on PS5 + Premium in October 2022:** the graph lists both the Premium Classics route and the
   $9.99 standalone purchase; both web arms named only Premium.
6. **l08, "which one purchase?" (PS5 + Premium):** the graph says "nothing"; both web arms say "a Windows PC", for a
   game whose developer now gives it away from his own site (not a store purchase).

## Losses (show honestly)

1. **Headline:** the graph alone is 50/53 on single questions against 51/53 for both web arms (recall 85% vs 88% and
   98%). Closer than run 4 (3 behind), but still behind.
2. **t23, Operation C on Switch:** it is in Contra Anniversary Collection; the graph does not know. Both web arms did.
3. **d15, Heretic in September 2025 (Series X + Game Pass Ultimate):** Heretic + Hexen is in the graph, but typed as a
   "derivative", so the route walk says "not playable" on a day it was in Game Pass.
4. **d25, Halo 2 in December 2014:** the Master Chief Collection is not linked to Halo 2.
5. **l03, Silent Hill 2:** the graph's best purchase counts GOG's 2024 remake as the 2001 game. Every arm got this
   list's purchase wrong, but ours for a reason we should fix.

## Neutral / explanatory

- **claude-relate beat the graph it runs on** (52/53 vs 50/53), both times by reasoning past the tool; once it lost a
  list game (Final Fantasy IV) by looking it up by title and matching a later version.
- **claude-web answered several dated questions from memory with no search** and missed two of them (KOTOR's Xbox One
  backward compatibility, Pokemon Snap on NSO).

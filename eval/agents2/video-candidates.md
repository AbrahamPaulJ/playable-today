# Run 2: hand-picked moments for the video (wins and losses, labelled)

Picked by hand from `adjudication.md`. Every claim is quoted from `raw/<arm>.jsonl` or `graph_answers.json`; check the
row before using it on screen. Label each clip as shown here, and never show a win without the matching loss.

## Wins for the dated graph
1. **d04 Metroid Fusion, 2023-04-12 (Switch + Expansion Pack). WIN.** claude-alone said no route. claude-relate
   called `ways_to_play` with `asof: 2023-04-12` and answered "subscription, NSO + Expansion Pack (GBA)", which is
   right (added 2023-03-08). Pair it with d03 (2023-02-01), where every arm correctly says no.
2. **d24 Red Dead Redemption, 2016-06-01 (Xbox One). WIN.** claude-alone claimed the backward-compatible version a
   month before it existed (wrong date). The graph and claude-relate correctly said no.
3. **d14 Star Wars: The Clone Wars, 2024-07-02 (PS5 + Premium). WIN for the graph, LOSS for claude-relate.** The
   graph is the only answer with both routes: Premium and the $4.99 PS Store release dated 6/11/2024. claude-relate
   made no tool call and said "not playable" from memory. The lesson: the tool only helps if the agent calls it.

## Losses (show at least as many)
4. **d22 Sonic CD, 2022-06-05 (PC). LOSS.** The graph says "buy on Steam", but Sega delisted it on 2022-05-20. The
   graph knows the delisting only from its own check on 2026-12-07. claude-web and gpt-web got it right.
5. **d13 Star Wars: The Clone Wars, 2024-05-14. LOSS.** The graph puts it in PS Plus Premium a month early, because
   the date comes from an undated Wikipedia list.
6. **d11 / d12 Final Fantasy X (Xbox Series X + Game Pass Ultimate). LOSS.** The graph has neither FFX/X-2 HD
   Remaster on Xbox nor the Game Pass history (in 2021-05-13, left 2022-05-15). It said no on both dates;
   claude-relate repeated it. Both web arms got both dates right.
7. **t08 Castlevania: Aria of Sorrow (Switch). LOSS.** The graph has Castlevania Advance Collection on Steam only, so
   it says not playable on a Switch. Every model arm named the $19.99 eShop collection.
8. **d10 GoldenEye 007, 2023-03-01 (Series X + Ultimate). LOSS.** The graph says "buy GoldenEye 007, Microsoft Store
   (listing not checked)": a product that never existed. It misses Game Pass because its Game Pass history starts on
   2026-12-07.

## For contrast (models without tools)
9. **t29 Virtua Cop (PS5), gpt-alone: "Arcade Archives: Virtua Cop".** No such product exists. One of gpt-alone's
   five invented products; the graph and claude-relate said no route, which is correct.
10. **d18 TMNT III, 2022-09-27 (PS5).** Every arm is right, and the graph answers in 0.01 s with sources. Use it only
    as a "fast and sourced" clip, not as a win: every arm got it.

## Honest framing line
"On questions we did not pick, the web-searching assistants beat our graph (51/51 and 50/51 vs 40/51), and Claude
with our graph was level with Claude alone (43 vs 44). Here is where the dated graph helped, and the six gaps it
showed us."

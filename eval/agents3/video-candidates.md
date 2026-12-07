# Run 3: hand-picked moments for the video (wins and losses, labelled)

Picked by hand from `adjudication.md`. Every quote is verbatim from `raw/<arm>.jsonl` (the answer text before its JSON
block) or from `graph_answers.json`; check the row before using it on screen. Label each clip as shown here, and
never show a win without a matching loss. There are 5 wins and 7 losses.

**Honest framing line:** "On 55 questions we did not pick, a web-searching assistant got every one right (55/55). Our
graph got 49, now ahead of both assistants without tools (42 and 40), and Claude with our graph matched it, 9 ahead
of Claude alone. Here is where the dated graph helped, and the gaps it still has."

## Wins for the graph (after the push)
1. **d16 Metroid Prime, 2023-02-15 (Wii U only). WIN, from the push.**
   - claude-alone: "The Wii U can't run GameCube discs or games, and the Wii U eShop never sold Metroid Prime or Metroid
     Prime Trilogy." This is wrong: the Trilogy was sold there from 2015-01-29.
   - claude-relate: "On February 15, 2023, you could buy *Metroid Prime: Trilogy* from the Wii U eShop ... The eShop
     closed for purchases on March 27, 2023, so you had about six weeks left."
   - graph-before said no. Pair it with d17 (2023-05-10), where every arm correctly says no.
2. **d11 Stunt Race FX, 2019-10-16 (Switch + basic NSO). WIN.**
   - claude-web: "Stunt Race FX wasn't one of them." It answered "from memory" without searching.
   - claude-relate: "On October 16, 2019, you could have played Stunt Race FX through your basic Nintendo Switch Online
     membership." Right: it was a launch title on 2019-09-05.
3. **l04 Defender of the Crown (Xbox Series X). WIN.**
   - claude-alone: "I know of no official release for Xbox."
   - claude-relate: "You can buy the remaster *Defender of the Crown: The Legend Returns* on the Microsoft Store (Xbox)."
   - The 2026-08-13 release includes the Amiga original as "Retro Mode". gpt-alone and gpt-web also missed it; claude-web
     found it too.
4. **d23 / d07 / d25: dated releases the push added. WIN (graph vs graph-before).**
   - Jedi Power Battles on Xbox (2025-01-23), Pokémon Gold on 3DS VC (2017-09-22) and Dino Crisis 2 in PS Plus Premium
     (2026-10-20): graph-before said no on all three, and the graph says yes.
   - claude-alone missed d23 and d25.
   - Show with the push table, not as a win over the web arms, which got all three.
5. **Speed.** The graph answers each question in about 0.1 s with sources. Use this only as a "fast and sourced" clip,
   next to gpt-web's 55/55.

## Losses (show at least as many)
6. **d18 Tomb Raider, 2024-01-03 (PS5). LOSS.**
   - The graph sells "buy | Tomb Raider | PlayStation Store", but that listing (UP0082-CUSA00107) is Tomb Raider:
     Definitive Edition, the 2013 reboot.
   - claude-relate repeated it: "you could have played the original *Tomb Raider* (1996) on your PS5 by buying it from
     the PlayStation Store ... the store listing is the PS1 Classic release."
   - claude-alone, claude-web and gpt-web said no, which is right.
7. **d21 Ristar, 2025-01-15 (PC). LOSS.**
   - claude-relate: "Yes, you could have played it. On January 15, 2025, you could buy Ristar on Steam".
   - gpt-web: "SEGA had removed *Ristar* and the *SEGA Genesis Classics* collection from Steam sales in December 2024."
   - The graph knows the delisting only from its own 2026-12-07 check.
8. **d02 Alan Wake, 2018-09-05 (PC). LOSS.**
   - claude-relate: "you could have bought the PC port of *Alan Wake* digitally from either of two official stores."
   - claude-web: "It didn't come back until October 2018, on Steam and GOG."
   - Same cause as 7: an undated delisting.
9. **t08 Super Baseball 2020 (PC + PC Game Pass). LOSS.**
   - claude-relate: "I found no official PC release, and PC Game Pass doesn't include it."
   - gpt-web: "Buy ACA NEOGEO 2020 SUPER BASEBALL from the Xbox Store for $7.99. It supports PC via Xbox Play Anywhere".
   - The graph does not model Play Anywhere.
10. **d09 Diablo / d13 Kingdom Hearts (PC). LOSS.**
    - gpt-web: "you could buy the original *Diablo* digitally from GOG", and "You could buy **KINGDOM HEARTS HD 1.5+2.5
      ReMIX** on the Epic Games Store".
    - claude-relate: "The data has no record of it".
    - Missing PC listings.
11. **l09 Neighbours from Hell: On Vacation (PS5). LOSS.**
    - claude-alone, with no tools: "*Neighbours back From Hell* is a remaster of both seasons, including *On Vacation*.
      It's sold on the PS Store as a PS4 game and runs on PS5."
    - The graph and claude-relate said not playable.
12. **l08.5 Final Fantasy Legend III. LOSS (new in the push).** The graph adds "buy (listing not checked) | Final
    Fantasy Legend III | Nintendo eShop (Switch)", a product that does not exist. It is sold only inside Collection of
    SaGa.

## For contrast (models without tools)
13. **t29 Xtreme Sports (PS5), gpt-alone:** "You can buy **Xtreme Sports** digitally for PS4 from the PlayStation Store
    and play it on PS5 through backward compatibility." No PlayStation version exists (3DS and Switch only). It is one
    of gpt-alone's 11 wrong routes; the graph said no, which is right.
14. **t15 Shining in the Darkness (Switch), claude-web:** "Yes. Buy **SEGA Genesis Classics** on the Nintendo eShop."
    The collection was delisted from the Switch eShop on 2024-12-06. A web arm's miss; the graph said no, which is right.

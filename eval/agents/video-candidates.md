# Video candidates (HAND-PICKED illustrations, not a sample)

Chosen by hand from the 200 answers in `raw/` to show typical wins and losses; the scored results are in report.md.
Quotes are verbatim from each arm's answer (the JSON block is left out). Truth was checked by hand on 2026-12-07
(adjudication.md). Same prompt for every arm (PLAN.md).

## Where the graph helps

1. **q22 echoshift (2009, PSP), on a PS5 with PlayStation Plus Premium**
   - gpt-alone: "You can't play *echoshift* on your PS5, and it isn't included with your PS Plus Premium membership.
     The route is to buy a PS Vita and purchase *echoshift* digitally from its PlayStation Store."
   - claude-alone: "Short answer: probably not with what you own. ... the only official route I know of is buying it
     digitally from the PS Store on a PSP-compatible device, such as a PS Vita."
   - claude-relate (8.5 s): "Yes, you can play it now. echoshift is available as a PSP Classic on PS4 and PS5 ...
     your PlayStation Plus Premium membership includes it in the classics catalog."
   - Truth: store.playstation.com/en-us/product/UP9000-PPSA07546_00-NPUG803030000000/ ("Included" with Premium; $9.99).

2. **q12 Texas Hold 'em (2006, Xbox 360), on an Xbox Series X with Game Pass Ultimate**
   - gpt-alone: "You can't buy *Texas Hold 'em* digitally now: it was delisted, and the Xbox 360 Store stopped
     selling games in 2024."
   - claude-alone: "Short answer: probably not. ... I don't believe *Texas Hold 'Em* ... is on the Xbox 360
     backward-compatibility list".
   - claude-relate: "Yes, you can play it. Texas Hold 'em (2006) is on the backward-compatible list for Xbox Series
     X/S, and you can buy it digitally from the Microsoft Store (Xbox)."
   - Truth: xbox.com/en-US/games/store/texas-holdem/BV3FNBP640JB/0001 ($4.99+, Xbox One and Series X|S).

3. **q30 Resident Evil – Code: Veronica X (2001), on a PS5 without PS Plus**
   - claude-alone: "No, not on your PS5 as far as I know. ... a PS3 is the practical purchase".
   - claude-relate: "Yes, you can play it today. ... sold on the PlayStation Store as a PS2 Classic for PS4 and PS5,
     and it runs on your PS5. ... The tool's listing came from a Wikipedia list of downloadable PS2 games, not from
     the store itself, so check the store page".
   - Truth: store.playstation.com/en-us/product/UP0102-CUSA07104_00-SLUS201840000001/ ($14.99, "playable on PS5").

4. **q07 Mortal Kombat Mythologies: Sub-Zero (1997), on a Switch 2 with NSO + Expansion Pack**
   - claude-alone: "No ... It isn't in *Mortal Kombat Legacy Kollection*, which covers only the arcade games."
   - claude-relate: "Yes, you can play it today by buying **Mortal Kombat: Legacy Kollection** on the Nintendo eShop."
   - Truth: Digital Eclipse's roster includes Mythologies: Sub-Zero
     (gameinformer.com/2025/08/21/mortal-kombat-legacy-kollections-full-roster-includes-mythologies-sub-zero-and-special).

5. **q31 Dropship: United Peace Force (2002, PS2), on a PS5 without PS Plus** (came back in 2025)
   - claude-alone: "no, there is no official way to play it today. ... *Dropship* has never been re-released."
   - claude-relate: "Yes ... sold on the PlayStation Store as a PS2 Classic (emulated) that runs on PS4 and PS5".
   - gpt-web agreed: "You can buy the PS4/PS5 version for $9.99 in the US PlayStation Store". claude-web said no.

6. **q18 Armored Core: Project Phantasma (1997), on a PS5 with PS Plus Premium**
   - claude-alone: "The Classics Catalog doesn't include Armored Core: Project Phantasma, as far as I know."
   - claude-relate: "PlayStation Plus Premium includes the PS1 Classic version ... at no extra cost."
   - Truth: store.playstation.com/en-us/product/UP0506-PPSA21308_00-ARMOREDCOREPP000 ("Included" with Premium).

## Where the AI beat the graph (show these too)

A. **q19 Naughty Boy (1982 arcade), PS5 + PS Plus Premium.** claude-relate (relaying the graph): "You can't play
   Naughty Boy (1982) on your PS5 ... Antstream Arcade subscription / Nintendo Switch". claude-web: "You can play it
   by buying **Arcade Archives NAUGHTY BOY**. It's a PS4 release from Hamster, and the PlayStation Store lists it as
   playable on PS5." gpt-alone, with no tools, also knew it. Truth: store.playstation.com/en-us/concept/235396
   ($7.99). The graph has no Arcade Archives source.

B. **q38 Skullgirls, Xbox Series X.** claude-relate: "Skullgirls is sold on the Microsoft Store for Xbox Series X/S
   ... It's a backward-compatible Xbox 360 title." That release was delisted on 2023-09-25. claude-alone, with no
   tools: "**Skullgirls 2nd Encore** is the 2012 game with its later updates ... sold digitally on the Xbox Store".
   Truth: xbox.com/en-us/games/store/skullgirls-2nd-encore/9N9796RNVLMB ($24.99+).

C. **q29 Pac-Man World 2, Windows PC.** claude-relate: "Buy **Pac-Man World 2 Re-Pac** on Steam. It's a 2025
   remaster of the same game". claude-web: "It's a remake, so it doesn't count under your rules." Bandai Namco calls
   Re-Pac a remake. The graph's "remaster" label was wrong, and the agent repeated it.

D. **q40 Mega Man X5, PS5.** claude-relate listed the graph's wrong route but doubted it: "Mega Man X Legacy
   Collection has X1–X4. The tool listed it as a route for X5, but I'm not sure that's right." Every other arm named
   only Collection 2.

E. **Extra routes from the web** (q15, q27): claude-web and gpt-web also named Arcade Archives CHOPPER 1 and
   Arcade Archives SPACE INVADERS PART II on Switch, which the graph lacks.

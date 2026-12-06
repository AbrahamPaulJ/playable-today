# Hand check: the 26 "came back since the survey" games

Checked 2026-12-07 (Adelaide). The claim: on the VGHF/SPN survey's whole-game sheets (Historical games, PlayStation 2),
26 games the survey marked **not in release on 2023-04-15** have a legal way to play them today (US) in our graph
(`eval/results.json`, `came_back_since_survey`). For each game the routes were taken from
`python -I -m playable.cli <QID> --own switch,switch2,nso-expansion,ps4,ps5,psplus-premium,xboxone,xboxseries,gamepass-ultimate,pc,mac,linux,antstream --json`
and then checked against a store page, a subscription catalogue, a publisher announcement or a dated Wikipedia row.

Verdicts: **CONFIRMED** = available today that way and arrived after 2023-04-15; **AVAILABLE-BUT-NOT-NEW** = available,
but it could already be bought on 2023-04-15; **WRONG** = not available that way; **UNSURE** = available today, arrival date
not settled.

**Summary: 20 CONFIRMED, 2 AVAILABLE-BUT-NOT-NEW, 1 WRONG, 3 UNSURE (26 games).** The defensible headline is
"at least 20 of 26" (up to 23 if the three Antstream dates hold).

| # | Title | QID | Our route (came-back kind) | Verdict | Evidence | Note |
|---|---|---|---|---|---|---|
| 1 | Mario Clash | Q2215664 | NSO + Expansion Pack, Virtual Boy – Nintendo Classics (Switch, Switch 2) | CONFIRMED | https://www.gematsu.com/2026/03/game-boy-advance-and-virtual-boy-nintendo-classics-add-mario-vs-donkey-kong-marios-tennis-and-mario-clash-on-march-10 | Added Mar 10, 2026. Needs the Virtual Boy accessory (or the cardboard version) as well as the Expansion Pack. |
| 2 | Rally Cross | Q5294700 | PS Plus Premium + PS Store, PS1 Classic (PS4/PS5) | CONFIRMED | https://blog.playstation.com/2024/01/10/playstation-plus-game-catalog-for-january-resident-evil-2-tiny-tinas-wonderlands-hardspace-shipbreaker-and-more/ | PS4/PS5 Jan 16, 2024. Wikipedia marks the 2007 PS3 PSone Classic as delisted, which agrees with the survey. |
| 3 | Dropship: United Peace Force | Q5308495 | PS Store, PS2 Classic (PS4/PS5) | CONFIRMED | https://blog.playstation.com/2025/02/12/playstation-plus-game-catalog-for-february-star-wars-jedi-survivor-topspin-2k25-lost-records-bloom-rage-tape-1-and-more/ | PS4/PS5 Feb 18, 2025, launched through the PS Plus catalogue. Our graph has only the store purchase and no PS Plus route (incomplete, not wrong). |
| 4 | Whomp 'Em | Q7997606 | Antstream Arcade (NES) | UNSURE | https://live.antstream.com/game-details/67fc5fb1-6f3d-42c6-8175-939bce7482ae/info | Listed today. Our `from` date (2023-07-14) is only the first archived full Antstream list after the survey; no list was archived between Aug 2020 and Jul 2023. Absent from the 2019 list; no dated mention found before the survey. Antstream was adding Jaleco NES/GB games through 2021–22, so it may have arrived before 2023-04-15. |
| 5 | Metal Gear | Q6552947 | Metal Gear Solid: Master Collection Vol. 1 (Steam, PS, Xbox, Switch) | CONFIRMED | https://store.steampowered.com/app/2131630/ | Released Oct 24, 2023 (same date on PS Store and eShop); includes the MSX2 and NES Metal Gear. Caveat: the 2011–13 MGS HD/Legacy collections (also containing Metal Gear) may still have been on the PS3/Vita stores in April 2023; that would be a question about the survey label, not about us. |
| 6 | Command & Conquer: Renegade | Q838003 | Steam (buy) | AVAILABLE-BUT-NOT-NEW | https://en.wikipedia.org/wiki/Command_%26_Conquer | Renegade has been in *C&C: The Ultimate Collection* on Origin/EA app since Oct 2012 (and in EA Play), so it could be bought on 2023-04-15. Only the Steam listing is new (Mar 7, 2024), and Steam sells it only through the Ultimate Collection bundle or EA Play, not on its own. Most likely a survey-label miss (the survey treats compilations as in release). |
| 7 | Star Wars: The Empire Strikes Back | Q54329 | Antstream Arcade (NES, 1991) | UNSURE | https://live.antstream.com/game-details/b6fcfcbe-7a1d-47ca-b0a9-d17ee6843853/info | The NES game is listed today (the Antstream mapping to the NES item is correct; the 1985 Atari arcade game is a separate entry). As in row 4, `from` = 2023-07-14 is a lower bound only. Antstream announced Lucasfilm games including "Star Wars for the NES" on Jan 22, 2021, so this probably arrived before the survey (lean: AVAILABLE-BUT-NOT-NEW). |
| 8 | Fire Fighter | Q85760969 | Xbox Game Pass Ultimate, *Retro Classics* (Imagic, Atari 2600) | CONFIRMED | https://en.wikipedia.org/w/index.php?title=Retro_Classics&oldid=1373417839 | Added May 21, 2025 (Retro Classics launch). Retro Classics (9MTVJ3HHTQGS) is in today's US Game Pass catalogue. Our extra "buy (listing not checked)" Microsoft Store route for Retro Classics is doubtful: the app is a Game Pass app with no list price. |
| 9 | Wargame Construction Set III: Age of Rifles 1846-1905 | Q7969356 | GOG + Steam (buy) | CONFIRMED | https://www.gog.com/en/game/wargame_construction_set_iii_age_of_rifles_18461905_campaigns | GOG release date 2023-12-19; Steam app 2707280 is also Dec 19, 2023. |
| 10 | Arthur's Birthday | Q63225437 | Steam, *Living Books Presents: Arthur's Birthday* (buy) | AVAILABLE-BUT-NOT-NEW | https://apps.apple.com/us/app/arthurs-birthday/id577614199 | Steam release Oct 15, 2023, but Wanderful's iOS version has been on the US App Store since Jan 4, 2013 ($4.99, still listed); Wanderful also lists Mac and Android versions. That version is Wanderful's rebuilt edition, not the 1997 disc, so the survey may have chosen not to count it. Either way, "came back since 2023" overstates it; our graph has no App Store source. |
| 11 | Paper Airplane Chase | Q3362873 | Nintendo eShop (Switch), "Paper Plane" (buy) | **WRONG** | https://www.nintendo.com/us/store/products/paper-plane-switch/ | The Switch "Paper Plane" is an unrelated 2025 game by Pix Arts (released 2025-05-16), matched on the title. Paper Airplane Chase is Nintendo's 2009 DSiWare WarioWare spin-off ("Paper Plane" in PAL regions) and has no Switch release. See the data fix below. |
| 12 | Daxter | Q2089087 | PS Store, PSP Classic (PS4/PS5) | CONFIRMED | https://store.playstation.com/en-us/product/UP9000-PPSA09695_00-NPUG803290000000 | Store release date Jun 18, 2024 ($9.99; also "Included" with PS Plus Premium, a route our graph does not have). |
| 13 | Zapper: One Wicked Cricket! | Q3574828 | Steam (buy) | CONFIRMED | https://store.steampowered.com/app/2766060/ | Steam release Feb 15, 2024. |
| 14 | SoulCalibur: Broken Destiny | Q2635263 | PS Plus Premium + PS Store, PSP Classic (PS4/PS5) | CONFIRMED | https://en.wikipedia.org/w/index.php?title=List_of_downloadable_PlayStation_Portable_games&oldid=1374465186 | PS4/PS5 Oct 17, 2023. Caveat: the PSN PSP release (2009, Vita-compatible 2012) might still have been on the Vita store in April 2023; not checked. |
| 15 | Batty Builders | Q134359632 | Antstream Arcade (Atari 8-bit) | UNSURE | https://live.antstream.com/game-details/4807d607-9190-4020-957c-08c9c507b072/info | Listed today. Same gap as row 4: `from` = 2023-07-14 is a lower bound only, it is absent from the 2019 list, and no pre-survey capture or news item was found. |
| 16 | Army Moves | Q55611 | Antstream Arcade (C64 and Amiga) | CONFIRMED | https://live.antstream.com/game-details/5314cf5e-7d0e-43fe-b395-f9b9a082d977/info | In today's catalogue, but absent from the full lists of 2019-11, 2023-07, 2024-06 and 2024-10, so it arrived after Oct 2024. |
| 17 | Las Vegas Poker & Blackjack | Q3218250 | Antstream Arcade (Intellivision) | CONFIRMED | https://live.antstream.com/game-details/d736123d-060c-4c52-bf7b-9932b9e5ce1f/info | Same as row 16: listed today, missing from every full list up to Oct 2024. |
| 18 | Sorcerian | Q2746704 | Nintendo eShop (Switch), EGGCONSOLE Sorcerian PC-8801mkIISR (buy) | CONFIRMED | https://www.nintendo.com/us/store/products/eggconsole-sorcerian-pc-8801mkiisr-switch/ | US eShop release 2024-06-13 (D4 Enterprise). Earlier re-releases (Wii VC 2008, Japan-only Project EGG, *Advanced* Sorcerian on Switch 2021) are either closed or different games. |
| 19 | Revenge of the 'Gator | Q3608223 | Nintendo Switch Online, Game Boy – Nintendo Classics | CONFIRMED | https://www.gematsu.com/2026/10/game-boy-nintendo-classics-adds-avenging-spirit-mole-mania-and-pinball-revenge-of-the-gator-on-october-27 | Added Oct 27, 2026 (base NSO). The 3DS Virtual Console release ended when the 3DS eShop closed (Mar 27, 2023). |
| 20 | Jak and Daxter: The Lost Frontier | Q1547059 | PS Store, PSP Classic (PS4/PS5) | CONFIRMED | https://store.playstation.com/en-us/product/UP9000-PPSA14325_00-NPUG803300000000 | Store release date Mar 19, 2024 ($9.99; also in PS Plus Premium, which our graph does not list). |
| 21 | SoulCalibur II | Q2067832 | NSO + Expansion Pack, GameCube – Nintendo Classics (Switch 2) | CONFIRMED | https://en.wikipedia.org/w/index.php?title=Nintendo_Classics&oldid=1387538380 | A GameCube launch title on Jun 5, 2025. Caveat: *Soulcalibur II HD Online* (PS3/360, 2013) is not on sale on the Xbox store today; whether it was in April 2023 was not checked (that bears on the survey label). |
| 22 | Dokapon Kingdom | Q3283936 | Steam (+ eShop, listing not checked), *Dokapon Kingdom: Connect* | CONFIRMED | https://en.wikipedia.org/wiki/Dokapon_Kingdom | *Connect* came out in Japan Apr 13, 2023 (before the survey, Japan only), worldwide on Switch May 9, 2023, and on Steam Sep 7, 2023. Wikipedia calls it a remake; we label it a direct "port". |
| 23 | Pac-Man World 2 | Q2737135 | *Pac-Man World 2 Re-Pac* (Steam, PS, Xbox, Switch, Switch 2) | CONFIRMED | https://store.steampowered.com/app/2324290/ | Released Sep 25–26, 2025. Wikipedia describes Re-Pac as a ground-up remake with changes; we label it "remaster". |
| 24 | Dynasty Warriors 3 | Q3042081 | *Dynasty Warriors 3: Complete Edition Remastered* (Steam, PS5, Xbox Series, Switch 2) | CONFIRMED | https://store.steampowered.com/app/3841510/ | Steam Sep 30, 2026; PS Store Oct 1, 2026. |
| 25 | Syphon Filter: Logan's Shadow | Q1403142 | PS Store, PSP Classic (PS4/PS5) | CONFIRMED | https://store.playstation.com/en-us/product/UP9000-PPSA06782_00-UCUS986060000000 | Store release date Mar 7, 2025 ($9.99; also in PS Plus Premium). Same Vita-store caveat as row 14 (PSN PSP release, Vita-compatible since 2012). |
| 26 | Ghosthunter | Q1992543 | PS Plus Premium + PS Store, PS2 Classic (PS4/PS5) | CONFIRMED | https://blog.playstation.com/2024/06/12/playstation-plus-game-catalog-for-june-monster-hunter-rise-football-manager-2024-crusader-kings-iii-after-us-and-more/ | PS4/PS5 Jun 18, 2024. |

## Data to fix

- **Paper Airplane Chase (Q3362873), wrong match.** `data/sources/eshop/sells.csv` row
  `eshop-switch,Q3362873@switch,2025-05-16,...paper-plane-switch/` ties Pix Arts' 2025 "Paper Plane" to Nintendo's
  DSiWare game. The match was possible because the Wikidata item carries the PAL title "Paper Plane" and a Switch
  platform claim (P400/P577 2023, which appear to come from *WarioWare, Inc.* on NSO, the game whose minigame it extends),
  so `data/sources/wikidata/releases.csv` also has a `Q3362873@switch` (and GBA/GameCube/3DS/Wii U) release. Remove that
  eShop match, and consider requiring the publisher or year to agree before an eShop title match is accepted.
  The game then drops out of "came back".
- **Antstream `from` dates are lower bounds.** For works first seen in the 2023-07-14 snapshot (Whomp 'Em, Star Wars:
  The Empire Strikes Back NES, Batty Builders), "came back since the survey" is not shown: no list exists between
  Aug 2020 and Jul 2023. Either count them as "available, arrival date unknown" or leave them out of the came-back count.
- **Not a graph error, but the claim overstates two games.** Command & Conquer: Renegade (EA app Ultimate Collection
  since 2012) and Arthur's Birthday (Wanderful iOS since 2013) could be bought on the survey date in some form.
- **Missing routes (minor).** Daxter, The Lost Frontier, Logan's Shadow and Dropship are also in the PS Plus
  catalogue, but our graph shows only the store purchase. Retro Classics' "buy" route on the Microsoft Store is
  doubtful. Kind labels: Dokapon Kingdom: Connect and Pac-Man World 2 Re-Pac are remakes per Wikipedia.

Note: web search was unavailable during this check, so the evidence comes from the sources fetched directly: store APIs and
pages (Steam, PlayStation Store, Nintendo eShop, GOG, App Store, Xbox catalogue), Wikipedia revisions, and Antstream's
own catalogue plus Internet Archive copies of its news posts.

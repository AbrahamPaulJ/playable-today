# Editions harvester report (2026-12-07)

Source: Wikidata (CC0). WDQS: `SELECT ?ed ?work WHERE { ?ed wdt:P31 wd:Q60997816; wdt:P629 ?work }`; items read with wbgetentities.

An edition (P31 video game edition, P629 edition of = the game) first released in a later year than the game, on a current platform, becomes a work `DERIVED_FROM {kind: 'edition'}` the game (followed as the same game) with one release per current platform. Console listings checked with msstore.py / psstore.py / eshop.py decision code; unsure rows are in neither file.

## Counts

- edition items on Wikidata (P31 video game edition, with P629): 512
- editions of a work in the graph: 94
- skipped: no release year on the edition or the game: 19
- skipped: same year as the game (a launch edition, not a re-release): 27
- skipped: no current platform: 16
- editions kept: 32
- pc release: no listing check: 25
- ps-store: unsure: 7
- ms-store: unsure: 7
- ps-store: listed: 10
- ms-store: listed: 25
- eshop-switch2: listed: 1
- eshop-switch: unsure: 1
- eshop-switch: listed: 2

- rows written: works 32, derived 32, releases 78, sells 38, not_listed 0

## Editions kept

| edition | game | platforms |
|---|---|---|
| Tomb Raider II: Golden Mask (Q3531019) | Tomb Raider II (Q816451) | pc |
| Grand Theft Auto V: Enhanced Edition (Q18754068) | Grand Theft Auto V (Q17452) | pc, ps4, xboxone |
| Super Postal (Q64007262) | Postal (Q1049783) | pc |
| The Witcher 2: Assassins of Kings Enhanced Edition (Q100984696) | The Witcher 2: Assassins of Kings (Q917272) | pc, xboxone |
| Saints Row IV: Re-Elected (Q107424264) | Saints Row IV (Q13060351) | pc, ps4, ps5 |
| Skullgirls Encore (Q107424272) | Skullgirls (Q766633) | pc |
| The Elder Scrolls V: Skyrim Anniversary Edition (Q109708349) | The Elder Scrolls V: Skyrim (Q323862) | xboxone, xboxseries, switch2 |
| Mall Tycoon 2 Deluxe (Q110211258) | Mall Tycoon 2 (Q6743974) | pc |
| Assassin's Creed Valhalla Ragnarök Edition (Q111794105) | Assassin's Creed Valhalla (Q92464687) | xboxone, xboxseries |
| Assassin's Creed Valhalla Complete Edition (Q111794287) | Assassin's Creed Valhalla (Q92464687) | xboxone, xboxseries |
| Sniper Ghost Warrior Contracts 2 Complete Edition (Q111795825) | Sniper Ghost Warrior Contracts 2 (Q96603716) | xboxone, xboxseries |
| Control: Ultimate Edition (Q114284709) | Control (Q54935655) | ps4, xboxone, pc, switch, ps5, xboxseries |
| My Friend Peppa Pig - Complete Edition (Q115988027) | My Friend Peppa Pig (Q109061849) | xboxone, xboxseries |
| Destroy All Humans 2 – Reprobed: Single Player (Q117648010) | Destroy All Humans! 2 – Reprobed (Q108578775) | ps4, xboxone |
| Might & Magic: Clash of Heroes - Definitive Edition (Q118206838) | Might & Magic: Clash of Heroes (Q3312841) | pc, switch, ps4 |
| Raiden IV x MIKADO remix (Q119858373) | Raiden IV (Q7283778) | xboxone, xboxseries, ps5, pc |
| Saints Row IV: Game of the Century Edition (Q122353670) | Saints Row IV (Q13060351) | pc |
| Anno 1800 Console Edition (Q123173186) | Anno 1800 (Q52432849) | xboxseries |
| Postal 2: Complete (Q124717664) | Postal 2 (Q1974968) | pc |
| Skullgirls: 2nd Encore (Q131864013) | Skullgirls (Q766633) | pc, ps4, xboxseries, xboxone, switch |
| Lost Planet: Extreme Condition - Colonies Edition (Q133262259) | Lost Planet: Extreme Condition (Q2081437) | pc, xboxone, xboxseries |
| Castlevania: Lords of Shadow – Mirror of Fate HD (Q133273298) | Castlevania: Lords of Shadow – Mirror of Fate (Q2690094) | pc |
| Grand Theft Auto V: Expanded and Enhanced Edition (Q137920743) | Grand Theft Auto V (Q17452) | pc, ps5, xboxseries |
| Warhammer 40,000: Dawn of War - Game of the Year Edition (Q141482245) | Warhammer 40,000: Dawn of War (Q1061708) | pc |
| Machinarium: Collector's Edition (Q141482273) | Machinarium (Q856950) | pc |
| Tom Clancy's Rainbow Six Siege: Deluxe Edition (Q141482377) | Tom Clancy's Rainbow Six Siege (Q17183996) | xboxone, pc, ps4, ps5, xboxseries |
| Tom Clancy's Ghost Recon: Wildlands - Year 2 Gold Edition (Q141482378) | Tom Clancy's Ghost Recon Wildlands (Q20155365) | xboxone, pc, ps4 |
| Tom Clancy's Ghost Recon: Wildlands - Ultimate Edition (Q141482380) | Tom Clancy's Ghost Recon Wildlands (Q20155365) | xboxone, pc, ps4 |
| Tom Clancy's Ghost Recon: Breakpoint - Deluxe Edition (Q141482882) | Tom Clancy's Ghost Recon Breakpoint (Q63675773) | xboxone, pc, ps4 |
| Age of Empires IV: Anniversary Edition (Q141483389) | Age of Empires IV (Q55154676) | xboxone, pc, ps5, xboxseries |
| Warhammer 40,000: Space Marine 2 - 2-Year Anniversary Edition (Q141484523) | Warhammer 40,000: Space Marine II (Q110055360) | pc, ps5, xboxseries |
| Dome Keeper: Deluxe Edition (Q141484675) | Dome Keeper (Q111509850) | pc, xboxseries |

## Store checks

| release | title | store | decision | source |
|---|---|---|---|---|
| Q18754068@ps4 | Grand Theft Auto V: Enhanced Edition | ps-store | unsure |  |
| Q18754068@xboxone | Grand Theft Auto V: Enhanced Edition | ms-store | unsure |  |
| Q100984696@xboxone | The Witcher 2: Assassins of Kings Enhanced Edition | ms-store | unsure |  |
| Q107424264@ps4 | Saints Row IV: Re-Elected | ps-store | listed | https://store.playstation.com/en-us/product/UP2047-CUSA01164_00-DIGISAINTSROW4NG |
| Q107424264@ps5 | Saints Row IV: Re-Elected | ps-store | unsure |  |
| Q109708349@xboxone | The Elder Scrolls V: Skyrim Anniversary Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9PBN02CTMRTH |
| Q109708349@xboxseries | The Elder Scrolls V: Skyrim Anniversary Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9PBN02CTMRTH |
| Q109708349@switch2 | The Elder Scrolls V: Skyrim Anniversary Edition | eshop-switch2 | listed | https://www.nintendo.com/us/store/products/the-elder-scrolls-v-skyrim-anniversary-edition-70010000103193-switch-2/ |
| Q111794105@xboxone | Assassin's Creed Valhalla Ragnarök Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9PCJS4XW5LHL |
| Q111794105@xboxseries | Assassin's Creed Valhalla Ragnarök Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9PCJS4XW5LHL |
| Q111794287@xboxone | Assassin's Creed Valhalla Complete Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NP1B2V92QZX |
| Q111794287@xboxseries | Assassin's Creed Valhalla Complete Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NP1B2V92QZX |
| Q111795825@xboxone | Sniper Ghost Warrior Contracts 2 Complete Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9P0V739HZLBK |
| Q111795825@xboxseries | Sniper Ghost Warrior Contracts 2 Complete Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9P0V739HZLBK |
| Q114284709@ps4 | Control: Ultimate Edition | ps-store | listed | https://store.playstation.com/en-us/product/UP4040-PPSA01949_00-CONTROLUEPS50000 |
| Q114284709@xboxone | Control: Ultimate Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9P2WJCRJBMRM |
| Q114284709@switch | Control: Ultimate Edition | eshop-switch | unsure |  |
| Q114284709@ps5 | Control: Ultimate Edition | ps-store | listed | https://store.playstation.com/en-us/product/UP4040-PPSA01949_00-CONTROLUEPS50000 |
| Q114284709@xboxseries | Control: Ultimate Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9P2WJCRJBMRM |
| Q115988027@xboxone | My Friend Peppa Pig - Complete Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NXG60KTG786 |
| Q115988027@xboxseries | My Friend Peppa Pig - Complete Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NXG60KTG786 |
| Q117648010@ps4 | Destroy All Humans 2 – Reprobed: Single Player | ps-store | listed | https://store.playstation.com/en-us/product/UP4389-CUSA36164_00-DAH2REPRODBEDPS4 |
| Q117648010@xboxone | Destroy All Humans 2 – Reprobed: Single Player | ms-store | unsure |  |
| Q118206838@switch | Might & Magic: Clash of Heroes - Definitive Edition | eshop-switch | listed | https://www.nintendo.com/us/store/products/might-and-magic-clash-of-heroes-definitive-edition-switch/ |
| Q118206838@ps4 | Might & Magic: Clash of Heroes - Definitive Edition | ps-store | listed | https://store.playstation.com/en-us/product/UP1482-CUSA32398_00-6604298872024088 |
| Q119858373@xboxone | Raiden IV x MIKADO remix | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NPC29BL574S |
| Q119858373@xboxseries | Raiden IV x MIKADO remix | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NPC29BL574S |
| Q119858373@ps5 | Raiden IV x MIKADO remix | ps-store | listed | https://store.playstation.com/en-us/product/UP1063-PPSA08832_00-RAIDENXMIKADOPS5 |
| Q123173186@xboxseries | Anno 1800 Console Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9PHKWCSZ0SQJ |
| Q131864013@ps4 | Skullgirls: 2nd Encore | ps-store | listed | https://store.playstation.com/en-us/product/UP2032-CUSA01606_00-SG2NDENCORE00000 |
| Q131864013@xboxseries | Skullgirls: 2nd Encore | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9N9796RNVLMB |
| Q131864013@xboxone | Skullgirls: 2nd Encore | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9N9796RNVLMB |
| Q131864013@switch | Skullgirls: 2nd Encore | eshop-switch | listed | https://www.nintendo.com/us/store/products/skullgirls-2nd-encore-switch/ |
| Q133262259@xboxone | Lost Planet: Extreme Condition - Colonies Edition | ms-store | unsure |  |
| Q133262259@xboxseries | Lost Planet: Extreme Condition - Colonies Edition | ms-store | unsure |  |
| Q137920743@ps5 | Grand Theft Auto V: Expanded and Enhanced Edition | ps-store | unsure |  |
| Q137920743@xboxseries | Grand Theft Auto V: Expanded and Enhanced Edition | ms-store | unsure |  |
| Q141482377@xboxone | Tom Clancy's Rainbow Six Siege: Deluxe Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NLJDN4Z1ZVG |
| Q141482377@ps4 | Tom Clancy's Rainbow Six Siege: Deluxe Edition | ps-store | unsure |  |
| Q141482377@ps5 | Tom Clancy's Rainbow Six Siege: Deluxe Edition | ps-store | unsure |  |
| Q141482377@xboxseries | Tom Clancy's Rainbow Six Siege: Deluxe Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9NLJDN4Z1ZVG |
| Q141482378@xboxone | Tom Clancy's Ghost Recon: Wildlands - Year 2 Gold Edition | ms-store | unsure |  |
| Q141482378@ps4 | Tom Clancy's Ghost Recon: Wildlands - Year 2 Gold Edition | ps-store | unsure |  |
| Q141482380@xboxone | Tom Clancy's Ghost Recon: Wildlands - Ultimate Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/C2N9CS4FS1QR |
| Q141482380@ps4 | Tom Clancy's Ghost Recon: Wildlands - Ultimate Edition | ps-store | unsure |  |
| Q141482882@xboxone | Tom Clancy's Ghost Recon: Breakpoint - Deluxe Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9N60PDBXC0MB |
| Q141482882@ps4 | Tom Clancy's Ghost Recon: Breakpoint - Deluxe Edition | ps-store | listed | https://store.playstation.com/en-us/product/UP0001-CUSA14405_00-TGTDLXEDITION000 |
| Q141483389@xboxone | Age of Empires IV: Anniversary Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9PHH1ZWRSZ41 |
| Q141483389@ps5 | Age of Empires IV: Anniversary Edition | ps-store | listed | https://store.playstation.com/en-us/product/UP6312-PPSA25366_00-0950569117932928 |
| Q141483389@xboxseries | Age of Empires IV: Anniversary Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9PHH1ZWRSZ41 |
| Q141484523@ps5 | Warhammer 40,000: Space Marine 2 - 2-Year Anniversary Edition | ps-store | listed | https://store.playstation.com/en-us/product/UP4133-PPSA04452_00-SMARINESIIEDYEA2 |
| Q141484523@xboxseries | Warhammer 40,000: Space Marine 2 - 2-Year Anniversary Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9N6GZJZV4XVH |
| Q141484675@xboxseries | Dome Keeper: Deluxe Edition | ms-store | listed | https://www.xbox.com/en-US/games/store/x/9P8XKV2D5DZ5 |

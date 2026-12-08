# pcplus: whole GOG catalogue, Epic Games Store, Xbox Play Anywhere

Run 2026-12-08 (`python -I -m playable.harvest.pcplus`; method in the harvester's docstring,
`src/playable/harvest/pcplus.py`). Fixes two error classes from eval run 3: PC store gaps (a game sold on GOG or
Epic that the graph said had no PC route) and Xbox Play Anywhere not being modelled.

## Rows written

| file | rows | what |
|---|---|---|
| `sells.csv` | 4,577 | gog 1,897 · epic 1,063 · ms-store-pc 1,617 |
| `runs_on.csv` | 1,674 | `pc`/native: 1,574 Xbox releases sold as Play Anywhere, 63 releases a PC store sells that had no PC platform, 37 GOG compilations |
| `releases.csv` | 99 | 62 new `<QID>@pc` releases (kind `re-release`, works with no PC release before, e.g. Code-Name: Iceman) and 37 GOG compilations `gog:<slug>` |
| `release_of.csv` | 152 | 62 direct, 90 `includes` (the games inside the 37 compilations) |
| `not_listed.csv` | 0 | (a 404 on Epic's content API is not a delisting: see Epic) |
| `gog_matches.csv` | 1,897 | not read by the build: one line per GOG product matched, with GOG's title, date and developers next to ours and what the match rests on |

Shared change (own commit): `data/curated/services.yaml` gained two stores, `epic` (Epic Games Store, pc) and
`ms-store-pc` (Microsoft Store (PC, Xbox Play Anywhere), pc). `docs/expected/08-playable-ids.txt` lists them.

## 1. GOG: the whole catalogue

- 8,553 products in GOG's US catalogue (games and packs, `catalog.gog.com/v1/catalog`); 314 coming-soon and 133
  early-access products skipped.
- **1,897 products matched** (1,860 single games, 37 compilations holding 90 of our games); 722 more matched releases
  that `pcstores` already sells on GOG (left to it, no duplicate row).
- Title match: normalised titles (case, punctuation, a leading "The", roman numerals; GOTY/Gold/Complete/Enhanced/
  Deluxe suffixes may be dropped; "Remastered", "Definitive", "HD", "Remake" never are, so a remaster never lands on
  the original). Then at least one of: original release year within a year of GOG's `releaseDate`, or a shared
  developer/publisher word (Wikidata P178/P123 by SPARQL vs GOG's developers/publishers). 221 title matches failed
  this (a remake or another game with the same name) and were dropped; ties between same-title works are skipped.
- Packs and compilations: GOG's product API (`api.gog.com/v2/games/<id>`, `includesGames`) lists what a pack holds.
  Games sold on their own are matched as their own products; the rest are matched by their own titles. GOG gives all
  games in a classic pack the first game's date, so there the same-title work nearest that date wins (within 10 years,
  never newer than the GOG product): "Alone in the Dark 1" in the trilogy is the 1992 game, not the 2008 or 2024 ones.
  DLC, upgrades, soundtracks and artbooks inside packs are ignored.
- `from` is GOG's `storeReleaseDate` (the day the product went on sale at GOG); `source` is the product page.

## 2. Epic Games Store

- Wikidata items with an Epic Games Store ID (P6278): 4,900; ours (work or release keys): 1,802.
- Checked on Epic's store-content API (the store page itself answers bots with a Cloudflare challenge): **899 live
  with an offer**. That API only serves pages from Epic's older CMS; newer slugs (with a hex suffix such as
  `a-way-out-635680`) answer 404 although the game is on sale, so a 404 is not treated as a delisting. For those the
  Wayback Machine's latest capture of `store.epicgames.com/en-US/p/<slug>` decides: a 200 captured in 2026 gives
  **164 more** rows (source = the snapshot URL); 725 have no such capture (redirected, captured as a Cloudflare 403,
  or only older captures) and get no row. 14 works not released yet (a coming-soon page) get no row.
- **1,063 Epic listings** in all. `from` is empty: neither source gives the day the game came to Epic.

## 3. Xbox Play Anywhere

- Every Microsoft Store listing other harvesters recorded (5,357 ms-store rows, 3,759 products) was looked up on
  `displaycatalog.mp.microsoft.com`. **1,061 products** carry Microsoft's `XPA` attribute (the flag behind the Play
  Anywhere badge) and can be bought for `Windows.Desktop` as well as `Windows.Xbox`; 14 more have XPA without a
  Desktop purchase and get nothing.
- For each of their ms-store rows: the Xbox release gets `RUNS_ON pc {mode: native}` (1,574 releases) and the new
  store `ms-store-pc` sells it (1,617 rows, `until` copied from the Xbox listing). Only these rows put the Microsoft
  Store on PC. `ms-store` itself stays Xbox-only (`platforms` and `sells_for`), because 194 of its rows sit on
  multi-platform QID releases that also run on PC: adding `pc` to it would have made all of those (mostly not Play
  Anywhere, e.g. Alone in the Dark 2024) PC routes. Checked on the test store: no store but steam, gog, epic and
  ms-store-pc is ON pc, so no `buy` route on PC goes through `ms-store`.
- Dates: when the PC side began is not in the catalogue. A listing first dated on or after Play Anywhere's launch
  (2016-09-13) for a game from 2013 on keeps the Xbox listing's date (these ship the Windows package at launch:
  Gears of War 4, Forza Horizon 4). The other 222 rows (backward-compatible classics such as Conker: Live and
  Reloaded and Morrowind, whose Windows package Microsoft added later, and late ports) get only the day we checked,
  flagged `from_is_harvest_day`.
- Two products are left out because the ms-store row they come from names the wrong game
  (`data/sources/fixes2/sells.csv`, not edited): `BZSWRLXJM182` "STAR WARS Battlefront" listed 2018-04-23 is the
  2004 game, not Q54862 (2015); `BPV56ZX2B8PJ` "Star Wars Battlefront II" listed 2018-04-23 is the 2005 game, not
  Q29154231 (2017). Both rows should be reassigned or removed there.
- Side effect, checked: an Xbox release with `RUNS_ON pc` also lets a Game Pass offer on it count on PC. Of the
  1,574 releases, 311 have a live Game Pass offer; for all but the two Battlefront rows above (now excluded) the
  same work already has a PC Game Pass or `@pc` offer, so no subscription route appears that was not there.

## Spot checks (by hand, against the source)

GOG (25 random new matches, seed 7, plus the four from eval run 3): all 29 right. Neversong (2020, Atmos Games),
The Legend of Heroes: Trails through Daybreak (pack; the 2021 game, GOG lists the 2024 English release), Pharaoh +
Cleopatra -> Pharaoh (1999), Sense: A Cyberpunk Ghost Story, Sleeping Dogs: Definitive Edition (its own 2014 item),
Ad Infinitum, art of rally, Shard of Spring (1986/GOG 1987, SSI), Secret Files: Sam Peters, Port Royale 2, Wingspan
(the 2020 Monster Couch game), Stray Gods, Songbringer, Dungeons & Dragons: Dark Sun Series -> Shattered Lands +
Wake of the Ravager (compilation), Sovereign Syndicate, Banished, Anima: Gate of Memories I & II Remaster, Giants:
Citizen Kabuto, Stasis, Anna's Quest, Little Big Workshop, Gex (1994 3DO game; GOG sells the 1996 PC version),
Stonekeep, Yesterday Origins, Dungeons 2; Diablo + Hellfire -> Diablo (Q220960), Codename: ICEMAN -> Q2168378,
Alone in the Dark: The Trilogy 1+2+3 -> the 1992, 1993 and 1995 games, Alone in the Dark (2024) -> Q113510585.

Epic (15): Beasts of Maravilla Island, Northgard, Blast Brigade, Farming Simulator 19, Control (Ultimate Edition item),
SpongeBob SquarePants: The Cosmic Shake, Road 96: Mile 0, Ghostbusters: Spirits Unleashed (content API, offer
present); A Whisper of Fall: Jinyiwei, Dragon Age: Origins (the Ultimate Edition page), Tintin Reporter - Cigars of
the Pharaoh, The Shapeshifting Detective, King's Bounty: The Legend, Life Is Feudal: MMO (2026 Wayback captures,
pages live). No Law (2027) was a coming-soon page: that check is why unreleased works now get no row. Kingdom Hearts
HD 1.5 + 2.5 ReMIX: live with an offer.

Xbox Play Anywhere (15, catalogue attributes read for each): PowerWash Simulator, Thronefall, PAC-MAN MUSEUM+, Active
Matter, Forza Motorsport, War Thunder, FINAL FANTASY III (pixel remaster), Day of the Tentacle Remastered, Tempopo,
Mega Mall Story, Warhammer 40,000: Rogue Trader, ACA NEOGEO BLAZING STAR, Echo Weaver, Archvale, PowerWash
Simulator 2: all `XPA` with a Desktop package. Halo 5: Guardians (no XPA flag) stays console-only.

## Known errors and gaps

- Kingdom Hearts HD 1.5 + 2.5 ReMIX: the Epic row is on release `Q28693467`, which has no RELEASE_OF (its contents
  are a Wikidata gap, `data/sources/compilations/wikidata_gaps.csv`), so no work reaches it yet; the CLI title search
  finds the PS Plus entry `local:kingdom-hearts-hd-1-5-2-5-remix` instead. The Steam row from `pcstores` has the same
  problem. The fix belongs to the compilations source (contents, or linking the local entry). 15 of these rows sit
  on such orphan releases (8 gog, 5 ms-store-pc, 2 epic).
- Epic: 725 IDs unsettled (no recent Wayback capture). Epic listings for works without a P6278 are not harvested.
- GOG: the US catalogue only; products whose title differs from ours beyond normalisation (subtitles, localised
  names) are missed (221 rejected on year/developer, ~560 packs whose contents matched nothing).
- Play Anywhere rows inherit any wrong game in the ms-store row they come from (two found and excluded above).
- The new `<QID>@pc` releases are kind `re-release` with GOG's store year: the original PC release date is not known
  from these sources.

Tests: `.venv/Scripts/python -I -m pytest -q tests` passes with these rows in place.

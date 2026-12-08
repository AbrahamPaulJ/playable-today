# handfix: small corrections found while integrating (Dec 8)

- `release_of.csv`: Kingdom Hearts HD 1.5 + 2.5 ReMIX (Q28693467) had no contents in Wikidata
  (`compilations/wikidata_gaps.csv`), so its PS4, PC (Steam, Epic) and Switch listings reached no game. Added the four
  playable games it contains (Kingdom Hearts Final Mix, Re:Chain of Memories, II Final Mix, Birth by Sleep Final Mix),
  per its Wikipedia article. 358/2 Days and Re:coded are included only as cutscene films, so they are left out.
- Edited in place (wrong game, found by the pcplus agent), product ids from the store URLs:
  - `msstore/sells.csv`: BZSWRLXJM182 is Star Wars: Battlefront (2004, Q54859), was mapped to the 2015 game Q54862.
  - `fixes2/sells.csv`: BPV56ZX2B8PJ is Star Wars: Battlefront II (2005, Q54865), was mapped to the 2017 game Q29154231.
- `sells.csv`: Disney Classic Games on PC. Steam sells the 2019 collection (app 1126190, 2019-10-29) and, from
  2021-11-23, the pack that adds The Jungle Book and the SNES Aladdin (app 1636800); GOG sells the full collection from
  2022-01-14 (its storeReleaseDate in GOG's catalogue). The PC release existed in the graph but no store sold it.

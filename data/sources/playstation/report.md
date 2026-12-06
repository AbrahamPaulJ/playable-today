# PlayStation harvest report

Generated 2026-12-06 by `python -I -m playable.harvest.playstation`.

## Sources
- https://en.wikipedia.org/w/index.php?title=List_of_downloadable_PlayStation_2_games&oldid=1387344787
- https://en.wikipedia.org/w/index.php?title=List_of_downloadable_PlayStation_games_(North_America)&oldid=1384131667
- https://en.wikipedia.org/w/index.php?title=List_of_downloadable_PlayStation_games_(PAL_region)&oldid=1389893524
- https://en.wikipedia.org/w/index.php?title=List_of_downloadable_PlayStation_Portable_games&oldid=1374465186
- https://blog.playstation.com/tag/playstation-plus/feed/ (pages 1-15, full post text; launch line-up https://blog.playstation.com/2022/05/16/20220516-psplus/)

## Must-pass checks
- [x] >= 3 PS2 classics with a ps4 release, ps5 via the ps5-plays-ps4 rule (78 found; e.g. Bully, Dark Cloud, Grand Theft Auto III, Grand Theft Auto: San Andreas, Grand Theft Auto: Vice City, Jak and Daxter: The Precursor Legacy)
- [x] >= 1 PS3 streaming-only title (32 found; e.g. Asura's Wrath, Castlevania: Lords of Shadow, Castlevania: Lords of Shadow 2, Crash Commando, Demon's Souls)

## Rows read
- blog Classics entries read: 150
- blog classics matched to listed titles: 51
- blog posts dated by stated availability: 23
- blog posts with a Classics section: 23
- launch line-up entries: 57
- offers added from blog only: 15
- offers without a start date: 34
- ps1 PAL rows merged into NA rows: 15
- ps1-na rows read: 288
- ps1-pal rows read: 297
- ps2 rows read: 376
- psp rows read: 598
- work: resolved via '<title> (video game)' after a non-game link: 8

## Rows written
- works.csv: 188
- releases.csv: 190
- release_of.csv: 190
- runs_on.csv: 363
- sells.csv: 152
- offers.csv: 147

## Rows skipped / fallbacks, by reason
- blog: PS4-native or PS VR2 entry (not a classic emulation): 43
- blog: classic not matched to exactly one listed title: 19
- ps1-na: not released on PS4/PS5: 232
- ps1-pal: PS4/PS5 cell has no parseable date: 1
- ps1-pal: not released on PS4/PS5: 281
- ps2: PS3-only classic (no PS4/PS5 release): 298
- ps3 streaming: no Wikidata game item with platform PS3 for the title: 3
- ps3 streaming: work already listed as a classic (kept both): 2
- psp: not released on PS4/PS5: 575
- psp: row has too few cells: 1
- sells: delisted from the PS Store, delisting date unknown (no sells row): 3
- sells: release was a pre-order bonus only (no sells row): 1
- work: link is to a section, used local: key: 4
- work: linked item is not a video game item, used local: key: 4
- work: linked page has no Wikidata item, used wp: key: 1

## Modelling notes
- `emu:ps-store:<work>` is one emulated product per classic: sold on the PS Store and, where the source says so, in the PS Plus Premium Classics catalogue. runs_on ps4 (and ps5 where the list gives a PS5 date; PS1/PSP PS4 and PS5 versions are bundled); otherwise PS5 reaches it through the `plays` rule.
- PS3 titles: `stream:psplus-premium:<work>`, runs_on mode **stream** on ps4, ps5 and pc (source: the May 16 2022 PlayStation.Blog post says PS3 games stream to PS4, PS5 and PC). `stream` is a new runs_on mode value; the builder should render it as "streaming (PS Plus Premium)".
- PS2 dagger rows give no addition date; the date comes from a matching PlayStation.Blog Classics entry when one exists, else `from` is empty.
- PS1/PSP offers: a PS4/PS5 date cell that cites a PS Plus Premium / Classics / Game Catalog source, or an exact-title match in a blog Classics section. Offer `from` is the PS4 release date or the post's stated availability date (else its publication date).
- Removals from the Classics catalogue are not tracked (`until` empty). Delisted store items (red cells) get no sells row because the delisting date is unknown; their runs_on rows stay (owners can still play).
- PS3-only PS2 classics (PS3 store) are out of scope and skipped.
- Linked items that are not video-game items (P31 seen: {'Q7058673': 3, 'Q210167': 1}) use a local: key.

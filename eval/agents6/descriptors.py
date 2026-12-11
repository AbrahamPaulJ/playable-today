"""Wording for the drawn list games: (title as asked, first-release year, original platform(s), source).

Drafted by draft_descriptors.py from Wikidata (sources/wikidata.json: label, P577 with platform qualifiers,
P400) and the English Wikipedia lead (sources/enwiki.json, with revision ids), then reviewed entry by entry against
those sources (46 of 82 corrected) before the questions were built; where neither has the game, the VGHF row. Not from our graph.
Run 5's rules: platforms of the first release year; one item for every version is named as the game."""

DESCRIPTORS = {
    # --- l01 (ps5) ---
    'Q2530723': ('Metroid', 1986, 'Famicom Disk System and NES', 'enwiki lead: 1986, Famicom Disk System in Japan, NES 1987; VGHF row is the 2004 GBA Classic NES Series release, the QID is the game'),
    'Q6581169': ('The Lord of the Rings: The Third Age', 2004, 'Game Boy Advance', 'enwiki rev 1373041335; Wikidata P577 2004'),
    'Q127527181': ('Soldier of Fortune: Platinum Edition', 2001, 'Windows', 'VGHF row (Historical games, 2001); no enwiki article for the edition'),
    'Q16259467': ('Elite Warriors: Vietnam', 2005, 'Windows', 'enwiki rev 1360548368; Wikidata P577 2005'),
    'Q3797547': ('Inca', 1992, 'DOS', 'enwiki lead: 1992 for MS-DOS; CD-i and Mac versions followed'),
    'Q327594': ('Final Fantasy XII', 2006, 'PlayStation 2', 'enwiki lead: PlayStation 2, March 2006 (later remaster not the original)'),
    'Q2963395': ('Chicken Run', 2000, 'PlayStation, Dreamcast, Windows and Game Boy Color', 'enwiki lead: based on the 2000 film; Game Boy Color version named in the lead'),
    'Q3930487': ('Rats!', 1998, 'Game Boy and Game Boy Color', 'enwiki rev 1283562853; Wikidata P577 1998'),
    # --- l02 (xsx-ultimate) ---
    'Q56688277': ('NFL 2K3', 2002, 'PlayStation 2, Xbox and GameCube', 'enwiki lead: 2002, PS2, Xbox and GameCube'),
    'Q7489029': ('Shantae', 2002, 'Game Boy Color', 'enwiki rev 1380792827; Wikidata P577 2002'),
    'Q1071749': ('The King of Fighters 2003', 2003, 'Neo Geo arcade and home systems', 'enwiki lead: 2003, Neo Geo arcade and home platforms'),
    'Q840547': ('Gurumin: A Monstrous Adventure', 2004, 'Windows', 'enwiki lead: 2004, Nihon Falcom (PSP and 3DS versions later)'),
    'Q126185436': ('Jack Nicklaus Golf', 1991, 'Amiga', 'Wikidata P577 1991 Amiga; no enwiki article (VGHF row is Game Boy 1992)'),
    # --- l03 (pc) ---
    'Q7885948': ('Game & Watch Gallery 3', 1999, 'Game Boy Color', 'enwiki lead: 1999, Game Boy Color'),
    'Q755186': ('Doom II', 1994, 'DOS', 'enwiki lead: 1994 for MS-DOS (VGHF row is the 2002 GBA port; the QID is the game)'),
    'Q2569809': ('Spyro: Attack of the Rhynocs', 2003, 'Game Boy Advance', 'enwiki rev 1368758136; Wikidata P577 2003'),
    'Q577926': ('Earthworm Jim 2', 1995, 'Sega Genesis and Super NES', 'enwiki lead: 1995 (VGHF row is the 2002 GBA port)'),
    'Q150294': ('Mortal Kombat', 1992, 'arcade', 'enwiki lead: 1992 for arcades (VGHF row is the 1993 Game Boy port)'),
    # --- l04 (ps5-premium) ---
    'Q3530595': ('Jinxter', 1987, '8-bit and 16-bit home computers (Amiga, Atari ST, Commodore 64 and others)', 'enwiki lead: 1987, 8-bit and 16-bit home computers'),
    'Q3154355': ('Iridion 3D', 2001, 'Game Boy Advance and Windows', 'enwiki rev 1377121296; Wikidata P577 2001'),
    'Q2907887': ('SpongeBob SquarePants: Creature from the Krusty Krab', 2006, 'PlayStation 2, GameCube, Wii, Windows, Game Boy Advance and Nintendo DS', 'enwiki lead: 2006, the listed platforms'),
    'Q2196385': ('G.I. Joe: A Real American Hero', 1985, 'Apple II and Commodore 64', 'enwiki lead: 1985, Epyx, Apple II and C64'),
    'Q995874': ('Fallout Tactics: Brotherhood of Steel', 2001, 'Windows', 'enwiki rev 1364798150; Wikidata P577 2001'),
    'Q1191215': ('Tales of Phantasia', 1995, 'Super Famicom (Japan only)', 'enwiki lead: 1995, Super Famicom, Japan only (VGHF row is the 2003 GBA port)'),
    'Q179247': ('The Secret of Monkey Island', 1990, 'DOS, Amiga and Atari ST', 'enwiki lead: 1990, Lucasfilm Games (Windows only via the 2009 remaster)'),
    # --- l05 (switch2-exp) ---
    'Q115805561': ('Chase H.Q.: Secret Police', 1999, 'Game Boy Color', 'enwiki rev 1382238736; Wikidata P577 1999'),
    'Q427050': ('Witchaven', 1995, 'DOS', 'enwiki lead: 1995, Capstone Software'),
    'Q2721014': ('Brutal Sports Football', 1993, 'Amiga', 'enwiki lead: 1993, originally for the Amiga'),
    'Q5268358': ("Dexter's Laboratory: Deesaster Strikes!", 2001, 'Game Boy Advance', 'enwiki rev 1371482452; Wikidata P577 2001'),
    'Q2590391': ('Lunar Lander', 1979, 'arcade', 'enwiki rev 1385483970; Wikidata P577 1979'),
    # --- l06 (switch-exp) ---
    'Q2374': ("Sid Meier's Civilization III", 2001, 'Windows', 'enwiki lead: 2001 (Mac 2002); VGHF title'),
    'Q387425': ('Jeremy McGrath Supercross 2000', 2000, 'Nintendo 64, PlayStation, Dreamcast and Game Boy Color', 'enwiki lead: Acclaim, 2000; VGHF row Game Boy Color 2000'),
    'Q58864649': ('Rhino Rumble', 2002, 'Game Boy Color', 'enwiki lead: a 2002 game for the Game Boy Color'),
    'Q1545555': ('Golden Sun', 2001, 'Game Boy Advance', 'enwiki rev 1381633059; Wikidata P577 2001'),
    'Q307273': ('GrimGrimoire', 2007, 'PlayStation 2', 'enwiki lead: 2007, PlayStation 2'),
    'Q970101': ('Soccer Kid', 1993, 'Amiga', 'enwiki lead: 1993, Krisalis, Amiga (VGHF row is the 2002 GBA port)'),
    'Q104879589': ('Stealth Mission', 1988, 'Commodore 64', 'enwiki rev 1314080957; VGHF row year; platform from VGHF sheet'),
    'Q127272439': ('Harry Potter and the Prisoner of Azkaban', 2004, 'Game Boy Advance', 'Wikidata P577 2004'),
    # --- l07 (switch-nso) ---
    'Q528310': ('Shogun: Total War', 2000, 'Windows', 'enwiki rev 1383717131; Wikidata P577 2000'),
    'Q3492568': ('Space Empires III', 1997, 'Windows', 'enwiki rev 1369850796; Wikidata P577 1997'),
    'Q7748782': ('The Lost World: Jurassic Park', 1997, 'Game Boy', 'enwiki rev 1382326102; Wikidata P577 1997'),
    'Q108742583': ('Crypto Cube', 1983, 'Commodore 64', 'VGHF row year; platform from VGHF sheet'),
    'Q1067771': ('Shin Megami Tensei III: Nocturne', 2003, 'PlayStation 2', 'enwiki rev 1384346401; Wikidata P577 2003'),
    'Q5514768': ('GT Advance 2: Rally Racing', 2001, 'Game Boy Advance', 'enwiki rev 1375396753; Wikidata P577 2001'),
    'Q115325093': ("Jim Henson's Muppets", 2000, 'Game Boy Color', 'enwiki lead: a 2000 platform game for Game Boy Color'),
    'Q2043898': ('Gangsters: Organized Crime', 1998, 'Windows', 'enwiki rev 1348321414; Wikidata P577 1998'),
    # --- l08 (switch2-exp) ---
    'Q3071624': ('Fight Fever', 1994, 'Neo Geo arcade (MVS)', 'enwiki lead: 1994, Neo Geo MVS arcade'),
    'Q1141140': ("Little Big Adventure (in North America: Relentless: Twinsen's Adventure)", 1994, 'DOS', 'enwiki lead: 1994, Adeline Software; VGHF title is the North American one'),
    'Q1313985': ('Harvest Moon: Friends of Mineral Town', 2003, 'Game Boy Advance', 'enwiki lead: Game Boy Advance, 2003'),
    'Q11184764': ('Sub Rebellion', 2002, 'PlayStation 2', 'enwiki rev 1361792281; Wikidata P577 2002'),
    'Q1881315': ('MDK', 1997, 'Windows', 'enwiki lead: 1997 for Windows, then Mac OS and PlayStation'),
    'Q2588591': ('Myst III: Exile', 2001, 'Windows and Mac OS', 'enwiki lead: 2001 (PS2 and Xbox versions 2002)'),
    'Q5152196': ('Commander Keen in Keen Dreams', 1991, 'DOS', 'enwiki lead: 1991 for DOS, Softdisk'),
    # --- l09 (ps5) ---
    'Q2034580': ('Side Pocket', 1986, 'arcade', 'enwiki lead: 1986, Data East, arcades'),
    'Q840742': ('Brain Challenge', 2007, 'mobile phones', 'enwiki lead: Gameloft, developed for mobile phones and iPod, consoles later'),
    'Q3494256': ('NHL 07', 2006, 'PlayStation 2, Xbox, Xbox 360, PSP and Windows', 'enwiki lead: 2006'),
    'Q15301576': ('Frontline: Fields of Thunder', 2007, 'Windows', 'VGHF row year'),
    'Q4907850': ("Bill & Ted's Excellent Game Boy Adventure: A Bogus Journey!", 1991, 'Game Boy', 'enwiki rev 1242881946; Wikidata P577 1991'),
    'Q107138227': ('Airforce Delta Storm', 2002, 'Game Boy Advance', 'Wikidata P577 2002'),
    'Q11443252': ('Mercenary Force', 1990, 'Game Boy', 'enwiki rev 1376148851; Wikidata P577 1990'),
    'Q1159321': ("Cosmo's Cosmic Adventure", 1992, 'DOS', 'enwiki lead: Apogee Software, 1992'),
    # --- l10 (pc-gamepass) ---
    'Q102181842': ('Tom and Jerry in Infurnal Escape', 2003, 'Game Boy Advance', 'enwiki rev 1354032358; Wikidata P577 2003'),
    'Q1758447': ('Mario Golf', 1999, 'Nintendo 64', 'enwiki rev 1379585161; Wikidata P577 1999'),
    'Q55587341': ('The Games: Summer Edition', 1988, 'home computers (Commodore 64, Amiga, Amstrad CPC, Apple II and others)', 'Wikidata P577 1988; no enwiki article'),
    'Q124070752': ('Ride! Carnival Tycoon', 2007, 'Windows', 'Wikidata P577 2007'),
    'Q97824737': ('4-in-1 Fun Pak', 1992, 'Game Boy', 'Wikidata P577 1992; VGHF title'),
    'Q4139384': ('The I of the Dragon', 2002, 'Windows', "enwiki lead: Primal Software; VGHF year 2002 (Wikidata's 2004 is a later release)"),
    'Q1974823': ('Zoop', 1995, 'Sega Genesis, Super NES, Game Boy, PlayStation and other systems', 'enwiki lead: 1995, many platforms'),
    # --- l11 (pc) ---
    'Q6015122': ('Incoming Forces', 2002, 'Windows', 'enwiki rev 1360478146; Wikidata P577 2002'),
    'Q794367': ('Beyond Good & Evil', 2003, 'Windows, Nintendo GameCube, PlayStation 2 and Xbox', 'enwiki rev 1388491251; Wikidata P577 2003'),
    'Q2034425': ('Pokémon Stadium', 1999, 'Nintendo 64', 'enwiki rev 1386767111; Wikidata P577 1999'),
    'Q2617932': ('Duke Nukem Advance', 2002, 'Game Boy Advance', 'enwiki rev 1376453970; Wikidata P577 2002'),
    'Q3933909': ('Revelations: The Demon Slayer', 1992, 'Game Boy (Japan; Game Boy Color in North America, 1999)', 'enwiki lead: Last Bible, Game Boy 1992 in Japan; VGHF row is the 1999 GBC release'),
    'Q97714389': ('The Jetsons: Robot Panic', 1992, 'Game Boy', 'Wikidata P577 1992'),
    # --- l12 (switch-nso) ---
    'Q1424444': ('Paradroid', 1985, 'Commodore 64', 'enwiki lead: a Commodore 64 game, Hewson, 1985'),
    'Q5226564': ('Dash of Destruction', 2008, 'Xbox 360', 'enwiki rev 1363473898; Wikidata P577 2008'),
    'Q1571727': ('International Track & Field 2000', 1999, 'PlayStation', 'enwiki lead: PlayStation 1999, Nintendo 64 2000 (VGHF row is the GBC game)'),
    'Q2358727': ('Dragon: The Bruce Lee Story', 1994, 'Sega Genesis and Super NES', 'Wikidata P577 1994; enwiki: Virgin, Genesis first'),
    'Q2579468': ('Crystal Mines II', 1992, 'Atari Lynx', 'enwiki rev 1380303816; Wikidata P577 1992'),
    'Q2641836': ('Marathon 2: Durandal', 1995, 'Classic Mac OS', 'enwiki lead: Bungie, November 24, 1995 (Windows 1996)'),
    'Q1150685': ('Sonic Riders: Zero Gravity', 2008, 'PlayStation 2 and Wii', 'enwiki lead: 2008, PS2 and Wii'),
    'Q96583239': ("MTV Sports: T.J. Lavin's Ultimate BMX", 2000, 'Game Boy Color', 'Wikidata P577 2000'),
}

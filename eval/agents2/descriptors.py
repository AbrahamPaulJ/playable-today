"""Hand-written wording for the drawn "today" games: (title as asked, first-release year, original platform(s), source).

Written after the draw and before any model or the graph answered, from Wikidata (sources/wikidata.json: label,
earliest P577 and its platform qualifiers, P400) and the English Wikipedia article where Wikidata was thin. Not from
our graph. Where the drawn QID is one platform's version (Wikidata keeps a separate item for it), the question names
that version (PLAN.md, "Same game").
"""

DESCRIPTORS = {
    "Q65040612": ("Barrage", 1998, "Windows", "Wikidata P577 1998-09-30, P400 Windows; enwiki Barrage (video game)"),
    "Q111802605": ("Bowling", 1999, "PlayStation", "Wikidata P577 1999-11-18, P400 PlayStation; enwiki Bowling (1999 video game)"),
    "Q2273753": ("Kirby's Dream Land 2", 1995, "Game Boy", "Wikidata P577 1995-03-21; enwiki"),
    "Q5505253": ("Frogger: Ancient Shadow", 2005, "PlayStation 2, Xbox and GameCube", "Wikidata P577 2005-09-27, P400"),
    "Q3026640": ("Dick Vitale's 'Awesome, Baby!' College Hoops", 1994, "Sega Genesis", "Wikidata P577 1994, P400 Mega Drive"),
    "Q796916": ("Brothers in Arms: Road to Hill 30", 2005, "Xbox, PlayStation 2 and Windows",
                "Wikidata P577 2005-03-01; Wii port 2008 not counted as original"),
    "Q116179311": ("Baldur's Gate: Dark Alliance (Game Boy Advance version)", 2004, "Game Boy Advance",
                   "Wikidata item is the GBA version only ('2004 video game for Game Boy Advance')"),
    "Q2291309": ("Castlevania: Aria of Sorrow", 2003, "Game Boy Advance", "Wikidata P577 2003-05-06; enwiki"),
    "Q63120678": (".hack//G.U. Vol. 3//Redemption", 2007, "PlayStation 2", "Wikidata P577 2007-01-18, P400 PS2"),
    "Q1970781": ("Jagged Alliance", 1995, "MS-DOS", "Wikidata P577 1995; enwiki: MS-DOS 1995 (DS port 2008)"),
    "Q11313808": ("Super Bust-A-Move 2", 2002, "PlayStation 2", "Wikidata (Super Puzzle Bobble 2) P577 2002-09, P400 PS2"),
    "Q943546": ("Spyro: A Hero's Tail", 2004, "PlayStation 2, Xbox and GameCube", "Wikidata P577 2004-11, P400"),
    "Q2078596": ("The Legend of Zelda: Oracle of Ages", 2001, "Game Boy Color", "Wikidata P577 2001-02-27; enwiki"),
    "Q953855": ("Def Jam Vendetta", 2003, "PlayStation 2 and GameCube", "Wikidata P577 2003-03-31/04-01, P400"),
    "Q693311": ("Rez", 2001, "Dreamcast and PlayStation 2", "Wikidata P577 2001-11-22; enwiki"),
    "Q3985728": ("Astyanax", 1989, "arcade and NES",
                 "Wikidata P577 1989-11 arcade, 1989-12-21 Famicom; enwiki The Astyanax"),
    "Q2191592": ("Championship Wrestling", 1986, "Commodore 64", "Wikidata P577 1986, P400 incl. C64; enwiki (Epyx)"),
    "Q134695270": ("Mr. TNT", 1983, "Commodore 64", "Wikidata description '1983 video game', P400 incl. C64; VGHF C64 sheet"),
    "Q7353296": ("Robopon Sun Version", 1998, "Game Boy Color",
                 "Wikidata P577 1998-12-04 (Japan), P400 Game Boy Color; enwiki Robopon Sun, Star, and Moon Versions"),
    "Q457957": ("Impossible Mission", 1984, "Commodore 64", "Wikidata P577 1984; enwiki (Epyx, C64)"),
    "Q5229396": ("Dave Mirra Freestyle BMX", 2000, "PlayStation", "Wikidata P577 2000-09-26; enwiki: PlayStation first"),
    "Q1264434": ("Duke Nukem II", 1993, "MS-DOS", "Wikidata P577 1993-12-03; enwiki"),
    "Q588710": ("Theme Hospital", 1997, "MS-DOS and Windows", "Wikidata P577 1997-03-31; enwiki"),
    "Q2431467": ("Turok: Dinosaur Hunter", 1997, "Nintendo 64", "Wikidata P577 1997-03-04 N64; enwiki"),
    "Q4675292": ("Acrobatic Dog-Fight", 1984, "arcade", "Wikidata P577 1984, P400 arcade (VGHF/MobyGames year 1985)"),
    "Q3282014": ("Ms. Pac-Man Maze Madness", 2000, "PlayStation and Nintendo 64", "Wikidata P577 2000-09-08, 2000-11-13 N64"),
    "Q1974580": ("Disney's The Jungle Book", 1994, "Sega Genesis, Super NES, NES, Game Boy, Game Gear and Master System",
                 "Wikidata P577 1994 SNES/NES (Virgin Interactive game; one item for every version)"),
    "Q610968": ("Mario Bros.", 1983, "arcade", "enwiki Mario Bros.: 1983 arcade (VGHF row is the GBA re-release; the QID "
                "is the game)"),
    "Q1970425": ("Virtua Cop", 1994, "arcade", "Wikidata P577 1994-09 arcade (Model 2), Saturn 1995"),
    "Q5259105": ("Dennis the Menace", 1993, "Super NES and Game Boy", "Wikidata P577 1993-11 SNES; VGHF Game Boy sheet"),
}

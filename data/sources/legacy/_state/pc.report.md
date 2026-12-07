## Part 2: dated Steam / GOG delistings

Input: `data/sources/pcstores/sells.csv` rows whose `until` is the pcstores check day (2026-12-07): 218.

- delistedgames.com (WordPress REST search; the entry title must equal the release, work or Steam store name; the latest dated delisting that names Steam / GOG, with no later relisting there).
- No Wayback Machine bound: tried and dropped. Captures of a Steam page keep a purchase block after the game is delisted (packages and bundles that include it): the Sonic CD page (app 200940, delisted 2022-05-20) shows one in captures from February-March 2026, so 'price on the page' would date its delisting four years late. Rows with no delistedgames.com date keep pcstores.py's check day (flagged as a harvest day by build.py), i.e. 'gone by 2026-12-07'.
- `from` = the Steam store's own release date (appdetails, as pcstores.py) when known.

| count | what |
|---|---|
| 63 | dated by delistedgames.com |
| 155 | no date found (pcstores row kept: until = its check day, flagged as harvest day) |

| store | release | title | how | until | evidence |
|---|---|---|---|---|---|
| steam | Q105104043 | Missile Command: Recharged | delistedgames | 2022-10-28 | https://delistedgames.com/missile-command-recharged/ |
| steam | Q123108131 | Wings! - Remastered Edition | delistedgames | 2023-12-22 | https://delistedgames.com/wings-remastered-edition/ |
| steam | Q138341511 | ClassiCube | delistedgames | 2023-03-08 | https://delistedgames.com/classicube/ |
| steam | Q3808216 | Jet Set Radio HD | delistedgames | 2025-01-26 | https://delistedgames.com/jet-set-radio/ |
| steam | Q17042687 | Pac-Man Museum | delistedgames | 2020-07-09 | https://delistedgames.com/pac-man-museum/ |
| steam | Q1989077 | Grand Theft Auto: Episodes from Liberty City | delistedgames | 2020-03-19 | https://delistedgames.com/grand-theft-auto-episodes-from-liberty-city/ |
| steam | Q4039657 | Grand Theft Auto IV: Complete Edition | delistedgames | 2020-01-10 | https://delistedgames.com/grand-theft-auto-iv/ |
| steam | Q37123@pc | Sonic the Hedgehog | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-the-hedgehog/ |
| steam | Q1470515@pc | Jet Set Radio | delistedgames | 2025-01-26 | https://delistedgames.com/jet-set-radio/ |
| steam | Q35627@pc | Sonic the Hedgehog 2 | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-the-hedgehog-2/ |
| steam | Q40166@pc | Assassin's Creed III | delistedgames | 2019-03-29 | https://delistedgames.com/assassins-creed-iii/ |
| steam | Q40177@pc | Sonic & Knuckles | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-knuckles/ |
| steam | Q94671@pc | Grand Theft Auto: Vice City | delistedgames | 2021-10-13 | https://delistedgames.com/grand-theft-auto-vice-city/ |
| steam | Q134138@pc | The Lion King | delistedgames | 2019-06-14 | https://delistedgames.com/disneys-the-lion-king/ |
| steam | Q149106@pc | Grand Theft Auto III | delistedgames | 2021-10-13 | https://delistedgames.com/grand-theft-auto-iii/ |
| steam | Q203310@pc | Doom 3 | delistedgames | 2022-08-10 | https://delistedgames.com/doom-3/ |
| gog | Q579105@pc | The Suffering | delistedgames | 2024-09-01 | https://delistedgames.com/the-suffering/ |
| steam | Q579708@pc | Sonic the Hedgehog CD | delistedgames | 2022-05-20 | https://delistedgames.com/sonic-cd/ |
| steam | Q604461@pc | Dark Void | delistedgames | 2024-05-08 | https://delistedgames.com/dark-void/ |
| steam | Q627877@pc | Unreal Tournament | delistedgames | 2022-12-14 | https://delistedgames.com/unreal-tournament-game-of-the-year-edition/ |
| steam | Q755186@pc | Doom II | delistedgames | 2024-08-08 | https://delistedgames.com/doom-ii/ |
| gog | Q755186@pc | Doom II | delistedgames | 2024-08-08 | https://delistedgames.com/doom-ii/ |
| steam | Q861203@pc | BloodRayne 2 | delistedgames | 2020-11-20 | https://delistedgames.com/bloodrayne-2/ |
| steam | Q892286@pc | Bone: Out from Boneville | delistedgames | 2019-05-23 | https://delistedgames.com/bone-out-from-boneville/ |
| gog | Q936008@pc | Republic: The Revolution | delistedgames | 2011-01-10 | https://delistedgames.com/republic-the-revolution/ |
| steam | Q940775@pc | Kingdoms of Amalur: Reckoning | delistedgames | 2020-07-09 | https://delistedgames.com/kingdoms-of-amalur-reckoning/ |
| steam | Q962443@pc | Spec Ops: The Line | delistedgames | 2024-01-29 | https://delistedgames.com/spec-ops-the-line/ |
| steam | Q973159@pc | Fable III | delistedgames | 2013-12-05 | https://delistedgames.com/fable-iii/ |
| steam | Q1130980@pc | Sam & Max Save the World | delistedgames | 2020-11-09 | https://delistedgames.com/sam-max-save-the-world/ |
| steam | Q1140712@pc | Resident Evil: Operation Raccoon City | delistedgames | 2021-11-09 | https://delistedgames.com/resident-evil-operation-raccoon-city/ |
| steam | Q1166232@pc | Dark Souls | delistedgames | 2018-05-08 | https://delistedgames.com/dark-souls-prepare-to-die-edition/ |
| steam | Q1514853@pc | Ghostbusters: The Video Game | delistedgames | 2017-02-06 | https://delistedgames.com/ghostbusters-the-video-game/ |
| steam | Q1974580@pc | The Jungle Book | delistedgames | 2019-07-03 | https://delistedgames.com/disneys-the-jungle-book/ |
| steam | Q1988780@pc | Driver: San Francisco | delistedgames | 2016-12-09 | https://delistedgames.com/driver-san-francisco/ |
| steam | Q2025168@pc | The Chronicles of Narnia: Prince Caspian | delistedgames | 2015-05-19 | https://delistedgames.com/the-chronicles-of-narnia-prince-caspian/ |
| steam | Q2250560@pc | Battlestations: Pacific | delistedgames | 2021-02-25 | https://delistedgames.com/battlestations-pacific/ |
| gog | Q2264793@pc | Slender: The Arrival | delistedgames | 2017-10-31 | https://delistedgames.com/slender-the-arrival/ |
| steam | Q2314853@pc | Midnight Club II | delistedgames | 2018-02-12 | https://delistedgames.com/midnight-club-ii/ |
| steam | Q2316701@pc | Duke Nukem: Manhattan Project | delistedgames | 2015-12-31 | https://delistedgames.com/duke-nukem-manhattan-project/ |
| steam | Q2368168@pc | Jurassic Park: The Game | delistedgames | 2018-11-14 | https://delistedgames.com/jurassic-park-the-game/ |
| steam | Q2420689@pc | Lost Planet 2 | delistedgames | 2021-11-09 | https://delistedgames.com/lost-planet-2/ |
| steam | Q2634628@pc | Operation Flashpoint: Red River | delistedgames | 2018-10-23 | https://delistedgames.com/operation-flashpoint-red-river/ |
| steam | Q2927389@pc | Bubble Ghost | delistedgames | 2024-10-17 | https://delistedgames.com/bubble-ghost/ |
| steam | Q3312841@pc | Might & Magic: Clash of Heroes | delistedgames | 2023-04-27 | https://delistedgames.com/might-magic-clash-of-heroes/ |
| steam | Q3621830@pc | Arctic Adventure | delistedgames | 2015-12-31 | https://delistedgames.com/arctic-adventure/ |
| steam | Q4691868@pc | Age of Booty | delistedgames | 2015-09-23 | https://delistedgames.com/age-of-booty/ |
| steam | Q4973485@pc | Broken Sword: Shadow of the Templars – The Director's Cut | delistedgames | 2024-11-06 | https://delistedgames.com/broken-sword-directors-cut/ |
| steam | Q5459950@pc | Flock! | delistedgames | 2024-05-08 | https://delistedgames.com/flock/ |
| steam | Q5557323@pc | Ghostbusters: Sanctum of Slime | delistedgames | 2017-02-06 | https://delistedgames.com/ghostbusters-sanctum-of-slime/ |
| steam | Q6730529@pc | Magic: The Gathering – Duels of the Planeswalkers 2012 | delistedgames | 2020-11-25 | https://delistedgames.com/magic-the-gathering-duels-of-the-planeswalkers-2012/ |
| steam | Q6730531@pc | Magic: The Gathering – Duels of the Planeswalkers 2013 | delistedgames | 2020-11-25 | https://delistedgames.com/magic-the-gathering-duels-of-the-planeswalkers-2013/ |
| steam | Q7283778@pc | Raiden IV | delistedgames | 2022-07-26 | https://delistedgames.com/raiden-iv/ |
| steam | Q7800668@pc | Ticket to Ride | delistedgames | 2023-10-03 | https://delistedgames.com/ticket-to-ride-classic-edition/ |
| steam | Q16267595@pc | Magic 2014 — Duels of the Planeswalkers | delistedgames | 2020-11-24 | https://delistedgames.com/magic-2014-duels-of-the-planeswalkers/ |
| steam | Q16982737@pc | Grid Autosport | delistedgames | 2020-07-01 | https://delistedgames.com/grid-autosport/ |
| steam | Q17457242@pc | F1 2014 | delistedgames | 2022-03-11 | https://delistedgames.com/f1-2014/ |
| steam | Q17494453@pc | Disney's Aladdin | delistedgames | 2019-06-14 | https://delistedgames.com/disneys-aladdin/ |
| steam | Q20031743@pc | Rocket League | delistedgames | 2020-09-23 | https://delistedgames.com/rocket-league/ |
| steam | Q28401316@pc | Toybox Turbos | delistedgames | 2025-03-14 | https://delistedgames.com/toybox-turbos/ |
| steam | Q1035505@pc | Heretic: Shadow of the Serpent Riders | delistedgames | 2025-08-07 | https://delistedgames.com/heretic-shadow-of-the-serpent-riders/ |
| gog | Q1035505@pc | Heretic: Shadow of the Serpent Riders | delistedgames | 2025-08-07 | https://delistedgames.com/heretic-shadow-of-the-serpent-riders/ |
| steam | Q1423930@pc | Hexen: Beyond Heretic | delistedgames | 2025-08-07 | https://delistedgames.com/hexen-beyond-heretic/ |
| gog | Q1423930@pc | Hexen: Beyond Heretic | delistedgames | 2025-08-07 | https://delistedgames.com/hexen-beyond-heretic/ |
| steam | Q122377869 | Head Over Heels | none |  |  |
| steam | Q123995749 | Real Myst | none |  |  |
| steam | Q7446152 | Sega Mega Drive Classic Collection | none |  |  |
| steam | Q4049308 | Serious Sam: Gold Edition | none |  |  |
| steam | Q65502565 | Duke Nukem 3D: Megaton Edition | none |  |  |
| steam | Q120795108 | Westward Collection | none |  |  |
| steam | Q135449100 | Strong Bad's Cool Game for Attractive People: Season 1 | none |  |  |
| steam | Q131906486 | Burnout: Paradise - The Ultimate Box | none |  |  |
| gog | Q136385693 | The Incredible Machine Mega Pack | none |  |  |
| gog | Q189784@pc | Doom | none |  |  |
| steam | Q4104@pc | Need for Speed: Shift | none |  |  |
| steam | Q55607@pc | Bonanza Bros. | none |  |  |
| steam | Q83265@pc | Grand Theft Auto: San Andreas | none |  |  |
| steam | Q94460@pc | Grand Theft Auto 2 | none |  |  |
| steam | Q195280@pc | Toy Story 3 | none |  |  |
| steam | Q389215@pc | Afterlife | none |  |  |
| gog | Q389215@pc | Afterlife | none |  |  |
| steam | Q427050@pc | Witchaven | none |  |  |
| gog | Q427050@pc | Witchaven | none |  |  |
| gog | Q477882@pc | Wing Commander: Prophecy | none |  |  |
| steam | Q532743@pc | I Am Alive | none |  |  |
| steam | Q535940@pc | Final Fantasy VI | none |  |  |
| steam | Q593781@pc | Flicky | none |  |  |
| steam | Q626822@pc | Phantasy Star IV | none |  |  |
| steam | Q642107@pc | Deus Ex: Human Revolution | none |  |  |
| steam | Q660148@pc | Condemned: Criminal Origins | none |  |  |
| steam | Q665135@pc | Brave | none |  |  |
| steam | Q676563@pc | Battlefield: Bad Company 2 | none |  |  |
| steam | Q684690@pc | Neighbours from Hell 2: On Vacation | none |  |  |
| steam | Q714782@pc | Sniper Elite V2 | none |  |  |
| steam | Q721001@pc | Phantasy Star II | none |  |  |
| steam | Q787462@pc | Golden Axe II | none |  |  |
| steam | Q794367@pc | Beyond Good & Evil | none |  |  |
| steam | Q900305@pc | Final Fantasy V | none |  |  |
| steam | Q914286@pc | Street Fighter IV | none |  |  |
| steam | Q942588@pc | Armed and Dangerous | none |  |  |
| gog | Q942588@pc | Armed and Dangerous | none |  |  |
| gog | Q951384@pc | Total Annihilation | none |  |  |
| steam | Q968138@pc | Grid 2 | none |  |  |
| steam | Q979080@pc | Bolt | none |  |  |
| steam | Q1046574@pc | Golden Axe | none |  |  |
| steam | Q1051980@pc | Unreal Tournament 3 | none |  |  |
| steam | Q1068778@pc | Tom Clancy's Rainbow Six | none |  |  |
| steam | Q1069752@pc | Gunstar Heroes | none |  |  |
| steam | Q1112940@pc | Columns | none |  |  |
| steam | Q1114671@pc | Leisure Suit Larry: Magna Cum Laude | none |  |  |
| steam | Q1114985@pc | Comix Zone | none |  |  |
| steam | Q1134672@pc | Alien Soldier | none |  |  |
| steam | Q1139272@pc | Crazy Taxi | none |  |  |
| steam | Q1143285@pc | Streets of Rage | none |  |  |
| gog | Q1166314@pc | Darksiders II | none |  |  |
| steam | Q1206683@pc | The King of Fighters XIII | none |  |  |
| steam | Q1264434@pc | Duke Nukem II | none |  |  |
| steam | Q1274056@pc | Shadow Man | none |  |  |
| steam | Q1275724@pc | Beyond Oasis | none |  |  |
| gog | Q1339030@pc | Limbo | none |  |  |
| steam | Q1355850@pc | Altered Beast | none |  |  |
| steam | Q1472780@pc | Fuel | none |  |  |
| steam | Q1486269@pc | Gods | none |  |  |
| steam | Q1855957@pc | Nights into Dreams | none |  |  |
| steam | Q1929072@pc | Shining Force | none |  |  |
| steam | Q1971610@pc | Ecco the Dolphin | none |  |  |
| steam | Q1979057@pc | Operation Flashpoint: Dragon Rising | none |  |  |
| steam | Q1979142@pc | Light Crusader | none |  |  |
| steam | Q1986123@pc | Toy Story Mania! | none |  |  |
| steam | Q2022824@pc | Saboteur | none |  |  |
| steam | Q2118860@pc | Pure | none |  |  |
| steam | Q2154888@pc | Ristar | none |  |  |
| steam | Q2160091@pc | Alien Storm | none |  |  |
| steam | Q2216367@pc | Sam & Max Beyond Time and Space | none |  |  |
| steam | Q2239210@pc | Sonic the Hedgehog Spinball | none |  |  |
| gog | Q2334324@pc | Sacred 2: Fallen Angel | none |  |  |
| steam | Q2337304@pc | Marvel: Ultimate Alliance | none |  |  |
| steam | Q2362073@pc | Dr. Robotnik's Mean Bean Machine | none |  |  |
| steam | Q2378952@pc | Vectorman | none |  |  |
| steam | Q2388752@pc | Sega Bass Fishing | none |  |  |
| steam | Q2410458@pc | Virtua Fighter 2 | none |  |  |
| steam | Q2412291@pc | NBA 2K12 | none |  |  |
| steam | Q2468652@pc | American McGee's Grimm | none |  |  |
| steam | Q2527245@pc | Call of Juarez: The Cartel | none |  |  |
| steam | Q2569030@pc | Streets of Rage 2 | none |  |  |
| steam | Q2615485@pc | Dirt: Showdown | none |  |  |
| steam | Q2627580@pc | Marvel: Ultimate Alliance 2 | none |  |  |
| steam | Q2628345@pc | Shining in the Darkness | none |  |  |
| gog | Q2630217@pc | Guilty Gear Isuka | none |  |  |
| steam | Q2638825@pc | Shinobi III: Return of the Ninja Master | none |  |  |
| steam | Q2656891@pc | Dynamite Headdy | none |  |  |
| steam | Q2660069@pc | Sword of Vermilion | none |  |  |
| steam | Q2702192@pc | Disney Universe | none |  |  |
| steam | Q2712152@pc | The Darkness | none |  |  |
| steam | Q2738582@pc | Shining Force II | none |  |  |
| steam | Q2745925@pc | The Revenge of Shinobi | none |  |  |
| steam | Q2785213@pc | Streets of Rage 3 | none |  |  |
| steam | Q2889334@pc | Kid Chameleon | none |  |  |
| gog | Q2982637@pc | Colin McRae Rally 2005 | none |  |  |
| steam | Q3120813@pc | Gunbird | none |  |  |
| steam | Q3358567@pc | OutRun 2006: Coast 2 Coast | none |  |  |
| steam | Q3492578@pc | Space Harrier II | none |  |  |
| steam | Q3530319@pc | ToeJam & Earl in Panic on Funkotron | none |  |  |
| steam | Q3555668@pc | Venus The Flytrap | none |  |  |
| steam | Q4037828@pc | ESWAT: City Under Siege | none |  |  |
| steam | Q4043591@pc | Magic: The Gathering – Duels of the Planeswalkers | none |  |  |
| steam | Q4047672@pc | Puzzle Quest 2 | none |  |  |
| steam | Q4657581@pc | A Kingdom for Keflings | none |  |  |
| steam | Q4895987@pc | Ford Racing 3 | none |  |  |
| steam | Q4943317@pc | Bookworm | none |  |  |
| steam | Q4959236@pc | BreakThru | none |  |  |
| gog | Q4959236@pc | BreakThru | none |  |  |
| steam | Q4964441@pc | Brian Lara International Cricket 2007 | none |  |  |
| steam | Q5152196@pc | Commander Keen in Keen Dreams | none |  |  |
| steam | Q7112096@pc | Outland | none |  |  |
| steam | Q7413089@pc | Samurai Aces | none |  |  |
| steam | Q7450594@pc | Sengoku Blade | none |  |  |
| gog | Q7800668@pc | Ticket to Ride | none |  |  |
| steam | Q11315414@pc | Sol Divide | none |  |  |
| steam | Q11680710@pc | Chicken Little | none |  |  |
| steam | Q16259302@pc | Strikers 1945 III | none |  |  |
| steam | Q16259348@pc | Super Thunder Blade | none |  |  |
| steam | Q16850104@pc | Cabela's Dangerous Hunts 2013 | none |  |  |
| steam | Q16970498@pc | Adventure Time: The Secret of the Nameless Kingdom | none |  |  |
| steam | Q20675858@pc | Disney's Chicken Little: Ace in Action | none |  |  |
| gog | Q22019785@pc | INSIDE | none |  |  |
| steam | Q42328578@pc | Zyconix | none |  |  |
| gog | Q43541160@pc | Human: Fall Flat | none |  |  |
| steam | Q59535090@pc | The Outer Worlds | none |  |  |
| gog | Q59535090@pc | The Outer Worlds | none |  |  |
| steam | Q901405@pc | RollerCoaster Tycoon 3 | none |  |  |
| steam | Q3059230@pc | Eternal Champions | none |  |  |
| steam | Q17452@pc | Grand Theft Auto V | none |  |  |
| steam | Q590516@pc | ARMA: Armed Assault | none |  |  |
| steam | Q590699@pc | Leisure Suit Larry in the Land of the Lounge Lizards | none |  |  |
| steam | Q625305@pc | Golden Axe III | none |  |  |
| gog | Q804859@pc | Baldur's Gate II: Shadows of Amn | none |  |  |
| steam | Q851032@pc | Gain Ground | none |  |  |
| steam | Q853541@pc | Sonic 3D Blast | none |  |  |
| steam | Q1584992@pc | Wonder Boy in Monster World | none |  |  |
| steam | Q1837963@pc | Vectorman 2 | none |  |  |
| steam | Q1967427@pc | Ecco: The Tides of Time | none |  |  |
| steam | Q2313010@pc | Alex Kidd in the Enchanted Castle | none |  |  |
| steam | Q2417526@pc | Leisure Suit Larry Goes Looking for Love (in Several Wrong Places) | none |  |  |
| steam | Q2527532@pc | Leisure Suit Larry 6: Shape Up or Slip Out! | none |  |  |
| steam | Q2623667@pc | Leisure Suit Larry 5: Passionate Patti Does a Little Undercover Work | none |  |  |
| steam | Q2742747@pc | Crack Down | none |  |  |
| steam | Q2904000@pc | Bio-Hazard Battle | none |  |  |
| steam | Q3020979@pc | DecapAttack | none |  |  |
| steam | Q3046920@pc | Ecco Jr. | none |  |  |
| steam | Q3067167@pc | Fatal Labyrinth | none |  |  |
| steam | Q3084448@pc | Phantasy Star III | none |  |  |
| steam | Q3569784@pc | Wonder Boy III: Monster Lair | none |  |  |
| steam | Q5985049@pc | Columns III | none |  |  |
| steam | Q7460497@pc | Shadow Dancer: The Secret of Shinobi | none |  |  |
| steam | Q10373364@pc | Sonic 3 & Knuckles | none |  |  |
| gog | Q11287334@pc | The Incredible Machine 3 | none |  |  |
| steam | Q15630929@pc | Hitman | none |  |  |
| steam | Q135448928@pc | Homestar Ruiner | none |  |  |


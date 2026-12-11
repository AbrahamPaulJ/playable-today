# Truth brief: every legal way to play each game today (run 6)

Today is December 11, 2026. You establish the truth for a pre-registered evaluation. You are given list ids from
`eval/agents6/questions.json`; each list has games (title as asked, first-release year, original platforms, Wikidata
QID `work`, and the VGHF study's own title and row). For **every game**, find **every official way to play it in the
United States today on a current device**, whatever the asker owns:

- **buy**: a digital listing you can purchase today on Steam, GOG, Epic, the Microsoft Store (Xbox One / Series X|S,
  or Windows PC), the PlayStation Store (PS4 / PS5), the Nintendo eShop (Switch / Switch 2); include the product
  name (the game itself, or a collection, remaster or port that **contains the same game**) and the devices it runs
  on (backward compatibility counts: a PS4 product runs on PS5, Xbox One and 360 back-compat titles run on Series X|S);
- **subscription**: a current catalogue that includes it: Nintendo Switch Online (+ Expansion Pack; GameCube on
  Switch 2 only), PlayStation Plus Essential / Extra / Premium (Premium Classics, PS3 streaming), Xbox Game Pass
  (Essential / Premium / Ultimate), PC Game Pass, Antstream Arcade; name the tier and devices.

Game identity: a route counts only if its product contains **that** game: the original, a port, a remaster, an
emulated re-release, or a compilation that includes it. **Not** a remake that is a different game, a same-named
different game, or a sequel. When the asked title is one platform's version (e.g. the Game Boy game), a product with
another platform's version of the same game counts (the question names the game), but say which version it is.
Physical and second-hand copies, ROMs and unofficial emulators do not count. Delisted products do not count, even
if a store page still exists ("no longer available", no purchase button, or the API says unavailable for the US).

Sources: the store pages and store APIs (Steam `store.steampowered.com/api/appdetails?appids=<id>&cc=us`,
steamdb.info, GOG `catalog.gog.com`, PlayStation Store `store.playstation.com/en-us`, Nintendo `nintendo.com/us`,
Xbox `xbox.com/en-US/games/store` or Microsoft's catalogue API), subscription catalogue lists (PlayStation's
`playstation.com/bin/imagic/gameslist?categoryList=plus-classics-list` and similar lists, the Game Pass catalogue,
Nintendo Classics pages), publisher posts, Wikipedia lists with revision ids, delistedgames.com. Use WebSearch and
WebFetch; if a site blocks scripts, say so and use another source. About 5 minutes per game; do not guess: mark
anything you cannot settle as `"unsure"` with the reason. **Do not use or look at any file in this repository other
than questions.json and this brief** (in particular nothing under data/, src/ or queries/: the graph is being
evaluated and must not inform the truth).

Write one JSON file, `eval/agents6/truth/<your batch name>.json`, exactly:

```json
{"checked": "2026-12-11", "by": "Claude Code agent (Sonnet)", "games": {
  "l01.1": {"title": "...", "work": "Q...", "routes": [
     {"how": "buy", "where": "Steam", "product": "...", "devices": ["pc"], "version": "the original DOS game",
      "evidence": "https://..."},
     {"how": "subscription", "where": "PlayStation Plus Premium", "product": "...", "devices": ["ps4", "ps5"],
      "evidence": "https://..."}],
   "not_counted": [{"product": "...", "why": "remake / delisted 2024-12-06 / different game", "evidence": "https://..."}],
   "unsure": "", "notes": ""}
}}
```

Keys are `<list id>.<game number in the list>`. Device ids: `pc`, `ps4`, `ps5`, `switch`, `switch2`, `xboxone`,
`xboxseries`. An empty `routes` list means no official way today. No em dashes anywhere. Reply with a two-line
summary: games done, how many have at least one route, and any game whose evidence was thin.

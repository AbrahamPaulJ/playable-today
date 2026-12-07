// title: Left a subscription since a date
// Games that left a subscription tier since $since (Game Pass, PlayStation Plus, Nintendo Switch Online):
// the OFFERS edge is kept and closed (`until`), never deleted, so the graph remembers what used to be included.
// Antstream dates come from archived catalogue lists: the first list a game is missing from.
// params: {"since": "2024-01-01"}
MATCH (s:Service)-[o:OFFERS]->(r:Release)-[:RELEASE_OF]->(w:Work)
WHERE o.until IS NOT NULL AND o.until >= date($since)
  AND NOT coalesce(o.until_is_harvest_day, false)  // harvest day = "gone when we first checked"
RETURN o.until AS left_on, s.name AS service, w.title AS game, r.title AS release
ORDER BY left_on DESC, service, game
LIMIT 100

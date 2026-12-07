// title: Delisted from a store since a date
// Store listings that ended since $since: games you could buy and then could not.
// params: {"since": "2020-01-01"}
MATCH (st:Store)-[s:SELLS]->(r:Release)-[:RELEASE_OF]->(w:Work)
WHERE s.until IS NOT NULL AND s.until >= date($since)
  AND NOT coalesce(s.until_is_harvest_day, false)  // harvest day = "gone when we first checked"
RETURN s.until AS delisted_on, st.name AS store, w.title AS game, r.title AS release
ORDER BY delisted_on DESC, store, game
LIMIT 100

// title: Joined a subscription since a date
// Games that joined a subscription tier since $since, newest first. The nightly job adds these from the live feed.
// params: {"since": "2024-01-01"}
MATCH (s:Service)-[o:OFFERS]->(r:Release)-[:RELEASE_OF]->(w:Work)
WHERE o.from IS NOT NULL AND o.from >= date($since)
  AND NOT coalesce(o.from_is_harvest_day, false)  // the first harvest day means "first seen", not when it joined
RETURN o.from AS joined_on, s.name AS service, w.title AS game, r.title AS release
ORDER BY joined_on DESC, service, game
LIMIT 100

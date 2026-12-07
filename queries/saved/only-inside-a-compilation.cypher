// title: Games sold today only inside a compilation
// Games you can buy today only inside a compilation: no release of the game itself is on sale, but a compilation
// that includes it is. A direct lookup says these games are gone; the graph walk finds them.
// params: {"asof": "2026-12-07"}
MATCH (c:Work)-[:DERIVED_FROM {kind: 'compilation'}]->(w:Work)
MATCH (cr:Release)-[:RELEASE_OF]->(c)
MATCH (st:Store)-[s:SELLS]->(cr)
WHERE (s.from IS NULL OR s.from <= date($asof)) AND (s.until IS NULL OR date($asof) < s.until)
  AND NOT EXISTS {
    MATCH (:Store)-[s2:SELLS]->(:Release)-[:RELEASE_OF]->(w)
    WHERE (s2.from IS NULL OR s2.from <= date($asof)) AND (s2.until IS NULL OR date($asof) < s2.until)
  }
RETURN w.title AS game, w.year AS year, collect(DISTINCT c.title)[0..3] AS inside, count(DISTINCT st) AS stores
ORDER BY year, game
LIMIT 200

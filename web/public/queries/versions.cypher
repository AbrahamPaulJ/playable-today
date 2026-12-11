// The platforms a game first came out on (original) or was ported to natively, for the version note: one Wikidata
// item covers every version of a game, so a route can be a different version than the one you remember.
MATCH (w:Work {key: $work})<-[:RELEASE_OF]-(r:Release)-[:RUNS_ON {mode: 'native'}]->(p:Platform)
WHERE r.kind IN ['original', 'port']
WITH p, collect(DISTINCT r.kind) AS kinds
RETURN p.id AS platform, p.name AS name, 'original' IN kinds AS original
ORDER BY original DESC, name

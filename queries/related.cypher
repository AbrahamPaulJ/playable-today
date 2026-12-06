// Games derived from this one that are NOT the same game (remakes, sequels and games based on it, as Wikidata
// records them): shown beside the routes as "related", never as a way to play the original.
MATCH (w:Work {key: $work})<-[d:DERIVED_FROM]-(v:Work)
WHERE NOT d.same
RETURN v.key AS key, v.title AS title, v.year AS year, d.kind AS kind, d.source AS source
ORDER BY v.year, v.title

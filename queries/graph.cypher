// The neighbourhood of one game ($work) that queries/routes.cypher walks, as edge rows, for the page's graph view:
// the game, the works that are the same game (DERIVED_FROM {same: true}, up to 3 hops, as the route query follows),
// what the game itself derives from and related games that are not the same game; their releases; the platforms
// those run on (and the consoles that play them through backward compatibility, PLAYS); the stores and subscription
// tiers that sell or offer them (with the tiers that include them and the devices they are ON); and the console
// stores the unchecked-listing branch would use (SHOP_FOR). No date filter: dated edges come back with from/until
// and the page fades them in and out as the date moves. Written from the bound end (relatedb/relate#1339).
MATCH (w:Work {key: $work})
MATCH (w)<-[:DERIVED_FROM {same: true}]-{0,3}(v:Work)
WITH w, collect(DISTINCT v) AS walk
CALL (w, walk) {
  RETURN w AS a, null AS rel, null AS b
  UNION
  UNWIND walk AS v
  MATCH (v)-[d:DERIVED_FROM]->(u:Work)
  WHERE u IN walk OR v = w
  RETURN v AS a, d AS rel, u AS b
  UNION
  MATCH (w)<-[d:DERIVED_FROM]-(u:Work)
  WHERE NOT d.same
  RETURN u AS a, d AS rel, w AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[ro:RELEASE_OF]->(v)
  RETURN r AS a, ro AS rel, v AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (x)-[s:SELLS|OFFERS]->(r)
  RETURN x AS a, s AS rel, r AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (r)-[ru:RUNS_ON]->(p:Platform)
  RETURN r AS a, ru AS rel, p AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (r)-[:RUNS_ON]->(p:Platform)<-[pl:PLAYS]-(hw:Platform)
  RETURN hw AS a, pl AS rel, p AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (x)-[:SELLS|OFFERS]->(r)
  MATCH (x)-[on:ON]->(hw:Platform)
  RETURN x AS a, on AS rel, hw AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (svc:Service)-[:OFFERS]->(r)
  MATCH (svc)<-[i:INCLUDES_TIER]-(top:Service)
  RETURN top AS a, i AS rel, svc AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (svc:Service)-[:OFFERS]->(r)
  MATCH (svc)<-[:INCLUDES_TIER]-(mid:Service)<-[i:INCLUDES_TIER]-(top:Service)
  RETURN top AS a, i AS rel, mid AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (r)-[:RUNS_ON {mode: 'native'}]->(p:Platform)<-[sf:SHOP_FOR]-(st:Store)
  WHERE NOT EXISTS { (st)-[:SELLS|NOT_LISTED]->(r) }
  RETURN st AS a, sf AS rel, p AS b
  UNION
  UNWIND walk AS v
  MATCH (r:Release)-[:RELEASE_OF]->(v)
  MATCH (r)-[:RUNS_ON {mode: 'native'}]->(:Platform)<-[:SHOP_FOR]-(st:Store)
  WHERE NOT EXISTS { (st)-[:SELLS|NOT_LISTED]->(r) }
  MATCH (st)-[on:ON]->(hw:Platform)
  RETURN st AS a, on AS rel, hw AS b
}
RETURN labels(a)[0] AS a_label, properties(a) AS a, type(rel) AS type, properties(rel) AS rel,
       labels(b)[0] AS b_label, properties(b) AS b

// Every legal way to play one game ($work) on what you own ($owned: platform and service ids), as of $asof.
// One statement: game -> remasters/ports/compilations (DERIVED_FROM {same: true}, up to 3 hops) -> releases -> how
// to get them. Remakes and games merely based on it are not the same game and are not followed (queries/related.cypher).
// Every variable-length pattern is written from its bound end (see relatedb/relate#1339).
MATCH (w:Work {key: $work})
WITH w, date($asof) AS asof
MATCH dpath = (w)<-[:DERIVED_FROM {same: true}]-{0,3}(v:Work)
MATCH (r:Release)-[ro:RELEASE_OF]->(v)
CALL (r, v, asof) {
  // 1. Buy it: a store listing that is live on the date, for a release that runs on something you own.
  MATCH (st:Store)-[s:SELLS]->(r)
  WHERE (s.from IS NULL OR s.from <= asof) AND (s.until IS NULL OR asof < s.until)
  MATCH (r)-[ru:RUNS_ON]->(p:Platform)
  WHERE ru.mode IN ['native', 'bc']
    AND (ru.from IS NULL OR ru.from <= asof) AND (ru.until IS NULL OR asof < ru.until)
  MATCH (p)<-[:PLAYS]-{0,1}(hw:Platform)
  WHERE hw.id IN $owned AND (st)-[:ON]->(hw) AND (hw.released IS NULL OR hw.released <= asof)
  RETURN 'buy' AS how, st.name AS via, st.id AS via_id, hw.name AS device, hw.id AS device_id,
         [s.source, ru.source] AS hop_sources
  UNION
  // 2. Buy it, listing not checked: a console release with no listing data at all in that console's own store
  //    (no listing, live or delisted, and no search that came back empty). Shown apart from checked listings, never as one.
  //    A backward-compatible title counts too (an Xbox 360 game the store check could not settle).
  MATCH (r)-[ru:RUNS_ON]->(p:Platform)<-[:SHOP_FOR]-(st:Store)
  WHERE ru.mode IN ['native', 'bc']
    AND (ru.from IS NULL OR ru.from <= asof) AND (ru.until IS NULL OR asof < ru.until)
    AND (ru.from IS NOT NULL OR r.year IS NULL OR r.year <= asof.year)
    // A native release older than the console it supposedly runs on is a platform list over-claiming (Wikidata lists
    // the 2001 Halo for Xbox Series): not a sign of a store listing.
    AND (ru.mode = 'bc' OR coalesce(r.year, v.year) IS NULL OR p.released IS NULL
         OR coalesce(r.year, v.year) >= p.released.year)
    AND NOT EXISTS { (st)-[:SELLS|NOT_LISTED]->(r) }
  MATCH (p)<-[:PLAYS]-{0,1}(hw:Platform)
  WHERE hw.id IN $owned AND (st)-[:ON]->(hw) AND (hw.released IS NULL OR hw.released <= asof)
  RETURN 'buy (listing not checked)' AS how, st.name AS via, st.id AS via_id, hw.name AS device, hw.id AS device_id,
         [ru.source] AS hop_sources
  UNION
  // 3. A subscription you hold (or a lower tier it includes) offers it, on a device you own that can run it.
  MATCH (svc:Service)-[o:OFFERS]->(r)
  WHERE (o.from IS NULL OR o.from <= asof) AND (o.until IS NULL OR asof < o.until)
  MATCH (svc)<-[:INCLUDES_TIER]-{0,2}(top:Service)
  WHERE top.id IN $owned
  MATCH (svc)-[:ON]->(hw:Platform)
  WHERE hw.id IN $owned AND (hw.released IS NULL OR hw.released <= asof)
    AND (NOT EXISTS { (r)-[:RUNS_ON]->() }
         OR EXISTS { (hw)-[:PLAYS]->{0,1}(:Platform)<-[:RUNS_ON]-(r) })
  WITH top, hw, collect(DISTINCT svc.name) AS tiers, collect(o.source)[0] AS src
  RETURN 'subscription' AS how,
         CASE WHEN top.name IN tiers THEN top.name ELSE top.name + ' > ' + tiers[0] END AS via, top.id AS via_id,
         hw.name AS device, hw.id AS device_id, [src] AS hop_sources
  UNION
  // 4. A copy you already own: through backward compatibility, or on its own (older) console that you still have.
  MATCH (r)-[ru:RUNS_ON]->(p:Platform)
  WHERE (ru.mode = 'bc' OR (ru.mode = 'native' AND NOT p.current))
    AND (ru.from IS NULL OR ru.from <= asof) AND (ru.until IS NULL OR asof < ru.until)
  MATCH (p)<-[:PLAYS]-{0,1}(hw:Platform)
  WHERE hw.id IN $owned AND (hw.released IS NULL OR hw.released <= asof)
  RETURN CASE WHEN ru.mode = 'bc' OR hw.id <> p.id THEN 'your copy (backward compatible)'
              ELSE 'your copy (on its own console)' END AS how,
         'disc or earlier purchase' AS via, null AS via_id,
         hw.name AS device, hw.id AS device_id, [ru.source] AS hop_sources
}
WITH DISTINCT how, via, via_id, device, device_id, r, ro, dpath, hop_sources
RETURN how, via, via_id, device, device_id, r.title AS release, r.kind AS release_kind,
       'compilation' IN [x IN relationships(dpath) | x.kind] AS in_compilation,
       [n IN nodes(dpath) | n.title] AS chain,
       [x IN relationships(dpath) | x.kind] AS chain_kinds,
       [x IN relationships(dpath) | x.source] + [ro.source] + hop_sources AS sources
ORDER BY how, via, device, release

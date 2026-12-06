// Every legal way to play one game ($work) on what you own ($owned: platform, service ids), as of $asof
// (a date or a 'YYYY-MM-DD' string, so the same file runs from Python, the CLI and the browser).
// One statement. Each row is a route; `chain` and `sources` are the path it walked, edge by edge.
// Note: variable-length patterns are written from their bound end; Relate 1.5.0 expands from the left node.
MATCH (w:Work {key: $work})
WITH w, date($asof) AS asof
MATCH dpath = (w)<-[:DERIVED_FROM]-{0,3}(v:Work)
MATCH (r:Release)-[ro:RELEASE_OF]->(v)
CALL (r, asof) {
  // 1. Buy it now: a store sells this release, and it runs on hardware you own (directly or by backward compatibility).
  MATCH (st:Store)-[s:SELLS]->(r)
  WHERE (s.from IS NULL OR s.from <= asof) AND (s.until IS NULL OR asof < s.until)
  MATCH (r)-[ru:RUNS_ON {mode: 'native'}]->(p:Platform)
  WHERE (ru.from IS NULL OR ru.from <= asof) AND (ru.until IS NULL OR asof < ru.until)
  MATCH (p)<-[:PLAYS]-{0,2}(hw:Platform)
  WHERE hw.id IN $owned AND (st)-[:ON]->(hw) AND (hw.released IS NULL OR hw.released <= asof)
  RETURN 'buy' AS how, st.name AS via, hw.name AS device, [s.source, ru.source] AS hop_sources
  UNION
  // 2. A subscription you have (or a tier it includes) offers this release on hardware you own.
  MATCH (svc:Service)-[o:OFFERS]->(r)
  WHERE (o.from IS NULL OR o.from <= asof) AND (o.until IS NULL OR asof < o.until)
  MATCH (svc)<-[:INCLUDES_TIER]-{0,2}(top:Service)
  WHERE top.id IN $owned
  MATCH (svc)-[:ON]->(hw:Platform)
  WHERE hw.id IN $owned AND (hw.released IS NULL OR hw.released <= asof)
  // One route per subscription you own, even when several of its tiers list the same release.
  WITH top, hw, collect(DISTINCT svc.name) AS tiers, collect(o.source)[0] AS src
  RETURN 'subscription' AS how,
         CASE WHEN top.name IN tiers THEN top.name ELSE top.name + ' > ' + tiers[0] END AS via,
         hw.name AS device, [src] AS hop_sources
  UNION
  // 3. A copy you already have still plays: title-specific backward compatibility.
  MATCH (r)-[ru:RUNS_ON {mode: 'bc'}]->(p:Platform)
  WHERE (ru.from IS NULL OR ru.from <= asof) AND (ru.until IS NULL OR asof < ru.until)
  MATCH (p)<-[:PLAYS]-{0,2}(hw:Platform)
  WHERE hw.id IN $owned AND (hw.released IS NULL OR hw.released <= asof)
  RETURN 'your copy (backward compatible)' AS how, 'disc or earlier purchase' AS via, hw.name AS device,
         [ru.source] AS hop_sources
}
RETURN how, via, device,
       r.title AS release, r.kind AS release_kind,
       ro.via = 'includes' AS in_compilation,
       [n IN nodes(dpath) | n.title] AS chain,
       [x IN relationships(dpath) | x.kind] AS chain_kinds,
       [x IN relationships(dpath) | x.source] + [ro.source] + hop_sources AS sources
ORDER BY how, via, device, release

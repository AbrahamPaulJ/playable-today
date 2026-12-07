// title: Games per subscription tier
// How many games each subscription tier carries on $asof, counting the lower tiers it includes
// (Game Pass Ultimate includes Premium includes Essential).
// params: {"asof": "2026-12-07"}
MATCH (top:Service)-[:INCLUDES_TIER]->{0,2}(svc:Service)-[o:OFFERS]->(r:Release)-[:RELEASE_OF]->(w:Work)
WHERE (o.from IS NULL OR o.from <= date($asof)) AND (o.until IS NULL OR date($asof) < o.until)
RETURN top.name AS tier, count(DISTINCT w) AS games
ORDER BY games DESC
